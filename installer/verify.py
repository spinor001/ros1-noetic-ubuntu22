"""Verify installed versions, overlay isolation and dynamically loaded modules."""
import csv
import os
from pathlib import Path
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET

root=Path(sys.argv[1])
errors=[]
with open(sys.argv[2]) as f:
    rows=list(csv.DictReader(f))
for row in rows:
    p=root/row['layer']/'install/share'/row['package']/'package.xml'
    if not p.is_file() or ET.parse(p).findtext('version')!=row['version']:
        errors.append(str(p))
for var in ['PATH','PYTHONPATH','CMAKE_PREFIX_PATH','LD_LIBRARY_PATH','ROS_PACKAGE_PATH']:
    if '/opt/ros/humble' in os.environ.get(var,''):
        errors.append(var+' 混入 Humble')
for cmd in ['roscore','rviz','gazebo','gzserver','plotjuggler','rqt','rqt_graph','roslaunch']:
    if not shutil.which(cmd):
        errors.append('找不到 '+cmd)
libs=['gui/install/lib/libgazebo_ros_openni_kinect.so','gui/install/lib/libgazebo_ros_bumper.so',
      'control/install/lib/libgazebo_ros_control.so','moveit/install/lib/moveit_ros_move_group/move_group',
      'tutorials/install/lib/moveit_tutorials/move_group_interface_tutorial']
libs+=['plot/install/lib/plotjuggler/lib'+name+'.so' for name in
       ['DataStreamMQTT_Mosquitto','PublisherVideoViewer','DataLoadParquet','DataStreamZcm',
        'DataLoadZcm','DataStreamZMQ','DataStreamWebSocket']]
libs += ['plot/install/lib/plotjuggler_ros/lib'+name+'.so' for name in
         ['DataLoadROS','DataStreamROS','RosTopicPublisher','RosoutPublisher']]
for lib in libs:
    res=subprocess.run(['ldd',root/lib],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
    if res.returncode or 'not found' in res.stdout or '/opt/ros/humble/' in res.stdout:
        errors.append(lib+' '+str([s for s in res.stdout.splitlines() if 'not found' in s or 'humble' in s]))
if errors:
    sys.exit('\n'.join(errors))
import rospy, cv2, cv_bridge, tf2_ros, moveit_commander, rqt_gui, rosbag, franka_gripper.msg
print(f'已验证 {len(rows)} 个安装包的版本、关键动态库和 Python 模块')
