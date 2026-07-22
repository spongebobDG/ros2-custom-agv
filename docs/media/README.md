# Media Guide

사진과 영상은 실기 검증 후 이 디렉터리에 추가합니다. 원본 전체보다 면접관이 설계와 결과를 빠르게 확인할 수 있는 자료만 선별합니다.

## Recommended files

| File | Content |
|---|---|
| `hardware-overview.webp` | AGV 전체와 센서/컴퓨팅 장치 라벨 |
| `wiring-overview.webp` | ESP32, RPi4, motor, IMU, LiDAR 연결 |
| `rviz-slam.webp` | map, scan, TF, odometry가 함께 보이는 화면 |
| `map-comparison.webp` | 실환경과 생성 지도 비교 |
| `nav2-demo.mp4` | 목표 지정부터 도착까지 끊기지 않은 주행 |
| `recovery-demo.mp4` | 장애물 또는 통신 단절 후 복구 |

## Capture checklist

- 촬영 날짜와 사용한 commit SHA 기록
- 실행한 launch 명령과 map 이름 기록
- 영상 배속 여부 표시
- 실패 장면을 숨기지 말고 원인과 수정 내용을 함께 기록
- 사람 얼굴, Wi-Fi SSID, 공인 IP, 시리얼 번호 등 민감정보 제거
- README용 이미지는 WebP 또는 PNG, 가능하면 1MB 이하
- 큰 원본 영상은 Git LFS보다 YouTube의 일부 공개 링크를 우선 고려

## README snippet

자료가 준비되면 README의 "미디어 추가 예정" 절을 아래 형식으로 교체합니다.

```markdown
## Demo

![Hardware overview](docs/media/hardware-overview.webp)

- [SLAM and Nav2 demo](https://youtu.be/REPLACE_ME)
- Environment: Ubuntu 22.04 / ROS 2 Humble / Raspberry Pi 4B
- Reproduction: `ros2 launch my_agv_bringup hw_nav2.launch.py ...`
```
