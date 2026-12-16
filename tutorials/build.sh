#!/bin/bash
set -e
cd ~/ros1_noetic/tutorials
source ../clean.sh
source ../install/setup.bash
source ../gui/activate.bash
source ../plot/activate.bash
source ../extras/activate.bash
source ../plugins/activate.bash
source ../moveit/activate.bash
source ../control/activate.bash
catkin_make -j9 -l15 install -DQt5X11Extras_DIR=$HOME/ros1_noetic/plot/root/usr/lib/x86_64-linux-gnu/cmake/Qt5X11Extras -DCMAKE_BUILD_TYPE=Release -DCMAKE_CXX_FLAGS_RELEASE="-O1 -DNDEBUG" -DCATKIN_ENABLE_TESTING=OFF -DPYTHON_EXECUTABLE=/usr/bin/python3 -DCMAKE_INSTALL_PREFIX=$PWD/install -DCMAKE_CXX_STANDARD=17 -DCMAKE_INSTALL_RPATH="$PWD/install/lib;$LD_LIBRARY_PATH" "$@"
