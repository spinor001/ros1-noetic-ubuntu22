# ROS 1 Noetic on Ubuntu 22.04

## 一键源码安装

适用于 Ubuntu 22.04 amd64、系统 Python 3.10 和 Bash。使用普通用户，确保 Ubuntu 的 main、universe 软件源可用，准备足够磁盘空间和内存。建议预留 20 GB 以上空间，内存紧张时使用 `--jobs 1`。首次下载需要访问 GitHub、PyPI 和 Ubuntu 软件源。

```bash
git clone https://github.com/spinor001/ros1-noetic-ubuntu22.git
cd ros1-noetic-ubuntu22
./install.sh --install-host-deps
```

安装目录默认为 `~/ros1_noetic`。**已有手工安装时，改用新的空闲路径**，例如 `./install.sh --prefix "$HOME/noetic-jammy" --install-host-deps`。目录由脚本创建。不要在仓库内安装，也不要对整个脚本使用 sudo。后文使用默认路径，选择自定义目录时请替换命令中的前缀。

- 主机已有开发依赖时，直接执行 `./install.sh` 即可，不需要 sudo。用 `./install.sh --check` 只检查系统和主机包。
- `--install-host-deps` 允许通过 sudo apt-get 补装缺失的通用开发包。先模拟 APT 事务，如果涉及移除、更新已有包或引入 ros-* 包就退出。APT 索引过期时先自行运行 `sudo apt-get update`。脚本不会卸载、升级或切换 Humble，不写入 /opt/ros 和 ~/.bashrc。
- Noetic、RViz、gazebo_ros_pkgs、PlotJuggler、rqt、MoveIt、控制器、Franka 及教程从源码编译。Gazebo Classic 11 本体、QtAV、Mosquitto 等从 Jammy 二进制包私有解包，Arrow 与 Parquet 来自 PyArrow wheel。ZCM 从源码构建。系统提供编译器、Qt、OpenCV、PCL 等公共依赖。
- [源码锁定清单](installer/sources.json)、[私有 deb 校验清单](installer/debs.json)、[工作区布局](installer/layout.json) 和 [兼容补丁](installer/jammy.diff) 共同定义构建输入。下载后先校验 SHA-256。安装器不从现有 Noetic 复制构建产物。
- 安装结束自动检查包版本、关键动态库、Python 导入、roscore、话题收发和 rosbag 读写。Gazebo 与 RViz 图形仿真需要可用的显示环境，请按后文单独启动。

### 缓存、续装和验证

下列命令各自独立，在仓库根目录执行。

```bash
# 仅预取，默认缓存为 ~/.cache/noetic-jammy
./install.sh --download-only

# 仅校验、解包、修补并生成工作区，不编译
./install.sh --prepare-only --offline --prefix "$HOME/noetic-jammy"

# 继续编译或在中断后重试，可降低并行数
./install.sh --offline --prefix "$HOME/noetic-jammy" --jobs 2

# 检查已由同版本安装器完成的工作区
./install.sh --verify-only --prefix "$HOME/noetic-jammy"
```

`--offline` 要求已具备主机依赖和完整缓存。可以用 `--cache 路径` 指定独立缓存目录。脚本在安装目录下的 `.build-logs` 保存各阶段日志与完成标志，失败后使用同一前缀和同一版仓库重试。相同版本会跳过已成功阶段。若安装器输入发生变化或检测到非本脚本管理的目录，会拒绝覆盖。不要移动已编译工作区，CMake 和 catkin 的安装文件包含绝对路径。

如果 apt-get 提示找不到包，请检查软件源和索引。若某个锁定文件在镜像中不存在，安装器会尝试 Ubuntu 官方归档与快照；校验失败不会继续。若编译出现 cc1plus 被终止，查看内存占用并降低并发。脚本未修改默认 ROS 环境，退出 Noetic 子终端后仍可使用 Humble。

### 安装器验证范围

在已有 Humble 的 Ubuntu 22.04 amd64 上，使用独立目录从源码分层构建，再用 Git 导出的安装器复跑 13 个构建阶段。另从空目录验证下载缓存、SHA-256 校验、解包、补丁及工作区生成。已检查 261 条安装包版本记录和关键插件的动态库依赖，完成 roscore、话题和 rosbag 测试。新构建的 Gazebo 场景用种子 123 的第 3 个姿态完成 RGB-D 物理抓放，水平落点误差约 0.51 mm。测试前后 Humble 的 273 个包清单和原有 .bashrc 校验值一致。

这台主机已具备开发依赖，未在全新 Ubuntu 上实测 sudo 补装步骤。可在仓库中运行 `python3 installer/test_installer.py` 测试校验失败、已有目录保护、APT 计划拦截和断点续装逻辑。

## 环境切换

新开终端执行 `~/ros1_noetic/noetic` 即可进入独立 Bash，执行 `exit` 返回原环境。
也可以直接执行 `~/ros1_noetic/noetic roscore` 或 `~/ros1_noetic/noetic rosversion -d`。
请勿在已加载 Humble 的终端直接 source install/setup.bash。启动脚本会同时配置私有依赖和日志目录。

基础环境包含 ros_base、ros_tutorials 和 roslint。RViz 与 Gazebo 的配置见下文。
源码位于 src，使用 Noetic 发行版清单 distro.yaml 中的版本。jammy.patch 记录 rosconsole 的 log4cxx 接口修改，已应用。
sysroot 保存独立解包的 Jammy 依赖及 rosversion 入口，install 保存编译结果。请保持目录位置不变。
如需重新编译当前源码，执行 `bash ~/ros1_noetic/build.sh`。编译时关闭上游测试，验证脚本可用 `~/ros1_noetic/noetic bash ~/ros1_noetic/smoke.sh` 运行。
用户项目建议在单独的 catkin 工作空间开发。

