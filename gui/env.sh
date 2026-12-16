gui=$HOME/ros1_noetic/gui
g=$gui/root/usr
lib=$g/lib/x86_64-linux-gnu
export PATH=$g/bin:$PATH LD_LIBRARY_PATH=$lib:$g/lib:$LD_LIBRARY_PATH LIBRARY_PATH=$lib:$LIBRARY_PATH
export CPATH=$g/include:$g/include/x86_64-linux-gnu:$CPATH PKG_CONFIG_PATH=$lib/pkgconfig:$g/share/pkgconfig:$PKG_CONFIG_PATH
export CMAKE_PREFIX_PATH=$g:$CMAKE_PREFIX_PATH
export GAZEBO_INSTALL_PREFIX=$g SDF_PATH=$g/share/sdformat9
source "$g/share/gazebo/setup.sh"
