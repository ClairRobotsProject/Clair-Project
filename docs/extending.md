# Adding a Policy, Skill, Sensor or robot

All code lives in `clair_agent/clair_agent/`. Three rules cover where everything goes:

1. **`core/` has one abstract base class per concept.** You subclass them; you never edit
   them to add something.
2. **Every other folder holds the concrete ones of one kind**: Policies in `policies/`,
   Skills in `skills/`, and so on. Each folder's `__init__.py` says what belongs there.
3. **`main.py` is where things get names.** It lists every robot and every Policy, and
   builds the Agent from the two names you launch with.

| I want to... | Write | In | Then |
| --- | --- | --- | --- |
| Run my algorithm | a `Policy` subclass | `policies/<name>.py` | add it to `POLICIES` in `main.py` |
| Ask the robot for something new | an `Action` dataclass | `actions/<kind>.py` | write a Skill that executes it |
| Carry out an Action | a `Skill` subclass | `skills/<kind>.py` | give it to a robot in `robots/<robot>.py` |
| Read a new sensor | a `Sensor` subclass and its `Observation` | `sensors/<name>.py`, `observations/<name>.py` | give it to a robot in `robots/<robot>.py` |
| Command new hardware | a `Driver` subclass | `drivers/<robot>.py` | use it in `robots/<robot>.py` |
| Support a new robot | a `build(node, clock)` function | `robots/<robot>.py` | add it to `ROBOTS` in `main.py` |

`core/`, `actions/`, `observations/`, `policies/` and `skills/` must not import ROS.
`scripts/check_architecture.py` checks this on every commit and in CI.

## A Policy (your algorithm)

A Policy receives the latest reading of every Sensor and returns the next Action, or
`None` when it is finished. The Agent calls it again after each Action completes.

```python
# clair_agent/clair_agent/policies/drive_one_metre.py
import math
from typing import Optional

from clair_agent.actions import DriveAction, StopAction
from clair_agent.core import Action, CompositeObservation, Policy


class DriveOneMetrePolicy(Policy):
    """Drive straight until odometry says the robot is 1 m from where it started."""

    def get_action(self, observation: CompositeObservation) -> Optional[Action]:
        odom = observation.get('odom')        # an OdometryObservation, or None
        if odom is None:
            return StopAction(duration=0.1)   # no odometry yet: wait
        if math.hypot(odom.x, odom.y) >= 1.0:
            return None                       # done: the run ends as succeeded
        return DriveAction(linear=0.15, duration=0.1)
```

Give it a name in `main.py`:

```python
from clair_agent.policies.drive_one_metre import DriveOneMetrePolicy

POLICIES = {
    'dance': dance,
    'drive_one_metre': lambda node: DriveOneMetrePolicy(),
}
```

Run it with `scripts/run_mvp.sh policy:=drive_one_metre`.

- What you can read: `observation.get('<sensor name>')`. The TurtleBot3 has `'odom'`
  (an `OdometryObservation`: `x`, `y`, `yaw`, `linear`, `angular`) and, with
  `use_camera:=true`, `'rgb_camera'` (an `RGBObservation` holding a height × width × 3 image).
- What you can return: an Action from `actions/`. Speeds are capped at the robot's limits
  by its Driver.
- If your Policy needs settings, write a small function like `dance()` in `main.py` that
  reads them with `node.declare_parameter(...)`, and list that function instead.
- Do not import ROS, and do not write the words `cmd_vel`, `Twist` or `publish` in a
  Policy file; the architecture check rejects them.

## An Action and the Skill that carries it out

An Action is plain data. A Skill says which Actions it accepts (`can_execute`) and carries
them out through its Drivers (`execute`). The Agent gives each Action to the first Skill
that accepts it.

```python
# clair_agent/clair_agent/actions/gripper.py
from dataclasses import dataclass

from clair_agent.core import Action


@dataclass(frozen=True)
class GripAction(Action):
    close: bool = True
```

```python
# clair_agent/clair_agent/skills/gripper.py
import threading

from clair_agent.actions.gripper import GripAction
from clair_agent.core import Action, ExecutionResult, ExecutionStatus, Skill
from clair_agent.drivers import GripperDriver


class GripperSkill(Skill):

    def __init__(self, driver: GripperDriver, name: str = 'gripper'):
        super().__init__(name, [driver])
        self.driver = driver

    def can_execute(self, action: Action) -> bool:
        return isinstance(action, GripAction)

    def execute(self, action: Action, cancel: threading.Event) -> ExecutionResult:
        try:
            self.driver.set_closed(action.close)
        except Exception as exc:
            return ExecutionResult(ExecutionStatus.FAILED, f'driver error: {exc}')
        return ExecutionResult(ExecutionStatus.SUCCEEDED)
```

