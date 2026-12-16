#!/bin/bash
set -e
cd ~/ros1_noetic/moveit
source ../clean.sh
source ../install/setup.bash
source ../gui/activate.bash
source ../plot/activate.bash
source ../extras/activate.bash
source ../plugins/activate.bash
source env.sh
catkin_make -DGLUT_glut_LIBRARY=/usr/lib/x86_64-linux-gnu/libglut.so.3 -DCATKIN_WHITELIST_PACKAGES="" -j11 -l16 install -DCMAKE_BUILD_TYPE=Release -DCMAKE_CXX_FLAGS_RELEASE="-O1 -DNDEBUG" -DCATKIN_ENABLE_TESTING=OFF -DPYTHON_EXECUTABLE=/usr/bin/python3 -DCMAKE_INSTALL_PREFIX=$PWD/install -DCMAKE_CXX_STANDARD=17 -DCMAKE_INSTALL_RPATH="$PWD/install/lib;$LD_LIBRARY_PATH" "$@"
