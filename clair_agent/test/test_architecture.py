# Copyright 2026 Technion Research and Development Foundation Ltd.
# SPDX-License-Identifier: Apache-2.0

"""Unit tests for the ROS-free core: State -> Policy -> Action -> Skill -> Driver."""

import math
import os
from dataclasses import dataclass

import pytest

from clair_agent.actions import (
    ArcAction, DriveAction, RotateAction, StopAction)
from clair_agent.core import (
    Action, Agent, CompositeObservation, ErrorCode, ExecutionStatus, Planner, Policy, Robot,
    RobotFactory, RunError, Skill, SkillStatus, State, StateEstimator)
from clair_agent.drivers import DifferentialDriveDriver
from clair_agent.observations import ClockObservation
from clair_agent.planners import DancePlannerFactory
from clair_agent.policies import (
    DanceStep, ScriptedDancePolicy, load_choreography, parse_choreography)
from clair_agent.sensors.clock import ClockSensor
from clair_agent.skills import (
    DriveArcSkill, DriveStraightSkill, StandStillSkill, TurnInPlaceSkill)
from clair_agent.state_estimators import DanceStateEstimator
from clair_agent.states import DanceState

DANCE_YAML = os.path.join(os.path.dirname(__file__), '..', 'config', 'dance.yaml')


class FakeClock(ClockSensor):
    """A clock Sensor whose time moves only when a test moves it."""

    def __init__(self):
        super().__init__()
        self.t = 0.0

    def now(self):
        return self.t

    def advance(self, seconds):
        self.t += seconds


class FakeDriver(DifferentialDriveDriver):
    max_linear = 0.22
    max_angular = 2.84

    def __init__(self):
        self.commands = []

    def set_velocity(self, linear, angular):
        self.commands.append(self.clamp(linear, angular))


@dataclass(frozen=True)
class Wave(Action):
    times: int = 1


class WaveSkill(Skill):
    """A goal-style Skill: started once, then busy until ``remaining`` checks have passed."""

    def __init__(self, checks=1, outcome=SkillStatus.SUCCEEDED):
        super().__init__('wave', [FakeDriver()])
        self.checks, self.outcome = checks, outcome
        self.started = []
        self.updates = 0
        self.remaining = None

    def start(self, action):
        self.started.append(action)
        self.remaining = self.checks

    def update(self):
        self.updates += 1
        self.remaining -= 1

    def status(self):
        if self.remaining is None:
            return SkillStatus.IDLE
        return SkillStatus.RUNNING if self.remaining > 0 else self.outcome

    def stop(self):
        self.remaining = None
        super().stop()


class FakeBaseFactory(RobotFactory):
    """The TurtleBot3's Skills and clock, on a fake Driver."""

    name = 'fake base'

    def __init__(self, driver=None):
        self.driver = driver or FakeDriver()
        self.clock = FakeClock()

    def create_skill_map(self):
        return {DriveAction: DriveStraightSkill(self.driver),
                RotateAction: TurnInPlaceSkill(self.driver),
                ArcAction: DriveArcSkill(self.driver),
                StopAction: StandStillSkill(self.driver)}

    def create_sensors(self):
        return [self.clock]


def fake_base(driver=None):
    return FakeBaseFactory(driver).create_robot()


@dataclass(frozen=True)
class Facts(State):
    """A State as in PDDL: the facts that are true. A goal names only some of them."""

    facts: frozenset = frozenset()

    def satisfies(self, goal):
        return goal.facts <= self.facts


def facts(*names):
    return Facts(frozenset(names))


class Replay(StateEstimator):
    """Reports the given States, one per step, and keeps reporting the last one."""

    def __init__(self, *states):
        self.states = list(states)

    def estimate(self, observation):
        return self.states.pop(0) if len(self.states) > 1 else self.states[0]


class Table(Policy):
    """A Policy written as a table: State -> Action."""

    def __init__(self, table):
        self.table = table

    def get_action(self, state):
        return self.table.get(state)


class PlannerWith(Planner):
    """Hands out the given Policies in order and remembers what it was asked."""

    def __init__(self, estimator, *policies):
        super().__init__(estimator)
        self.policies = list(policies)
        self.asked = []

    def get_policy(self, state, goal):
        self.asked.append((state, goal))
        return self.policies.pop(0)


