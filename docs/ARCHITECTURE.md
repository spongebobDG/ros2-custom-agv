# Architecture

## Responsibilities

`my_agv_bringup`은 알고리즘이나 하드웨어 드라이버 자체보다 여러 ROS 2 패키지를 일관된 인터페이스로 조립하는 orchestration 계층입니다.

| Package | Responsibility | Included here |
|---|---|---|
| `my_agv_bringup` | launch, parameter, RViz, world, operational scripts | yes |
| `my_agv_base` | ESP32 serial protocol, motor command, encoder odometry, IMU/battery publication | no |
| `my_agv_description` | URDF/Xacro and Gazebo plugins | no |
| `my_agv_nav2` | Nav2 behavior, planner/controller, costmap parameters | no |
| `my_agv_cartographer` | Cartographer Lua and launch configuration | no |

## Hardware data path

```mermaid
sequenceDiagram
    participant MCU as ESP32
    participant Base as my_agv_base
    participant Lidar as YDLidar driver
    participant Filter as scan_filter
    participant RF2O as rf2o
    participant EKF as robot_localization
    participant SLAM as SLAM/Nav2

    MCU->>Base: encoder + IMU serial frame
    Base-->>EKF: /odom_enc (vx)
    Base-->>EKF: /imu/data (angular_velocity.z)
    Lidar-->>Filter: /scan_raw
    Filter-->>RF2O: /scan
    RF2O-->>EKF: /odom_lidar (x, y, yaw)
    EKF-->>SLAM: /odom + odom→base_footprint
    Filter-->>SLAM: /scan
    SLAM-->>Base: /cmd_vel
```

## Simulation data path

Ignition Fortress의 differential-drive, LiDAR, IMU 플러그인이 Gazebo Transport 토픽을 발행합니다. `ros_gz_bridge`가 이를 실기와 같은 ROS 토픽으로 변환하므로 SLAM과 Nav2 상위 계층은 실행 환경에 의존하지 않습니다.

```text
Gazebo /cmd_vel  ← ROS_TO_GZ ← Nav2/teleop
Gazebo odom      → GZ_TO_ROS → /odom
Gazebo scan      → GZ_TO_ROS → /scan
Gazebo imu       → GZ_TO_ROS → /imu/data
Gazebo pose      → GZ_TO_ROS → /tf
```

## TF ownership

```mermaid
flowchart LR
    MAP["map"] -->|"SLAM or AMCL"| ODOM["odom"]
    ODOM -->|"EKF in hardware<br/>Gazebo in simulation"| FOOT["base_footprint"]
    FOOT -->|"robot_state_publisher"| BASE["base_link"]
    BASE -->|"URDF"| LASER["laser_link"]
    BASE -->|"URDF"| IMU["imu_link"]
```

하드웨어에서 `my_agv_base`와 rf2o의 `publish_tf`는 false입니다. 같은 frame pair를 둘 이상의 노드가 발행하지 않도록 EKF만 `odom → base_footprint`를 담당합니다.

## Sensor fusion model

EKF 상태 벡터는 robot_localization의 15차원 순서를 따릅니다.

```text
[x, y, z, roll, pitch, yaw,
 vx, vy, vz, v_roll, v_pitch, v_yaw,
 ax, ay, az]
```

| Source | Enabled state | Reason |
|---|---|---|
| `/odom_enc` | `vx` | differential-drive의 단기 전진 속도 |
| `/imu/data` | `v_yaw` | 회전 구간의 빠른 각속도 관측 |
| `/odom_lidar` | `x`, `y`, `yaw` | 휠 슬립에 독립적인 로컬 자세 보정 |

rf2o와 SLAM이 같은 LiDAR를 사용하므로 두 추정값은 통계적으로 완전히 독립적이지 않습니다. 실기 검증에서는 아래 구성을 비교해야 합니다.

1. encoder + IMU EKF, SLAM에 raw scan 사용
2. rf2o local odometry, SLAM에 raw scan 사용
3. encoder + IMU + rf2o EKF, SLAM에 raw scan 사용

최종 구성은 직선/회전 drift, loop closure 이후 map 변형, Nav2 성공률로 선택합니다.

## Startup sequencing

현재 시뮬레이션은 Gazebo 0초, spawn 6초, bridge 9초, SLAM 18초의 고정 지연을 사용합니다. 이는 실제로 관찰한 초기화 문제를 격리하기 위한 운영상 완화책이며 완성된 readiness 설계는 아닙니다.

후속 개선은 다음 순서입니다.

1. Gazebo create 서비스 및 spawn 성공 확인
2. `/clock`, `/scan`, `/odom`, TF 수신 확인
3. 조건 충족 후 SLAM/Nav2 launch
4. 시간 초과 시 명확한 실패 상태와 진단 출력
