# Copyright 2026 Technion Research and Development Foundation Ltd.
# SPDX-License-Identifier: Apache-2.0

"""Unit tests for the ROS-free core: Policy -> Action -> Skill -> Driver."""

import os
from dataclasses import dataclass

import pytest

from clair_agent.actions import (
    ArcAction, DriveAction, RotateAction, StopAction)
from clair_agent.core import (
    Action, Agent, CompositeObservation, ExecutionStatus, Policy, Skill, SkillStatus)
from clair_agent.drivers import DifferentialDriveDriver
from clair_agent.policies import DanceStep, ScriptedDancePolicy, parse_choreography
from clair_agent.sensors.clock import ClockSensor
from clair_agent.skills import (
    DriveArcSkill, DriveStraightSkill, StandStillSkill, TurnInPlaceSkill)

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

    actions = (Wave,)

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


def base_skills(driver):
    """What the TurtleBot3 can do, on a fake Driver."""
    return [DriveStraightSkill(driver), TurnInPlaceSkill(driver),
            DriveArcSkill(driver), StandStillSkill(driver)]


class Scripted(Policy):
    """Returns the given Actions, one per step, then None."""

    def __init__(self, *actions):
        self.plan = list(actions)

    def get_action(self, observation):
        return self.plan.pop(0) if self.plan else None


def make_agent(steps, step_seconds=0.1, driver=None):
    """The dance on a fake robot; each Agent step moves the fake clock forward."""
    clock = FakeClock()
    driver = driver or FakeDriver()
    agent = Agent(ScriptedDancePolicy(steps), base_skills(driver), [clock])
    return agent, driver, clock, (lambda: clock.advance(step_seconds))


def test_dance_runs_every_step_through_the_driver_and_stops():
    steps = [DanceStep(DriveAction(linear=0.1), 1.0),
             DanceStep(RotateAction(angular=1.0), 0.5),
             DanceStep(StopAction(), 0.2)]
    agent, driver, clock, pace = make_agent(steps)

    report = agent.run(pace)

    assert report.ok
    assert report.actions == [s.action for s in steps]
    assert clock.t == pytest.approx(1.7)
    assert (0.1, 0.0) in driver.commands and (0.0, 1.0) in driver.commands
    assert driver.commands[-1] == (0.0, 0.0)


def test_the_policy_holds_each_move_for_its_duration_on_the_clock():
    agent, driver, clock, pace = make_agent(
        [DanceStep(DriveAction(linear=0.1), 1.0)], step_seconds=0.25)  # exact in binary

    assert agent.run(pace).ok
    assert clock.t == pytest.approx(1.0)
    assert driver.commands[:4] == [(0.1, 0.0)] * 4
    assert set(driver.commands[4:]) == {(0.0, 0.0)}


@pytest.mark.parametrize('step_seconds', [0.01, 0.05, 0.1])
def test_timing_follows_the_clock_not_how_often_the_agent_steps(step_seconds):
    steps = [DanceStep(DriveAction(linear=0.1), 1.0), DanceStep(StopAction(), 0.5)]
    agent, _, clock, pace = make_agent(steps, step_seconds)
    report = agent.run(pace)
    assert report.ok
    assert clock.t == pytest.approx(1.5, abs=step_seconds)
    assert report.steps == pytest.approx(1.5 / step_seconds, abs=2)


def test_driver_clamps_to_robot_limits():
    agent, driver, _, pace = make_agent([DanceStep(ArcAction(linear=5.0, angular=-9.0), 0.1)])
    agent.run(pace)
    assert driver.commands[0] == (0.22, -2.84)


def test_cancel_stops_the_robot_and_skips_remaining_steps():
    steps = [DanceStep(DriveAction(linear=0.1), 10.0),
             DanceStep(RotateAction(angular=1.0), 10.0)]
    agent, driver, clock, _ = make_agent(steps)

    def pace_then_cancel():
        clock.advance(0.1)
        if clock.t >= 1.0:
            agent.cancel()

    report = agent.run(pace_then_cancel)

    assert report.status is ExecutionStatus.CANCELLED
    assert len(report.actions) == 1
    assert clock.t < 2.0
    assert driver.commands[-1] == (0.0, 0.0)
    assert (0.0, 1.0) not in driver.commands


def test_agent_can_run_again_after_reset():
    agent, _, _, pace = make_agent([DanceStep(DriveAction(linear=0.1), 0.3)])
    first = agent.run(pace)
    agent.reset()
    second = agent.run(pace)
    assert first.ok and second.ok
    assert len(first.actions) == len(second.actions) == 1


def test_action_without_a_skill_fails_and_stops():
    driver = FakeDriver()
    agent = Agent(Scripted(Wave()), base_skills(driver))
    report = agent.run(lambda: None)

    assert report.status is ExecutionStatus.FAILED
    assert 'no skill can execute Wave' in report.message
    assert 'DriveAction, RotateAction, ArcAction, StopAction' in report.message
    assert set(driver.commands) == {(0.0, 0.0)}  # only stops, one from each Skill


