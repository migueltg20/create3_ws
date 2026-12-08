import time
from unittest.mock import Mock

from mi_create3.wait_for_mapping import MappingReadiness
from nav_msgs.msg import OccupancyGrid, Odometry
from sensor_msgs.msg import Imu, PointCloud2


def test_navigation_waits_for_free_map_recent_cloud_and_transform():
    node = MappingReadiness.__new__(MappingReadiness)
    node.has_map = False
    node.last_cloud = 0.0
    node.last_ground = 0.0
    node.last_obstacles = 0.0
    node.last_imu = 0.0
    node.last_wheels = 0.0
    node.imu_frame = ''
    node.tf_buffer = Mock()
    node.tf_buffer.can_transform.return_value = False

    grid = OccupancyGrid()
    grid.header.frame_id = 'map'
    grid.info.width = 1
    grid.info.height = 1
    grid.data = [-1]
    node.on_map(grid)
    node.on_cloud(PointCloud2())
    assert len(node.missing()) == 6

    grid.data = [0]
    node.on_map(grid)
    cloud = PointCloud2()
    cloud.width = 1
    cloud.height = 1
    node.on_cloud(cloud)
    node.on_ground(PointCloud2())
    node.on_obstacles(PointCloud2())
    imu = Imu()
    imu.header.frame_id = 'imu_link'
    imu.orientation.w = 1.0
    node.on_imu(imu)
    odom = Odometry()
    odom.header.frame_id = 'odom'
    odom.child_frame_id = 'base_link'
    node.on_wheels(odom)
    node.tf_buffer.can_transform.return_value = True
    assert node.missing() == []

    node.last_cloud = time.monotonic() - 3.0
    assert 'nube de profundidad reciente y no vacía' in node.missing()
    node.on_cloud(PointCloud2())
    assert node.last_cloud == 0.0
    node.last_ground = time.monotonic() - 3.0
    assert 'segmentación de suelo y obstáculos' in node.missing()
    imu.orientation_covariance[0] = -1.0
    node.on_imu(imu)
    assert 'IMU válida y reciente con TF a base_link' in node.missing()
