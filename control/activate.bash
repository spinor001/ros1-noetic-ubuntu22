source "$HOME/ros1_noetic/control/env.sh" || return 1
source "$HOME/ros1_noetic/control/install/setup.bash" || return 1
export GAZEBO_PLUGIN_PATH="$HOME/ros1_noetic/control/install/lib:$GAZEBO_PLUGIN_PATH"
unset cprefix
