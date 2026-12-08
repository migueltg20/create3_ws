from mi_create3.imu_covariance import set_unknown_covariances
from sensor_msgs.msg import Imu


def test_unknown_covariances_get_configured_variances():
    message = Imu()

    assert set_unknown_covariances(message, 0.0004, 0.0009) == (True, True)
    assert list(message.angular_velocity_covariance) == [
        0.0004, 0.0, 0.0, 0.0, 0.0004, 0.0, 0.0, 0.0, 0.0004]
    assert list(message.orientation_covariance) == [
        0.0009, 0.0, 0.0, 0.0, 0.0009, 0.0, 0.0, 0.0, 0.0009]


def test_existing_or_unavailable_measurements_are_preserved():
    message = Imu()
    for covariance in (
        [0.01, 0.0, 0.0, 0.0, 0.02, 0.0, 0.0, 0.0, 0.03],
        [-1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
    ):
        message.angular_velocity_covariance = covariance
        message.orientation_covariance = covariance
        assert set_unknown_covariances(message, 0.0004, 0.0009) == (False, False)
        assert list(message.angular_velocity_covariance) == covariance
        assert list(message.orientation_covariance) == covariance
