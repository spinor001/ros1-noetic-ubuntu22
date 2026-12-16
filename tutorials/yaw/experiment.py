"""Panda contact-only pick and place in the private Gazebo world."""
import csv, os, sys, time, math, collections
import actionlib, rospy, moveit_commander as mc
from controller_manager_msgs.srv import ListControllers
from geometry_msgs.msg import PoseStamped
from gazebo_msgs.msg import ContactsState, ModelStates
from gazebo_msgs.srv import GetJointProperties, GetModelState
from franka_gripper.msg import MoveAction, MoveGoal, GraspAction, GraspGoal
from control_msgs.msg import FollowJointTrajectoryActionResult

def require(ok,why):
    if not ok:
        raise RuntimeError(why)

require(os.environ.get('ROS_MASTER_URI')=='http://127.0.0.1:11325' and
        os.environ.get('GAZEBO_MASTER_URI')=='http://127.0.0.1:11355','请使用 yaw/panda')
mc.roscpp_initialize(sys.argv)
rospy.init_node('panda_vision',anonymous=True)
for service in ['/controller_manager/list_controllers','/gazebo/get_model_state','/get_planning_scene']:
    rospy.wait_for_service(service,timeout=35)
require(rospy.get_param('/use_sim_time',False) and
        'franka_gazebo/FrankaHWSim' in rospy.get_param('/robot_description','') and
        'SimpleControllerManager' in rospy.get_param('/move_group/moveit_controller_manager',''),'需要 Gazebo 仿真')
ctrl='effort_joint_trajectory_controller'
ls=rospy.ServiceProxy('/controller_manager/list_controllers',ListControllers)
for _ in range(50):
    states={c.name:c.state for c in ls().controller}
    if all(states.get(n)=='running' for n in [ctrl,'franka_state_controller','franka_gripper']):
        break
    time.sleep(.4)
else:
    raise RuntimeError(states)
model=rospy.ServiceProxy('/gazebo/get_model_state',GetModelState)
joint=rospy.ServiceProxy('/gazebo/get_joint_properties',GetJointProperties)
def box():
    r=model('pick_box','world')
    require(r.success,'请先启动 yaw/panda 场景')
    p=r.pose.position
    return (p.x,p.y,p.z)

def tilt():
    q=model('pick_box','world').pose.orientation
    return math.degrees(math.acos(max(-1,min(1,1-2*(q.x*q.x+q.y*q.y)))))

def width():
    return sum(joint('panda::panda_finger_joint'+str(i)).position[0] for i in (1,2))

contacts=collections.deque(maxlen=300)
rows=[]
results=[]
stage='start'
def contact(m):
    names=' '.join(s.collision1_name+' '+s.collision2_name for s in m.states)
    contacts.append((rospy.get_time(),*(int(n in names) for n in ['leftfinger','rightfinger','pick_table'])))

def sample(m):
    now=rospy.get_time()
    if rows and now-rows[-1][0]<.019: return
    if 'pick_box' not in m.name or not contacts: return
    p=m.pose[m.name.index('pick_box')].position
    t,l,r,b=contacts[-1]
    rows.append((now,stage,p.x,p.y,p.z,l,r,b,now-t))
subs=[rospy.Subscriber('/pick_contacts',ContactsState,contact,queue_size=10),
      rospy.Subscriber('/gazebo/model_states',ModelStates,sample,queue_size=3),
      rospy.Subscriber('/'+ctrl+'/follow_joint_trajectory/result',FollowJointTrajectoryActionResult,
                       lambda m:results.append((m.status.status,m.result.error_code)))]
arm=mc.MoveGroupCommander('panda_arm')
scene=mc.PlanningSceneInterface(synchronous=True)
move=actionlib.SimpleActionClient('/franka_gripper/move',MoveAction)
grasp=actionlib.SimpleActionClient('/franka_gripper/grasp',GraspAction)
for client in (move,grasp):
    require(client.wait_for_server(rospy.Duration(10)),'等待夹爪超时')
def command(client,goal):
    client.send_goal(goal)
    if not client.wait_for_result(rospy.Duration(8)):
        client.cancel_goal()
        raise RuntimeError('夹爪超时')
    result=client.get_result()
    print(stage,result)
    require(client.get_state()==3 and result.success,'夹爪动作失败')
    rospy.sleep(.25)

def report():
    for _ in range(80):
        now=rospy.get_time()
        recent=[x for x in list(contacts) if 0<=now-x[0]<.18]
        if len(recent)>=5: break
        time.sleep(.025)
    require(len(recent)>=5,'缺少接触反馈')
    rates=[sum(x[i] for x in recent)/len(recent) for i in (1,2,3)]
    w=width()
    print(stage,'width',round(w,6),'contacts',*(round(a,2) for a in rates))
    return w,rates