def run_script(actions, robot, pace=lambda: None):
    """Run the given Actions, one per step, and return the report."""
    states = [facts(i) for i in range(len(actions) + 1)]
    policy = Table(dict(zip(states, actions)))
    agent = Agent(robot, PlannerWith(Replay(*states), policy))
    return agent.run(states[-1], pace)


class Dance:
    """The dance on a fake robot; each Agent step moves the fake clock forward."""

    def __init__(self, steps, step_seconds=0.1, driver=None):
        robot, problem = FakeBaseFactory(driver), DancePlannerFactory(steps)
        self.clock, self.driver = robot.clock, robot.driver
        self.step_seconds = step_seconds
        self.goal = problem.create_goal()
        self.agent = Agent(robot.create_robot(), problem.create_planner())

    def pace(self):
        self.clock.advance(self.step_seconds)

    def run(self, pace=None):
        return self.agent.run(self.goal, pace or self.pace)


def test_dance_runs_every_step_through_the_driver_and_stops():
    steps = [DanceStep(DriveAction(linear=0.1), 1.0),
             DanceStep(RotateAction(angular=1.0), 0.5),
             DanceStep(StopAction(), 0.2)]
    dance = Dance(steps)

    report = dance.run()

    assert report.ok
    assert report.message == 'goal reached after 3 actions'
    assert report.error is None
    assert report.actions == [s.action for s in steps]
    assert dance.clock.t == pytest.approx(1.7)
    assert (0.1, 0.0) in dance.driver.commands and (0.0, 1.0) in dance.driver.commands
    assert dance.driver.commands[-1] == (0.0, 0.0)


def test_each_move_lasts_its_duration_on_the_clock():
    dance = Dance([DanceStep(DriveAction(linear=0.1), 1.0)], step_seconds=0.25)  # exact in binary

    assert dance.run().ok
    assert dance.clock.t == pytest.approx(1.0)
    assert dance.driver.commands[:4] == [(0.1, 0.0)] * 4
    assert set(dance.driver.commands[4:]) == {(0.0, 0.0)}


@pytest.mark.parametrize('step_seconds', [0.01, 0.05, 0.1])
def test_timing_follows_the_clock_not_how_often_the_agent_steps(step_seconds):
    steps = [DanceStep(DriveAction(linear=0.1), 1.0), DanceStep(StopAction(), 0.5)]
    dance = Dance(steps, step_seconds)
    report = dance.run()
    assert report.ok
    assert dance.clock.t == pytest.approx(1.5, abs=step_seconds)
    assert report.steps == pytest.approx(1.5 / step_seconds, abs=2)


def test_driver_clamps_to_robot_limits():
    dance = Dance([DanceStep(ArcAction(linear=5.0, angular=-9.0), 0.1)])
    dance.run()
    assert dance.driver.commands[0] == (0.22, -2.84)


def test_cancel_stops_the_robot_and_skips_remaining_steps():
    steps = [DanceStep(DriveAction(linear=0.1), 10.0),
             DanceStep(RotateAction(angular=1.0), 10.0)]
    dance = Dance(steps)

    def pace_then_cancel():
        dance.pace()
        if dance.clock.t >= 1.0:
            dance.agent.cancel()

    report = dance.run(pace_then_cancel)

    assert report.status is ExecutionStatus.CANCELLED
    assert report.error is None
    assert len(report.actions) == 1
    assert dance.clock.t < 2.0
    assert dance.driver.commands[-1] == (0.0, 0.0)
    assert (0.0, 1.0) not in dance.driver.commands


def test_agent_can_run_again_after_reset():
    dance = Dance([DanceStep(DriveAction(linear=0.1), 0.3)])
    first = dance.run()
    dance.agent.reset()
    second = dance.run()
    assert first.ok and second.ok
    assert len(first.actions) == len(second.actions) == 1


def test_action_without_a_skill_fails_and_stops():
    driver = FakeDriver()
    report = run_script([Wave()], fake_base(driver))

    assert report.status is ExecutionStatus.FAILED
    assert report.error == RunError(
        ErrorCode.NO_SKILL,
        message='fake base has no skill for Wave',
        cause="Wave is not in the robot's skill map",
        hint='add it to the map, or use one of: '
             'DriveAction, RotateAction, ArcAction, StopAction')
    assert set(driver.commands) == {(0.0, 0.0)}  # only stops, one from each Skill


