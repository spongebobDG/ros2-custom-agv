#!/usr/bin/env python3
"""
LaserScan 필터 노드
YDLidar 가 측정 불가 각도에 반환하는 0.0 값을 inf 로 교체합니다.
slam_toolbox / Nav2 모두 inf 를 "측정 없음"으로 올바르게 처리합니다.

/scan_raw  →  [filter]  →  /scan

구현: 스캔 배열을 NumPy 벡터 연산으로 한 번에 정규화합니다.
성능 수치는 대상 하드웨어에서 별도로 측정해 docs/VALIDATION.md에 기록합니다.
"""
import numpy as np
import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy, DurabilityPolicy
from sensor_msgs.msg import LaserScan


class ScanFilter(Node):
    def __init__(self):
        super().__init__('scan_filter')

        self.declare_parameter('min_range', 0.10)
        self.declare_parameter('max_range', 12.0)
        self._min = float(self.get_parameter('min_range').value)
        self._max = float(self.get_parameter('max_range').value)
        self._inf = float('inf')

        best_effort_qos = QoSProfile(
            depth=10,
            reliability=ReliabilityPolicy.BEST_EFFORT,
            durability=DurabilityPolicy.VOLATILE,
        )

        self._sub = self.create_subscription(
            LaserScan, '/scan_raw', self._cb, best_effort_qos)
        self._pub = self.create_publisher(
            LaserScan, '/scan', 10)

        self.get_logger().info(
            f'ScanFilter 시작: min={self._min}m max={self._max}m  '
            f'/scan_raw → /scan')

    def _cb(self, msg: LaserScan) -> None:
        # numpy 벡터연산: 범위 밖 값을 inf로 교체
        r = np.array(msg.ranges, dtype=np.float32)
        invalid = (r < self._min) | (r > self._max) | np.isnan(r) | np.isinf(r)
        r[invalid] = self._inf

        msg.ranges    = r.tolist()
        msg.range_min = self._min
        msg.range_max = self._max
        self._pub.publish(msg)


def main(args=None):
    rclpy.init(args=args)
    node = ScanFilter()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