## 启动 Gazebo 和 RViz

打开两个普通终端。第一个终端运行以下命令，启动 Gazebo 空世界。roslaunch 会在需要时自动启动 ROS Master。

```bash
~/ros1_noetic/noetic roslaunch gazebo_ros empty_world.launch
```

等 Gazebo 启动后，在第二个终端启动 RViz。

```bash
~/ros1_noetic/noetic rviz
```

空世界只提供地面和光照。RViz 需要订阅 ROS 话题并设置正确的 Fixed Frame 才能显示机器人数据。空世界没有发布 map 坐标系时，RViz 可能提示缺少该坐标系。

只需要仿真服务时，在第一条命令末尾加上 `gui:=false`。只运行 RViz 时，可以先在另一终端执行 `~/ros1_noetic/noetic roscore`。结束仿真可按 Ctrl+C。

## 图形组件与维护

- RViz 1.14.26、gazebo_ros、gazebo_plugins 和 gazebo_msgs 2.9.3 从 Noetic 源码编译，源码位于 `~/ros1_noetic/gui/src`，安装到 `~/ros1_noetic/gui/install`。
- Gazebo Classic 11.10.2 和所需的额外系统库来自 Ubuntu 22.04 软件包，单独解包到 `~/ros1_noetic/gui/root`。保留该目录及其路径。Noetic 与 Gazebo Classic 都已停止官方维护。
- 本机将 kdl_parser 调整为 C++17，为 RViz 单独查找 OgreOverlay，并为 Gazebo 使用动态 Protobuf 库。运行 `bash ~/ros1_noetic/gui/build.sh` 可基于现有依赖重新编译图形组件。
- 通过 `noetic.bash` 加载 `gui/activate.bash`，仅在 Noetic 子进程中启用相关路径。普通终端仍默认使用 Humble，运行 `rviz2` 可启动 ROS 2 版本。

## PlotJuggler 曲线分析

在普通终端运行 `~/ros1_noetic/noetic plotjuggler`。若已进入 Noetic 子终端，直接执行 `plotjuggler`。安装前已打开的 Noetic 子终端需退出后重新进入。

- 实时查看 ROS 1 话题时，先启动 roscore 或 Gazebo 的 ROS 启动文件，并确保有节点发布数据。在 Streaming 下拉框选择 **ROS Topic Subscriber**，点击 **Start**，选中话题并确认。展开左侧 Timeseries List，将数值字段拖入右侧图表。
- 离线打开 rosbag 无需启动 roscore。使用 Data 区域的加载按钮，或运行 `~/ros1_noetic/noetic plotjuggler -d /实际路径/记录.bag`，选中要导入的话题并确认。
- 也可执行 `~/ros1_noetic/noetic roslaunch plotjuggler_ros plotjuggler.launch`。

PlotJuggler 3.9.1 和 plotjuggler_ros 2.1.1 从源码编译。源码和私有 Qt 依赖分别位于 `~/ros1_noetic/plot/src` 和 `~/ros1_noetic/plot/root`。本机将 ros_type_introspection 调整为 C++17，并为 ZeroMQ 插件指定动态库。使用 `bash ~/ros1_noetic/plot/build.sh` 可在本机重新编译。可选插件的使用方法见下文。

## rqt 和 rqt_graph

rqt 0.5.5、rqt_graph 0.4.16 和 qt_gui_core 0.4.5 已从 Noetic 源码编译。已打开的 Noetic 终端请先执行 `exit`，重新运行 `~/ros1_noetic/noetic`。普通终端仍默认加载 ROS 2 Humble。

先在一个普通终端执行 `~/ros1_noetic/noetic roscore`。如果已有 ROS Master，直接在另一个终端选用以下命令。

```bash
~/ros1_noetic/noetic rqt
~/ros1_noetic/noetic rqt_graph
```

第一条打开插件管理界面，可从 Plugins → Introspection → Node Graph 打开节点图。第二条直接打开节点图。启动发布与订阅节点后，点击刷新按钮查看连接。若只看到空图，请检查 `~/ros1_noetic/noetic rosnode list`，并检查图中的隐藏选项。

Noetic 的 rqt 使用独立配置 `~/.config/ros.org/rqt_gui_noetic.ini`（设置 XDG_CONFIG_HOME 时以该目录为准）。Humble 保留原配置和 `/opt/ros/humble/bin` 命令。重新编译 rqt 可执行 `bash ~/ros1_noetic/extras/build.sh`。

## rqt 常用插件与机器人插件

已安装 Noetic 的 `rqt_common_plugins` 0.4.11 和 `rqt_robot_plugins` 0.5.8。两个集合共依赖 30 个包，其中 27 个提供可单独打开的界面。`rqt_bag_plugins` 在 Bag 内提供图像和曲线视图，`rqt_py_common` 是共享工具库，`rqt_robot_dashboard` 是开发机器人仪表盘的框架。

如果 rqt 已经在运行，请先关闭窗口。已有的 Noetic 子终端需退出后重新进入。在普通终端执行以下命令，重新扫描插件并打开 rqt。使用实时数据前请确认 ROS Master 已启动。

```bash
~/ros1_noetic/noetic rqt --force-discover
```

从 **Plugins** 菜单选择工具。也可以在普通终端单独启动下列命令。

| 用途 | 命令 |
|---|---|
| 查看所有顶层插件标识 | `~/ros1_noetic/noetic rqt --list-plugins` |
| 浏览话题 | `~/ros1_noetic/noetic rqt_topic` |
| 绘制数值曲线 | `~/ros1_noetic/noetic rqt_plot` |
| 查看图像 | `~/ros1_noetic/noetic rqt_image_view` |
| 打开录制文件 | `~/ros1_noetic/noetic rqt_bag` |
| 查看 TF 树 | `~/ros1_noetic/noetic rqt --standalone rqt_tf_tree.tf_tree.RosTfTree` |
| 在 rqt 中打开 RViz | `~/ros1_noetic/noetic rqt --standalone rqt_rviz/RViz` |

