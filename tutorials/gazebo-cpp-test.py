import rospy, time, signal, subprocess
from sensor_msgs.msg import Joy
rospy.init_node('gazebo_tutorial_check',anonymous=True)
pub=rospy.Publisher('/rviz_visual_tools_gui',Joy,queue_size=1)
p=subprocess.Popen(['./gazebo','cpp'],stdout=open('gazebo-cpp.log','w'),stderr=subprocess.STDOUT)
try:
    for i in range(75):
        if p.poll() is not None: break
        time.sleep(1)
        pub.publish(Joy(buttons=[0,1,0,0,0]))
    log=open('gazebo-cpp.log').read()
    if p.poll()!=0 or 'FAILED' in log or '100.00% achieved' not in log or not all('Visualizing plan '+str(i)+' (' in log for i in range(1,8)):
        raise RuntimeError('查看 gazebo-cpp.log')
finally:
    if p.poll() is None:
        p.send_signal(signal.SIGINT)
        p.wait(timeout=20)
