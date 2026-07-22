"""
Gazebo + Nav2 자율주행 런치 파일 (저장된 지도 사용)

사전 조건:
  1. sim_slam.launch.py로 지도 생성 완료
  2. ros2 run nav2_map_server map_saver_cli -f ~/sim_map 으로 저장

사용법:
  ros2 launch my_agv_bringup sim_nav2.launch.py map:=/root/sim_map.yaml

  RViz에서:
    1. "2D Pose Estimate" → 초기 위치 지정
    2. "Nav2 Goal"        → 목표 지점 클릭 → 자율주행
"""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, TimerAction
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():

    use_sim_time = LaunchConfiguration('use_sim_time', default='true')
    gui          = LaunchConfiguration('gui',          default='false')
    map_file     = LaunchConfiguration('map',          default='/root/sim_map.yaml')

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

    # ── 2. initialpose relay 노드 ────────────────────────────────
    # 외부 PC RViz2가 /initialpose_raw로 발행한 wall clock 타임스탬프를
    # Time(0,0)으로 교체 → AMCL(use_sim_time=true)이 최신 TF를 사용하도록 허용
    initialpose_relay = Node(
        package='my_agv_bringup',
        executable='initialpose_relay.py',
        name='initialpose_relay',
        output='screen',
        parameters=[{
            'use_sim_time': use_sim_time,
            'input_topic': '/initialpose_raw',
            'output_topic': '/initialpose',
        }],
    )

    # ── 3. Nav2 자율주행 스택 (브릿지 안정화 후 시작) ────────────
    # sim_bringup: spawn(6s) → bridge(9s)
    # Nav2는 /scan, /odom, /tf 연결 필요 → bridge 안정화 6초 후인 15s에 시작
    nav2 = TimerAction(
        period=15.0,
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
                    'use_sim_time': use_sim_time,
                }.items(),
            )
        ]
    )

    return LaunchDescription([
        DeclareLaunchArgument('use_sim_time', default_value='true'),
        DeclareLaunchArgument('gui',          default_value='false'),
        DeclareLaunchArgument('map',
                              default_value='/root/sim_map.yaml',
                              description='AMCL이 로드할 저장된 지도 (.yaml)'),

        sim_bringup,
        initialpose_relay,
        nav2,
    ])