def test_driver_error_is_reported_as_failure():
    class BrokenDriver(FakeDriver):
        def set_velocity(self, linear, angular):
            if linear:
                raise RuntimeError('link down')
            super().set_velocity(linear, angular)

    agent, _, _, pace = make_agent([DanceStep(DriveAction(linear=0.1), 1.0)],
                                   driver=BrokenDriver())
    report = agent.run(pace)
    assert report.status is ExecutionStatus.FAILED
    assert 'link down' in report.message


def test_a_driver_that_cannot_even_stop_is_reported_not_raised():
    class DeadDriver(FakeDriver):
        def set_velocity(self, linear, angular):
            raise RuntimeError('link down')

    agent, _, _, pace = make_agent([DanceStep(DriveAction(linear=0.1), 1.0)],
                                   driver=DeadDriver())
    report = agent.run(pace)
    assert report.status is ExecutionStatus.FAILED
    assert 'link down' in report.message


def test_the_agent_needs_no_clock_but_the_dance_does():
    agent = Agent(ScriptedDancePolicy([DanceStep(StopAction(), 1.0)]),
                  base_skills(FakeDriver()))
    with pytest.raises(RuntimeError, match='needs a clock Sensor'):
        agent.run(lambda: None)


def test_a_policy_times_itself_by_reading_the_clock():
    class DriveThenTurn(Policy):
        def __init__(self):
            self.start = None

        def get_action(self, observation):
            now = observation.get('clock').time
            if self.start is None:
                self.start = now
            if now - self.start < 2.0:
                return DriveAction(linear=0.15)
            if now - self.start < 3.0:
                return RotateAction(angular=1.0)
            return None

    clock, driver = FakeClock(), FakeDriver()
    agent = Agent(DriveThenTurn(), base_skills(driver), [clock])
    report = agent.run(lambda: clock.advance(0.5))
    assert report.ok
    # Driving and turning are two Skills, so the first is stopped before the second starts.
    assert driver.commands[:7] == [(0.15, 0.0)] * 4 + [(0.0, 0.0)] + [(0.0, 1.0)] * 2
    assert clock.t == pytest.approx(3.0)


def test_moving_to_another_skill_stops_the_previous_one():
    base, wave = FakeDriver(), WaveSkill()
    policy = Scripted(DriveAction(linear=0.1), Wave())
    Agent(policy, [DriveStraightSkill(base), wave]).run(lambda: None)
    assert base.commands[:2] == [(0.1, 0.0), (0.0, 0.0)]  # stopped before the wave
    assert wave.started == [Wave()]


def test_a_skill_is_started_once_while_the_policy_keeps_its_action():
    wave = WaveSkill(checks=2)
    report = Agent(Scripted(*[Wave()] * 5), [wave]).run(lambda: None)
    assert report.ok
    assert wave.started == [Wave()]
    assert wave.updates == 2  # no more updates once it has succeeded


def test_a_new_action_of_the_same_skill_starts_it_again():
    wave = WaveSkill()
    Agent(Scripted(Wave(times=1), Wave(times=2)), [wave]).run(lambda: None)
    assert wave.started == [Wave(times=1), Wave(times=2)]


def test_a_skill_that_fails_while_running_ends_the_run():
    wave = WaveSkill(checks=2, outcome=SkillStatus.FAILED)
    report = Agent(Scripted(*[Wave()] * 5), [wave]).run(lambda: None)
    assert report.status is ExecutionStatus.FAILED
    assert 'wave failed' in report.message and 'Wave' in report.message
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
    agent = Agent(Scripted(action), base_skills(driver))
    assert [s.name for s in agent.skills if s.can_execute(action)] == [skill_name]
    assert agent.run(lambda: None).ok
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


def test_the_skills_decide_which_actions_a_policy_may_use():
    agent = Agent(ScriptedDancePolicy([DanceStep(StopAction(), 1.0)]),
                  [*base_skills(FakeDriver()), WaveSkill()])
    assert agent.available_actions == [
        DriveAction, RotateAction, ArcAction, StopAction, Wave]


def test_a_skill_must_list_the_actions_it_accepts():
    class Silent(WaveSkill):
        actions = ()

    with pytest.raises(ValueError, match='must list the Action types'):
        Silent()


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
    policy = ScriptedDancePolicy.from_yaml(DANCE_YAML)
    assert len(policy) > 0
    for step in policy.steps:
        assert abs(step.action.linear) <= 0.22
        assert abs(step.action.angular) <= 2.84


def test_ros_free_layers_do_not_mention_ros():
    import pathlib

    import clair_agent
    package = pathlib.Path(clair_agent.__file__).parent
    sources = [path for folder in ('core', 'actions', 'observations', 'policies', 'skills')
               for path in (package / folder).glob('*.py')]
    sources += [package / 'sensors' / 'clock.py', package / 'sensors' / 'wall_clock.py']
    assert sources
    for path in sources:
        text = path.read_text()
        for banned in ('rclpy', 'geometry_msgs', 'cmd_vel', 'gazebo'):
            assert banned not in text, f'{path.parent.name}/{path.name} mentions {banned}'
