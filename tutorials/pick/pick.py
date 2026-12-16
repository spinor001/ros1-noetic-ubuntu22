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

require(os.environ.get('ROS_MASTER_URI')=='http://127.0.0.1:11323' and
        os.environ.get('GAZEBO_MASTER_URI')=='http://127.0.0.1:11353','请使用 pick/panda')
mc.roscpp_initialize(sys.argv)
rospy.init_node('panda_pick_place',anonymous=True)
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
    require(r.success,'请先启动 pick/panda 场景')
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
    p=box()
    recent=[x for x in list(contacts) if rospy.get_time()-x[0]<.18]
    require(len(recent)>=5,'缺少接触反馈')
    rates=[sum(x[i] for x in recent)/len(recent) for i in (1,2,3)]
    w=width()
    print(stage,'tilt',round(tilt(),3),'xyz',*(round(a,6) for a in p),'width',round(w,6),'contacts',*(round(a,2) for a in rates))
    return p,w,rates

def travel(name,y,z):
    global stage
    stage=name
    pose=PoseStamped().pose
    pose.position.x,pose.position.y,pose.position.z=.46,y,z
    pose.orientation.x,pose.orientation.y=-math.cos(math.pi/8),math.sin(math.pi/8)
    path,f=arm.compute_cartesian_path([pose],.006,avoid_collisions=True)
    require(f>.999999 and len(path.joint_trajectory.points)>1,f'{name} 路径不完整 {f}')
    path=arm.retime_trajectory(arm.get_current_state(),path,.22,.16)
    print(name,'points',len(path.joint_trajectory.points),'duration',path.joint_trajectory.points[-1].time_from_start.to_sec())
    results.clear()
    ok=arm.execute(path,wait=True)
    rospy.sleep(.35)
    require(ok and results==[(3,0)],f'{name} 执行失败 {results}')
    actual=arm.get_current_pose().pose.position
    require(math.dist((actual.x,actual.y,actual.z),(.46,y,z))<.005,'末端偏差过大')
    return report()

def pause(msg):
    if sys.argv[1]=='run': input(msg+'，按回车继续 ')

def main():
    global stage
    rospy.sleep(.6)
    p,w,c=report()
    src=min([-.13,.13],key=lambda y:abs(p[1]-y))
    dst=-src
    require(math.dist(p,(.46,src,.15))<.006 and c[2]>.8,'盒子未在起点稳定放置，请重启专用仿真')
    table=PoseStamped()
    table.header.frame_id='world'
    table.pose.orientation.w=1
    table.pose.position.x=.46
    table.pose.position.z=.06
    scene.add_box('pick_table',table,size=(.36,.56,.12))
    require('pick_table' in scene.get_known_object_names(),'工作台未加入规划场景')
    pause('准备接近')
    stage='open'
    command(move,MoveGoal(width=.076,speed=.08))
    require(width()>.069,'未张开')
    start=arm.get_current_pose().pose.position
    if math.dist((start.x,start.y,start.z),(.46,src,.39))>.002:
        travel('approach',src,.39)
    travel('descend',src,.266)
    pause('准备夹紧并提升')
    stage='grasp'
    goal=GraspGoal(width=.04,speed=.05,force=12.)
    goal.epsilon.inner=goal.epsilon.outer=.003
    command(grasp,goal)
    p,w,c=report()
    require(.037<w<.043 and min(c[:2])>.7,'双指未夹住')
    def held(info,y):
        p,w,c=info
        require(min(c[:2])>.7 and c[2]==0 and .037<w<.043 and
                math.dist(p,(.46,y, .274))<.012,'搬运中失去抓持')
    held(travel('lift',src,.39),src)
    held(travel('carry',dst,.39),dst)
    pause('准备下降并松开')
    p,w,c=travel('lower',dst,.272)
    require(min(c[:2])>.7 and abs(p[2]-.156)<.006,'下降时失去夹持')
    stage='release'
    command(move,MoveGoal(width=.076,speed=.08))
    p,w,c=report()
    require(w>.069 and max(c[:2])==0 and c[2]>.8,'释放失败')
    p,w,c=travel('retreat',dst,.39)
    stage='settle'
    rospy.sleep(1)
    end,w,c=report()
    require(math.dist(p,end)<.001 and math.dist(end,(.46,dst,.15))<.006 and
            c[2]>.8 and max(c[:2])==0 and tilt()<2,'未稳定放置')
    flight=[r for r in rows if r[1]=='carry']
    require(len(flight)>20 and all(r[5:8]==(1,1,0) and r[4]>.25 and r[8]<.1 for r in flight),'搬运过程接触异常')
    print('dual contact carry samples',len(flight))
    print('PASS',src,'->',dst,'horizontal_error_mm',1000*math.dist(end[:2],(.46,dst)))
try:
    main()
finally:
    with open('trace.csv','w') as out:
        writer=csv.writer(out)
        writer.writerow(['sim_s','stage','x','y','z','left','right','table','contact_age'])
        writer.writerows(rows)
    mc.roscpp_shutdown()
