"""
Gazebo + Cartographer SLAM 런치 파일

기동 순서:
  t=0s   Xvfb + Gazebo + robot_state_publisher
  t=6s   로봇 스폰
  t=9s   ros_gz_bridge 시작
  t=18s  Cartographer 시작 (브릿지 TF 안정화 9초 후)

사용법:
  # 헤드리스 SLAM (RPi4B 권장)
  ros2 launch my_agv_bringup sim_slam.launch.py gui:=false

  # teleop으로 지도 생성 (다른 터미널)
  ros2 run teleop_twist_keyboard teleop_twist_keyboard

  # 지도 저장
  ros2 run nav2_map_server map_saver_cli -f ~/sim_map
"""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, TimerAction
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():

    use_sim_time = LaunchConfiguration('use_sim_time', default='true')
    gui          = LaunchConfiguration('gui',          default='false')

    # ── 1. Gazebo 시뮬레이션 기동 ────────────────────────────────
    sim_bringup = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            PathJoinSubstitution([
                FindPackageShare('my_agv_bringup'),
                'launch', 'sim_bringup.launch.py'
            ])
        ),
        launch_arguments={
            'gui':          gui,
            'use_sim_time': use_sim_time,
        }.items(),
    )

    # ── 2. Cartographer SLAM (브릿지 안정화 후 시작) ─────────────
    # sim_bringup: Xvfb→Gazebo(0s) → spawn(6s) → bridge(9s)
    # bridge 시작(9s) 후 TF 스트림이 안정화되는 데 추가 9초 확보
    # → 18초에 시작: 과거 TF 메시지 버퍼가 비워진 후 구독 시작
    # (13s 시작 시 TF_OLD_DATA 폭주로 SIGABRT 크래시 발생)
    cartographer = TimerAction(
        period=18.0,
        actions=[
            IncludeLaunchDescription(
                PythonLaunchDescriptionSource(
                    PathJoinSubstitution([
                        FindPackageShare('my_agv_cartographer'),
                        'launch', 'cartographer.launch.py'
                    ])
                ),
                launch_arguments={
                    'use_sim_time': use_sim_time,
                }.items(),
            )
        ]
    )

    return LaunchDescription([
        DeclareLaunchArgument('use_sim_time', default_value='true'),
        DeclareLaunchArgument('gui',          default_value='false',
                              description='Gazebo GUI 표시 여부'),

        sim_bringup,
        cartographer,
    ])
