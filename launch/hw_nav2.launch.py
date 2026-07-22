"""
실제 하드웨어 Nav2 자율주행 런치 파일

사전 조건:
  1. hw_slam.launch.py로 지도 생성 완료
  2. ros2 run nav2_map_server map_saver_cli -f ~/hw_map 으로 저장

사용법:
  ros2 launch my_agv_bringup hw_nav2.launch.py map:=/root/hw_map.yaml

  RViz에서:
    1. "2D Pose Estimate" → 초기 위치 지정
    2. "Nav2 Goal"        → 목표 지점 클릭 → 자율주행
"""


from launch import LaunchDescription
from launch.actions import (
    DeclareLaunchArgument,
    IncludeLaunchDescription,
    TimerAction,
)
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():

    serial_port       = LaunchConfiguration('serial_port',
                                             default='/dev/ttyAGV_IMU')
    serial_port_lidar = LaunchConfiguration('serial_port_lidar',
                                             default='/dev/ttyAGV_LIDAR')
    map_file = LaunchConfiguration('map', default='/root/hw_map.yaml')

    # ── 1. 하드웨어 기동 ─────────────────────────────────────────
    hw_bringup = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            PathJoinSubstitution([
                FindPackageShare('my_agv_bringup'),
                'launch', 'agv_bringup.launch.py'
            ])
        ),
        launch_arguments={
            'serial_port':       serial_port,
            'serial_port_lidar': serial_port_lidar,
        }.items(),
    )

    # ── 2. Nav2 자율주행 (하드웨어 안정화 후 시작) ───────────────
    # 하드웨어 노드 + IMU 필터 초기화 대기 (5초)
    nav2 = TimerAction(
        period=5.0,
        actions=[
            IncludeLaunchDescription(
                PythonLaunchDescriptionSource(
                    PathJoinSubstitution([
                        FindPackageShare('my_agv_nav2'),
                        'launch', 'nav2.launch.py'
                    ])
                ),
                launch_arguments={
                    'map':          map_file,
                    'use_sim_time': 'false',
                }.items(),
            )
        ]
    )

    return LaunchDescription([
        DeclareLaunchArgument('serial_port',
                              default_value='/dev/ttyAGV_IMU',
                              description='ESP32 시리얼 포트'),
        DeclareLaunchArgument('serial_port_lidar',
                              default_value='/dev/ttyAGV_LIDAR',
                              description='YDLidar TG-15 시리얼 포트'),
        DeclareLaunchArgument('map',
                              default_value='/root/hw_map.yaml',
                              description='AMCL이 로드할 저장된 지도 (.yaml)'),

        hw_bringup,
        nav2,
    ])
