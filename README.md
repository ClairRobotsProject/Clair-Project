# Clair-Project

A modular robot-control architecture that separates decision-making (**Policy**),
executable behavior (**Skill**), robot adapters (**Driver**) and sensing (**Sensor**),
coordinated by an **Agent**. The design is in
[docs/robot-agent-architecture.md](docs/robot-agent-architecture.md).

This repository currently holds the **MVP: a TurtleBot3 performs a dance in Gazebo**
through the architecture, on ROS 2 Humble.

## Why

Getting a robot to do anything in ROS 2 usually means learning nodes, topics, launch
files, drivers and simulators first, and wiring every new robot together by hand.
Clair-Project puts a small, robot-independent Python layer on top of ROS 2, so the
research code only decides *what* to do and the framework handles *how*:

- **Research code needs no ROS.** States, Planners, Policies and Actions are plain Python;
  only Drivers and Sensors talk to ROS, and CI checks that this boundary holds.
- **Swap the robot, keep the code.** A new robot means a new Driver, not a new Agent;
  the next step, a UR arm, will reuse the same core classes.
- **Simulation and logs included.** One command starts Gazebo, runs the Agent and saves
  the whole run to a log file.
- **Tested without a robot.** The core is unit-tested with a fake Driver and clock on
  every change.

## Requirements

