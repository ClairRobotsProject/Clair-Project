# Copyright 2026 Technion Research and Development Foundation Ltd.
# SPDX-License-Identifier: Apache-2.0

"""The ROS node that runs an Agent: build it, wait for the robot, run, reset, stop.

Shared by every robot and Planner. ``main.py`` decides what gets built; this file only
runs it. The robot is always stopped before the node exits, including on Ctrl-C.
"""

import signal
import threading
import time
from typing import Callable, Tuple

import rclpy
from rclpy.executors import ExternalShutdownException, SingleThreadedExecutor
from rclpy.node import Node
from rclpy.signals import SignalHandlerOptions
from std_srvs.srv import Empty

from clair_agent.core import Agent, ExecutionStatus, State
from clair_agent.observations import OdometryObservation

BuildAgent = Callable[[Node], Tuple[Agent, State]]


class AgentNode(Node):

    def __init__(self, build_agent: BuildAgent):
        super().__init__('agent')
        self.runs = self.declare_parameter('runs', 1).value
        # How often the Agent takes a step (and re-sends commands).
        self.step_period = 1.0 / self.declare_parameter('control_rate_hz', 20.0).value
        self.startup_timeout = self.declare_parameter('startup_timeout', 60.0).value
        # Service called between runs to put the robot back at its start pose.
        # '' disables it. Type is 'empty' (Gazebo Classic /reset_world) or
        # 'set_entity_pose' (ros_gz bridge of /world/<name>/set_pose, which moves
        # `reset_entity` to the origin; Fortress ignores a full world reset).
        self.reset_service = self.declare_parameter('reset_service', '').value
        self.reset_service_type = self.declare_parameter(
            'reset_service_type', 'empty').value
        self.reset_entity = self.declare_parameter(
            'reset_entity', 'turtlebot3_burger').value
        if self.reset_service_type not in ('empty', 'set_entity_pose'):
            raise ValueError(
                f'unknown reset_service_type {self.reset_service_type!r}')

        self.agent, self.goal = build_agent(self)
        self.robot = self.agent.robot

    def wait_until_ready(self, stop: threading.Event) -> bool:
        """Wait until every Driver is connected and every Sensor, the clock too, has data."""
        deadline = time.monotonic() + self.startup_timeout
        while not stop.is_set() and time.monotonic() < deadline:
            missing = self.robot.not_ready()
            if not missing:
                return True
            self.get_logger().info(
                'waiting for ' + ', '.join(missing), throttle_duration_sec=5.0)
            time.sleep(0.1)
        if not stop.is_set():
            self.get_logger().error(
                f'robot not ready after {self.startup_timeout:.0f} s; is the simulation running?')
        return False

    def reset_world(self) -> bool:
        if not self.reset_service:
            return True
        if self.reset_service_type == 'set_entity_pose':
            # Imported here so the Gazebo Classic path does not need ros_gz.
            from ros_gz_interfaces.srv import SetEntityPose
            client = self.create_client(SetEntityPose, self.reset_service)
            request = SetEntityPose.Request()
            request.entity.name = self.reset_entity
            request.pose.orientation.w = 1.0
        else:
            client = self.create_client(Empty, self.reset_service)
            request = Empty.Request()
        try:
            if not client.wait_for_service(timeout_sec=5.0):
                self.get_logger().warn(
                    f'reset service {self.reset_service} unavailable; continuing without reset')
                return False
            future = client.call_async(request)
            deadline = time.monotonic() + 10.0
            while not future.done() and time.monotonic() < deadline:
                time.sleep(0.02)
            if not future.done():
                self.get_logger().warn(f'reset service {self.reset_service} timed out')
                return False
            if getattr(future.result(), 'success', True) is False:
                self.get_logger().warn(f'reset service {self.reset_service} refused')
                return False
            time.sleep(0.5)  # let the robot settle at its start pose
            self.get_logger().info(f'world reset via {self.reset_service}')
            return True
        finally:
            self.destroy_client(client)

    def log_pose(self, prefix: str) -> None:
        for reading in self.agent.observe().observations.values():
            if isinstance(reading, OdometryObservation):
                self.get_logger().info(
                    f'{prefix} pose: x={reading.x:+.3f} m, y={reading.y:+.3f} m, '
                    f'yaw={reading.yaw:+.3f} rad')
                return

    def run_all(self) -> ExecutionStatus:
        """Run the Agent ``runs`` times, resetting the world in between."""
        status = ExecutionStatus.SUCCEEDED
        for run in range(1, self.runs + 1):
            if run > 1:
                self.reset_world()
            self.agent.reset()
            self.get_logger().info(f'=== run {run}/{self.runs} ===')
            self.log_pose('start')
            report = self.agent.run(
                self.goal, pace=lambda: time.sleep(self.step_period))
            self.log_pose('end')
            self.get_logger().info(
                f'run {run}: {report.status.value} - {report.message}')
            status = report.status
            if not report.ok:
                break
        return status


def run(build_agent: BuildAgent, args=None) -> int:
    """Start ROS, run the Agent that ``build_agent`` returns, and shut down cleanly."""
    # We handle signals ourselves so the robot is stopped before ROS shuts down.
    rclpy.init(args=args, signal_handler_options=SignalHandlerOptions.NO)
    node = AgentNode(build_agent)
    stop = threading.Event()

    def on_signal(signum, frame):
        node.get_logger().info('cancel requested; stopping the robot')
        stop.set()
        node.agent.cancel()

    signal.signal(signal.SIGINT, on_signal)
    signal.signal(signal.SIGTERM, on_signal)

    executor = SingleThreadedExecutor()
    executor.add_node(node)

    def spin():
        try:
            executor.spin()
        except ExternalShutdownException:
            pass

    spinner = threading.Thread(target=spin, daemon=True)
    spinner.start()

    status = ExecutionStatus.FAILED
    try:
        if node.wait_until_ready(stop):
            status = node.run_all()
        elif stop.is_set():
            status = ExecutionStatus.CANCELLED
    finally:
        # Repeat the stop so it lands even if one message is dropped.
        for _ in range(5):
            node.robot.stop()
            time.sleep(0.05)
        executor.shutdown()
        spinner.join(timeout=2.0)  # the spin thread must be gone before teardown
        node.destroy_node()
        rclpy.shutdown()
    return 0 if status is ExecutionStatus.SUCCEEDED else 1
