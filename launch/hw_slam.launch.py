"""
실제 하드웨어 SLAM 런치 파일

지원 엔진:
  slam_toolbox (기본)  — 경량, RPi4B 권장, 루프 클로저 지원
  cartographer         — 고품질, CPU 부하 높음

사용법:
  # slam_toolbox (기본)
  ros2 launch my_agv_bringup hw_slam.launch.py

  # Cartographer
  ros2 launch my_agv_bringup hw_slam.launch.py slam_engine:=cartographer

지도 저장 (별도 터미널):
  ros2 run nav2_map_server map_saver_cli -f ~/maps/my_map

지도 저장 후 확인:
  ls ~/maps/
  # my_map.pgm  my_map.yaml
"""

from launch import LaunchDescription
from launch.actions import (
    DeclareLaunchArgument,
    IncludeLaunchDescription,
    TimerAction,
)
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import (
    LaunchConfiguration,
    PathJoinSubstitution,
    PythonExpression,
)
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():

    # ── 런치 인수 ─────────────────────────────────────────────────
    serial_port       = LaunchConfiguration('serial_port',
                                            default='/dev/ttyAGV_IMU')
    serial_port_lidar = LaunchConfiguration('serial_port_lidar',
                                            default='/dev/ttyAGV_LIDAR')
    slam_engine       = LaunchConfiguration('slam_engine',
                                            default='slam_toolbox')

    # slam_engine 조건
    use_slam_toolbox  = PythonExpression(["'", slam_engine, "' == 'slam_toolbox'"])
    use_cartographer  = PythonExpression(["'", slam_engine, "' == 'cartographer'"])

    # ── 설정 파일 경로 ────────────────────────────────────────────
    slam_toolbox_params = PathJoinSubstitution([
        FindPackageShare('my_agv_bringup'), 'config', 'slam_toolbox.yaml'
    ])
    cartographer_config_dir = PathJoinSubstitution([
        FindPackageShare('my_agv_cartographer'), 'config'
    ])

    # ── 1. 하드웨어 기동 (공통) ───────────────────────────────────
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

    # ── 2a. slam_toolbox (online_async) ──────────────────────────
    slam_toolbox_node = TimerAction(
        period=5.0,
        actions=[
            Node(
                condition=IfCondition(use_slam_toolbox),
                package='slam_toolbox',
                executable='async_slam_toolbox_node',
                name='slam_toolbox',
                output='screen',
                # 단일 설정 원본: config/slam_toolbox.yaml
                parameters=[slam_toolbox_params, {'use_sim_time': False}],
            )
        ]
    )

    # ── 2b. Cartographer ─────────────────────────────────────────
    cartographer_node = TimerAction(
        period=3.0,
        actions=[
            Node(
                condition=IfCondition(use_cartographer),
                package='cartographer_ros',
                executable='cartographer_node',
                name='cartographer_node',
                output='screen',
                parameters=[{'use_sim_time': False}],
                arguments=[
                    '-configuration_directory', cartographer_config_dir,
                    '-configuration_basename', 'my_agv_2d.lua',
                ],
                remappings=[
                    ('scan',     '/scan'),
                    ('odom',     '/odom'),
                    ('imu',      '/imu/data'),
                ],
            ),
            Node(
                condition=IfCondition(use_cartographer),
                package='cartographer_ros',
                executable='cartographer_occupancy_grid_node',
                name='cartographer_occupancy_grid_node',
                output='screen',
                parameters=[{
                    'use_sim_time': False,
                    'resolution': 0.05,
                    'publish_period_sec': 1.0,
                }],
            ),
        ]
    )

    return LaunchDescription([
        DeclareLaunchArgument(
            'serial_port',
            default_value='/dev/ttyAGV_IMU',
            description='ESP32 시리얼 포트'),
        DeclareLaunchArgument(
            'serial_port_lidar',
            default_value='/dev/ttyAGV_LIDAR',
            description='YDLidar TG-15 시리얼 포트'),
        DeclareLaunchArgument(
            'slam_engine',
            default_value='slam_toolbox',
            description='SLAM 엔진 선택: slam_toolbox | cartographer',
            choices=['slam_toolbox', 'cartographer']),

        hw_bringup,
        slam_toolbox_node,
        cartographer_node,
    ])