- `execute` blocks until the Action is done. In a long Action, check `cancel.is_set()`
  regularly and return `ExecutionStatus.CANCELLED` when it is; see
  `skills/base_motion.py`.
- A Skill talks to hardware only through its Drivers, so it needs no ROS.

## A Driver

A Driver is the only code that commands hardware. A **family** in `drivers/` says which
commands a kind of hardware accepts, without ROS. A concrete Driver implements the family
for one robot, usually over ROS.

```python
# clair_agent/clair_agent/drivers/gripper.py  (the family: no ROS)
from abc import abstractmethod

from clair_agent.core import Driver


class GripperDriver(Driver):

    @abstractmethod
    def set_closed(self, closed: bool) -> None:
        """Close (True) or open (False) the gripper."""

    def stop(self) -> None:
        pass  # a gripper holds its position
```

Export a new family from `drivers/__init__.py` and add its file to `PURE_FILES` in
`scripts/check_architecture.py`, so Skills can import it without ROS. Put the concrete,
ROS-backed Driver in its own file, such as `drivers/ur_gripper.py`; `drivers/turtlebot3.py`
is an example. Implement `is_ready()` too if the robot side can be missing (for example,
nothing subscribed to your command topic yet).

## A Sensor and its Observation

The Observation is plain data in `observations/`. For a ROS topic, the Sensor subclasses
`TopicSensor`, which subscribes and keeps the newest message, and implements only
`_convert(msg)`.

```python
# clair_agent/clair_agent/observations/battery.py
from dataclasses import dataclass

from clair_agent.core import Observation


@dataclass(frozen=True)
class BatteryObservation(Observation):
    percentage: float = 0.0
```

```python
# clair_agent/clair_agent/sensors/battery.py
from rclpy.node import Node
from sensor_msgs.msg import BatteryState

from clair_agent.observations.battery import BatteryObservation

from .topic_sensor import TopicSensor, stamp_seconds


class BatterySensor(TopicSensor):

    def __init__(self, node: Node, topic: str = 'battery_state', name: str = 'battery'):
        super().__init__(node, name, BatteryState, topic, 10)

    def _convert(self, msg: BatteryState) -> BatteryObservation:
        return BatteryObservation(stamp=stamp_seconds(msg.header.stamp),
                                  percentage=msg.percentage)
```

Add it to a robot's `build()` (next section). Policies then read it with
`observation.get('battery')`. The Agent waits until **every** Sensor has data before it
starts, so only attach Sensors whose topic the robot or simulation really publishes.

## A robot

A robot file picks the Driver(s), Skills and Sensors, and reads the robot's own ROS
parameters. Only the chosen robot's `build()` runs, so two robot files can use the same
parameter names.

```python
# clair_agent/clair_agent/robots/my_robot.py
from rclpy.node import Node

from clair_agent.core import Clock, Robot
from clair_agent.drivers.my_robot import MyRobotDriver
from clair_agent.sensors import OdometrySensor
from clair_agent.skills import BaseMotionSkill


def build(node: Node, clock: Clock) -> Robot:
    topic = node.declare_parameter('cmd_vel_topic', 'cmd_vel').value
    driver = MyRobotDriver(node, topic)
    return Robot(name='My robot',
                 skills=[BaseMotionSkill(driver, clock)],
                 sensors=[OdometrySensor(node, 'odom')])
```

Give it a name in `main.py`:

```python
from clair_agent.robots import my_robot, turtlebot3

ROBOTS = {
    'turtlebot3': turtlebot3.build,
    'my_robot': my_robot.build,
}
```

With the robot or its simulation already running, start the Agent with
`ros2 launch clair_agent agent.launch.py robot:=my_robot policy:=dance`. The launch files
run on simulation time; on real hardware, use
`ros2 run clair_agent agent --ros-args -p robot:=my_robot -p policy:=dance` instead.

A wheeled base that accepts ROS velocity commands can reuse `BaseMotionSkill`, every
existing base-motion Action and every Policy written for the TurtleBot3. A different kind
of robot, such as an arm, needs its own Actions and Skills, and Policies written for it.

## Before you commit

```bash
cd clair_agent && python3 -m pytest test      # no ROS needed
cd .. && pre-commit run --all-files           # lint and the architecture check
```

Test a new Policy or Skill without ROS by running it on a fake robot: `FakeDriver` and
`FakeClock` in `clair_agent/test/test_architecture.py` show how.
