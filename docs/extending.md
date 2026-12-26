# Adding an algorithm, Skill, Sensor or robot

All code lives in `clair_agent/clair_agent/`. Three rules cover where everything goes:

1. **`core/` has one abstract base class per concept.** You subclass them; you never edit
   them to add something.
2. **Every other folder holds the concrete ones of one kind**: Policies in `policies/`,
   Skills in `skills/`, and so on. Each folder's `__init__.py` says what belongs there.
3. **`main.py` is where things get names.** It lists every robot and every algorithm, and
   builds the Agent from the two names you launch with.

| I want to... | Write | In | Then |
| --- | --- | --- | --- |
| Run my algorithm | a `State`, a `StateEstimator`, a `Policy`, and a `Planner` with its `PlannerFactory` | `states/`, `state_estimators/`, `policies/`, `planners/` | add the factory to `PLANNERS` in `main.py` |
| Ask the robot for something new | an `Action` dataclass | `actions/<kind>.py` | write a Skill that executes it |
| Carry out an Action | a `Skill` subclass | `skills/<kind>.py` | add it to a robot's map in `robots/<robot>.py` |
| Read a new sensor | a `Sensor` subclass and its `Observation` | `sensors/<name>.py`, `observations/<name>.py` | give it to a robot in `robots/<robot>.py` |
| Use another time source | a `ClockSensor` subclass | `sensors/<name>_clock.py` | give it to a robot instead of its current clock |
| Command new hardware | a `Driver` subclass | `drivers/<robot>.py` | use it in `robots/<robot>.py` |
| Support a new robot | a `RobotFactory` subclass | `robots/<robot>.py` | add it to `ROBOTS` in `main.py` |

`core/`, `states/`, `state_estimators/`, `planners/`, `policies/`, `actions/`,
`observations/` and `skills/` must not import ROS.
`scripts/check_architecture.py` checks this on every commit and in CI.

## Your algorithm: State, StateEstimator, Planner, Policy

An algorithm has four small parts. The Agent calls each of them; they never call each
other. At every step (20 times a second by default):

1. The **StateEstimator** turns the latest reading of every Sensor into a **State**.
2. If the State satisfies the **goal**, the run ends as succeeded. A goal is a State too.
3. The **Policy** gives the Action for that State. The same State always gives the same
   Action.
4. At the first step, and whenever the Policy returns `None` because it does not know the
   State, the Agent asks the **Planner** for a new Policy, from the current State to the
   goal. If the Planner has none either, the run fails.

This one drives until odometry says the robot is 1 m from where it started:

```python
# clair_agent/clair_agent/states/distance.py
from dataclasses import dataclass

from clair_agent.core import State


@dataclass(frozen=True)
class DistanceState(State):
    metres: float = 0.0

    def satisfies(self, goal: 'DistanceState') -> bool:
        return self.metres >= goal.metres     # further than the goal is fine too
```

```python
# clair_agent/clair_agent/state_estimators/distance.py
import math

from clair_agent.core import CompositeObservation, StateEstimator
from clair_agent.observations import OdometryObservation
from clair_agent.states.distance import DistanceState


class DistanceEstimator(StateEstimator):

    def estimate(self, observation: CompositeObservation) -> DistanceState:
        odom = observation.find(OdometryObservation)
        return DistanceState(metres=math.hypot(odom.x, odom.y))
```

```python
# clair_agent/clair_agent/policies/drive_forward.py
from clair_agent.actions import DriveAction
from clair_agent.core import Policy
from clair_agent.states.distance import DistanceState


class DriveForwardPolicy(Policy):

    def get_action(self, state: DistanceState) -> DriveAction:
        return DriveAction(linear=0.15)       # right in every State before the goal
```

```python
# clair_agent/clair_agent/planners/drive_forward.py
from clair_agent.core import Planner, PlannerFactory
from clair_agent.policies.drive_forward import DriveForwardPolicy
from clair_agent.state_estimators.distance import DistanceEstimator
from clair_agent.states.distance import DistanceState


class DriveForwardPlanner(Planner):

    def get_policy(self, state: DistanceState, goal: DistanceState) -> DriveForwardPolicy:
        return DriveForwardPolicy()


class DriveForwardFactory(PlannerFactory):
    """Creates the parts of this problem. They all use DistanceState."""

    def __init__(self, metres: float):
        self.metres = metres

    def create_state_estimator(self) -> DistanceEstimator:
        return DistanceEstimator()

    def create_planner(self) -> DriveForwardPlanner:
        return DriveForwardPlanner(self.create_state_estimator())

    def create_goal(self) -> DistanceState:
        return DistanceState(metres=self.metres)
```

