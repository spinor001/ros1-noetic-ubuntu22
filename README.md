# Ubuntu 22.04 上的 ROS 1 Noetic 与 Panda 视觉抓放

在已使用 ROS 2 Humble 的 Ubuntu 22.04 x86_64 主机上，将 ROS 1 Noetic 从源码编译到用户目录。使用独立 Bash 子进程切换环境，不需要 Docker。示例从 MoveIt 运动规划逐步扩展到 Gazebo 物理抓放和 RGB-D 位置与角度识别。

**[完整安装配置、操作命令和验证记录](ubuntu22上安装ros1.md)** · [ROS 包版本清单](packages.csv) · [私有目录解包的 Ubuntu 软件包清单](private-debs.csv)

## 使用范围

这是已验证工作区的配置快照与示例源码。仓库包含环境入口、分层构建命令、部分兼容补丁、仿真世界和验证脚本。上游源码、系统开发库、完整兼容性修改、构建产物和运行日志未打包。**仅克隆仓库无法直接运行 ROS**。新机器从零安装仍需准备对应源码与依赖。已有工作区请先比较文件，避免覆盖自己的修改。

Noetic 与 Gazebo Classic 已停止官方维护。示例面向本机仿真，不连接真实机械臂。默认终端保留 Humble，不要将 Noetic 的 setup.bash 写入 .bashrc。

## 构建顺序与隔离

在独立目录保存本仓库，用于对照现有的 `~/ros1_noetic` 工作区。脚本使用固定安装前缀。下表按依赖顺序列出本机配置。

| 层 | 准备内容 | 已有源码和依赖时的构建入口 |
|---|---|---|
| 根目录 | Noetic ros_base、catkin、rosconsole 的 log4cxx 兼容补丁、sysroot | `bash build.sh` |
| gui | RViz 1.14.26、Gazebo Classic 11、gazebo_ros_pkgs | `bash gui/build.sh` |
| plot、extras | 先准备私有 Qt、QtAV、Mosquitto、PyArrow 等依赖，再构建 PlotJuggler 与 rqt | `bash plot/build.sh`、`bash extras/build.sh` |
| plugins | rqt_common_plugins、rqt_robot_plugins | `bash plugins/build.sh` |
| moveit | 先准备 bootstrap、EigenPy、Ruckig 和 OMPL，再构建 MoveIt 1.1.16 | `bash moveit/deps.sh bootstrap`、`bash moveit/build.sh` |
| control | libfranka、ros_control、ros_controllers、gazebo_ros_control、franka_gazebo | `bash control/lib.sh`、`bash control/build.sh` |
| tutorials | moveit_tutorials、moveit_visual_tools、rviz_visual_tools、PCL | `bash tutorials/build.sh` |

每层源码位于相应的 src，安装到同层 install。基础依赖保存在 sysroot，分层依赖主要在各层 root/usr。版本清单来自安装后的 package.xml 和本机下载的 deb 文件名，只覆盖已记录的依赖。图形启动器还需要可用的 X 显示环境。PlotJuggler 的快捷入口 `plot/bin/plotjuggler` 指向 `../install/lib/plotjuggler/plotjuggler`。

[noetic](noetic) 启动子进程，[clean.sh](clean.sh) 清理继承的 ROS 变量，[noetic.bash](noetic.bash) 依次加载各层。完成配置后，可在默认 Humble 终端检查隔离和基础通信。

```bash
echo "$ROS_DISTRO"
~/ros1_noetic/noetic rosversion -d
~/ros1_noetic/noetic bash ~/ros1_noetic/smoke.sh
echo "$ROS_DISTRO"
ros2 pkg prefix rclcpp
```

本机前后均为 Humble，Noetic 子进程报告 noetic。Humble 的 273 个包列表未变，rclpy 节点创建与关闭通过。

## Panda 示例入口

以下路径均相对于 `~/ros1_noetic`。终端 A 保持运行，等 MoveIt 就绪后再打开终端 B。

| 示例 | 终端 A | 终端 B | ROS / Gazebo 端口 |
|---|---|---|---|
| MoveIt 与 Gazebo 联合仿真 | `./tutorials/gazebo` | `./tutorials/gazebo check` | 11321 / 11351 |
| RViz 教程，模拟控制器 | `./tutorials/panda` | `./tutorials/panda cpp` | 11322 / 无 |
| 双指物理抓放 | `./tutorials/pick/panda` | `./tutorials/pick/panda check` | 11323 / 11353 |
| RGB-D 随机位置 | `./tutorials/vision/panda` | `./tutorials/vision/panda check` | 11324 / 11354 |
| RGB-D 随机位置与偏航角 | `./tutorials/yaw/panda` | `./tutorials/yaw/panda check` | 11325 / 11355 |

## 随机角度抓放

[相机检测](tutorials/yaw/camera.py) 从同步的彩色图和深度图拟合盒顶旋转矩形，利用蓝色方向点区分正方形的四个朝向。通过相机内参与 TF 反投影到世界坐标。[抓放程序](tutorials/yaw/experiment.py) 选择腕部转角较小的等价抓取姿态，用 MoveIt 规划并执行，利用物理接触夹紧和搬运。释放时要求盒边平行于目标区，蓝点方向不固定。

![RGB-D 位置与方向标注](tutorials/yaw/verified/3/detection.png)

使用随机种子 123 分别测试 5 个位置与朝向。5 个样本均完成夹持、搬运、稳定放置和关节回位。平均水平定位误差 0.097 mm，平均偏航角识别误差 0.213°，平均水平落点误差 0.371 mm。第 4 个样本在增加传感器就绪等待后复测通过。结果仅适用于此仿真世界中的单个直立标记盒子。

终端 A 启动角度场景后，可在终端 B 单独复现第 3 个样本。

```bash
cd ~/ros1_noetic/tutorials/yaw
./panda check 1 123 3
```

终端会打印结果目录。用 `./panda python3 verify.py results/实际目录名` 复算该次结果，检查标记缺失和深度异常时是否拒绝抓取。结束后在终端 A 按 Ctrl+C。

[角度验证数据](tutorials/yaw/metrics.txt) · [物理抓放接触曲线](tutorials/pick/forward.png) · [随机位置验证图](tutorials/vision/results/verified/summary.png)
