"""
원격 PC 시각화 런치 파일
════════════════════════════════════════════════════════════════════════
RPi4B(로봇)가 agv_bringup.launch.py 로 이미 실행 중일 때,
외부 Ubuntu 22.04 PC에서 이 파일을 실행합니다.

포함 노드:
  • rviz2   — agv_monitor.rviz 설정으로 자동 실행
  • (선택)  — rqt, teleop 은 별도 터미널에서 실행 권장

사전 조건 (원격 PC):
  sudo apt install ros-humble-rviz2 ros-humble-teleop-twist-keyboard \\
                   ros-humble-rqt ros-humble-rqt-common-plugins \\
                   ros-humble-rqt-graph ros-humble-rqt-plot \\
                   ros-humble-nav2-rviz-plugins

환경 변수 (양쪽 머신 동일하게):
  export ROS_DOMAIN_ID=0
  export CYCLONEDDS_URI=file:///path/to/cyclone_dds.xml   # WiFi 사용 시

사용법:
  # 일반 모니터링
  ros2 launch my_agv_bringup remote_viz.launch.py

  # SLAM 지도 작성 시 (Fixed Frame=map, 지도 표시)
  ros2 launch my_agv_bringup remote_viz.launch.py mode:=slam
════════════════════════════════════════════════════════════════════════
"""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution, PythonExpression
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():

    mode = LaunchConfiguration('mode', default='monitor')
    use_sim_time = LaunchConfiguration('use_sim_time', default='false')
    initialpose_topic = LaunchConfiguration('initialpose_topic', default='/initialpose')

    default_rviz = PythonExpression([
        "'",
        PathJoinSubstitution([FindPackageShare('my_agv_bringup'), 'rviz', 'agv_slam.rviz']),
        "' if '",
        mode,
        "' == 'slam' else '",
        PathJoinSubstitution([FindPackageShare('my_agv_bringup'), 'rviz', 'agv_monitor.rviz']),
        "'"
    ])

    rviz_config = LaunchConfiguration('rviz_config', default=default_rviz)

    return LaunchDescription([
        DeclareLaunchArgument(
            'mode',
            default_value='monitor',
            description='RViz 모드: monitor(기본) | slam'),
        DeclareLaunchArgument(
            'rviz_config',
            default_value=default_rviz,
            description='RViz 설정 파일 경로 (직접 지정 시 mode 무시)'
        ),
        DeclareLaunchArgument(
            'use_sim_time',
            default_value='false',
            description='Gazebo 원격 시각화 시 true로 설정'
        ),
        DeclareLaunchArgument(
            'initialpose_topic',
            default_value='/initialpose',
            description='시뮬레이션 relay 사용 시 /initialpose_raw로 설정'
        ),

        # ── RViz2 ────────────────────────────────────────────
        Node(
            package='rviz2',
            executable='rviz2',
            name='rviz2',
            arguments=['-d', rviz_config],
            parameters=[{'use_sim_time': use_sim_time}],
            remappings=[('/initialpose', initialpose_topic)],
            output='screen',
        ),
    ])
