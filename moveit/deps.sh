#!/bin/bash
set -e
cd ~/ros1_noetic/moveit
source ../clean.sh
source ../install/setup.bash
if [[ $1 == bootstrap ]]; then
 cd bootstrap
 catkin_make install -j4 -DCATKIN_ENABLE_TESTING=OFF -DPYTHON_EXECUTABLE=/usr/bin/python3 -DCMAKE_INSTALL_PREFIX=$PWD/install
else
 cmake -S "$1" -B "$1-build" -DCMAKE_BUILD_TYPE=Release -DCMAKE_CXX_FLAGS_RELEASE="-O1 -DNDEBUG" -DCMAKE_INSTALL_PREFIX=$PWD/root/usr -DCMAKE_CXX_STANDARD=17 -DBUILD_TESTING=OFF -DBUILD_TESTS=OFF -DBUILD_EXAMPLES=OFF -DBUILD_PYTHON_INTERFACE=ON -DPYTHON_EXECUTABLE=/usr/bin/python3
 cmake --build "$1-build" -j6 --target install
fi
