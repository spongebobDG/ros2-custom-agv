# Troubleshooting

## Remote PC에서 토픽이 보이지 않음

1. 양쪽의 `ROS_DOMAIN_ID`가 같은지 확인합니다. 이 저장소의 기본값은 `0`입니다.
2. 양쪽의 `RMW_IMPLEMENTATION`이 `rmw_cyclonedds_cpp`인지 확인합니다.
3. `config/cyclone_dds.xml`의 RPi와 원격 PC IP를 실제 주소로 수정합니다.
4. Docker를 사용하면 host networking 여부와 UDP 방화벽을 확인합니다.
5. XML 파싱 오류는 CycloneDDS 시작 로그에서 먼저 확인합니다.

```bash
printenv | grep -E 'ROS_DOMAIN_ID|RMW_IMPLEMENTATION|CYCLONEDDS_URI'
ros2 daemon stop
ros2 daemon start
ros2 node list
```

## `/scan`이 없거나 SLAM이 장애물로 가득 참

```bash
ros2 topic hz /scan_raw
ros2 topic echo /scan_raw --once
ros2 topic hz /scan
```

- 장치 포트가 `/dev/ttyAGV_LIDAR`인지 확인합니다.
- `scan_raw`의 QoS가 BEST_EFFORT인지 확인합니다.
- `0.0`, NaN, 유효 범위 밖 값은 `scan_filter`가 `inf`로 바꿉니다.
- `laser_link`와 `base_link` TF가 존재하는지 확인합니다.

## EKF가 sensor timeout 경고를 출력함

```bash
ros2 topic hz /odom_enc /imu/data /odom_lidar
ros2 topic echo /diagnostics --once
```

현재 `sensor_timeout`은 10 Hz 입력의 지터를 고려해 0.25초입니다. 소스 주기가 지속적으로 낮다면 timeout만 늘리기 전에 시리얼 손실, CPU 부하, QoS를 먼저 점검합니다.

## TF가 흔들리거나 두 위치로 보임

```bash
ros2 run tf2_tools view_frames
ros2 topic info /tf --verbose
```

- 하드웨어에서는 EKF만 `odom → base_footprint`를 발행해야 합니다.
- `my_agv_base`와 rf2o의 `publish_tf`는 false여야 합니다.
- SLAM과 AMCL을 동시에 실행하지 않습니다. 둘 다 `map → odom`을 발행할 수 있습니다.

## 외부 RViz의 Initial Pose가 시뮬레이션에서 실패함

원격 RViz를 sim time으로 실행합니다.

```bash
ros2 launch my_agv_bringup remote_viz.launch.py \
  use_sim_time:=true initialpose_topic:=/initialpose_raw
```

`sim_nav2.launch.py`는 `/initialpose_raw`의 wall-clock stamp를 `Time(0,0)`으로 바꿔 `/initialpose`에 발행하는 relay를 함께 실행합니다. `/clock`과 모든 Nav2 lifecycle node의 `use_sim_time`도 true인지 확인합니다.

## Gazebo에서 센서가 늦게 나타남

현재 launch는 고정 지연을 사용합니다. 저성능 장비에서 부족하면 지연값을 임의로 계속 늘리기보다 다음 토픽을 기준으로 준비 상태를 확인합니다.

```bash
ros2 topic echo /clock --once
ros2 topic echo /scan --once
ros2 topic echo /odom --once
```
