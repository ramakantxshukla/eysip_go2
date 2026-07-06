<div align="center">

# Environment-aware gait optimization for indoor Service Robots Using SLAM in Unitree go2 bot

This repository couples locomotion control for the Unitree GO2 with SLAM to adapt gait parameters based on environmental and localization quality. The goal is improved stability, mapping accuracy, energy efficiency, and reduced noise in indoor service scenarios.

</div>

---

## Table of Contents

- [About](#about)
- [Prerequisites](#prerequisites)
- [Launch Sequence](#launch-sequence)
- [LIO-SAM SLAM](#lio-sam-slam)
- [Usage](#usage)
- [Mapping vs Localization (nav2)](#mapping-vs-localization-nav2)
- [Parameter Tuning](#parameter-tuning)
- [Screenshots & Videos](#screenshots--videos)
- [Project Structure](#project-structure)
- [Team](#team)
- [License](#license)

---

## About

Adaptive gait optimization for a Unitree GO2 robot integrated with SLAM and navigation stacks (mapping, localization, and Nav2) for indoor service tasks.

## Prerequisites

- Ubuntu 22.04 (ROS 2 Humble) or Ubuntu 24.04 (ROS 2 Jazzy)
- ROS 2 installed and sourced
- colcon: `sudo apt install python3-colcon-common-extensions`
- rosdep: `sudo apt install python3-rosdep`

Build and prepare the workspace:

```bash
source /opt/ros/humble/setup.bash   # or 'jazzy' if using Jazzy
rosdep update
rosdep install --from-paths src --ignore-src -r -y
colcon build --symlink-install
source install/setup.bash
```

## Launch Sequence

The primary launch files used in this workspace are:

- `ros2 launch go2_desc gazebo.launch.py` — launches the Gazebo world and brings up the champ controller used to drive the robot via `/cmd_vel`.
- `ros2 launch go2_desc slam.launch.py` — launches the Gazebo world, champ controller and  SLAM/Mapping nodes (supports optional Nav2 integration by giving parameter use_nav2:=true).
- `ros2 launch go2_desc localization_and_nav2.launch.py` — launches Gazebo world AMCL Localization and Nav2 for navigation using an occupancy grid map.

Typical workflow (minimal):

1. Start Gazebo and bringup (this also starts the controller):

```bash
ros2  launch go2_desc gazebo.launch.py
```
<!-- Screenshot -->
![Gazebo scene](assets/screenshots/gazebo_scene.png)

<!-- Video (click to play) -->
[Gazebo walkthrough video](assets/videos/gazebo_walkthrough.mp4)

2. Drive the robot with teleop:

```bash
ros2 run teleop_twist_keyboard teleop_twist_keyboard
# publish cmd_vel to /cmd_vel to drive the robot
```
<!-- Screenshot -->
![Teleop interface / cmd_vel view](assets/screenshots/teleop_cmdvel.png)

<!-- Video (click to play) -->
[Teleop driving demo](assets/videos/teleop_demo.mp4)


3. Start SLAM (mapping):

```bash
ros2  launch go2_desc slam.launch.py
```
<!-- Screenshot -->
![SLAM map building](assets/screenshots/slam_map.png)

<!-- Video (click to play) -->
[SLAM mapping walkthrough](assets/videos/slam_mapping.mp4)


3. Start SLAM (mapping) and NAV2:
```bash
ros2  launch go2_desc slam.launch.py use_nav2:=true
```
<!-- Screenshot -->
![SLAM + Nav2 map view](assets/screenshots/slam_nav2_map.png)

<!-- Video (click to play) -->
[SLAM with Nav2 demo](assets/videos/slam_nav2_demo.mp4)


4. For navigation/localization using a prebuilt map:

```bash
ros2  launch go2_desc localization_and_nav2.launch.py
```
<!-- Screenshot -->
![Nav2 localization / RViz view](assets/screenshots/nav2_localization.png)

<!-- Video (click to play) -->
[Nav2 navigation demo](assets/videos/nav2_navigation_demo.mp4)

---

## LIO-SAM SLAM

This project integrates **LIO-SAM** (Tightly-coupled Lidar Inertial Odometry via Smoothing and Mapping) for high-precision 3D SLAM using the Velodyne VLP-16 LiDAR and IMU.

### Launch LIO-SAM

```bash
# Terminal 1: Start Gazebo with required nodes
ros2 launch go2_desc gazebo.launch.py add_pointcloud_time:=true publish_odom:=false

# Terminal 2: Wait 5 seconds, then start LIO-SAM
ros2 launch lio_sam run.launch.py
```

### LIO-SAM Topics

Key topics published by LIO-SAM:
- `/lio_sam/mapping/odometry` - High-frequency odometry (IMU rate)
- `/lio_sam/mapping/map_global` - Global point cloud map
- `/lio_sam/mapping/path` - Trajectory path
- `/lio_sam/mapping/cloud_registered` - Registered point clouds

### Move the Robot for Mapping

LIO-SAM requires motion to build a map. Use teleop to drive:
```bash
ros2 run teleop_twist_keyboard teleop_twist_keyboard
```

Or publish velocity commands directly:
```bash
ros2 topic pub /cmd_vel geometry_msgs/msg/Twist "{linear: {x: 0.2}}" -r 10
```

### Save Map

Map is automatically saved on shutdown to `~/map/` directory (configurable in `params.yaml`).



## Project Structure

```
Environment-aware-gait-optimization-Project/
├── src/                      # ROS 2 packages
│   └── go2_desc/             # robot description + launches
│       └── launch/           # primary launch files
├── launch/                   # top-level launch files (if present)
├── config/                   # parameter YAML files
├── urdf/                     # robot description files (URDF/xacro)
├── worlds/                   # Gazebo worlds
├── assets/                   # images, videos, diagrams
└── docs/                     # documentation
```

## Team

| Name | Role |
|------|------|
| Subham Chhotaray | Intern |
| Ramakant Shukla | Intern |
| Shakthi Magender, Ajay Balaji | Mentor |

## License

MIT — see LICENSE for details.

---
