source "$HOME/ros1_noetic/gui/env.sh" || return 1
source "$HOME/ros1_noetic/gui/install/setup.bash" || return 1
export GAZEBO_PLUGIN_PATH="$HOME/ros1_noetic/gui/install/lib:${GAZEBO_PLUGIN_PATH%:}"
export GAZEBO_MODEL_PATH="${GAZEBO_MODEL_PATH%:}"
export GAZEBO_RESOURCE_PATH="${GAZEBO_RESOURCE_PATH%:}"
export LD_LIBRARY_PATH="${LD_LIBRARY_PATH%:}"
unset gui g lib
