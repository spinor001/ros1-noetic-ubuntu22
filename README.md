# Ubuntu 22.04 上的 ROS 1 Noetic 与 Panda 视觉抓放

在已使用 ROS 2 Humble 的 Ubuntu 22.04 x86_64 主机上，将 ROS 1 Noetic 从源码编译到用户目录。使用独立 Bash 子进程切换环境，不需要 Docker。示例从 MoveIt 运动规划逐步扩展到 Gazebo 物理抓放和 RGB-D 位置与角度识别。

**[完整安装配置、操作命令和验证记录](ubuntu22上安装ros1.md)** · [ROS 包版本清单](packages.csv) · [私有目录解包的 Ubuntu 软件包清单](private-debs.csv)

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

Noetic 与 Gazebo Classic 已停止官方维护。示例面向本机仿真，不连接真实机械臂。默认终端保留 Humble，不要将 Noetic 的 setup.bash 写入 .bashrc。

## 构建顺序与隔离

安装器将仓库中的脚本和示例生成到指定工作区。下表按依赖顺序列出本机配置。

| 层 | 准备内容 | 已有源码和依赖时的构建入口 |
|---|---|---|
| 根目录 | Noetic ros_base、catkin、rosconsole 的 log4cxx 兼容补丁、sysroot | `bash build.sh` |
| gui | RViz 1.14.26、Gazebo Classic 11、gazebo_ros_pkgs | `bash gui/build.sh` |
| plot、extras | 先准备私有 Qt、QtAV、Mosquitto、PyArrow 等依赖，再构建 PlotJuggler 与 rqt | `bash plot/build.sh`、`bash extras/build.sh` |
| plugins | rqt_common_plugins、rqt_robot_plugins | `bash plugins/build.sh` |
| moveit | 先准备 bootstrap、EigenPy、Ruckig 和 OMPL，再构建 MoveIt 1.1.16 | `bash moveit/deps.sh bootstrap`、`bash moveit/build.sh` |
| control | libfranka、ros_control、ros_controllers、gazebo_ros_control、franka_gazebo | `bash control/lib.sh`、`bash control/build.sh` |
| tutorials | moveit_tutorials、moveit_visual_tools、rviz_visual_tools、PCL | `bash tutorials/build.sh` |

上表所列命令用于维护已经准备好的工作区。每层源码位于相应的 src，安装到同层 install。基础依赖保存在 sysroot，分层依赖主要在各层 root/usr。版本清单来自安装后的 package.xml 和本机下载的 deb 文件名，只覆盖已记录的依赖。图形启动器还需要可用的 X 显示环境。PlotJuggler 的快捷入口 `plot/bin/plotjuggler` 指向 `../install/lib/plotjuggler/plotjuggler`。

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
