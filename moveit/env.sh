mi=$HOME/ros1_noetic/moveit/root/usr
export PATH=$mi/bin:$PATH
export PYTHONPATH=$mi/lib/python3/dist-packages:$mi/lib/python3.10/site-packages:$mi/lib/python3.10/dist-packages:$PYTHONPATH
export LD_LIBRARY_PATH=$mi/lib:$mi/lib/x86_64-linux-gnu:$LD_LIBRARY_PATH
export CPATH=$mi/include:$CPATH
export LIBRARY_PATH=$mi/lib:$mi/lib/x86_64-linux-gnu:$LIBRARY_PATH
export CMAKE_PREFIX_PATH=$mi:$CMAKE_PREFIX_PATH
export PKG_CONFIG_PATH=$mi/lib/pkgconfig:$mi/lib/x86_64-linux-gnu/pkgconfig:$PKG_CONFIG_PATH
source "$HOME/ros1_noetic/moveit/bootstrap/install/setup.bash" --extend || return 1