def test_driver_error_is_reported_as_failure():
    class BrokenDriver(FakeDriver):
        def set_velocity(self, linear, angular):
            if linear:
                raise RuntimeError('link down')
            super().set_velocity(linear, angular)

    report = Dance([DanceStep(DriveAction(linear=0.1), 1.0)], driver=BrokenDriver()).run()
    assert report.status is ExecutionStatus.FAILED
    assert report.message == 'drive_straight failed: link down'
    assert report.error == RunError(
        ErrorCode.SKILL_FAILED,
        message='drive_straight failed',
        cause='link down',
        hint='check that the robot is on and connected (driver: BrokenDriver)')


def test_an_error_without_a_text_still_names_its_cause():
    class SilentDriver(FakeDriver):
        def set_velocity(self, linear, angular):
            if linear:
                raise TimeoutError

    report = Dance([DanceStep(DriveAction(linear=0.1), 1.0)], driver=SilentDriver()).run()
    assert report.error.cause == 'TimeoutError'


def test_an_error_prints_all_four_parts():
    error = RunError(ErrorCode.SKILL_FAILED, 'grip failed', 'motor fault', 'check the cable')
    assert str(error).split('\n') == [
        '  code:    SKILL_FAILED',
        '  message: grip failed',
        '  cause:   motor fault',
        '  hint:    check the cable']


def test_a_driver_that_cannot_even_stop_is_reported_not_raised():
    class DeadDriver(FakeDriver):
        def set_velocity(self, linear, angular):
            raise RuntimeError('link down')

    report = Dance([DanceStep(DriveAction(linear=0.1), 1.0)], driver=DeadDriver()).run()
    assert report.status is ExecutionStatus.FAILED
    assert 'link down' in report.message


def test_the_agent_needs_no_clock_but_the_dance_does():
    dance = Dance([DanceStep(StopAction(), 1.0)])
    dance.agent.robot.sensors = []
    with pytest.raises(RuntimeError, match='needs a clock Sensor'):
        dance.run()


def test_moving_from_one_base_skill_to_another_stops_the_first():
    dance = Dance([DanceStep(DriveAction(linear=0.15), 2.0),
                   DanceStep(RotateAction(angular=1.0), 1.0)], step_seconds=0.5)
    assert dance.run().ok
    # Driving and turning are two Skills, so the first is stopped before the second starts.
    assert dance.driver.commands[:7] == [(0.15, 0.0)] * 4 + [(0.0, 0.0)] + [(0.0, 1.0)] * 2
    assert dance.clock.t == pytest.approx(3.0)


def test_moving_to_another_skill_stops_the_previous_one():
    base, wave = FakeDriver(), WaveSkill()
    run_script([DriveAction(linear=0.1), Wave()],
               Robot('two skills', {DriveAction: DriveStraightSkill(base), Wave: wave}))
    assert base.commands[:2] == [(0.1, 0.0), (0.0, 0.0)]  # stopped before the wave
    assert wave.started == [Wave()]


def test_a_skill_is_started_once_while_the_policy_keeps_its_action():
    wave = WaveSkill(checks=2)
    report = run_script([Wave()] * 5, Robot('waver', {Wave: wave}))
    assert report.ok
    assert wave.started == [Wave()]
    assert wave.updates == 2  # no more updates once it has succeeded


def test_a_new_action_of_the_same_skill_starts_it_again():
    wave = WaveSkill()
    run_script([Wave(times=1), Wave(times=2)], Robot('waver', {Wave: wave}))
    assert wave.started == [Wave(times=1), Wave(times=2)]


def test_a_skill_that_fails_while_running_ends_the_run():
    wave = WaveSkill(checks=2, outcome=SkillStatus.FAILED)
    report = run_script([Wave()] * 5, Robot('waver', {Wave: wave}))
    assert report.status is ExecutionStatus.FAILED
    assert report.error.code is ErrorCode.SKILL_FAILED
    assert 'could not carry out Wave' in report.error.cause
    assert report.steps == 3
    assert wave.status() is SkillStatus.IDLE  # stopped


@pytest.mark.parametrize('action, skill_name', [
    (DriveAction(linear=0.1), 'drive_straight'),
    (RotateAction(angular=1.0), 'turn_in_place'),
    (ArcAction(linear=0.1, angular=1.0), 'drive_arc'),
    (StopAction(), 'stand_still'),
])
def test_each_thing_the_base_can_do_is_its_own_skill(action, skill_name):
    driver = FakeDriver()
    robot = fake_base(driver)
    assert robot.skill_for(action).name == skill_name
    assert run_script([action], robot).ok
    assert driver.commands[0] == (action.linear, action.angular)


