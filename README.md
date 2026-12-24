# ROS 2 Custom AGV Bringup

[![Static validation](https://github.com/spongebobDG/ros2-custom-agv/actions/workflows/validate.yml/badge.svg)](https://github.com/spongebobDG/ros2-custom-agv/actions/workflows/validate.yml)

직접 제작한 2륜 AGV를 ROS 2로 구동하기 위한 패키지입니다. 차량은 ESP32 구동부, 휠 엔코더, IMU, YDLidar TG-15, Raspberry Pi 4로 구성했고, 센서 융합부터 SLAM, Nav2, 원격 시각화까지 하나의 실행 명령으로 연결합니다.

> ROS 2 Humble bringup for a self-built two-wheel AGV: sensor fusion, SLAM, Nav2, simulation, and remote visualization.

[![직접 제작한 AGV 주행](docs/media/agv-demo.gif)](docs/media/agv-demo-highlight.mp4)

3.5배속 미리보기입니다. 누르면 원속도 40초 영상이 열립니다.

| 구분 | 내용 |
|---|---|
| 차량 | 직접 제작한 2륜 AGV |
| 센서 | 휠 엔코더, IMU, YDLidar TG-15 |
| 컴퓨터 | Raspberry Pi 4, ESP32 |
| 핵심 | EKF 센서 융합, TF 발행자 정리, LiDAR 이상값 처리 |
| 상태 | 실기 주행 영상 공개, 정량 성능은 미측정 |

하드웨어와 Gazebo는 `/cmd_vel`, `/odom`, `/scan`, `/imu/data` 인터페이스를 함께 사용합니다.

## 프로젝트 범위

이 저장소가 직접 포함하는 범위는 다음과 같습니다.

- 실기 및 Ignition Fortress 시뮬레이션 기동
- 엔코더·IMU·LiDAR 오도메트리의 EKF 융합
- SLAM Toolbox 또는 Cartographer 선택 실행
- 저장 지도 기반 Nav2 실행
- LiDAR 이상값 정규화 및 시뮬레이션 초기 자세 relay
- CycloneDDS 기반 원격 RViz 모니터링
- 지도 산출물과 정적 검증 자동화

구동부 드라이버, URDF, Nav2 파라미터, Cartographer 설정은 companion package인 `my_agv_base`, `my_agv_description`, `my_agv_nav2`, `my_agv_cartographer`에 있습니다. 해당 소스는 이 저장소에 없어 이 저장소만으로 전체 시스템을 재현할 수는 없습니다.

## Demo

- [전체 실기 주행 영상 — 2분 51초, 12.1MB](docs/media/agv-real-hardware-demo.mp4)
- [외부 장애물 투입 구간 하이라이트 — 40초, 4.0MB](docs/media/agv-demo-highlight.mp4)
- 공개본 사양: 720×1280, H.264, 30fps, 무음, 촬영 메타데이터 제거

영상은 실제 제작한 AGV가 제한된 테스트 코스에서 이동하고 후반부에 외부 장애물이 투입되는 장면을 보여줍니다. 단일 영상만으로 제어 모드, Nav2 목표 도달 성공률, 위치 정확도까지 입증할 수는 없으므로 해당 항목은 별도 측정 전까지 미검증으로 둡니다.

## 시스템 구조

```mermaid
flowchart LR
    ESP["ESP32<br/>encoder + IMU"] --> BASE["my_agv_base"]
    BASE --> OE["/odom_enc · vx"]
    BASE --> IMU["/imu/data · yaw rate"]

    LIDAR["YDLidar TG-15"] --> RAW["/scan_raw"]
    RAW --> FILTER["scan_filter"]
    FILTER --> SCAN["/scan"]
    SCAN --> RF2O["rf2o"]
    RF2O --> OL["/odom_lidar · x/y/yaw"]

    OE --> EKF["robot_localization EKF"]
    IMU --> EKF
    OL --> EKF
    EKF --> ODOM["/odom + odom→base_footprint"]

    SCAN --> SLAM["SLAM Toolbox / Cartographer"]
    ODOM --> SLAM
    SLAM --> NAV["Nav2"]
    NAV --> CMD["/cmd_vel"]
    CMD --> BASE
```

TF 발행자는 역할별로 한 곳만 유지합니다.

- `robot_state_publisher`: 로봇 링크의 정적/관절 TF
- EKF: `odom → base_footprint`
- SLAM 또는 AMCL: `map → odom`
- `my_agv_base`와 rf2o: TF 발행 비활성화

상세 설계는 [Architecture](docs/ARCHITECTURE.md)를 참고하세요.

## 기술 스택

| 영역 | 구성 |
|---|---|
| OS / middleware | Ubuntu 22.04, ROS 2 Humble, CycloneDDS |
| Compute / MCU | Raspberry Pi 4B, ESP32 |
| Sensors | wheel encoder, MPU6050-class IMU, YDLidar TG-15 |
| Localization | robot_localization EKF, rf2o, AMCL |
| Mapping | SLAM Toolbox, Cartographer |
| Navigation | Nav2 |
| Simulation | Ignition Fortress, ros_gz_bridge, Xvfb |
| Visualization | RViz2, rviz_imu_plugin |

## 실행 경로

| 목적 | 명령 |
|---|---|
| 실기 센서·오도메트리 기동 | `ros2 launch my_agv_bringup agv_bringup.launch.py` |
| 실기 SLAM | `ros2 launch my_agv_bringup hw_slam.launch.py` |
| 실기 Cartographer | `ros2 launch my_agv_bringup hw_slam.launch.py slam_engine:=cartographer` |
| 실기 Nav2 | `ros2 launch my_agv_bringup hw_nav2.launch.py map:=/absolute/map.yaml` |
| 시뮬레이터 | `ros2 launch my_agv_bringup sim_bringup.launch.py gui:=true` |
| 시뮬레이션 SLAM | `ros2 launch my_agv_bringup sim_slam.launch.py gui:=false` |
| 시뮬레이션 Nav2 | `ros2 launch my_agv_bringup sim_nav2.launch.py map:=/absolute/map.yaml` |
| 원격 실기 RViz | `ros2 launch my_agv_bringup remote_viz.launch.py` |
| 원격 시뮬레이션 RViz | `ros2 launch my_agv_bringup remote_viz.launch.py use_sim_time:=true initialpose_topic:=/initialpose_raw` |

## 설치

```bash
mkdir -p ~/agv_ws/src
cd ~/agv_ws/src
git clone https://github.com/spongebobDG/ros2-custom-agv.git my_agv_bringup

# companion package도 같은 src 디렉터리에 배치
cd ~/agv_ws
rosdep install --from-paths src --ignore-src -r -y
colcon build --symlink-install
source install/setup.bash
```

원격 시각화 PC는 다음 스크립트로 설정할 수 있습니다.

```bash
ROS_DOMAIN_ID=0 bash scripts/setup_remote_pc.sh
```

시리얼 장치에는 `/dev/ttyAGV_IMU`, `/dev/ttyAGV_LIDAR`처럼 재부팅 후에도 유지되는 udev 이름을 사용하는 것을 권장합니다.

## 핵심 문제 해결

### 센서 융합과 TF 소유권

휠 슬립에 민감한 엔코더는 전진 속도, 짧은 구간의 회전에 강한 IMU는 yaw rate, 스캔 매칭은 로컬 `x/y/yaw`를 담당합니다. 같은 오도메트리 메시지의 pose와 twist를 동시에 넣어 정보를 중복 계상하지 않았습니다.

### LiDAR 이상값 처리

YDLidar가 측정 실패를 `0.0`으로 발행하면 SLAM에서 근거리 장애물로 해석될 수 있습니다. `scan_filter.py`가 유효 범위 밖의 값을 `inf`로 정규화하고 메시지의 `range_min/range_max`도 일치시킵니다.

### 시뮬레이션 시간 불일치

외부 RViz의 wall-clock `/initialpose_raw`와 Gazebo sim time이 충돌하는 문제를 `initialpose_relay.py`로 분리했습니다. relay는 타임스탬프를 변환한 뒤 AMCL 전용 `/initialpose`로 발행하므로 AMCL이 변환 전 메시지를 먼저 받지 않습니다.

### 제한된 RPi 자원

SLAM 파라미터는 하나의 YAML을 단일 원본으로 사용하며 지도 갱신 주기와 노드 추가 임계값을 RPi4 기준으로 조정했습니다. 성능 수치는 영상·로그와 함께 실제 장비에서 다시 측정한 뒤 공개합니다.

## 검증 상태

| 항목 | 현재 상태 | 근거 |
|---|---|---|
| Python/YAML/XML/PGM 정적 검증 | 자동화 완료 | `tools/validate_portfolio.py`, GitHub Actions |
| EKF mask 및 공분산 크기 | 자동 검증 | encoder `vx`, IMU `v_yaw`, LiDAR `x/y/yaw`, 15×15 |
| 지도 산출물 | 9개 포함 | `worlds/*.pgm`, `worlds/*.yaml` |
| 실기 주행 영상 | 공개 완료 | 40초 하이라이트, 2분 51초 전체본 |
| ROS 2 Humble package build | 통과 | WSL Ubuntu 22.04, Humble, `colcon build` |
| 전체 로봇 통합 실행 | 미검증 | companion package와 실기 장비 필요 |
| 실기 정량 성능 | 미측정 | rosbag, 기준점, 반복 측정표 미첨부 |
| 시뮬레이션 재현 | companion package 추가 후 검증 예정 | URDF/Nav2/Cartographer 설정 미포함 |

측정할 지표와 재현 절차는 [Validation](docs/VALIDATION.md)에 정리했습니다. 확인되지 않은 성능 수치는 기재하지 않습니다.

## 미디어 및 증거

실기 주행 전체본, 40초 하이라이트, 대표 이미지와 장애물 투입 장면을 `docs/media`에 추가했습니다. 다음 자료는 후속 촬영·측정 후 보완합니다.

1. 하드웨어 전체 구성 및 센서 장착 위치
2. RViz의 map/odom/scan/TF 화면
3. SLAM 전후 지도 비교
4. 실행 명령과 rosbag이 연결된 Nav2 목표 주행 검증

영상 변환 정보, 해시와 추가 촬영 체크리스트는 [Media Guide](docs/media/README.md)에 있습니다.

## 알려진 한계와 다음 작업

- 고정 시간 기반 Gazebo 기동 순서를 lifecycle/readiness 기반으로 교체
- 동일 LiDAR를 rf2o와 SLAM이 함께 사용할 때의 상관 오차 비교 실험
- companion package 공개 또는 재현 가능한 최소 mock package 제공
- 실기 rosbag, RViz 캡처, CPU/RAM 사용률, 위치 오차, Nav2 성공률 첨부
- udev 규칙, BOM, 배선도 추가

## 저장소 안내

- [Architecture](docs/ARCHITECTURE.md): 노드·토픽·TF 구조와 설계 판단
- [Validation](docs/VALIDATION.md): 자동 검사와 실기 측정 계획
- [Troubleshooting](docs/TROUBLESHOOTING.md): DDS, TF, sim time, serial 점검
- [Media Guide](docs/media/README.md): 추후 사진·영상 추가 규칙
- [License](LICENSE): Apache-2.0
