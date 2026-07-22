#!/usr/bin/env bash
# ROS 2 Humble 원격 시각화 PC 설정 스크립트
#
# 사용법:
#   git clone <repository-url>
#   cd my_agv_bringup
#   ROS_DOMAIN_ID=0 bash scripts/setup_remote_pc.sh
#
# 이 스크립트는 현재 checkout을 ~/agv_ws/src에 심볼릭 링크하고,
# RViz/진단 도구와 CycloneDDS를 설치한 뒤 my_agv_bringup만 빌드합니다.

set -Eeuo pipefail

GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

info()  { echo -e "${GREEN}[INFO]${NC}  $*"; }
warn()  { echo -e "${YELLOW}[WARN]${NC}  $*"; }
error() { echo -e "${RED}[ERROR]${NC} $*" >&2; exit 1; }

ROS_DISTRO_NAME="${ROS_DISTRO_NAME:-humble}"
AGV_DOMAIN_ID="${ROS_DOMAIN_ID:-0}"
WORKSPACE="${AGV_WORKSPACE:-${HOME}/agv_ws}"
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
PACKAGE_ROOT="$(cd -- "${SCRIPT_DIR}/.." && pwd)"
SOURCE_LINK="${WORKSPACE}/src/my_agv_bringup"

if [[ ! -f "/opt/ros/${ROS_DISTRO_NAME}/setup.bash" ]]; then
  error "ROS 2 ${ROS_DISTRO_NAME}가 없습니다. ROS 2를 먼저 설치하세요."
fi

# shellcheck disable=SC1090
source "/opt/ros/${ROS_DISTRO_NAME}/setup.bash"

info "원격 시각화 의존성 설치"
sudo apt-get update -qq
sudo apt-get install -y \
  "ros-${ROS_DISTRO_NAME}-nav2-rviz-plugins" \
  "ros-${ROS_DISTRO_NAME}-rmw-cyclonedds-cpp" \
  "ros-${ROS_DISTRO_NAME}-robot-state-publisher" \
  "ros-${ROS_DISTRO_NAME}-rviz-imu-plugin" \
  "ros-${ROS_DISTRO_NAME}-rviz2" \
  "ros-${ROS_DISTRO_NAME}-teleop-twist-keyboard" \
  "ros-${ROS_DISTRO_NAME}-tf2-tools" \
  python3-colcon-common-extensions

info "워크스페이스 준비: ${WORKSPACE}"
mkdir -p "${WORKSPACE}/src"

if [[ -e "${SOURCE_LINK}" && ! -L "${SOURCE_LINK}" ]]; then
  error "${SOURCE_LINK}가 이미 존재하며 심볼릭 링크가 아닙니다. 수동으로 정리하세요."
fi

ln -sfn "${PACKAGE_ROOT}" "${SOURCE_LINK}"

info "my_agv_bringup 빌드"
cd "${WORKSPACE}"
colcon build --packages-select my_agv_bringup --symlink-install

ENV_BLOCK_START="# === AGV Remote PC ==="
ENV_BLOCK_END="# === AGV Remote PC END ==="
BASHRC="${HOME}/.bashrc"
DDS_CONFIG="${WORKSPACE}/install/my_agv_bringup/share/my_agv_bringup/config/cyclone_dds.xml"

if grep -qF "${ENV_BLOCK_START}" "${BASHRC}"; then
  warn "${BASHRC}에 AGV 환경 블록이 이미 있어 자동 변경하지 않습니다."
else
  info "${BASHRC}에 ROS 2 원격 환경 추가"
  {
    echo
    echo "${ENV_BLOCK_START}"
    echo "source /opt/ros/${ROS_DISTRO_NAME}/setup.bash"
    echo "source ${WORKSPACE}/install/setup.bash"
    echo "export ROS_DOMAIN_ID=${AGV_DOMAIN_ID}"
    echo "export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp"
    echo "export CYCLONEDDS_URI=file://${DDS_CONFIG}"
    echo "export RCUTILS_LOGGING_SEVERITY_THRESHOLD=INFO"
    echo "${ENV_BLOCK_END}"
  } >> "${BASHRC}"
fi

info "설정 완료"
info "1) config/cyclone_dds.xml의 피어 IP를 실제 네트워크에 맞게 수정"
info "2) 새 터미널에서: ros2 topic list"
info "3) 실기 모니터링: ros2 launch my_agv_bringup remote_viz.launch.py"
info "4) 시뮬레이션: ros2 launch my_agv_bringup remote_viz.launch.py use_sim_time:=true initialpose_topic:=/initialpose_raw"
