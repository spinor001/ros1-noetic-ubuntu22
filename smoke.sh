#!/bin/bash
set -eo pipefail
cd ~/ros1_noetic
test "$ROS_DISTRO" = noetic
test "$ROS_VERSION" = 1
! command -v ros2
rosversion -d
rosversion roslaunch
rosstack find ros_base
rospack list | wc -l
python3 -c 'import rospy,roslaunch,rosbag,rosmaster;print(rospy.__file__)'
export ROS_IP=127.0.0.1
port=$(python3 -c 'import socket;s=socket.socket();s.bind(("127.0.0.1",0));print(s.getsockname()[1])')
export ROS_MASTER_URI=http://127.0.0.1:$port
roscore -p "$port" >core.log 2>&1 &
core=$!
trap 'kill -TERM "$core" ${talker:+"$talker"} 2>/dev/null || true; wait' EXIT
for i in {1..20}; do rosnode list 2>/dev/null | grep -q /rosout && break; sleep .3; done
rosnode list
rosrun roscpp_tutorials talker >talker.log 2>&1 &
talker=$!
timeout 12 rostopic echo -n 1 /chatter |grep -i 'hello world'
rosservice call /talker/get_loggers >loggers.log
python3 - <<'PY'
from std_msgs.msg import String
import rosbag,tempfile
with tempfile.TemporaryDirectory() as d:
 with rosbag.Bag(d+'/test.bag','w',compression='bz2') as b:b.write('/check',String('ok'))
 with rosbag.Bag(d+'/test.bag') as b:assert next(b.read_messages()).message.data=='ok'
print('bag read/write OK')
PY