机器人插件显示的内容取决于当前 ROS 网络中的节点和话题。MoveIt 监视插件需要已有的 MoveIt 环境。Robot Steering 会发布速度指令，连接实机前请核对目标话题。

### 安装与维护

源码位于 `~/ros1_noetic/plugins/src`，构建结果位于 `plugins/install`，私有依赖位于 `plugins/root`。Noetic 启动脚本会自动加载 `plugins/activate.bash`。本地 QtPy 将 Noetic 使用的 pyqt 别名映射为 pyqt5，使 Plot 和 Bag 的曲线插件可以加载。重装私有 QtPy 时需保留这项修改。

使用 `bash ~/ros1_noetic/plugins/build.sh` 可在本机基于现有依赖重新编译两个集合。默认终端的 rqt 仍属于 Humble，两个版本的插件目录和布局配置相互独立。

## PlotJuggler 可选插件

运行 `~/ros1_noetic/noetic plotjuggler`，按数据源选择功能。

- **MQTT** 在 Streaming 选择 MQTT Subscriber (Mosquitto)，点击 Start。填写服务器地址、端口和 Topics filter，按消息格式选择 json 等解析器。点击 Connect，等消息出现，选中话题并确认。过滤框中的占位符不生效，需要输入实际话题名。插件会在本地 Qt 设置中保存连接信息，包括明文密码。测试使用临时回环服务，已停止，未启用系统 MQTT 服务。
- **视频** 在 Publishers 勾选 Video Viewer，点击 Load Video 载入文件。可以按帧号或毫秒时间关联曲线。打开文件后默认暂停，拖动滑块查看画面，也可使用 Decode as individual images 逐帧解码。
- **Parquet** 使用 Data 加载 .parquet 文件，选择时间列，或用行号作为横轴。
- **ZCM** 提供实时订阅和日志导入两个插件。解析自定义消息时需提供对应的类型库。已验证插件加载，未验证实际 ZCM 数据。

扩展依赖位于 `~/ros1_noetic/extras`。QtAV 与 Mosquitto 从 Ubuntu 软件包私有解包，Arrow 和 Parquet 使用 PyArrow 16.1.0 提供的 C++ 库，ZCM 从源码编译。PlotJuggler 构建脚本已配置这些依赖，MQTT 空过滤器提示和账户字段修正记录在 `extras/mqtt.patch`。保留这些目录以供运行及重新编译。

## MoveIt 1 运动规划

本机的 ROS 1 Noetic 使用 MoveIt 1.1.16，包含 move_group、MoveIt Commander、RViz MotionPlanning 插件、Setup Assistant，以及 OMPL、CHOMP 和 Pilz 规划器。已打开的 Noetic 子终端请先退出再进入，以加载新路径。普通终端默认使用 ROS 2 Humble。

### 用 Panda 示例试运行

在普通终端执行以下命令。示例默认启动 RViz 和模拟控制器，不需要 Gazebo 或实体机械臂。没有 ROS Master 时，roslaunch 会自动启动一个。

```bash
~/ros1_noetic/noetic roslaunch panda_moveit_config demo.launch moveit_controller_manager:=fake
```

等模型加载完成后，在 RViz 的 **MotionPlanning** 面板选择 `panda_arm`。在 **Planning** 页将目标设为 `extended`，点击 **Plan** 预览轨迹。使用上面的模拟控制器时，点击 **Execute** 可观察模拟关节运动。按 Ctrl+C 结束示例。

只运行规划节点时，在命令末尾加上 `use_rviz:=false`。若要为自己的机器人生成配置，在另一个普通终端启动配置助手。

```bash
~/ros1_noetic/noetic roslaunch moveit_setup_assistant setup_assistant.launch
```

### 检查版本与维护

```bash
~/ros1_noetic/noetic rosversion moveit_core
~/ros1_noetic/noetic python3 -c 'import moveit_commander; print(moveit_commander.__file__)'
```

源码、安装结果和私有依赖分别在 `~/ros1_noetic/moveit/src`、`moveit/install` 和 `moveit/root/usr` 下。启动脚本会加载 `moveit/activate.bash`。不要把 Noetic 的 setup.bash 追加到默认终端配置中。

MoveIt 及其 ROS 依赖按本地 Noetic 发行清单从源码构建。EigenPy 3.8.2、Ruckig 0.9.2、pybind11_catkin 2.10.3 分开构建，OMPL 等依赖来自本地解包的 Ubuntu 22.04 软件包。基于现有依赖重新编译 MoveIt 可运行 `bash ~/ros1_noetic/moveit/build.sh`。


本机兼容性调整包括将 spacenav_node 和 rosparam_shortcuts 切换至 C++17，修正 Noetic 私有 FCL 配置中的 libccd 路径，以及指定系统已有的 GLUT 动态库。安装验证使用独立 ROS Master 和虚拟显示器，已检查 Panda 的 OMPL 规划、模拟执行、RViz 模型显示和 Setup Assistant 启动。此处的 demo.launch 仅用模拟控制器。Gazebo 联合仿真见下一节。未连接实机，未配置 MongoDB。

## MoveIt 与 Gazebo 联合仿真

本机已安装 ros_control 0.20.0、ros_controllers 0.22.0、gazebo_ros_control 2.9.3、franka_gazebo 0.10.1 和 libfranka 0.9.2。使用 Panda 七轴机械臂和双指夹爪，Gazebo Classic 11 负责物理仿真，RViz 显示 MoveIt 规划和关节反馈。

### 一条命令启动

在普通终端执行以下命令。无需单独运行 roscore、Gazebo 或上一节的 demo.launch。

