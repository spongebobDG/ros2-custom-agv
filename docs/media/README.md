# Media Evidence

실제 하드웨어와 검증 범위를 확인할 수 있는 공개 자료를 모은 디렉터리입니다.

## Included files

| File | Content | Public size |
|---|---|---:|
| `agv-real-hardware-demo.webp` | README 대표 이미지, 원본 80초 지점 | 50KB |
| `agv-obstacle-test.webp` | 외부 장애물 투입 장면, 원본 126초 지점 | 55KB |
| `agv-demo-highlight.mp4` | 원본 112–152초 구간 하이라이트 | 4.0MB |
| `agv-demo.gif` | README 미리보기, 하이라이트의 일부를 3.5배속으로 변환 | 2.7MB |
| `agv-real-hardware-demo.mp4` | 전체 길이 실기 주행 공개본 | 12.1MB |

## Provenance and encoding

원본은 로컬의 `customcar.mp4`이며 저장소에는 포함하지 않습니다.

| Item | Value |
|---|---|
| Source SHA-256 | `4DD37CE3D55C7DE2F1C3E6853E3BB7212A5DFA22907E04314F8475D297FF6896` |
| Source format | 1080×1920, H.264, 30fps, AAC stereo, 171.5초, 439,686,526 bytes |
| Public full SHA-256 | `27D4F2F080B84AE715659D53544BE521FF7C4E6ED33DD4DBCED624196BD3975F` |
| Highlight SHA-256 | `55BEB8BF22DE442F1E05BC89048D12680582AFE2DF4C3728DC5EB6D1FCD402F7` |
| Public encoding | 720×1280, H.264 High, yuv420p, 30fps, fast-start MP4 |
| Privacy treatment | audio와 source metadata 제거 |
| Playback speed | 원속도, 배속 없음 |

## Evidence interpretation

영상에서 직접 확인할 수 있는 범위:

- 실제 제작한 2륜 AGV 하드웨어
- 제한된 실내 테스트 코스에서의 이동
- 후반부 외부 장애물 투입 장면
- 주행 중 LiDAR와 onboard electronics가 장착된 상태

영상만으로 확인할 수 없는 범위:

- teleop, waypoint, Nav2 중 어떤 명령원이 사용되었는지
- 목표 도달 성공률과 위치 오차
- 장애물 회피 알고리즘의 판단 과정
- 센서별 기여도, CPU/RAM, 통신 지연

위 항목은 RViz 캡처, 실행 명령, rosbag, 반복 측정표가 연결되기 전까지 정량 성과로 표현하지 않습니다.

## Remaining captures

| File | Planned content |
|---|---|
| `hardware-overview.webp` | AGV 전체와 센서/컴퓨팅 장치 라벨 |
| `wiring-overview.webp` | ESP32, RPi4, motor, IMU, LiDAR 연결 |
| `rviz-slam.webp` | map, scan, TF, odometry가 함께 보이는 화면 |
| `map-comparison.webp` | 실환경과 생성 지도 비교 |
| `nav2-evidence.mp4` | launch 명령·RViz·목표 도달이 연결된 검증 영상 |

## Capture checklist

- 촬영 날짜와 사용한 commit SHA 기록
- 실행한 launch 명령과 map 이름 기록
- 영상 배속 여부 표시
- 실패 장면을 숨기지 말고 원인과 수정 내용을 함께 기록
- 사람 얼굴, Wi-Fi SSID, 공인 IP, 시리얼 번호 등 민감정보 제거
- README용 이미지는 WebP 또는 PNG, 가능하면 1MB 이하
- 큰 원본 영상은 Git LFS보다 YouTube 일부 공개 링크를 우선 고려
