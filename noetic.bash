source "$HOME/ros1_noetic/clean.sh" || return 1
export ROS_HOME="$HOME/ros1_noetic/ros_home"
export ROS_LOG_DIR="$ROS_HOME/log"
source "$HOME/ros1_noetic/install/setup.bash" || return 1
source "$HOME/ros1_noetic/gui/activate.bash" || return 1
source "$HOME/ros1_noetic/plot/activate.bash" || return 1
source "$HOME/ros1_noetic/extras/activate.bash" || return 1
source "$HOME/ros1_noetic/plugins/activate.bash" || return 1
source "$HOME/ros1_noetic/moveit/activate.bash" || return 1
source "$HOME/ros1_noetic/control/activate.bash" || return 1
source "$HOME/ros1_noetic/tutorials/activate.bash" || return 1
if [[ $- == *i* ]]; then
  PS1='(noetic) \u@\h:\w\$ '
fi
