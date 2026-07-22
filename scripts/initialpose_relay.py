#!/usr/bin/env python3
"""
initialpose_relay.py

외부 PC RViz2의 /initialpose 메시지는 wall clock 타임스탬프를 가집니다.
AMCL이 use_sim_time=true로 실행 중일 때 이 타임스탬프로 TF 조회를
시도하지만 Gazebo sim time과 맞지 않아 실패합니다.

이 노드는 /initialpose_raw를 수신하여 header.stamp를 Time(0,0)으로
교체한 뒤 /initialpose로 발행합니다.
Time(0,0) 타임스탬프는 AMCL이 최신 TF를 사용하도록 해 문제를 해결합니다.
"""
import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, QoSDurabilityPolicy, QoSReliabilityPolicy
from geometry_msgs.msg import PoseWithCovarianceStamped
from builtin_interfaces.msg import Time


class InitialPoseRelay(Node):
    def __init__(self):
        super().__init__('initialpose_relay')

        self.declare_parameter('input_topic', '/initialpose_raw')
        self.declare_parameter('output_topic', '/initialpose')
        input_topic = str(self.get_parameter('input_topic').value)
        output_topic = str(self.get_parameter('output_topic').value)

        qos = QoSProfile(
            depth=10,
            reliability=QoSReliabilityPolicy.RELIABLE,
            durability=QoSDurabilityPolicy.VOLATILE,
        )

        self.pub = self.create_publisher(
            PoseWithCovarianceStamped, output_topic, qos)
        self.sub = self.create_subscription(
            PoseWithCovarianceStamped, input_topic,
            self.callback, qos)
        self.get_logger().info(
            f'initialpose_relay 시작: {input_topic} → {output_topic}, '
            'wall clock 타임스탬프를 Time(0,0)으로 변환')

    def callback(self, msg: PoseWithCovarianceStamped):
        original_stamp = f"{msg.header.stamp.sec}.{msg.header.stamp.nanosec:09d}"
        msg.header.stamp = Time(sec=0, nanosec=0)
        self.pub.publish(msg)
        self.get_logger().info(
            f'initialpose relay: stamp {original_stamp} → Time(0,0)  '
            f'위치=({msg.pose.pose.position.x:.3f}, {msg.pose.pose.position.y:.3f})'
        )


def main():
    rclpy.init()
    node = InitialPoseRelay()
    rclpy.spin(node)
    rclpy.shutdown()


if __name__ == '__main__':
    main()
