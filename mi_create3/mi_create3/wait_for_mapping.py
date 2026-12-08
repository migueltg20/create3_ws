"""Wait for usable RGB-D mapping data before starting navigation."""

import math
import time

from nav_msgs.msg import OccupancyGrid, Odometry
import rclpy
from rclpy.node import Node
from rclpy.qos import (
    DurabilityPolicy, QoSProfile, ReliabilityPolicy, qos_profile_sensor_data)
from rclpy.time import Time
from sensor_msgs.msg import Imu, PointCloud2
from tf2_ros import Buffer, TransformListener


class MappingReadiness(Node):
    """Observe the map, a recent nonempty cloud and the robot transform."""

    def __init__(self) -> None:
        super().__init__('wait_for_mapping')
        self.has_map = False
        self.last_cloud = 0.0
        self.last_ground = 0.0
        self.last_obstacles = 0.0
        self.last_imu = 0.0
        self.last_wheels = 0.0
        self.imu_frame = ''
        self.tf_buffer = Buffer(node=self)
        self.tf_listener = TransformListener(self.tf_buffer, self)
        map_qos = QoSProfile(
            depth=1, reliability=ReliabilityPolicy.RELIABLE,
            durability=DurabilityPolicy.TRANSIENT_LOCAL)
        self.map_subscription = self.create_subscription(
            OccupancyGrid, '/map', self.on_map, map_qos)
        self.cloud_subscription = self.create_subscription(
            PointCloud2, '/camera/depth/points_nav', self.on_cloud,
            qos_profile_sensor_data)
        self.ground_subscription = self.create_subscription(
            PointCloud2, '/camera/depth/ground', self.on_ground,
            qos_profile_sensor_data)
        self.obstacle_subscription = self.create_subscription(
            PointCloud2, '/camera/depth/obstacles', self.on_obstacles,
            qos_profile_sensor_data)
        self.imu_subscription = self.create_subscription(
            Imu, '/imu/with_covariance', self.on_imu, qos_profile_sensor_data)
        self.wheel_subscription = self.create_subscription(
            Odometry, '/odom', self.on_wheels, qos_profile_sensor_data)

    def on_map(self, message: OccupancyGrid) -> None:
        self.has_map = (
            message.header.frame_id == 'map' and
            message.info.width > 0 and message.info.height > 0 and
            any(cell == 0 for cell in message.data))

    def on_cloud(self, message: PointCloud2) -> None:
        self.last_cloud = time.monotonic() if message.width * message.height else 0.0

    def on_ground(self, message: PointCloud2) -> None:
        self.last_ground = time.monotonic()

    def on_obstacles(self, message: PointCloud2) -> None:
        self.last_obstacles = time.monotonic()

    def on_imu(self, message: Imu) -> None:
        orientation = message.orientation
        quaternion = (orientation.x, orientation.y, orientation.z, orientation.w)
        valid = (
            bool(message.header.frame_id) and
            message.orientation_covariance[0] >= 0.0 and
            message.angular_velocity_covariance[0] >= 0.0 and
            all(math.isfinite(value) for value in quaternion) and
            math.isfinite(message.angular_velocity.z) and
            abs(sum(value * value for value in quaternion) - 1.0) < 0.05)
        self.last_imu = time.monotonic() if valid else 0.0
        self.imu_frame = message.header.frame_id if valid else ''

    def on_wheels(self, message: Odometry) -> None:
        valid = (
            message.header.frame_id == 'odom' and
            message.child_frame_id == 'base_link' and
            math.isfinite(message.twist.twist.linear.x) and
            math.isfinite(message.twist.twist.angular.z))
        self.last_wheels = time.monotonic() if valid else 0.0

    def missing(self) -> list[str]:
        missing = []
        if not self.has_map:
            missing.append('mapa con espacio libre')
        if not self.last_cloud or time.monotonic() - self.last_cloud > 2.0:
            missing.append('nube de profundidad reciente y no vacía')
        if (not self.last_ground or not self.last_obstacles or
                time.monotonic() - min(self.last_ground, self.last_obstacles) > 2.0):
            missing.append('segmentación de suelo y obstáculos')
        if (not self.last_imu or time.monotonic() - self.last_imu > 2.0 or
                not self.tf_buffer.can_transform('base_link', self.imu_frame, Time())):
            missing.append('IMU válida y reciente con TF a base_link')
        if not self.last_wheels or time.monotonic() - self.last_wheels > 2.0:
            missing.append('odometría de ruedas reciente')
        if not self.tf_buffer.can_transform('map', 'base_link', Time()):
            missing.append('TF map -> base_link')
        return missing


def main(args=None) -> int:
    rclpy.init(args=args)
    node = MappingReadiness()
    next_warning = 0.0
    try:
        while rclpy.ok():
            rclpy.spin_once(node, timeout_sec=0.2)
            missing = node.missing()
            if not missing:
                node.get_logger().info('Mapa, profundidad y TF disponibles; iniciando Nav2.')
                return 0
            if time.monotonic() >= next_warning:
                node.get_logger().warn('Esperando: ' + ', '.join(missing))
                next_warning = time.monotonic() + 10.0
        return 1
    except KeyboardInterrupt:
        return 1
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()
