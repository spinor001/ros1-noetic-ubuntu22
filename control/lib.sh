#!/bin/bash
set -e
cd ~/ros1_noetic/control
source ../clean.sh
source env.sh
cmake -S libfranka -B franka-build -DCMAKE_INSTALL_PREFIX=$cprefix -DCMAKE_BUILD_TYPE=Release -DBUILD_EXAMPLES=OFF -DBUILD_TESTS=OFF
cmake --build franka-build --target install -j8
