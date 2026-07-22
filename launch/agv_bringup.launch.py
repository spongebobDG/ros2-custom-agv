"""
AGV 하드웨어 통합 런치 파일

기동 노드:
  1. robot_state_publisher      — URDF 로드 + /tf_static 퍼블리시
  2. agv_base_node              — ESP32 통신 → /odom_enc + /imu/data + /battery/voltage
  3. rf2o_laser_odometry        — LiDAR 스캔 매칭 오도메트리 → /odom_lidar
  4. ekf_filter_node            — 엔코더 + IMU + LiDAR 오도메트리 융합 → /odom + TF
  5. ydlidar_ros2_driver_node   — YDLidar TG-15 /scan_raw 퍼블리시
  6. scan_filter                — /scan_raw → /scan (0.0 → inf 변환)

사용법:
  ros2 launch my_agv_bringup agv_bringup.launch.py
  ros2 launch my_agv_bringup agv_bringup.launch.py \\
    serial_port:=/dev/ttyUSB0 serial_port_lidar:=/dev/ttyUSB1
"""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.conditions import IfCondition
from launch.substitutions import Command, FindExecutable, LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():

    # ── 런치 인수 ─────────────────────────────────────────────────
    serial_port       = LaunchConfiguration('serial_port',       default='/dev/ttyAGV_IMU')
    serial_port_lidar = LaunchConfiguration('serial_port_lidar', default='/dev/ttyAGV_LIDAR')
    use_lidar         = LaunchConfiguration('use_lidar',         default='true')

    # ── URDF 로드 ─────────────────────────────────────────────────
    robot_description = ParameterValue(
        Command([
            FindExecutable(name='xacro'), ' ',
            PathJoinSubstitution([
                FindPackageShare('my_agv_description'), 'urdf', 'my_agv.urdf.xacro'
            ])
        ]),
        value_type=str
    )

    params_file = PathJoinSubstitution([
        FindPackageShare('my_agv_bringup'), 'config', 'agv_params.yaml'
    ])

    lidar_params_file = PathJoinSubstitution([
        FindPackageShare('my_agv_bringup'), 'config', 'ydlidar_tg15.yaml'
    ])

    ekf_params_file = PathJoinSubstitution([
        FindPackageShare('my_agv_bringup'), 'config', 'ekf.yaml'
    ])

    # ── 1. robot_state_publisher ─────────────────────────────────
    rsp_node = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        name='robot_state_publisher',
        output='screen',
        parameters=[{
            'robot_description': robot_description,
            'use_sim_time': False,
        }],
    )

    # ── 2. AGV base (ESP32 통신 + 엔코더 오도메트리) ──────────────
    # /odom_enc 퍼블리시, TF는 EKF가 담당하므로 publish_tf=false
    base_node = Node(
        package='my_agv_base',
        executable='agv_base_node',
        name='agv_base_node',
        output='screen',
        parameters=[
            params_file,
            {
                'serial_port': serial_port,
                'odom_topic':  'odom_enc',   # EKF 입력용 원시 오도메트리
                'publish_tf':  False,         # TF는 EKF가 퍼블리시
            },
        ],
    )

    # ── 3. rf2o LiDAR 오도메트리 ─────────────────────────────────
    # /scan → LiDAR 스캔 매칭 → /odom_lidar (휠 슬립과 무관한 독립 오도메트리)
    rf2o_node = Node(
        package='rf2o_laser_odometry',
        executable='rf2o_laser_odometry_node',
        name='rf2o_laser_odometry',
        output='screen',
        parameters=[{
            'laser_scan_topic':   '/scan',
            'odom_topic':         '/odom_lidar',
            'publish_tf':         False,      # TF는 EKF가 담당
            'base_frame_id':      'base_footprint',
            'odom_frame_id':      'odom',
            'init_pose_from_topic': '',
            'freq':               10.0,       # LiDAR 주파수와 일치
        }],
        condition=IfCondition(use_lidar),
    )

    # ── 4. EKF (엔코더 + IMU + LiDAR 오도메트리 3중 융합) ────────
    # /odom_enc + /imu/data + /odom_lidar → /odom + odom→base_footprint TF
    ekf_node = Node(
        package='robot_localization',
        executable='ekf_node',
        name='ekf_filter_node',
        output='screen',
        parameters=[ekf_params_file],
        remappings=[('odometry/filtered', 'odom')],
    )

    # ── 5. YDLidar TG-15 → /scan_raw 퍼블리시 ───────────────────
    lidar_node = Node(
        package='ydlidar_ros2_driver',
        executable='ydlidar_ros2_driver_node',
        name='ydlidar_ros2_driver_node',
        output='screen',
        parameters=[
            lidar_params_file,
            {'port': serial_port_lidar},
        ],
        remappings=[('scan', 'scan_raw')],
        condition=IfCondition(use_lidar),
    )

    # ── 6. LaserScan 필터 (0.0 → inf 변환) ──────────────────────
    scan_filter_node = Node(
        package='my_agv_bringup',
        executable='scan_filter.py',
        name='scan_filter',
        output='screen',
        parameters=[{
            'min_range': 0.10,
            'max_range': 12.0,
        }],
        condition=IfCondition(use_lidar),
    )

    return LaunchDescription([
        DeclareLaunchArgument('serial_port',
                              default_value='/dev/ttyAGV_IMU',
                              description='ESP32 시리얼 포트'),
        DeclareLaunchArgument('serial_port_lidar',
                              default_value='/dev/ttyAGV_LIDAR',
                              description='YDLidar TG-15 시리얼 포트'),
        DeclareLaunchArgument('use_lidar',
                              default_value='true',
                              description='YDLidar TG-15 노드 기동 여부'),

        rsp_node,
        base_node,
        rf2o_node,
        ekf_node,
        lidar_node,
        scan_filter_node,
    ])