Give the factory a name in `main.py`:

```python
from clair_agent.planners.drive_forward import DriveForwardFactory

PLANNERS = {
    'dance': dance,
    'drive_one_metre': lambda node: DriveForwardFactory(metres=1.0),
}
```

Run it with `scripts/run_mvp.sh planner:=drive_one_metre`.

- What an estimator can read: `observation.get('<sensor name>')`, or
  `observation.find(<type>)`, which finds a reading whatever the robot calls its Sensor.
  The TurtleBot3 has `'clock'`
  (a `ClockObservation`: `time` in seconds), `'odom'` (an `OdometryObservation`: `x`, `y`,
  `yaw`, `linear`, `angular`) and, with `use_camera:=true`, `'rgb_camera'` (an
  `RGBObservation` holding a height × width × 3 image).
- What a Policy can return: an Action that is in the robot's map; the Agent logs that list
  when it starts. Speeds are capped at the robot's limits by its Driver.
- To do something for a set time, let the estimator read the clock. The dance does this:
  `state_estimators/dance.py` counts the finished moves, with the durations from
  `config/dance.yaml`, and `policies/dance.py` maps that number to a move. Times are as
  precise as one step: raise `control_rate_hz` for finer timing.
- If your algorithm needs settings, write a function in `main.py` that reads them with
  `node.declare_parameter(...)` and returns the factory, as `dance()` does.
- Do not import ROS in these files, and do not write the words `cmd_vel`, `Twist` or
  `publish` in a Policy file; the architecture check rejects them.

### Using a PDDL solver

`Planner` asks the question a PDDL solver answers: the State is the initial state, the
goal is the goal, and the plan comes back as a Policy.

- **State:** the set of facts that are true. The goal is a State that names only the facts
  you care about, so `satisfies` returns `goal.facts <= self.facts`.
- **Planner:** give the solver `state` and `goal`. Follow the plan from `state`, and store
  the Action for each State you pass through in a dictionary.
- **Policy:** look the State up in that dictionary with `.get(state)`. A State that is not
  in the plan gives `None`, so the Agent plans again from where the robot really is.

The Agent waits for the Planner and stops the robot while it plans.

## An Action and the Skill that carries it out

An Action is plain data and belongs to the problem: it says what should happen, without
naming a Skill, a Driver or a Sensor. A Skill is one thing the robot's hardware can do,
such as closing its gripper. The two do not know each other: the **robot** has a map that
says which Skill carries out each type of Action.

When the Policy returns a new Action, the Agent finds its Skill in the robot's map and
calls `start`. While the Policy keeps returning that Action, the Agent checks `status` at
every step and calls `update` as long as the Skill is running. When the Policy moves on to
an Action of another Skill, or the run ends, the Agent calls the old Skill's `stop`. The
Skill never sees the clock or any other Sensor.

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
from clair_agent.actions.gripper import GripAction
from clair_agent.core import Skill, SkillStatus
from clair_agent.drivers import GripperDriver


class GripperSkill(Skill):

    def __init__(self, driver: GripperDriver, name: str = 'gripper'):
        super().__init__(name, [driver])
        self.driver = driver
        self._started = False

    def start(self, action: GripAction) -> None:
        self.driver.set_closed(action.close)
        self._started = True

    def status(self) -> SkillStatus:
        return SkillStatus.RUNNING if self._started else SkillStatus.IDLE

    def stop(self) -> None:
        self._started = False
        super().stop()
