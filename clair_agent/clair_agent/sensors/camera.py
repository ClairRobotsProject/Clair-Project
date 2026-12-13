# Copyright 2026 Technion Research and Development Foundation Ltd.
# SPDX-License-Identifier: Apache-2.0

"""RGB camera Sensor: images from a sensor_msgs/Image topic."""

from typing import Optional

import numpy as np
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Image

from clair_agent.observations import RGBObservation

from .topic_sensor import TopicSensor, stamp_seconds


class RGBCamera(TopicSensor):
    """RGB camera, e.g. the one on a TurtleBot3 Waffle Pi (640 x 480)."""

    def __init__(self, node: Node, topic: str = 'camera/image_raw',
                 name: str = 'rgb_camera'):
        super().__init__(node, name, Image, topic, qos_profile_sensor_data)
        self._node = node

    def _convert(self, msg: Image) -> Optional[RGBObservation]:
        if msg.encoding not in ('rgb8', 'bgr8'):
            self._node.get_logger().warn(
                f'{self.name}: unsupported encoding {msg.encoding!r}',
                throttle_duration_sec=5.0)
            return None
        rows = np.frombuffer(msg.data, dtype=np.uint8).reshape(msg.height, msg.step)
        image = rows[:, :msg.width * 3].reshape(msg.height, msg.width, 3)
        if msg.encoding == 'bgr8':
            image = image[:, :, ::-1]
        return RGBObservation(stamp=stamp_seconds(msg.header.stamp), image=image,
                              width=msg.width, height=msg.height)