def test_base_motion_resends_its_velocity_until_it_is_stopped():
    driver = FakeDriver()
    skill = DriveStraightSkill(driver)
    assert skill.status() is SkillStatus.IDLE
    skill.start(DriveAction(linear=0.1))
    skill.update()
    assert skill.status() is SkillStatus.RUNNING
    skill.stop()
    assert skill.status() is SkillStatus.IDLE
    assert driver.commands == [(0.1, 0.0), (0.1, 0.0), (0.0, 0.0)]


def test_the_robots_map_decides_which_actions_a_policy_may_use():
    robot = fake_base()
    robot.skill_map[Wave] = WaveSkill()
    agent = Agent(robot, PlannerWith(Replay(facts())))
    assert agent.available_actions == [
        DriveAction, RotateAction, ArcAction, StopAction, Wave]


class OneSkillFactory(RobotFactory):
    """Another kind of robot: a single Skill carries out every Action of the dance."""

    name = 'one skill'

    def __init__(self):
        self.skill, self.clock = WaveSkill(checks=1000), FakeClock()

    def create_skill_map(self):
        return dict.fromkeys((DriveAction, RotateAction, ArcAction, StopAction), self.skill)

    def create_sensors(self):
        return [self.clock]


@pytest.mark.parametrize('robot_factory', [FakeBaseFactory(), OneSkillFactory()])
def test_another_robot_needs_only_another_factory(robot_factory):
    steps = load_choreography(DANCE_YAML)
    problem = DancePlannerFactory(steps)
    agent = Agent(robot_factory.create_robot(), problem.create_planner())
    report = agent.run(problem.create_goal(), lambda: robot_factory.clock.advance(0.05))
    assert report.ok
    assert report.actions == [step.action for step in steps]


AT_A, AT_B, LOST = facts('at a'), facts('at b'), facts('lost')
DRIVE, TURN = DriveAction(linear=0.1), RotateAction(angular=1.0)


def test_the_planner_is_asked_once_while_the_policy_knows_every_state():
    planner = PlannerWith(Replay(AT_A, AT_A, AT_A, AT_B), Table({AT_A: DRIVE}))
    report = Agent(fake_base(), planner).run(AT_B, lambda: None)
    assert report.ok
    assert planner.asked == [(AT_A, AT_B)]


def test_a_state_the_policy_does_not_know_makes_the_agent_plan_again_from_there():
    planner = PlannerWith(Replay(AT_A, LOST, AT_A, AT_B),
                          Table({AT_A: DRIVE}), Table({LOST: TURN, AT_A: DRIVE}))
    report = Agent(fake_base(), planner).run(AT_B, lambda: None)
    assert report.ok
    assert report.actions == [DRIVE, TURN, DRIVE]
    assert planner.asked == [(AT_A, AT_B), (LOST, AT_B)]


def test_the_robot_is_stopped_while_a_new_plan_is_made():
    driver = FakeDriver()

    class SlowPlanner(PlannerWith):
        def get_policy(self, state, goal):
            self.last_command = driver.commands[-1] if driver.commands else None
            return super().get_policy(state, goal)

    planner = SlowPlanner(Replay(AT_A, LOST, AT_B), Table({AT_A: DRIVE}), Table({LOST: DRIVE}))
    report = Agent(fake_base(driver), planner).run(AT_B, lambda: None)
    assert report.ok
    assert planner.last_command == (0.0, 0.0)
    assert report.actions == [DRIVE, DRIVE]  # started again, though it is the same Action


@pytest.mark.parametrize('answer, cause', [
    (None, 'the planner returned no Policy'),
    (Table({}), 'the new Policy has no Action for'),
])
def test_the_run_fails_when_the_planner_has_no_way_to_the_goal(answer, cause):
    planner = PlannerWith(Replay(AT_A), answer)
    report = Agent(fake_base(), planner).run(AT_B, lambda: None)
    assert report.status is ExecutionStatus.FAILED
    assert report.error.code is ErrorCode.NO_PLAN
    assert 'found no way' in report.error.message
    assert cause in report.error.cause
    assert len(planner.asked) == 1  # asked once, not forever


def test_a_goal_that_is_already_reached_needs_no_plan():
    more_than_the_goal = facts('at b', 'holding cup')
    planner = PlannerWith(Replay(more_than_the_goal))
    report = Agent(fake_base(), planner).run(AT_B, lambda: None)
    assert report.ok and report.actions == [] and planner.asked == []