from gazebo_msgs.srv import GetLinkState
link=rospy.ServiceProxy('/gazebo/get_link_state',GetLinkState)

def yaw(q):
    return math.degrees(math.atan2(2*(q.w*q.z+q.x*q.y),1-2*(q.y*q.y+q.z*q.z)))

def box_yaw():
    r=model('pick_box','world')
    require(r.success,'模型读取失败')
    return yaw(r.pose.orientation)

def hand_yaw():
    r=link('panda::panda_leftfinger','world')
    require(r.success,'夹爪读取失败')
    return yaw(r.link_state.pose.orientation)

def wrap(deg,period=360):
    return (deg+period/2)%period-period/2

def travel(name,xy,z,angle=0.):
    x,y=xy
    global stage
    stage=name
    pose=PoseStamped().pose
    pose.position.x,pose.position.y,pose.position.z=x,y,z
    half=math.radians(angle-45)/2  # link8 -> downward hand has a fixed 45 degree offset
    pose.orientation.x,pose.orientation.y=-math.cos(half),-math.sin(half)
    path,f=arm.compute_cartesian_path([pose],.006,avoid_collisions=True)
    require(f>.999999 and len(path.joint_trajectory.points)>1,f'{name} 路径不完整 {f}')
    path=arm.retime_trajectory(arm.get_current_state(),path,.22,.16)
    print(name,'points',len(path.joint_trajectory.points),'duration',path.joint_trajectory.points[-1].time_from_start.to_sec())
    results.clear()
    ok=arm.execute(path,wait=True)
    rospy.sleep(.35)
    require(ok and results==[(3,0)],f'{name} 执行失败 {results}')
    actual=arm.get_current_pose().pose.position
    require(math.dist((actual.x,actual.y,actual.z),(x,y,z))<.005,'末端偏差过大')
    return report()

import random, json, pathlib, datetime
from gazebo_msgs.msg import ModelState
from gazebo_msgs.srv import SetModelState
from camera import detect

def randomize(rng):
    # Only the test fixture moves the block, before exposure and with the arm clear.
    p=arm.get_current_pose().pose.position
    require(p.z>.37 and tilt()<2 and abs(box()[2]-.15)<.003,'请先重启视觉场景')
    report_state=report()[1]
    require(report_state[2]>.8 and max(report_state[:2])==0,'盒子未独立落稳')
    m=ModelState(model_name='pick_box',reference_frame='world')
    m.pose.position.x=rng.uniform(.405,.515)
    m.pose.position.y=rng.uniform(-.185,-.075)
    m.pose.position.z=.151
    half=rng.uniform(-math.pi,math.pi)/2
    m.pose.orientation.z=math.sin(half)
    m.pose.orientation.w=math.cos(half)
    res=rospy.ServiceProxy('/gazebo/set_model_state',SetModelState)(m)
    require(res.success,res.status_message)
    rospy.sleep(.8)

def ready():
    global stage
    stage='home'
    arm.set_named_target('ready')
    arm.set_max_velocity_scaling_factor(.25)
    arm.set_max_acceleration_scaling_factor(.18)
    ok,path,_,_=arm.plan()
    require(ok and len(path.joint_trajectory.points)>1,'回位规划失败')
    results.clear()
    ok=arm.execute(path,wait=True)
    rospy.sleep(.4)
    require(ok and results==[(3,0)],f'回位失败 {results}')
    target=arm.get_named_target_values('ready')
    require(max(abs(target[n]-q) for n,q in zip(arm.get_active_joints(),arm.get_current_joint_values()))<.005,'回位偏差')
    print('ready OK')

def execute(estimate):
    global stage
    src=estimate[:2]
    dst=estimate[3:5]
    stage='open'
    command(move,MoveGoal(width=.076,speed=.08))
    require(width()>.069,'未张开')
    angle=wrap(estimate[6],90)
    print('grasp yaw',angle)
    travel('approach',src,.39,angle)
    travel('descend',src,estimate[2]+.086,angle)
    measured=hand_yaw()
    print('finger yaw',measured)
    require(abs(wrap(measured-angle))<1,'指尖角度误差')
    stage='grasp'
    goal=GraspGoal(width=.04,speed=.05,force=12.)
    goal.epsilon.inner=goal.epsilon.outer=.003
    command(grasp,goal)
    w,c=report()
    require(.037<w<.043 and min(c[:2])>.7,'双指未夹住')
    for label,xy,z in [('lift',src,.39),('carry',dst,.39),('lower',dst,estimate[5]+.152)]:
        w,c=travel(label,xy,z,angle if label=='lift' else 0.)
        require(min(c[:2])>.7 and c[2]==0 and .037<w<.043,'搬运中失去抓持')
    stage='release'
    command(move,MoveGoal(width=.076,speed=.08))
    w,c=report()
    require(w>.069 and max(c[:2])==0 and c[2]>.8,'释放失败')
    travel('retreat',dst,.39)
    ready()
    stage='settle'
    rospy.sleep(1)
    return measured