```bash
~/ros1_noetic/control/panda
```

启动脚本加载 Noetic，并在本机使用 ROS Master 端口 11321 和 Gazebo Master 端口 11351。若端口占用，脚本会提示后退出。已启动的普通 Noetic 终端默认连接 11311，请用下面带 panda 前缀的命令访问本次仿真。

1. 等待 Gazebo 和 RViz 都显示 Panda 模型，终端出现 `You can start planning now!`，确认 Gazebo 正在运行。
2. 在 RViz 的 MotionPlanning → Planning 选择 `panda_arm`，Start State 设为当前状态。切换到 Joints 页，将第一关节从初始 0 调到约 0.35 弧度，或拖动末端交互标记设置目标。
3. 回到 Planning 页，点击 Plan 预览轨迹，再点击 Execute。观察左侧或另一个窗口中的 Gazebo 模型跟随动作。单独点击 Plan 只显示规划预览。
4. 测试夹爪时，选择 `panda_hand`，将 Goal State 设为 `open`，再规划并执行。
5. 在启动终端按 Ctrl+C 关闭。等待 roslaunch 完成退出后再重启。

### 查看控制器和关节反馈

仿真运行时，在第二个普通终端按需执行以下命令。

```bash
~/ros1_noetic/control/panda rosservice call /controller_manager/list_controllers
~/ros1_noetic/control/panda rostopic echo -n 1 /joint_states
~/ros1_noetic/control/panda rosservice call /gazebo/get_joint_properties "joint_name: 'panda::panda_joint1'"
~/ros1_noetic/control/panda rqt_graph
```

正常情况下 `franka_state_controller`、`effort_joint_trajectory_controller`、`franka_gripper` 均为 `running`。MoveIt 通过 `/effort_joint_trajectory_controller/follow_joint_trajectory` 发送轨迹，Gazebo 通过 `gazebo_ros_control` 和 `franka_gazebo/FrankaHWSim` 更新模型。夹爪使用 `/franka_gripper/gripper_action`。

如果已有专用的 Noetic 环境，希望使用该环境的默认端口，可单独运行 `~/ros1_noetic/noetic roslaunch panda_moveit_config demo_gazebo.launch`。这与上面的一键启动是两种不同的入口，选择一个即可。普通入口可追加 `gazebo_gui:=false` 关闭 Gazebo 界面，RViz 仍会启动。

### 本机验证与维护

- 用虚拟显示器和软件渲染测试了两个窗口。通过 MoveIt Commander 和 OMPL 规划并执行轨迹，控制器返回成功。Gazebo 回读第一关节约 0.350 弧度，七关节最大目标误差小于 0.001 弧度。夹爪打开后两指各约 0.035 米。这些是本机测试结果，不代表实机精度。
- 启动时 Franka 插件可能提示根命名空间与 arm_id 不同，插件采用 panda。退出时 Gazebo 服务可能先于控制器关闭，出现卸载通信警告或 SIGTERM 提示。测试中 roslaunch 最终正常退出，未遗留仿真进程。
- 源码和安装目录在 `~/ros1_noetic/control/src`、`~/ros1_noetic/control/install`，私有依赖在 `control/root/usr`。复用 MoveIt 工作空间中已有的 hardware_interface、joint_limits_interface 和 controller_manager_msgs。Noetic 启动脚本只在子进程加载 `control/activate.bash`。
- 本机使用 C++17 构建 Franka ROS 包和 boost_sml。基于现有源码和依赖重新编译时，先运行 `bash ~/ros1_noetic/control/lib.sh`，再运行 `bash ~/ros1_noetic/control/build.sh`。此配置仅用于仿真。

## MoveIt 教程与 Panda 运动规划

### 在 RViz 中逐步运行

在普通终端 A 执行下列命令。它会启动独立的 ROS Master、Panda 模型、move_group 和 RViz。等 RViz 左侧 MotionPlanning 状态正常、左下角出现 RvizVisualToolsGui 面板后，保持这个终端运行。

```bash
~/ros1_noetic/tutorials/panda
```

在普通终端 B 启动 C++ MoveGroupInterface 教程。

```bash
~/ros1_noetic/tutorials/panda cpp
```

终端 B 提示 `Waiting to continue` 时，在 RViz 左下角单击 **Next**。每次看到提示后再点一次，直到终端 B 退出。教程依次演示位姿目标、关节目标、路径约束、笛卡尔路径、无障碍规划、绕过长方体、携带圆柱体避障。C++ 示例只规划和显示轨迹。界面中的文字、坐标轴和轨迹线来自 `/rviz_visual_tools`。

也可以在终端 B 运行 Python 版 MoveGroupCommander 教程。请让上一个示例先退出。如果中途打断过示例，建议重启终端 A 中的程序，恢复初始规划场景。

```bash
~/ros1_noetic/tutorials/panda python
```

按终端 B 的提示逐次按回车。Python 示例会通过 MoveIt 模拟控制器执行关节、位姿及笛卡尔运动，还会演示添加、附着、分离和移除盒子。完成后在终端 A 按 Ctrl+C 关闭本次演示。

- 教程使用本机端口 `11322`，无需另开 roscore。若端口被占用，启动脚本会退出。可用 `~/ros1_noetic/tutorials/panda rosnode list` 查看该端口的节点。
- 这套演示使用 `MoveItFakeControllerManager`，不连接实机。需要 Gazebo 物理仿真时使用上一节的 `~/ros1_noetic/control/panda`。两个入口使用不同的 ROS Master。
- 教程专用配置是 `tutorials/panda.launch` 和 `tutorials/tutorial.rviz`。如果面板被隐藏，可在 RViz 的 Panels 菜单中勾选 RvizVisualToolsGui。原有 Panda 的 RViz 配置保持不变。

