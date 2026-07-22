"""
Gazebo 시뮬레이션 기본 런치 파일

구동 전략:
  - Ignition Fortress (ign-gazebo6, gz_version=6) 사용
    → ros-humble-ros-gz 패키지가 Fortress 기반으로 빌드되어
      있어 ros_gz_sim create(스폰), ros_gz_bridge 모두 v6과 통신
  - 헤드리스(gui:=false): Xvfb 가상 디스플레이(:99) 사용
    → Fortress는 --headless-rendering 미지원, Xvfb로 대체

기동 순서 (타이머):
  t=0s  Xvfb 기동 (헤드리스 시) + gz sim 기동 + RSP 기동
  t=6s  로봇 스폰 (gz sim 초기화 대기)
  t=9s  ros_gz_bridge 시작 (스폰 완료 후)

사용법:
  ros2 launch my_agv_bringup sim_bringup.launch.py            # GUI
  ros2 launch my_agv_bringup sim_bringup.launch.py gui:=false # 헤드리스
"""

from launch import LaunchDescription
from launch.actions import (
    DeclareLaunchArgument, IncludeLaunchDescription,
    ExecuteProcess, SetEnvironmentVariable, TimerAction
)
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import (
    Command, FindExecutable, LaunchConfiguration,
    PathJoinSubstitution
)
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare
from launch_ros.parameter_descriptions import ParameterValue
from launch.conditions import IfCondition, UnlessCondition


def generate_launch_description():

    # ── 런치 인수 ─────────────────────────────────────────────────
    gui          = LaunchConfiguration('gui',          default='true')
    world_file   = LaunchConfiguration('world',        default='agv_test.world')
    use_sim_time = LaunchConfiguration('use_sim_time', default='true')

    world_path = PathJoinSubstitution([
        FindPackageShare('my_agv_bringup'), 'worlds', world_file
    ])

    # ── URDF 로드 (ParameterValue 필수 — YAML 파싱 오류 방지) ────
    robot_description = ParameterValue(
        Command([
            FindExecutable(name='xacro'), ' ',
            PathJoinSubstitution([
                FindPackageShare('my_agv_description'),
                'urdf', 'my_agv_gazebo.urdf.xacro'
            ])
        ]),
        value_type=str
    )

    # ── 1a. 헤드리스: Xvfb 가상 디스플레이 기동 ─────────────────
    # Fortress(v6)는 --headless-rendering 미지원 → Xvfb로 대체
    # DISPLAY=:99 에 렌더링 → 실제 화면 출력 없음
    # 이미 :99가 실행 중이면 Xvfb는 실패하지만 기존 디스플레이를 재사용
    start_xvfb = ExecuteProcess(
        cmd=['bash', '-c',
             'rm -f /tmp/.X99-lock /tmp/.X11-unix/X99 2>/dev/null; '
             'Xvfb :99 -screen 0 1280x1024x24'],
        output='log',
        condition=UnlessCondition(gui),
    )

    set_display_headless = SetEnvironmentVariable(
        name='DISPLAY',
        value=':99',
        condition=UnlessCondition(gui),
    )

    # ── 1b. 헤드리스: Ignition Fortress 서버 ────────────────────
    gazebo_headless = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            PathJoinSubstitution([
                FindPackageShare('ros_gz_sim'),
                'launch', 'gz_sim.launch.py'
            ])
        ),
        launch_arguments={
            'gz_args':    [world_path, ' -r -s'],
            'gz_version': '6',
            'on_exit_shutdown': 'true',
        }.items(),
        condition=UnlessCondition(gui),
    )

    # ── 1c. GUI 모드: Fortress 서버+클라이언트 ──────────────────
    gazebo_gui = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            PathJoinSubstitution([
                FindPackageShare('ros_gz_sim'),
                'launch', 'gz_sim.launch.py'
            ])
        ),
        launch_arguments={
            'gz_args':    [world_path, ' -r'],
            'gz_version': '6',
            'on_exit_shutdown': 'true',
        }.items(),
        condition=IfCondition(gui),
    )

    # ── 2. robot_state_publisher ──────────────────────────────────
    rsp_node = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        name='robot_state_publisher',
        output='screen',
        parameters=[{
            'robot_description': robot_description,
            'use_sim_time':      use_sim_time,
        }],
    )

    # ── 3. 로봇 스폰 ─────────────────────────────────────────────
    # Xvfb + gz sim 초기화 완료까지 6초 대기
    spawn_robot = TimerAction(
        period=6.0,
        actions=[
            Node(
                package='ros_gz_sim',
                executable='create',
                name='spawn_robot',
                output='screen',
                arguments=[
                    '-name',  'my_agv',
                    '-topic', 'robot_description',
                    '-x', '0.0',
                    '-y', '0.0',
                    '-z', '0.05',
                    '-Y', '0.0',
                ],
            )
        ]
    )

    # ── 4. ros_gz_bridge (Ignition Transport ↔ ROS2 DDS) ─────────
    bridge_config = PathJoinSubstitution([
        FindPackageShare('my_agv_bringup'),
        'config', 'ros_gz_bridge.yaml'
    ])

    ros_gz_bridge = TimerAction(
        period=9.0,  # 스폰(6초) + 플러그인 초기화 여유 3초
        actions=[
            Node(
                package='ros_gz_bridge',
                executable='parameter_bridge',
                name='ros_gz_bridge',
                output='screen',
                parameters=[{
                    'config_file':  bridge_config,
                    'use_sim_time': use_sim_time,
                    # /tf 는 VOLATILE 유지 — TRANSIENT_LOCAL 설정 시
                    # Cartographer 늦은 구독 시점에 과거 TF 메시지 폭주 →
                    # TF_OLD_DATA 홍수 → SIGABRT 크래시 발생
                }],
            )
        ]
    )

    return LaunchDescription([
        DeclareLaunchArgument(
            'gui',
            default_value='true',
            description='Gazebo GUI 표시 여부 (false=헤드리스+Xvfb)'
        ),
        DeclareLaunchArgument(
            'world',
            default_value='agv_test.world',
            description='worlds/ 내 월드 파일 이름'
        ),
        DeclareLaunchArgument(
            'use_sim_time',
            default_value='true',
            description='시뮬레이션 시각 사용 여부'
        ),

        # 헤드리스: Xvfb 먼저, DISPLAY 설정
        start_xvfb,
        set_display_headless,

        # Gazebo (gui/headless 분기)
        gazebo_gui,
        gazebo_headless,

        rsp_node,
        spawn_robot,
        ros_gz_bridge,
    ])
