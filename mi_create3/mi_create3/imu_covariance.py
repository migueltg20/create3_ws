"""Supply explicit fallbacks when the IMU omits covariance."""

import math

from rcl_interfaces.msg import ParameterDescriptor
import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Imu


def set_unknown_covariances(
        message: Imu, angular_variance: float, orientation_variance: float
) -> tuple[bool, bool]:
    """Set fallbacks only for all-zero, unknown covariances."""
    changed = []
    for covariance, variance in (
            (message.angular_velocity_covariance, angular_variance),
            (message.orientation_covariance, orientation_variance)):
        unknown = not any(covariance)
        if unknown:
            for index in (0, 4, 8):
                covariance[index] = variance
        changed.append(unknown)
    return changed[0], changed[1]


class ImuCovariance(Node):
    """Preserve measured IMU covariances and fill unknown covariances."""

    def __init__(self) -> None:
        super().__init__('imu_covariance')
        self.angular_variance = self.read_variance('angular_velocity_variance')
        self.orientation_variance = self.read_variance('orientation_variance')

        self.warned = False
        self.publisher = self.create_publisher(Imu, '/imu/with_covariance', 10)
        self.subscription = self.create_subscription(
            Imu, '/imu', self.on_imu, qos_profile_sensor_data)

    def on_imu(self, message: Imu) -> None:
        angular, orientation = set_unknown_covariances(
            message, self.angular_variance, self.orientation_variance)
        if (angular or orientation) and not self.warned:
            self.get_logger().warn(
                'IMU covariance is unknown; using configured fallback variance '
                f'(angular={self.angular_variance} rad^2/s^2, '
                f'orientation={self.orientation_variance} rad^2). '
                'Calibrate for real hardware.')
            self.warned = True
        self.publisher.publish(message)

    def read_variance(self, name: str) -> float:
        self.declare_parameter(name, 0.0004, ParameterDescriptor(read_only=True))
        value = self.get_parameter(name).get_parameter_value().double_value
        if not math.isfinite(value) or value <= 0.0:
            raise ValueError(f'{name} must be finite and positive')
        return value


def main(args=None) -> None:
    rclpy.init(args=args)
    node = ImuCovariance()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()