### 源码安装与维护

安装目录为 `~/ros1_noetic/tutorials/install`，由 Noetic 启动脚本在 control 之后加载 `tutorials/activate.bash`。无需改动 ~/.bashrc 或 /opt/ros/humble。

- [moveit_tutorials](https://github.com/moveit/moveit_tutorials/tree/19130b1487b3794f4a93848c9cdc0cac5e8c4c6d) 0.1.0 使用 Noetic 对应的 master 源码，完整提交号保存在 `tutorials/revision`。教程原文及示例源码位于 `tutorials/src/moveit_tutorials/doc`。
- 同一工作空间源码编译了 moveit_visual_tools 3.6.1、rviz_visual_tools 3.9.3、perception_pcl 1.7.4、pcl_msgs、graph_msgs 和 joy。joystick 工具仅解包到 `tutorials/root/usr`。使用现有的 MoveIt 1.1.16 和系统 PCL。为适配 Ubuntu 22.04，joy 和 pcl_ros 使用 C++17，并为 PCL 工具补上 pcl_msgs 消息头生成依赖。
- 基于本机保留的源码与依赖，可按以下命令检查版本、重新构建和自动验证。验证时请先关闭端口 11322 上的教程。脚本使用 Xvfb，自动发送 Next 和回车，更新 tutorials 目录中的日志与 `screen.png`。

```bash
~/ros1_noetic/noetic rosversion moveit_tutorials
~/ros1_noetic/noetic rosversion moveit_visual_tools
bash ~/ros1_noetic/tutorials/build.sh
bash ~/ros1_noetic/tutorials/verify.sh
```

本机在 Xvfb 和软件渲染下验证通过。C++ 教程收到 7 条非空轨迹，笛卡尔路径完成率 100%。Python 教程的 4 次模拟执行均返回 SUCCEEDED，两条笛卡尔路径完成率均为 100%。可查看 `tutorials/cpp.log`、`tutorials/python.log`、`tutorials/demo.log` 和 [RViz 运行截图](tutorials/screen.png)。安装前后 Humble 的 273 个包列表一致，默认终端仍加载 Humble，rclpy 节点创建与关闭测试通过。

## 在 Gazebo 中执行 Panda 规划教程

### 运行方式

终端 A 启动 Gazebo、Panda、MoveIt 和带 Next 面板的 RViz。

```bash
~/ros1_noetic/tutorials/gazebo
```

等 Gazebo 中出现 Panda、仿真时钟前进且终端显示 `You can start planning now!` 后，在终端 B 运行以下命令。

```bash
~/ros1_noetic/tutorials/gazebo run
```

按回车依次执行关节目标、末端位姿目标、笛卡尔路径和附着盒子后的反向路径。可以在 Gazebo 中观察机械臂跟随轨迹，在终端 B 查看每段的目标与实测关节角。盒子只用于 MoveIt 碰撞检查，Gazebo 中没有生成实体盒子或模拟抓取载荷。测试完成后，在终端 A 按 Ctrl+C 退出。

- 想连续执行四段并自动检查，使用 `~/ros1_noetic/tutorials/gazebo check`。建议从新启动的默认姿态开始。运行时保持仿真未暂停，避免同时从 RViz 发送其他运动目标。
- 想看 C++ 教程的七步规划，使用 `~/ros1_noetic/tutorials/gazebo cpp`，按 RViz 的 Next 推进。该示例沿用上游的规划与可视化行为，Gazebo 机械臂保持原位。观察轨迹执行请用 run 或 check。
- 此入口复用 `control/panda` 的 ROS 端口 11321 和 Gazebo 端口 11351。如果已经启动了 `control/panda`，可直接运行终端 B 的命令。需要 Next 面板时建议用本节终端 A 的入口。原 `tutorials/panda` 仍使用端口 11322 的模拟控制器。
- `gazebo headless` 只关闭 Gazebo 窗口，保留 RViz。若中途停止并遗留碰撞物体，请重启本次仿真后再运行。

### 执行与验证

`tutorials/gazebo_demo.py` 复用已安装的 MoveGroupPythonInterfaceTutorial，速度和加速度缩放均设为 0.2。启动前检查仿真时间、FrankaHWSim、MoveIt 控制器管理器以及三个运行中的控制器。笛卡尔路径未完整规划时停止执行。轨迹经 FollowJointTrajectory 发送给 effort_joint_trajectory_controller，由 gazebo_ros_control 驱动 Panda。

每段验证同一个目标 ID 的控制器返回值与反馈，要求动作成功、关节有实际位移、采样跟踪误差峰值小于 0.05 rad。执行结束后等 0.6 秒仿真时间，通过 `/gazebo/get_joint_properties` 逐个读取七个关节，与控制器轨迹终点比较，最大绝对误差须小于 0.01 rad。全部通过会显示 `PASS 4/4`。

关闭上述仿真后，可用以下命令在虚拟显示器上复测 C++ 和 Python 示例并绘图。测试会更新本目录的 gazebo 日志和反馈文件。

```bash
cd ~/ros1_noetic/tutorials
../noetic xvfb-run -a -s '-screen 0 2000x1080x24' bash gazebo-test.sh
grep -E 'tracking_peak|Cartesian fraction|PASS' gazebo-test.log
../noetic python3 gazebo-plot.py
```

### 位姿目标与结果文件

一次复测中，直接执行上游位姿目标时控制器对第二关节返回 `GOAL_TOLERANCE_VIOLATED`，详见 `tutorials/gazebo-abort.log`。Gazebo 版保留教程的目标位置 (0.4, 0.1, 0.4) 米和单位四元数，使用首次成功姿态附近的关节值作为 `/compute_ik` 的求解初值。MoveIt 重新计算无碰撞逆解，再规划、执行并核对末端位姿。原始教程、控制器参数和验收容差均保持不变。

自动验证先运行 C++ 规划，再连续执行两轮 Python 教程。两轮的执行记录分别保存在 `gazebo-test.log` 和 `gazebo-repeat.log`。每次四段执行全部通过后，`gazebo-feedback.csv` 会更新为该轮数据。图中上半部分为关节 4 的目标和实际反馈，下半部分为每个采样时刻七个关节中最大的绝对误差。空白区间是两次轨迹执行之间的间隔。

本机使用 Xvfb 和软件渲染验证，Gazebo 与 RViz 窗口均正常启动。C++ 七步规划通过。调整逆解初值后，Python 连续两轮共 8 段执行均返回 SUCCEEDED，四次笛卡尔路径完成率均为 100%。两轮合计最大采样跟踪误差为 0.011901 rad，Gazebo 回读的最大终点误差为 0.000477 rad。以下为第二轮的 274 个反馈样本。

![Panda 轨迹跟踪](tutorials/gazebo-tracking.png)

## Panda 在 Gazebo 中物理抓取、搬运和放置

### 启动与操作

在普通终端 A 运行下列命令。此入口会启动专用 Gazebo 世界、Panda、MoveIt 和 RViz。Gazebo 工作台上有蓝、绿两个放置区，橙色盒子初始位于蓝区。

```bash
~/ros1_noetic/tutorials/pick/panda
```

等 Gazebo 加载完成并开始计时，MoveIt 提示 `You can start planning now!` 后，在普通终端 B 运行以下命令。

```bash
~/ros1_noetic/tutorials/pick/panda run
```

根据提示按三次回车，依次完成接近和下降、夹紧和搬运、下降松开和撤离。请在 Gazebo 窗口观察橙色盒子，RViz 用于查看 MoveIt 的工作台和机械臂轨迹。盒子悬空时请及时继续，长时间夹持会受仿真接触漂移影响。

如需自动执行全流程并检查结果，终端 B 改用以下命令。成功时输出 `PASS` 和水平落点误差，单位为毫米。再次执行会从当前放置区向另一区搬运。一次只运行一个抓放程序，不要同时从 RViz 发送运动命令。

```bash
~/ros1_noetic/tutorials/pick/panda check
```

- 完成后在终端 A 按 Ctrl+C 关闭仿真。若运行中断、盒子偏离放置区或控制器报错，关闭后重新启动专用场景即可恢复初始状态。等待端口释放后再启动。
- 只关闭 Gazebo 图形窗口时，终端 A 可用 `~/ros1_noetic/tutorials/pick/panda headless`，仍需 RViz 显示环境。
- 专用 ROS Master 和 Gazebo 端口分别为 11323 和 11353。此入口在子进程中加载本机 Noetic 环境，不改动原有的 11321 联合仿真、11322 模拟控制器教程和 Humble 启动设置。

### 物理模型与规划

所有新增文件位于 `~/ros1_noetic/tutorials/pick`。本例复用已安装的 MoveIt、franka_gazebo、franka_gripper、gazebo_ros_control 和 Gazebo 接触传感器插件，无需安装系统软件包。

- `pick.world` 定义 120 mm 高的工作台和 40 × 40 × 60 mm、质量 60 g 的动态盒子。两个放置区中心位于世界坐标 x = 0.46 m，y = ±0.13 m。盒子受重力、碰撞、摩擦和接触面扭转摩擦作用。没有固定关节、物体瞬移或强制跟随夹爪的插件。
- `pick.py` 使用 MoveIt 计算笛卡尔路径，检查路径完整性并重新进行时间参数化，经 effort_joint_trajectory_controller 执行。工作台加入 MoveIt 碰撞场景。盒子只在 Gazebo 中参与物理接触，程序按已知尺寸和两个固定工位规划。搬运经过预留的上方净空，不提供任意障碍物下的带物避障。
- Franka 夹爪通过 `/franka_gripper/move` 张开到约 76 mm，使用 `/franka_gripper/grasp` 以 12 N 的力指令夹紧。夹持高度高于盒子重心，到达目标区后在盒底距台面约 6 mm 时松开，让盒子靠重力落稳。

### 抓放验收与数据

程序逐段检查 MoveIt 执行结果、轨迹控制器动作结果和末端位置。通过 Gazebo 的关节服务读取两指开口，通过 `/gazebo/model_states` 和 `/gazebo/get_model_state` 读取盒子的位置和姿态，使用 `/pick_contacts` 区分左右指和桌面接触。

- 抓住后开口应在 37 至 43 mm 之间。横移阶段所有记录点均须双指接触、无台面接触，盒子中心离地高度大于 250 mm。
- 松开后开口须超过 69 mm，双指与盒子脱离，盒子重新接触台面。机械臂撤离后再等 1 秒仿真时间，要求漂移小于 1 mm、目标中心三维偏差小于 6 mm、倾角小于 2°。
- 第一次调试曾发生放下后翻倒。调整夹持高度、抓力、释放高度和接触摩擦后，自动正向和反向均通过。正向横移约 260 mm，提升约 124 mm，落点水平误差 0.35 mm。反向落点水平误差 0.62 mm。两次横移各记录 116 个双指接触样本。结果仅反映此仿真场景。
- 每次运行会更新 `trace.csv`，以下命令可用最近一次的数据重新生成 `pick.png`。

```bash
cd ~/ros1_noetic/tutorials/pick
./panda python3 plot.py
```

![正向抓放的盒子位置与接触记录](tutorials/pick/forward.png)

另用 Xvfb 和软件渲染运行图形版 `run`，按三次回车走完全流程。横移 132 个采样点全部双指接触，最终水平偏差 0.40 mm。可查看 [启动场景](tutorials/pick/initial.png)、[夹紧前](tutorials/pick/before.png)、[悬空搬运](tutorials/pick/carried.png)、[松开并撤离](tutorials/pick/placed.png) 和 交互运行日志。

## Panda 通过 RGB-D 视觉自主抓放

### 启动与复测

在普通终端 A 运行以下命令。它在独立端口 11324 和 11354 启动 Gazebo、RGB-D 相机、MoveIt 与 RViz。原物理抓放入口保持不变。无需在 Humble 终端手动加载 Noetic。

```bash
~/ros1_noetic/tutorials/vision/panda
```

等 Gazebo 时钟开始前进、MoveIt 提示可以规划后，在终端 B 运行以下命令，随机摆放盒子并连续执行 5 次视觉抓放。最后一个参数为随机种子，可省略以重新抽样。仅运行一次可用 `~/ros1_noetic/tutorials/vision/panda check`。

```bash
~/ros1_noetic/tutorials/vision/panda check 5 20261216
```

若想逐步观察，等前一条命令结束后依次执行以下命令。`random` 将现有盒子放在随机起点并拍照，`detect` 仅重新测量，`run` 重新拍照并执行抓放，保持当前起点不变。终端会打印结果目录和 RGB-D 测量值，前三项是盒顶中心，后三项是绿色目标区中心，单位为米。

```bash
cd ~/ros1_noetic/tutorials/vision
./panda random
./panda detect
./panda run
```

成功后盒子停在绿色目标区，机械臂回到相机视野边缘。下一次先用 `random` 重新摆放，或直接用 `check`。程序在图像中找不到合格的起点盒子或完整绿色目标时，会停止执行。不要同时启动多个抓放程序。若中途停止、盒子掉落或控制器报错，在终端 A 用 Ctrl+C 退出并重启此场景。

### 从相机到夹爪

- 新增工作目录为 `~/ros1_noetic/tutorials/vision`，复用 Noetic 中的 Gazebo OpenNI 插件、cv_bridge、OpenCV、TF、MoveIt 和 Franka 控制器。使用 `pick.world` 和 `pick.launch` 定义俯视相机与光学坐标系。相机世界位置为 (0.46, 0, 1.10) m，分辨率 640 × 480，设定帧率 8 Hz。
- 可在第三个终端运行 `~/ros1_noetic/tutorials/vision/panda rqt_image_view`，选择 `/rgbd/color/image_raw` 或 `/rgbd/depth/image_raw`。相机还提供 `/rgbd/depth/camera_info` 与 `/rgbd/points`。深度图采用 32FC1，单位为米。
- `camera.py` 使用时间差小于 25 ms 的彩色与深度图，按颜色、深度平面、尺寸和矩形完整度识别橙色盒顶与绿色目标。通过相机内参反投影，再使用 `rgbd_optical` 到 `world` 的 TF 转换。对本机 OpenNI 插件的一基主点坐标减 1 后使用 OpenCV 零基像素坐标。三帧测量任一轴的极差超过 1 mm 时停止。
- `experiment.py` 仅在随机测试的拍摄前调用 Gazebo 设置盒子初始位置。MoveIt 的接近、下降、提升、平移和放置目标由 RGB-D 测量值与已知夹爪偏移计算。接触传感器和关节反馈检查抓持状态，Gazebo 盒子真值用于测试前状态检查和事后评分，不用来修正抓取坐标。运动中没有绑定、瞬移或强制跟随。
- 适用范围为单个直立且边缘平行于工作台的 40 × 40 × 60 mm 橙色盒子。测试随机化世界 X 在 405 至 515 mm、Y 在 −185 至 −75 mm 之间的位置。绿色放置区固定在 (460, 130) mm。相机在动作开始前定位，运动中不做连续视觉伺服。未验证随机角度、遮挡、多物体或移动目标。

### 结果检查

每批记录保存在 `vision/results/时间戳/轮次/`。可查看 `detection.png` 标注图、`color.png` 原图、`depth.npy` 米制深度、`trace.csv` 接触与轨迹和 `result.json` 评分。水平定位误差要求小于 3 mm，横移期间所有记录点都须双指夹持且离台。松开后检查 1 秒内的位置漂移小于 1 mm，三维落点偏差小于 6 mm，倾角小于 2°，双指脱离且台面接触。出错会立即中止该批次并记录错误。

### 标定与复现

首批固定种子试验有 4 轮通过，第 5 轮在下降阶段因第三关节终点容差检查中止。当时位置偏差约 0.000024 rad，停止后测到的速度偏差约 0.030 rad/s。只在视觉场景的 `pick.launch` 中将该关节轨迹控制器的微分增益从 30 调为 18，未改共享配置、控制器容差或验证标准。保留了 `initial-test.log` 与 `initial-launch.log`。第二批第 5 轮完成释放后回位中止，见 `cartesian-return.log`。由于仅固定末端回位姿态无法保证七关节每次回到同一构型，改为 MoveIt 规划至命名关节目标 `ready`，检查动作成功且七关节最大误差小于 0.005 rad。

视觉场景的相机位置、安装方向和内参固定，RGB 与深度已对齐。每轮的 `calibration.npz` 记录内参矩阵 K，以及相机到世界的旋转 R 和平移 origin。脚本将盒顶深度换算到世界坐标，用盒顶高度加 86 mm 得到 panda_link8 的抓取高度。释放时使用检测到的目标表面高度加 152 mm，使盒底在台面上方约 6 mm 处松开。

以下命令可以在仿真关闭后离线复查。将目录换为其他完整的 check 批次也可以使用。第一条 Python 命令回放原始图像，并检查无颜色、深度无效与深度偏移 20 mm 时是否拒绝定位。第二条根据实际盒子轨迹绘图，并独立复算定位、放置误差及横移接触样本数。

```bash
cd ~/ros1_noetic/tutorials/vision
batch=$(ls -td results/*/ | head -1)  # 请先确认最近一次是完整的 check 批次
./panda python3 test_detector.py "$batch"
./panda python3 summary.py "$batch"
```

### 本机验证记录

使用种子 20261216，最终配置下 5 个不同起点均验证了视觉定位、双指夹持、搬运、释放、直立稳定和关节回位。长批次测试进程两次收到终止信号，未完成的记录不计为通过。汇总使用完成的第 1、2 轮及单独复测的第 3、4、5 轮，不代表一次连续运行的成功率。按序复测第 5 个位置可以执行 `~/ros1_noetic/tutorials/vision/panda check 1 20261216 5`，三个参数依次为轮数、种子、起始序号。

| 起点序号 | 水平定位误差 (mm) | 水平落点误差 (mm) | 横移双指接触采样数 |
| --- | ---: | ---: | ---: |
| 1 | 0.092 | 0.458 | 119 |
| 2 | 0.462 | 0.914 | 107 |
| 3 | 0.524 | 0.829 | 131 |
| 4 | 0.134 | 0.416 | 97 |
| 5 | 0.147 | 0.611 | 118 |

平均水平定位误差 0.272 mm，平均水平落点误差 0.646 mm。以上仅为仿真测量。另用新随机位置分步执行 random、detect、run，通过全部检查，定位误差 0.275 mm，落点误差 0.398 mm。Humble 安装包清单与测试前相同，rclpy 独立节点和 Noetic 基础通信测试正常。

[相机识别示例](tutorials/vision/results/verified/1/detection.png) · [复算记录](tutorials/vision/results/verified/metrics.txt)

![五个随机位置的实测搬运轨迹和误差](tutorials/vision/results/verified/summary.png)

## RGB-D 随机位置与旋转角度抓放

终端 A 启动专用世界，使用 ROS 端口 11325 和 Gazebo 端口 11355。旧版 vision 和 pick 入口不变。

```bash
~/ros1_noetic/tutorials/yaw/panda
```

等 MoveIt 就绪、Gazebo 时钟前进后，在终端 B 任选一种方式运行。第一种方式每次在拍摄前随机摆放一次，然后识别、抓取、对齐、释放并回位。

```bash
cd ~/ros1_noetic/tutorials/yaw
./panda check
```

分步观察时使用以下命令。random 随机摆放并拍照，detect 只测量，run 重新识别当前姿态并执行抓放。可在终端打印的结果目录查看 detection.png。放置成功后请先重新摆放再运行，以免目标区被遮挡。

```bash
cd ~/ros1_noetic/tutorials/yaw
./panda random
./panda detect
./panda run
```

以下命令按序复现本机测试。参数依次是次数、随机种子和起始样本序号。每次输出 PASS 才会继续。运行结束后在终端 A 按 Ctrl+C。若仿真中断或物体掉落，重启此场景再单独重测对应序号。

```bash
cd ~/ros1_noetic/tutorials/yaw
for i in 1 2 3 4 5; do
  ./panda check 1 123 "$i" || break
done
```

### 朝向识别与规划

- 随机范围为世界坐标 X 405 至 515 mm、Y −185 至 −75 mm、绕竖直轴的偏航角 −180° 至 180°。仍使用 40 × 40 × 60 mm 的直立方形截面盒子。为消除正方形的四重对称性，在盒顶局部 +X 方向加了一个仅用于显示的蓝点，碰撞形状和质量不变。此入口要求该标记可见。
- RGB-D 检测器在盒顶深度平面上拟合最小外接旋转矩形，以蓝点从四条等价方向中确定完整偏航角。检查标记位置、尺寸、边缘方向一致性和三帧稳定性，拒绝缺失标记或异常深度。输出数组最后一项是世界坐标系下的角度，单位为度。
- 夹爪选取 −45° 至 45° 之间的等价抓取角。MoveIt 在接近时调整腕部，保持该角度下降、夹紧和提升，在横移中将夹爪转回零度，让盒边与绿色目标区平行。目标只要求边对齐，蓝点可能指向四个不同方向。未验证倾斜、堆叠、运动目标或实机。
- 抓取坐标和角度来自 RGB-D。通过 Gazebo 单独读取左指姿态、盒子真值与接触状态验收。要求完整偏航角误差和夹爪相对盒边的误差均小于 3°，释放后盒边对齐误差小于 4°。保留上一节的位置、接触、直立和回位检查。

### 实测结果

第 4 个样本首次启动时接触反馈不足，在保持采样要求不变的情况下加入最多 2 秒就绪等待后重新测试。以下为分次复测结果，夹爪角是 Gazebo 指尖实测值，落点误差为水平距离。

| 序号 | 盒子真值 | RGB-D 估计 | 夹爪角 | 落点误差 | 放置对齐误差 |
|---|---:|---:|---:|---:|---:|
| 1 | −33.39° | −33.69° | −33.69° | 0.237 mm | 0.007° |
| 2 | −166.26° | −165.96° | 14.04° | 0.484 mm | 0.123° |
| 3 | 126.75° | 126.87° | 36.87° | 0.471 mm | 0.123° |
| 4 | −59.83° | −59.74° | 30.26° | 0.404 mm | 0.137° |
| 5 | −22.94° | −23.20° | −23.20° | 0.262 mm | 0.017° |

5 个样本共 643 个横移采样点均为双指接触且离台。平均水平定位误差 0.097 mm，平均角度识别误差 0.213°，平均落点误差 0.371 mm。以上是理想仿真相机下的样本结果。可以运行 `./panda python3 verify.py results/时间戳` 离线复核自己完成的 check 批次，使用实际输出路径。复核包含去除方向点、无效深度和深度偏移的拒绝测试。

[查看第 3 个样本的方向标注](tutorials/yaw/verified/3/detection.png) · [复算指标](tutorials/yaw/metrics.txt)
