#!/bin/bash
set -e
cd "$HOME/ros1_noetic/tutorials"
export XDG_CONFIG_HOME=$PWD/testhome/.config LIBGL_ALWAYS_SOFTWARE=1 DISABLE_ROS1_EOL_WARNINGS=1
./gazebo >gazebo-launch.log 2>&1 &
launch=$!
trap 'kill -TERM "$launch" 2>/dev/null || true; wait' EXIT
sleep 6
kill -0 "$launch"
../control/panda python3 gazebo-cpp-test.py
timeout 180 ./gazebo check >gazebo-test.log 2>&1
timeout 180 ./gazebo check >gazebo-repeat.log 2>&1
xwininfo -root -tree | grep -E '"Gazebo"|tutorial.rviz - RViz'
