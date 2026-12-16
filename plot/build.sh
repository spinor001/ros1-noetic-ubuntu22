#!/bin/bash
set -e
cd ~/ros1_noetic/plot
source ../clean.sh
source ../install/setup.bash
source ../gui/activate.bash
source env.sh
source ../extras/optional.sh
qtav=$ep/include/x86_64-linux-gnu/qt5
catkin_make -j10 -DCMAKE_DISABLE_FIND_PACKAGE_fastcdr=ON -DQTAV_INCLUDE_DIR=$qtav/QtAV -DQTAVWIDGETS_INCLUDE_DIR=$qtav/QtAVWidgets -DQt5Network_DIR=/usr/lib/x86_64-linux-gnu/cmake/Qt5Network -DQt5Svg_DIR=$pj/lib/x86_64-linux-gnu/cmake/Qt5Svg -DQt5WebSockets_DIR=$pj/lib/x86_64-linux-gnu/cmake/Qt5WebSockets -DQt5X11Extras_DIR=$pj/lib/x86_64-linux-gnu/cmake/Qt5X11Extras -l16 install -DCMAKE_BUILD_TYPE=Release -DCATKIN_ENABLE_TESTING=OFF -DPYTHON_EXECUTABLE=/usr/bin/python3 -DCMAKE_INSTALL_PREFIX=$PWD/install -DCMAKE_CXX_STANDARD=17 -DCMAKE_CXX_FLAGS_RELEASE="-O2 -DNDEBUG" -DCMAKE_INSTALL_RPATH="$PWD/install/lib;$LD_LIBRARY_PATH" "$@"
