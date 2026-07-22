# Interview Guide

이 문서는 코드를 과장하지 않고 면접에서 설계 판단과 문제 해결 과정을 설명하기 위한 발표 가이드입니다. 성능 수치는 `docs/VALIDATION.md`에 근거가 생긴 뒤에만 추가합니다.

## 30-second introduction

> ROS 2 Humble 기반 2륜 AGV에서 ESP32 엔코더·IMU·YDLidar 데이터를 통합하고, 실기와 Gazebo가 같은 토픽 인터페이스를 사용하도록 bringup 계층을 구성했습니다. 엔코더 속도, IMU 각속도, LiDAR 스캔 매칭 자세를 EKF에서 융합하고 SLAM과 Nav2까지 연결했습니다. 개발 과정에서는 TF 중복, LiDAR 이상값, 시뮬레이션 시간, Wi-Fi DDS discovery 문제를 분리해 해결했습니다.

## Three-minute presentation

### 1. Problem

- 휠 엔코더만 사용하면 슬립과 회전 오차가 누적됨
- LiDAR의 `0.0` 측정 실패값이 SLAM에서 장애물로 해석됨
- 여러 odometry 노드가 같은 TF를 발행하면 로봇 자세가 흔들림
- 외부 RViz wall clock과 Gazebo sim time이 달라 initial pose가 실패함
- Wi-Fi 환경에서 DDS multicast discovery가 불안정함

### 2. Architecture decision

- 엔코더는 `vx`, IMU는 `v_yaw`, rf2o는 `x/y/yaw` 역할로 분리
- 하드웨어의 `odom → base_footprint` TF는 EKF 한 노드만 발행
- 센서 원본 `/scan_raw`과 알고리즘 입력 `/scan`을 분리
- 실기와 Gazebo 모두 `/cmd_vel`, `/odom`, `/scan`, `/imu/data` 계약 유지
- SLAM Toolbox 설정은 한 YAML을 단일 원본으로 관리

### 3. Troubleshooting

- `scan_filter`: 유효 범위 밖 값을 `inf`로 정규화
- `initialpose_relay`: `/initialpose_raw`의 stamp를 변환해 `/initialpose`로 전달
- `remote_viz`: 실기와 simulation time을 launch argument로 분리
- CycloneDDS: domain과 peer 설정을 양쪽 시스템에서 일치시킴
- TF ownership: base와 rf2o의 TF를 끄고 EKF에 단일화

### 4. Validation boundary

- Python, YAML, XML, map 파일을 GitHub Actions에서 자동 검사
- Ubuntu 22.04/ROS 2 Humble에서 package-level `colcon build` 확인
- 지도 9개와 실기 영상은 포함하지만 rosbag·주행 성공률·CPU/RAM 측정은 아직 미첨부
- 전체 재현에는 companion package와 실기 장비가 필요

### 5. Next improvement

- fixed timer startup을 topic/service readiness 기반으로 변경
- rf2o와 SLAM의 LiDAR 상관 오차를 A/B/C 구성으로 비교
- 실기 위치 오차, 목표 도달 성공률, 정지 지연, 자원 사용량 측정
- 사진, 배선도, rosbag, 주행 영상을 commit SHA와 함께 추가

## STAR cases

### TF conflict prevention

- Situation: encoder odometry, rf2o, EKF가 모두 odometry와 TF를 다룰 수 있었음
- Task: Nav2가 사용하는 TF tree를 한 가지 경로로 안정화
- Action: base/rf2o의 TF 발행을 끄고 EKF만 local odometry TF를 담당하도록 분리
- Result: 코드상 `map → odom → base_footprint` 소유권이 명확해짐
- Evidence: `launch/agv_bringup.launch.py`, `config/ekf.yaml`, `docs/ARCHITECTURE.md`

### Simulation initial pose time mismatch

- Situation: 외부 RViz 메시지는 wall clock, AMCL은 Gazebo sim time을 사용
- Task: AMCL이 최신 TF 기준으로 initial pose를 처리하도록 구성
- Action: raw/output 토픽을 분리한 relay로 stamp를 `Time(0,0)`으로 변환
- Result: AMCL이 변환 전 메시지를 직접 받는 경로를 제거
- Evidence: `scripts/initialpose_relay.py`, `launch/sim_nav2.launch.py`

### Configuration drift removal

- Situation: SLAM 파라미터가 launch와 YAML에 중복되어 서로 다른 값으로 변경됨
- Task: 실제 사용 설정을 누구나 한 파일에서 확인 가능하게 정리
- Action: launch의 inline parameter를 제거하고 `slam_toolbox.yaml`만 로드
- Result: 튜닝값의 단일 원본 확보
- Evidence: `launch/hw_slam.launch.py`, `config/slam_toolbox.yaml`

## Likely questions

### 왜 EKF에 모든 센서 항목을 전부 넣지 않았나요?

같은 센서에서 계산된 pose와 twist를 모두 사용하면 정보를 중복 계상할 수 있습니다. 센서별로 상대적으로 신뢰할 관측만 선택했고, 최종 선택은 동일 경로의 비교 실험으로 검증할 계획입니다.

### rf2o와 SLAM이 같은 LiDAR를 사용해도 되나요?

기능적으로 가능하지만 두 추정 오차가 독립적이지 않습니다. 그래서 encoder+IMU, rf2o 단독, 3센서 융합을 비교하고 map 변형과 목표 도달률을 기준으로 선택해야 합니다. 현재 저장소는 이 위험을 알려진 한계로 공개합니다.

### 왜 lifecycle 대신 고정 지연을 사용했나요?

초기 TF 폭주와 bridge 준비 시간을 빠르게 격리하기 위한 운영상 완화책이었습니다. 장비 성능에 따라 깨질 수 있으므로 `/clock`, `/scan`, `/odom`, spawn 성공을 조건으로 하는 readiness 방식이 다음 개선입니다.

### 이 저장소만 clone하면 전체 로봇이 실행되나요?

아닙니다. 이 저장소는 orchestration 패키지이며 base driver, URDF, Nav2, Cartographer companion package가 필요합니다. 현재 공개 범위와 미검증 항목을 README에 구분했습니다.

### 직접 검증한 범위는 어디까지인가요?

정적 파싱, dependency contract, EKF mask, map 연결, shell syntax, ament build, launch argument 생성을 검증했습니다. 실기 정량 결과는 영상·rosbag·측정표를 첨부하기 전까지 주장하지 않습니다.

## Do not overclaim

- 지도 파일이 있다는 사실을 자율주행 성공률로 바꾸어 말하지 않기
- 주석의 튜닝 이유를 실제 benchmark 결과로 표현하지 않기
- companion package의 구현을 이 저장소의 개인 구현으로 단정하지 않기
- 팀 작업이라면 본인 수행, 공동 수행, 전체 시스템 범위를 분리하기
- 측정하지 않은 latency, 오차, FPS, 성공률을 추정값으로 기재하지 않기

## Media-day checklist

1. 공개 실기 영상과 원본 SHA-256 기록 — 완료
2. 하드웨어 전체, 배선, 센서 위치 사진 촬영
3. `/scan`, `/odom`, TF, map이 함께 보이는 RViz 캡처
4. 동일 경로 센서 구성 A/B/C rosbag 저장
5. Nav2 동일 목표 10회 결과 기록
6. CPU/RAM과 topic rate를 타임스탬프와 함께 저장
7. README의 `미측정` 항목만 근거와 함께 교체
