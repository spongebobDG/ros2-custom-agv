# Validation

이 문서는 정적 검증과 실제 로봇 검증을 분리합니다. 코드만 통과한 항목을 실기 성능으로 표현하지 않습니다.

## Automated static validation

로컬 실행:

```bash
python3 -m pip install pyyaml
python3 tools/validate_portfolio.py
bash -n scripts/setup_remote_pc.sh
```

자동 검사는 다음을 확인합니다.

- Python launch/script AST 파싱
- YAML 및 XML 파싱
- EKF mask 15개, process covariance 225개
- 의도한 센서별 EKF 활성 상태
- launch에서 참조한 ROS package의 `package.xml` 선언
- map YAML과 PGM 이미지 연결 및 이미지 크기
- 공개 MP4/WebP의 파일 signature와 GitHub 파일 크기 제한
- README, LICENSE, 주요 문서 존재

## ROS 2 integration validation

### Package-level build result

2026-07-22에 WSL Ubuntu 22.04와 ROS 2 Humble에서 이 패키지 단독 ament build를 확인했습니다.

```text
ament_cmake: 1.3.14
result: Summary: 1 package finished [3.07s]
launch argument inspection: remote_viz.launch.py, hw_slam.launch.py passed
```

이는 CMake 설치와 launch description 생성이 정상임을 뜻합니다. Companion package가 필요한 노드 실행과 실제 토픽 연결까지 검증했다는 의미는 아닙니다.

### Full integration procedure

Companion package를 같은 workspace에 배치한 Ubuntu 22.04/ROS 2 Humble 환경에서 실행합니다.

```bash
cd ~/agv_ws
rosdep install --from-paths src --ignore-src -r -y
colcon build --symlink-install
source install/setup.bash

ros2 launch my_agv_bringup agv_bringup.launch.py
ros2 node list
ros2 topic list
ros2 run tf2_tools view_frames
ros2 topic hz /scan /odom /imu/data
ros2 topic echo /diagnostics --once
```

기본 합격 조건:

- `map → odom → base_footprint → base_link → laser_link` TF가 끊기지 않음
- 동일 TF frame pair의 발행자가 하나임
- 정지 상태에서 odometry가 지속적으로 발산하지 않음
- `/scan`, `/odom`, `/imu/data`가 설정 주기와 합리적 오차 범위 내로 수신됨
- EKF diagnostics에 stale sensor 또는 covariance 오류가 없음

## Evidence table

영상·사진·rosbag을 추가할 때 아래 표를 실제 측정값으로 채웁니다. 값이 없으면 `미측정`으로 둡니다.

| Metric | Method | Result | Evidence |
|---|---|---|---|
| 직선 5m 종점 오차 | 시작/종점 실측 5회 | 미측정 | 추후 rosbag/표 추가 |
| 제자리 360° yaw 오차 | 기준 마커 대비 5회 | 미측정 | 추후 영상/표 추가 |
| loop closure 전후 map 변형 | 동일 경로 반복 | 미측정 | 지도 비교 이미지 추가 |
| Nav2 목표 도달 성공률 | 동일 목표 10회 | 미측정 | 추후 영상/로그 추가 |
| 긴급 정지 지연 | `/cmd_vel` 차단부터 정지 | 미측정 | 고속 영상 또는 로그 추가 |
| RPi4 CPU/RAM | 10분 주행 중 수집 | 미측정 | CSV/그래프 추가 |
| `/scan` filter latency | callback 계측 | 미측정 | 로그/benchmark 추가 |
| Wi-Fi 재연결 시간 | AP 단절/복구 반복 | 미측정 | DDS discovery 로그 추가 |

## Suggested experiment matrix

| Variant | Encoder `vx` | IMU `v_yaw` | rf2o pose | Purpose |
|---|---:|---:|---:|---|
| A | yes | yes | no | LiDAR odometry 없는 기준선 |
| B | no | no | yes | rf2o 단독 drift 확인 |
| C | yes | yes | yes | 현재 3센서 구성 |

모든 실험은 동일 경로, 동일 속도, 동일 map 해상도에서 수행하고 rosbag과 파라미터 파일을 함께 보관합니다.

## Current evidence boundary

현재 저장소에는 9개의 지도, 2분 51초 실기 주행 영상, 40초 하이라이트와 대표 이미지가 있습니다. 영상으로 실제 하드웨어가 테스트 코스에서 이동하고 외부 장애물이 투입되는 장면은 확인할 수 있습니다.

다만 영상에는 실행 launch 명령, `/cmd_vel` 발생원, RViz 화면, rosbag, 위치 기준점, CPU/RAM 로그가 연결되어 있지 않습니다. 따라서 이를 Nav2 자율주행 성공률이나 장애물 회피 성능의 정량 증거로 사용하지 않습니다.
