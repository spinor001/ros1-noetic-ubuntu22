#!/bin/bash
set -e
cd ~/ros1_noetic/gui
source ../clean.sh
source ../install/setup.bash
source env.sh
catkin_make -j12 -l16 install -DCMAKE_BUILD_TYPE=Release -DCATKIN_ENABLE_TESTING=OFF -DPYTHON_EXECUTABLE=/usr/bin/python3 -DCMAKE_INSTALL_PREFIX=$PWD/install -DCMAKE_CXX_STANDARD=17 -DCMAKE_CXX_FLAGS_RELEASE="-O1 -DNDEBUG" -DCMAKE_INSTALL_RPATH="$PWD/install/lib;$LD_LIBRARY_PATH" "$@"