def validate(estimate,truth,initial,measured):
    # All ground-truth comparisons take place after the last trajectory.
    end=box()
    flight=[r for r in rows if r[1]=='carry']
    rest=[r for r in rows if r[1]=='settle']
    err=1000*math.dist(estimate[:2],truth[:2])
    final=1000*math.dist(end[:2],(.46,.13))
    print('truth',truth,'end',end,'vision_mm',err,'place_mm',final)
    require(err<3 and abs(estimate[2]-truth[2]-.03)<.003,'RGB-D 定位偏差')
    require(len(flight)>20 and all(r[5:8]==(1,1,0) and r[4]>.25 and abs(r[8])<.1 for r in flight),'搬运接触异常')
    require(len(rest)>20 and all(math.dist(r[2:5],end)<.001 and r[5:8]==(0,0,1) for r in rest)
            and math.dist(end,(.46,.13,.15))<.006 and tilt()<2,'未稳定放置')
    final_yaw=box_yaw()
    yaw_error=abs(wrap(estimate[6]-initial))
    grasp_error=abs(wrap(measured-initial,90))
    place_angle=abs(wrap(final_yaw,90))
    print('initial, measured, final',initial,measured,final_yaw,'errors',yaw_error,grasp_error,place_angle)
    require(yaw_error<3 and grasp_error<3 and place_angle<4,'角度超差')
    return dict(truth_yaw=initial,gripper_yaw=measured,goal_yaw=wrap(estimate[6],90),
                final_yaw=final_yaw,yaw_error=yaw_error,grasp_error=grasp_error,place_angle=place_angle,truth=truth,estimate=estimate.tolist(),end=end,vision_mm=err,place_mm=final,
                lift_mm=1000*(max(r[4] for r in flight)-truth[2]),carry_samples=len(flight))

def main():
    global stage
    mode=sys.argv[1]
    count=int(sys.argv[2]) if mode=='check' and len(sys.argv)>2 else 1
    require(1<=count<=30,'试验次数 1 到 30')
    seed=int(sys.argv[3]) if mode=='check' and len(sys.argv)>3 else random.SystemRandom().randrange(2**32)
    rng=random.Random(seed)
    first=int(sys.argv[4]) if mode=='check' and len(sys.argv)>4 else 1
    require(1<=first<=1000,'起始序号须在 1 到 1000 之间')
    for _ in range(3*(first-1)):
        rng.random()
    root=pathlib.Path('results')/datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f')
    print('results',root,'seed',seed)
    table=PoseStamped()
    table.header.frame_id='world'
    table.pose.orientation.w=1
    table.pose.position.x=.46
    table.pose.position.z=.06
    scene.add_box('pick_table',table,size=(.36,.56,.12))
    require('pick_table' in scene.get_known_object_names(),'工作台缺失')
    rospy.sleep(.7)
    for i in range(count):
        folder=root/str(i+first)
        folder.mkdir(parents=True)
        stage='start'
        rows.clear()
        record={'seed':seed,'trial':i+first,'mode':mode}
        try:
            if mode in ('random','check'):
                randomize(rng)
            estimate=detect(folder)
            record['estimate']=estimate.tolist()
            print('RGB-D',estimate,flush=True)
            if mode in ('random','detect'): return
            truth=box()
            initial=box_yaw()
            record['truth_yaw']=initial
            measured=execute(estimate)
            record.update(validate(estimate,truth,initial,measured))
            print('PASS',i+1,'/',count)
        except Exception as e:
            record['error']=str(e)
            raise
        finally:
            (folder/'result.json').write_text(json.dumps(record,indent=2,ensure_ascii=False))
            with open(folder/'trace.csv','w') as out:
                writer=csv.writer(out)
                writer.writerow(['sim_s','stage','x','y','z','left','right','table','contact_age'])
                writer.writerows(list(rows))
try:
    main()
finally:
    mc.roscpp_shutdown()
