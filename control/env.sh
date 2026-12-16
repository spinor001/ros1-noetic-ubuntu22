cprefix=$HOME/ros1_noetic/control/root/usr
export CMAKE_PREFIX_PATH=$cprefix:$CMAKE_PREFIX_PATH
export LD_LIBRARY_PATH=$cprefix/lib:$cprefix/lib/x86_64-linux-gnu:$LD_LIBRARY_PATH
export PKG_CONFIG_PATH=$cprefix/lib/pkgconfig:$PKG_CONFIG_PATH
