unset AMENT_PREFIX_PATH COLCON_PREFIX_PATH CMAKE_PREFIX_PATH ROS_DISTRO ROS_VERSION ROS_PYTHON_VERSION ROS_LOCALHOST_ONLY ROS_PACKAGE_PATH ROS_ROOT ROS_ETC_DIR ROS_MASTER_URI ROS_HOSTNAME ROS_IP ROS_DOMAIN_ID RMW_IMPLEMENTATION
export PATH=/usr/local/bin:/usr/bin:/bin:/usr/local/sbin:/usr/sbin:/sbin
dep=$HOME/ros1_noetic/sysroot/usr
export PYTHONPATH=$dep/lib/python3/dist-packages
export LD_LIBRARY_PATH=$dep/lib/x86_64-linux-gnu
export LIBRARY_PATH=$LD_LIBRARY_PATH
export CPATH=$dep/include:$dep/include/x86_64-linux-gnu:$dep/include/apr-1.0
export PKG_CONFIG_PATH=$LD_LIBRARY_PATH/pkgconfig
export CMAKE_PREFIX_PATH=$dep
export SBCL_HOME=$dep/lib/sbcl
export PATH=$dep/bin:$PATH
