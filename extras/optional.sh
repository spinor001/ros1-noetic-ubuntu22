extra=$HOME/ros1_noetic/extras
ep=$extra/root/usr
export LD_LIBRARY_PATH=$ep/lib/x86_64-linux-gnu:$ep/lib:$extra/arrow/pyarrow:$LD_LIBRARY_PATH
export CMAKE_PREFIX_PATH=$ep:$CMAKE_PREFIX_PATH
export PJ_ZCM_INSTALL_DIR=$ep
