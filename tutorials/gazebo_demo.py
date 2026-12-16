"""Run the installed MoveIt tutorial against the local Panda Gazebo simulation."""
import os
import runpy
import sys
import time
from pathlib import Path
import numpy as np
import rospy
import moveit_commander as mc
from controller_manager_msgs.srv import ListControllers
from gazebo_msgs.srv import GetJointProperties
from control_msgs.msg import (FollowJointTrajectoryActionGoal, FollowJointTrajectoryActionResult,
                              FollowJointTrajectoryActionFeedback)

def require(ok, message):
    if not ok:
        raise RuntimeError(message)

ctrl = 'effort_joint_trajectory_controller'
joints = ['panda_joint%d' % i for i in range(1,8)]
base = '/' + ctrl + '/follow_joint_trajectory/'
mode = sys.argv[1]
require(os.environ['ROS_MASTER_URI']=='http://127.0.0.1:11321' and
        os.environ['GAZEBO_MASTER_URI']=='http://127.0.0.1:11351', '请使用 tutorials/gazebo 启动')
for service in ['/gazebo/get_joint_properties','/controller_manager/list_controllers','/get_planning_scene']:
    rospy.wait_for_service(service, timeout=40)
require(rospy.get_param('/use_sim_time',False) and
        'franka_gazebo/FrankaHWSim' in rospy.get_param('/robot_description','') and
        'SimpleControllerManager' in rospy.get_param('/move_group/moveit_controller_manager',''),
        '未检测到 Panda Gazebo 仿真')
ls = rospy.ServiceProxy('/controller_manager/list_controllers',ListControllers)
for _ in range(60):
    states = {c.name:c.state for c in ls().controller}
    if all(states.get(c)=='running' for c in [ctrl,'franka_state_controller','franka_gripper']):
        break
    time.sleep(.4)
else:
    raise RuntimeError(states)
print('controllers',states)
read = rospy.ServiceProxy('/gazebo/get_joint_properties',GetJointProperties)
def positions():
    values=[]
    for name in joints:
        r=read('panda::'+name)
        require(r.success and r.position, r.status_message)
        values.append(r.position[0])
    return np.array(values)

print('Gazebo initial',positions())
if mode=='cpp':
    os.execlp('roslaunch','roslaunch','moveit_tutorials','move_group_interface_tutorial.launch')

def main():
    src = Path(__file__).parent/'install/lib/moveit_tutorials/move_group_python_interface_tutorial.py'
    tutorial = runpy.run_path(str(src))
    demo = tutorial['MoveGroupPythonInterfaceTutorial']()
    group = demo.move_group
    group.set_planning_time(10)
    group.set_max_velocity_scaling_factor(.2)
    group.set_max_acceleration_scaling_factor(.2)
    goals, results, feedback = [], [], []
    subs = [rospy.Subscriber(base+topic, msg, data.append, queue_size=500)
            for topic,msg,data in [('goal',FollowJointTrajectoryActionGoal,goals),
                                   ('result',FollowJointTrajectoryActionResult,results),
                                   ('feedback',FollowJointTrajectoryActionFeedback,feedback)]]
    time.sleep(1)
    rows=[]
    def step(label, action):
        if mode=='run':
            input('按回车开始 '+label+' … ')
        before=positions()
        goals.clear()
        results.clear()
        feedback.clear()
        print('开始',label)
        ok=action()
        rospy.sleep(.6)
        require(len(goals)==1, f'{label} 收到 {len(goals)} 个控制器目标')
        g=goals[0]
        traj=g.goal.trajectory
        require(set(traj.joint_names)==set(joints) and len(traj.points)>1,'轨迹不完整')
        goal_id=g.goal_id.id
        statuses=[(m.status.status,m.result.error_code) for m in results if m.status.goal_id.id==goal_id]
        require(statuses==[(3,0)], f'{label} 控制器执行失败 {statuses}')
        samples=[m.feedback for m in feedback if m.status.goal_id.id==goal_id]
        require(len(samples)>2, '缺少轨迹反馈')
        for f in samples:
            idx = [f.joint_names.index(n) for n in joints]
            rows.append([label, f.header.stamp.to_sec()] +
                        [point.positions[i] for point in (f.desired,f.actual) for i in idx])
        peak=np.max(np.abs([f.error.positions for f in samples]))
        target=np.array([traj.points[-1].positions[traj.joint_names.index(n)] for n in joints])
        after=positions()
        err=np.max(np.abs(target-after))
        delta=np.max(np.abs(before-after))
        print('target',target,'\nGazebo',after)
        print(f'{label} points={len(traj.points)} samples={len(samples)} action={statuses} max_change={delta:.6f} tracking_peak={peak:.6f} final_error={err:.6f} rad')
        require(ok and delta>.01 and peak<.05 and err<.01, f'{label} 未通过检查，示例返回 {ok}')
    def cartesian(scale):
        plan, fraction=demo.plan_cartesian_path(scale)
        print('Cartesian fraction',fraction)
        require(fraction>=.999999,'笛卡尔路径不完整，停止执行')
        demo.display_trajectory(plan)
        return group.execute(plan, wait=True)
    step('关节目标',demo.go_to_joint_state)
    def pose_goal():
        # Seed the redundant seventh DOF near the branch with room for both Cartesian paths.
        from moveit_msgs.srv import GetPositionIK, GetPositionIKRequest
        from geometry_msgs.msg import PoseStamped
        pose=PoseStamped()
        pose.header.frame_id=group.get_planning_frame()
        pose.pose.orientation.w=1
        pose.pose.position.x,pose.pose.position.y,pose.pose.position.z=.4,.1,.4
        req=GetPositionIKRequest()
        ik=req.ik_request
        ik.group_name='panda_arm'
        ik.ik_link_name=group.get_end_effector_link()
        ik.pose_stamped=pose
        ik.avoid_collisions=True
        ik.timeout=rospy.Duration(2)
        ik.robot_state=demo.robot.get_current_state()
        js=ik.robot_state.joint_state
        seed=dict(zip(joints,[-1.33,-1.05,1.76,-2.55,-1.73,1.04,.65]))
        js.position=[seed.get(n,v) for n,v in zip(js.name,js.position)]
        response=rospy.ServiceProxy('/compute_ik',GetPositionIK)(req)
        require(response.error_code.val==1,'位姿逆解失败')
        sol=response.solution.joint_state
        target={n:v for n,v in zip(sol.name,sol.position) if n in joints}
        require(len(target)==7,'逆解不完整')
        success=group.go(target,wait=True)
        group.stop()
        return success and tutorial['all_close'](pose.pose,group.get_current_pose().pose,.01)
    step('位姿目标',pose_goal)
    step('笛卡尔路径',lambda:cartesian(1))
    require('box' not in demo.scene.get_known_object_names() and
            not demo.scene.get_attached_objects(['box']),'规划场景内已有 box')
    require(demo.add_box(),'添加盒子失败')
    try:
        require(demo.attach_box(),'附着盒子失败')
        step('附着盒子返回',lambda:cartesian(-1))
    finally:
        if demo.scene.get_attached_objects(['box']):
            require(demo.detach_box(),'分离盒子失败')
        require(demo.remove_box(),'移除盒子失败')
    import csv
    with open('gazebo-feedback.csv','w',newline='') as out:
        writer=csv.writer(out)
        writer.writerow(['stage','sim_time']+[k+n for k in ['desired_','actual_'] for n in joints])
        writer.writerows(rows)
    print('PASS 4/4')
try:
    main()
finally:
    mc.roscpp_shutdown()