- Ubuntu 22.04
- [ROS 2 Humble](https://docs.ros.org/en/humble/Installation/Ubuntu-Install-Debs.html)
  (`ros-humble-desktop`), installed in `/opt/ros/humble`
- Gazebo Fortress (the `ign gazebo` command). `scripts/install_dependencies.sh` installs
  the ROS 2 to Gazebo bridge; if `ign gazebo --version` still fails afterwards, install
  Fortress with [Gazebo's guide](https://gazebosim.org/docs/fortress/install_ubuntu).
- `git`, and a desktop session to see the Gazebo window (or run without one, see
  `headless` below)

## Quick start

```bash
# 1. Clone the repository anywhere
git clone https://github.com/ClairRobotsProject/Clair-Project.git
cd Clair-Project

# 2. Install the dependencies (once; Gazebo Fortress by default, add "classic"
#    for the official TurtleBot3 simulation)
scripts/install_dependencies.sh

# 3. Build and run the dance
scripts/run_mvp.sh
```

`run_mvp.sh` runs the Gazebo Fortress stand-in by default. To use the official
TurtleBot3 model in Gazebo Classic instead, run `scripts/install_dependencies.sh classic`
once and then `scripts/run_mvp.sh classic` (see [Simulators](#simulators)). Other
arguments are passed to the launch, for example `scripts/run_mvp.sh headless:=true`.

After each run, `run_mvp.sh` asks whether to run again: yes puts the robot back at
its start pose and repeats, no closes Gazebo. Ctrl-C stops the robot and closes Gazebo.
Choose another planner with `scripts/run_mvp.sh planner:=<name>` (the names are in
[main.py](clair_agent/clair_agent/main.py)).

The simulation's output goes to `logs/<simulator>_<date>.log`, not the terminal; the
newest run is always `logs/latest.log`. To follow it live, run
`tail -f logs/latest.log` in another terminal.

`run_mvp.sh` builds with colcon in the first of these that applies, and prints which one it used:

1. the workspace named by the `COLCON_WS` environment variable;
2. the workspace whose `src/` folder contains the repository, if there is one
   (your home directory never counts);
3. a private workspace in `~/.cache/clair_agent_ws`.

### The same thing by hand

```bash
# Once: build (from the repository root; build/, install/ and log/ are created
# there and are git-ignored)
source /opt/ros/humble/setup.bash
colcon build --symlink-install

# Terminal 1: Gazebo Fortress and the ROS 2 bridge, without the Agent
source /opt/ros/humble/setup.bash && source install/setup.bash
ros2 launch clair_agent turtlebot3_fortress.launch.py start_agent:=false

# Terminal 2: the Agent (the dance on the TurtleBot3 by default)
source /opt/ros/humble/setup.bash && source install/setup.bash
ros2 launch clair_agent agent.launch.py
```

Or both in one command:

```bash
ros2 launch clair_agent turtlebot3_fortress.launch.py
```

Press Ctrl-C at any time; the Agent stops the robot before it exits.

### Launch arguments

| Argument | Default | Meaning |
| --- | --- | --- |
| `robot` | `turtlebot3` | Robot to run on: a name from `ROBOTS` in `main.py` |
| `planner` | `dance` | Planner to run: a name from `PLANNERS` in `main.py` |
| `model` | `$TURTLEBOT3_MODEL` or `burger` | `burger`, `waffle` or `waffle_pi`; sets the velocity limits |
| `dance_file` | `config/dance.yaml` | Choreography for the `dance` planner |
| `runs` | `1` | Run the planner this many times, resetting the robot's pose in between |
| `use_camera` | `false` | Attach the RGB camera Sensor (`waffle_pi`) |
| `shutdown_when_done` | `false` | Close the simulation when the Agent finishes |
| `headless` | `false` | Fortress launch only: no Gazebo window |
| `start_agent` | `true` | `false` starts only the simulation, without the Agent |

## Simulators

| Launch file | Simulator | Robot model | Needs |
| --- | --- | --- | --- |
| `turtlebot3_classic.launch.py` | Gazebo Classic 11 | Official ROBOTIS TurtleBot3 | `turtlebot3_gazebo` |
| `turtlebot3_fortress.launch.py` | Gazebo Fortress | Stand-in with Burger wheel geometry | `ros_gz_sim`, `ros_gz_bridge` |

Both expose `cmd_vel`, `odom` and `/clock`, so the Agent code is identical.
`agent.launch.py` starts only the Agent, for a simulation or robot that is already running. The
Fortress stand-in ([worlds/dance_floor.sdf](clair_agent/worlds/dance_floor.sdf)) is
a box on two wheels with the Burger's wheel radius and separation; it is not the
ROBOTIS model.

In Fortress the between-runs reset moves the robot back to the origin but does not
zero its wheel odometry, so logged poses keep accumulating across runs.

The Fortress window opens with a close-up camera on the robot. To change the view, edit `<camera_pose>` in `clair_agent/config/gui.config` (x y z roll pitch yaw).

## Where the code lives

```
clair_agent/                the ROS 2 package (package.xml, setup.py)
├── clair_agent/            the Python code
│   ├── main.py             START HERE: robots and planners by name; builds the Agent
│   ├── core/               one abstract base class per concept, and the Agent loop
│   ├── states/             what each problem needs to know; goals too (plain data)
│   ├── state_estimators/   work out the State from the Observations
│   ├── planners/           find a Policy that leads from a State to the goal; one factory per problem
│   ├── policies/           which Action to do in each State
│   ├── actions/            what a Policy can ask for (plain data)
│   ├── skills/             what the hardware can do, through Drivers
│   ├── drivers/            the only code that commands the hardware
│   ├── sensors/            read the robot and return Observations
│   ├── observations/       what the Sensors report (plain data)
│   ├── robots/             one factory per robot: its Driver, Sensors, and the Skill for each Action
│   └── ros/                ROS plumbing: the node that runs an Agent, launch helpers
├── config/                 dance.yaml, square.yaml, triangle.yaml (choreographies),
│                           gui.config (the Gazebo view)
├── launch/                 agent, turtlebot3_classic and turtlebot3_fortress launch files
├── worlds/                 the Gazebo Fortress world with the stand-in robot
└── test/                   unit tests (no ROS needed, except test_ros_wiring.py)
scripts/                    install, run, and the checks CI runs
docs/                       the design document and the guide to extending the code
```

`core/`, `states/`, `state_estimators/`, `planners/`, `policies/`, `actions/`, `skills/`
and `observations/` contain no ROS code; CI checks this. Every folder's `__init__.py` says what belongs in it and how to add one.

**To add an algorithm, Skill, Sensor or robot, follow [docs/extending.md](docs/extending.md).**

## How the dance maps onto the architecture

```
ScriptedDancePolicy --Action--> Agent --start--> TurnInPlaceSkill --set_velocity--> TurtleBot3Driver --cmd_vel--> Gazebo
        ^
        +--State-- DanceStateEstimator <--Observation-- RosClockSensor / OdometrySensor / RGBCamera
```

| Concept | Abstract base | MVP class | File |
| --- | --- | --- | --- |
| Agent | — | `Agent` | `core/agent.py` |
| State | `core/state.py` | `DanceState` | `states/dance.py` |
| StateEstimator | `core/state_estimator.py` | `DanceStateEstimator` | `state_estimators/dance.py` |
| Planner | `core/planner.py` | `DancePlanner` | `planners/dance.py` |
| Policy | `core/policy.py` | `ScriptedDancePolicy` | `policies/dance.py` |
| Action | `core/action.py` | `DriveAction`, `RotateAction`, `ArcAction`, `StopAction` | `actions/base_motion.py` |
| Skill | `core/skill.py` | `DriveStraightSkill`, `TurnInPlaceSkill`, `DriveArcSkill`, `StandStillSkill` | `skills/base_motion.py` |
| Driver | `core/driver.py`, family `drivers/differential_drive.py` | `TurtleBot3Driver` | `drivers/turtlebot3.py` |
| Sensor | `core/sensor.py`, ROS helper `sensors/topic_sensor.py` | `OdometrySensor`, `RGBCamera` | `sensors/odometry.py`, `sensors/camera.py` |
| Clock (a Sensor) | `sensors/clock.py` | `RosClockSensor` | `sensors/ros_clock.py` |
| Observation | `core/observation.py` | `OdometryObservation`, `RGBObservation`, `ClockObservation` | `observations/odometry.py`, `observations/camera.py`, `observations/clock.py` |
| Robot | `core/robot.py` | made by `TurtleBot3Factory` | `robots/turtlebot3.py` |
| RobotFactory | `core/robot_factory.py` | `TurtleBot3Factory` | `robots/turtlebot3.py` |
| PlannerFactory | `core/planner_factory.py` | `DancePlannerFactory` | `planners/dance.py` |

Paths are relative to `clair_agent/clair_agent/`. `main.py` pairs a Robot with a
Planner, each from its own factory, and `ros/node.py` runs the result. `TurtleBot3Driver` is
the only code that publishes `cmd_vel`.

Decisions taken where the design document left a choice open:

- The Agent works in **steps**, 20 a second by default (`control_rate_hz`): read every
  Sensor, estimate the State, ask the Policy for its Action, give that to the Skill that
  the Robot maps it to. The Agent has no clock and times nothing.
- The **clock is a Sensor**. The dance's StateEstimator reads it to know when each move
  has lasted long enough. Policies and Skills never see a clock or a Sensor.
- A **Skill is one thing the hardware can do**, and never waits: `start` begins an Action
  and returns, `status` says whether it is running, succeeded or failed, `stop` ends it.
  While the Policy keeps returning the same Action, the Skill just keeps running.
- An **Action belongs to the problem**: it says what should happen and names no Skill,
  Driver or Sensor.
- An **Agent is made from two objects**, `Agent(robot, planner)`. The Robot holds everything
  that depends on the hardware, the Planner everything that depends on the problem.
- The **Robot maps each Action type to the Skill** that carries it out. Those are the only
  Actions a Policy may use, and the Agent logs them when it starts. Any other Action fails
  the run.
- Robots and Planners are created with the **Abstract Factory** pattern: one `RobotFactory`
  per robot and one `PlannerFactory` per problem. Another robot or problem is another
  factory; the Agent and the code that builds it stay the same.
- A **goal is a State**, as in PDDL: it says what must be true at the end. The run ends
  when `state.satisfies(goal)`.
- The **Policy says when to plan again**: `Policy.get_action` returning `None` means it does
  not know the State. The Agent stops the robot and asks the Planner for a new Policy. If
  there is none, the run fails.
- A **failed run says why**: `RunReport.error` holds a code, a message, the cause and a hint
  (`core/error.py`), and the Agent logs all four.
- The Agent hands the StateEstimator a `CompositeObservation` holding the latest reading of
  every Sensor by name; a Sensor with no data yet reads as `None`.
- The TurtleBot3's clock Sensor follows **simulation time**, so the dance is the same at
  any real-time factor. Each move lasts its duration to within one step (1/20 s).

## Changing the dance

Edit [clair_agent/config/dance.yaml](clair_agent/config/dance.yaml) or pass your own
file with `dance_file:=/path/to/dance.yaml`:

```yaml
dance:
  - {name: step forward, linear: 0.15, duration: 2.0}   # m/s, seconds
  - {name: spin,         angular: 2.0, duration: 3.14}  # rad/s
  - {name: pause,        duration: 0.5, repeat: 2}
```

Two shapes are ready to run, a square and a triangle with 0.6 m sides:

```bash
scripts/run_mvp.sh dance_file:=$PWD/clair_agent/config/square.yaml
scripts/run_mvp.sh dance_file:=$PWD/clair_agent/config/triangle.yaml
```

They are driven by time only, so the robot can end a few centimetres from where it started.

## Tests

```bash
cd clair_agent && python3 -m pytest test        # no ROS or simulator needed
```

The tests drive the Agent with a fake Driver and clock and cover the full
State → Policy → Action → Skill → Driver path, planning again, velocity clamping, cancellation, repeat
runs, failure reporting, choreography parsing and the Robot bundle.
`test_ros_wiring.py` needs ROS: it checks that every robot and planner listed in
`main.py` builds, and runs in CI's ROS 2 build job (it is skipped without ROS).

## Development workflow

Work follows GitFlow: branch off `develop` as `feature/<what-you-do>` (or
`bugfix/<name>`), pull `develop` before merging, and open a pull request back into
`develop`. Every push and pull request is checked by CI (`.github/workflows/ci.yml`);
a merge into `main` runs CD (`cd.yml`): it repeats every CI check and then publishes a versioned
GitHub Release containing a source archive (the version comes from `clair_agent/package.xml`;
nothing is installed anywhere). If that version is already released, nothing is published and
the run shows a warning, so bump the version in the release or hotfix branch.

Set up the local checks once, from the repository root:

```bash
python3 -m pip install -r requirements-dev.txt
pre-commit install
```

Commits then run flake8, shellcheck, YAML and Python syntax checks, the
architecture layering check ([scripts/check_architecture.py](scripts/check_architecture.py)) and require the
commit message to name a GitHub issue and an easyBacklog story ID, for example
`Refs #74 CI-1`, or `[B3]` for a backlog story in the theme-letter form
([scripts/check_commit_message.py](scripts/check_commit_message.py));
pushes also run the unit tests. CI applies the same message rule to every commit pushed to a work branch or opened in a PR
into `develop`. Run everything by hand with `pre-commit run --all-files`.

The full workflow rules are in [AGENTS.md](AGENTS.md). It is written for the team and is
also loaded automatically by AI coding agents (Codex, Copilot, Cursor); `CLAUDE.md` is a
one-line pointer that makes Claude Code load the same file. Both are project files, not
personal workspace settings.

## Next

The POC (pick and place with a simulated UR arm) adds manipulation Actions, Skills
and an arm Driver on the same core classes. It is not started.

## License

Copyright 2026 Technion Research and Development Foundation Ltd. Licensed under the
[Apache License, Version 2.0](LICENSE); see [NOTICE](NOTICE). Redistributions must include a
copy of the license, keep copyright and attribution notices (including the contents of NOTICE),
and mark files you changed.