```

Add the pair to the map of every robot that has a gripper ([A robot](#a-robot)):
`GripAction: GripperSkill(gripper_driver)`. An Action that is not in the map fails the run.

To close the gripper and give it a second, let the State change one second after the
gripper started to close; until then the Policy keeps returning `GripAction(close=True)`.

- `start`, `status` and `update` must return quickly; the Agent waits for them.
- `start` is called once per Action, so it is the place to send a goal ("move to this
  pose"). If the hardware must keep hearing a command, such as a velocity, re-send it in
  `update`; the base-motion Skills do.
- If the hardware can tell when it is done, return `SUCCEEDED` or `FAILED` from `status`.
  This gripper cannot, so it stays `RUNNING` and the Policy decides when to move on.
- If something goes wrong, raise an exception or return `FAILED`; the Agent reports the
  Action as failed and stops the robot. The exception's text is reported as the cause, so
  say what went wrong.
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

Add it to a robot's `create_sensors()` (next section). StateEstimators then read it with
`observation.get('battery')`. The Agent waits until **every** Sensor has data before it
starts, so only attach Sensors whose topic the robot or simulation really publishes.

### The clock is a Sensor too

A clock is an ordinary Sensor that reports the time as a `ClockObservation`. Nothing in the
framework reads it; StateEstimators that care about time do. Two come with the code:
`RosClockSensor` (simulation time under Gazebo, ROS time otherwise) and `WallClockSensor`
(the computer's clock). Another time source, such as a real-time clock chip, subclasses
`ClockSensor` (`sensors/clock.py`) and implements one method:

```python
# clair_agent/clair_agent/sensors/rtc_clock.py
from .clock import ClockSensor


class RtcClockSensor(ClockSensor):

    def __init__(self, rtc, name: str = 'clock'):
        super().__init__(name)
        self.rtc = rtc

    def now(self):
        return self.rtc.seconds()   # current time in seconds, or None if not started
```

## A robot

A robot file has one `RobotFactory`. It reads the robot's own ROS parameters and creates
the parts that must fit the same hardware: the Skills with their Driver(s), and the
Sensors. Only the chosen robot's factory is created, so two robot files can use the same
parameter names.

```python
# clair_agent/clair_agent/robots/my_robot.py
from rclpy.node import Node

from clair_agent.actions import ArcAction, DriveAction, RotateAction, StopAction
from clair_agent.core import RobotFactory
from clair_agent.drivers.my_robot import MyRobotDriver
from clair_agent.sensors.odometry import OdometrySensor
from clair_agent.sensors.ros_clock import RosClockSensor
from clair_agent.skills import (
    DriveArcSkill, DriveStraightSkill, StandStillSkill, TurnInPlaceSkill)


class MyRobotFactory(RobotFactory):

    name = 'My robot'

    def __init__(self, node: Node):
        self.node = node
        self.topic = node.declare_parameter('cmd_vel_topic', 'cmd_vel').value

    def create_skill_map(self):
        driver = MyRobotDriver(self.node, self.topic)
        return {
            DriveAction: DriveStraightSkill(driver),
            RotateAction: TurnInPlaceSkill(driver),
            ArcAction: DriveArcSkill(driver),
            StopAction: StandStillSkill(driver),
        }

    def create_sensors(self):
        return [RosClockSensor(self.node), OdometrySensor(self.node, 'odom')]
```

Give it a name in `main.py`:

```python
from clair_agent.robots.my_robot import MyRobotFactory

ROBOTS = {
    'turtlebot3': TurtleBot3Factory,
    'my_robot': MyRobotFactory,
}
```

With the robot or its simulation already running, start the Agent with
`ros2 launch clair_agent agent.launch.py robot:=my_robot planner:=dance`. The launch files
run on simulation time; on real hardware, use
`ros2 run clair_agent agent --ros-args -p robot:=my_robot -p planner:=dance` instead.

A wheeled base that accepts ROS velocity commands can reuse the Skills in
`skills/base_motion.py`, every existing base-motion Action and every algorithm written
for the TurtleBot3. A different kind of robot, such as an arm, needs its own Actions and
Skills, and algorithms written for it.

## Before you commit

```bash
cd clair_agent && python3 -m pytest test      # no ROS needed
cd .. && pre-commit run --all-files           # lint and the architecture check
```

Test a new algorithm or Skill without ROS by running it on a fake robot: `FakeDriver` and
`FakeClock` (a clock Sensor whose time moves only when the test moves it) in
`clair_agent/test/test_architecture.py` show how.
