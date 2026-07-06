#!/usr/bin/env python3
"""
Republishes /lidar/points with a 'time' field added per point.
LIO-SAM requires a float32 'time' field for motion deskewing.
Also filters NaN points and sets is_dense=True as required by LIO-SAM.
"""
import struct
import math
import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy, HistoryPolicy
from sensor_msgs.msg import PointCloud2, PointField


class PointCloudTimeAdder(Node):
    def __init__(self):
        super().__init__('pointcloud_time_adder')

        self.declare_parameter('scan_period', 0.1)
        self.declare_parameter('input_topic', '/lidar/points')
        self.declare_parameter('output_topic', '/lidar/points_timed')

        self.scan_period = self.get_parameter('scan_period').value
        input_topic  = self.get_parameter('input_topic').value
        output_topic = self.get_parameter('output_topic').value

        qos = QoSProfile(
            reliability=ReliabilityPolicy.BEST_EFFORT,
            history=HistoryPolicy.KEEP_LAST,
            depth=5,
        )

        self.pub = self.create_publisher(PointCloud2, output_topic, qos)
        self.sub = self.create_subscription(PointCloud2, input_topic, self.callback, qos)
        self.get_logger().info(f'{input_topic} -> {output_topic} (adding time field)')

    def callback(self, msg: PointCloud2):
        field_map = {f.name: f for f in msg.fields}

        # Pass through if time already exists
        if 'time' in field_map:
            self.pub.publish(msg)
            return

        old_step = msg.point_step
        new_step = old_step + 4  # float32 time
        num_points = msg.width * msg.height
        scan_period = self.scan_period
        cols = msg.width  # azimuth columns for time offset

        x_off = field_map['x'].offset if 'x' in field_map else 0

        new_fields = list(msg.fields) + [
            PointField(name='time', offset=old_step,
                       datatype=PointField.FLOAT32, count=1)
        ]

        out_data = bytearray()
        valid_count = 0

        for i in range(num_points):
            src = i * old_step
            # NaN filter on x
            x = struct.unpack_from('f', msg.data, src + x_off)[0]
            if math.isnan(x):
                continue

            point = bytearray(new_step)
            point[:old_step] = msg.data[src:src + old_step]

            # Time offset: fraction of scan period based on azimuth column
            col = i % cols if cols > 0 else 0
            t = scan_period * col / cols if cols > 0 else 0.0
            struct.pack_into('f', point, old_step, t)

            out_data += point
            valid_count += 1

        out = PointCloud2()
        out.header = msg.header
        out.height = 1
        out.width = valid_count
        out.fields = new_fields
        out.is_bigendian = msg.is_bigendian
        out.point_step = new_step
        out.row_step = new_step * valid_count
        out.data = bytes(out_data)
        out.is_dense = True  # NaN filtered above

        self.pub.publish(out)


def main():
    rclpy.init()
    node = PointCloudTimeAdder()
    rclpy.spin(node)
    rclpy.shutdown()


if __name__ == '__main__':
    main()
