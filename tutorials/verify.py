import os, time, subprocess as sp, signal, pathlib
os.environ.update(ROS_MASTER_URI='http://127.0.0.1:11322', ROS_IP='127.0.0.1', LIBGL_ALWAYS_SOFTWARE='1',DISABLE_ROS1_EOL_WARNINGS='1',XDG_CONFIG_HOME=os.path.abspath('testhome/.config'),PYTHONUNBUFFERED='1',ROSCONSOLE_STDOUT_LINE_BUFFERED='1')
import rospy
from sensor_msgs.msg import Joy
from moveit_msgs.msg import DisplayTrajectory,MoveGroupActionResult,ExecuteTrajectoryActionResult
from visualization_msgs.msg import MarkerArray
ps=[]
def start(log,*args):
 p=sp.Popen(['./panda',*args],stdout=open(log,'w'),stderr=sp.STDOUT,stdin=sp.PIPE,start_new_session=True)
 ps.append(p)
 return p
paths=[]; results=[]; marks=[]
def path(m):
 for t in m.trajectory:
  paths.append(len(t.joint_trajectory.points))
  print('points',paths[-1],flush=True)
def result(m):
 results.append(m.result.error_code.val)
 print(m._type,results[-1],flush=True)
def mark(m):
 marks.extend(a.text for a in m.markers if a.text)
try:
 demo=start('demo.log')
 time.sleep(3)
 assert demo.poll() is None
 rospy.init_node('check_panda_tutorial')
 rospy.wait_for_service('/get_planning_scene',30)
 rospy.Subscriber('/move_group/display_planned_path',DisplayTrajectory,path)
 rospy.Subscriber('/rviz_visual_tools',MarkerArray,mark)
 rospy.Subscriber('/move_group/result',MoveGroupActionResult,result)
 rospy.Subscriber('/execute_trajectory/result',ExecuteTrajectoryActionResult,result)
 pub=rospy.Publisher('/rviz_visual_tools_gui',Joy,queue_size=1)
 time.sleep(4)
 print(rospy.get_param('/move_group/moveit_controller_manager'),flush=True)
 cpp=start('cpp.log','cpp')
 for i in range(65):
  time.sleep(1.3)
  if i==10: sp.check_call(['python3','../plot/grab.py'])
  if cpp.poll() is not None: break
  pub.publish(Joy(buttons=[0,1,0,0,0]))
 print('cpp',cpp.poll(),paths,results,marks,flush=True)
 log=pathlib.Path('cpp.log').read_text()
 assert cpp.poll()==0 and all('Visualizing plan '+str(i)+' (' in log for i in range(1,8)) and 'FAILED' not in log and '100.00% achieved' in log
 assert len(paths)>=6 and min(paths)>0 and marks and results==[1]*6
 results.clear()
 py=start('python.log','python')
 py.communicate(input=b'\n'*24,timeout=100)
 time.sleep(1)
 print('python',py.poll(),paths,results,flush=True)
 assert py.returncode==0 and 'Python tutorial demo complete!' in pathlib.Path('python.log').read_text() and results==[1]*4
finally:
 for p in reversed(ps):
  if p.poll() is None:
   os.killpg(p.pid,signal.SIGINT)
   p.wait(timeout=30)