def test_a_goal_is_a_state_and_may_name_only_part_of_it():
    assert facts('at b', 'holding cup').satisfies(facts('at b'))
    assert not facts('at b').satisfies(facts('at b', 'holding cup'))
    assert DanceState(moves_done=2).satisfies(DanceState(moves_done=2))
    assert not DanceState(moves_done=1).satisfies(DanceState(moves_done=2))


def test_the_dance_is_split_into_estimator_and_policy():
    estimator = DanceStateEstimator([1.0, 0.5])
    policy = ScriptedDancePolicy([DanceStep(DRIVE, 1.0), DanceStep(TURN, 0.5)])

    def at(seconds):
        return estimator.estimate(CompositeObservation(
            observations={'clock': ClockObservation(stamp=seconds)}))

    # The step at 11.2 is late, but the second move still ends on schedule, at 11.5.
    assert [at(t).moves_done for t in (10.0, 10.9, 11.2, 11.5)] == [0, 0, 1, 2]
    assert policy.get_action(DanceState(0)) == DRIVE
    assert policy.get_action(DanceState(1)) == TURN
    assert policy.get_action(DanceState(2)) is None
    estimator.reset()
    assert at(20.0) == DanceState(moves_done=0)


def test_find_returns_a_reading_by_type_whatever_the_sensor_is_called():
    clock = FakeClock()
    clock.name = 'rtc'
    clock.advance(4.0)
    observation = CompositeObservation(observations={'rtc': clock.read(), 'odom': None})
    assert observation.find(type(clock.read())).time == 4.0
    assert observation.find(DriveAction) is None


def test_choreography_parsing_picks_action_types_and_repeats():
    steps = parse_choreography({'dance': [
        {'name': 'fwd', 'linear': 0.1, 'duration': 1},
        {'angular': 1.0, 'duration': 1, 'repeat': 2},
        {'linear': 0.1, 'angular': 1.0, 'duration': 1},
        {'duration': 0.5},
    ]})
    assert [type(s.action) for s in steps] == [
        DriveAction, RotateAction, RotateAction, ArcAction, StopAction]
    assert steps[0].action.label == 'fwd'
    assert [s.duration for s in steps] == [1, 1, 1, 1, 0.5]


@pytest.mark.parametrize('bad', [
    {}, {'dance': 'spin'}, {'dance': [{'linear': 0.1}]},
    {'dance': [{'duration': 1, 'speed': 3}]}, {'dance': [{'duration': -1}]},
])
def test_choreography_parsing_rejects_bad_input(bad):
    with pytest.raises(ValueError):
        parse_choreography(bad)


def test_default_dance_file_is_valid_and_within_burger_limits():
    steps = load_choreography(DANCE_YAML)
    assert steps
    for step in steps:
        assert abs(step.action.linear) <= 0.22
        assert abs(step.action.angular) <= 2.84


@pytest.mark.parametrize('shape, sides', [('square', 4), ('triangle', 3)])
def test_shape_files_have_equal_sides_and_end_where_they_start(shape, sides):
    steps = load_choreography(DANCE_YAML.replace('dance.yaml', f'{shape}.yaml'))
    x = y = yaw = 0.0
    lengths = []
    for step in steps:
        length = step.action.linear * step.duration
        x += length * math.cos(yaw)
        y += length * math.sin(yaw)
        yaw += step.action.angular * step.duration
        if length:
            lengths.append(length)
    assert lengths == [pytest.approx(0.6)] * sides
    assert (x, y) == pytest.approx((0.0, 0.0), abs=0.001)
    assert yaw == pytest.approx(2 * math.pi, abs=0.001)


def test_ros_free_layers_do_not_mention_ros():
    import pathlib

    import clair_agent
    package = pathlib.Path(clair_agent.__file__).parent
    folders = ('core', 'states', 'state_estimators', 'planners', 'policies', 'actions',
               'observations', 'skills')
    sources = [path for folder in folders for path in (package / folder).glob('*.py')]
    sources += [package / 'sensors' / 'clock.py', package / 'sensors' / 'wall_clock.py']
    assert sources
    for path in sources:
        text = path.read_text()
        for banned in ('rclpy', 'geometry_msgs', 'cmd_vel', 'gazebo'):
            assert banned not in text, f'{path.parent.name}/{path.name} mentions {banned}'
