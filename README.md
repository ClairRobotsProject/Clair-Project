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

- **Research code needs no ROS.** Policies, Actions and Observations are plain Python;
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

After each dance, `run_mvp.sh` asks whether to dance again: yes puts the robot back at
its start pose and repeats, no closes Gazebo. Ctrl-C stops the robot and closes Gazebo.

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
ros2 launch clair_agent tb3_dance_fortress.launch.py start_agent:=false

# Terminal 2: the dance Agent
source /opt/ros/humble/setup.bash && source install/setup.bash
ros2 launch clair_agent dance.launch.py
```

Or both in one command:

```bash
ros2 launch clair_agent tb3_dance_fortress.launch.py
```

Press Ctrl-C at any time; the Agent stops the robot before it exits.

### Launch arguments

| Argument | Default | Meaning |
| --- | --- | --- |
| `model` | `$TURTLEBOT3_MODEL` or `burger` | `burger`, `waffle` or `waffle_pi`; sets the velocity limits |
| `dance_file` | `config/dance.yaml` | Choreography to perform |
| `runs` | `1` | Perform the dance this many times, resetting the robot's pose in between |
| `use_camera` | `false` | Attach the RGB camera Sensor (`waffle_pi`) |
| `shutdown_when_done` | `false` | Close the simulation when the dance ends |
| `headless` | `false` | Fortress launch only: no Gazebo window |
| `start_agent` | `true` | `false` starts only the simulation, without the Agent |

## Simulators

| Launch file | Simulator | Robot model | Needs |
| --- | --- | --- | --- |
| `tb3_dance.launch.py` | Gazebo Classic 11 | Official ROBOTIS TurtleBot3 | `turtlebot3_gazebo` |
| `tb3_dance_fortress.launch.py` | Gazebo Fortress | Stand-in with Burger wheel geometry | `ros_gz_sim`, `ros_gz_bridge` |

Both expose `cmd_vel`, `odom` and `/clock`, so the Agent code is identical. The
Fortress stand-in ([worlds/dance_floor.sdf](clair_agent/worlds/dance_floor.sdf)) is
a box on two wheels with the Burger's wheel radius and separation; it is not the
ROBOTIS model.

In Fortress the between-runs reset moves the robot back to the origin but does not
zero its wheel odometry, so logged poses keep accumulating across runs.

The Fortress window opens with a close-up camera on the robot. To change the view, edit `<camera_pose>` in `clair_agent/config/gui.config` (x y z roll pitch yaw).

## How the dance maps onto the architecture

```
ScriptedDancePolicy --Action--> Agent --execute--> BaseMotionSkill --set_velocity--> TurtleBot3Driver --cmd_vel--> Gazebo
        ^                         |
        +------Observation--------+<------ OdometrySensor / RGBCamera <---- odom, camera/image_raw
```

| Architecture element | Class | File |
| --- | --- | --- |
| Agent | `Agent` | `clair_agent/core/agent.py` |
| Policy | `Policy` → `ScriptedDancePolicy` | `core/policy.py`, `policies/dance_policy.py` |
| Action | `Action` → `BaseMotionAction` → `DriveAction`, `RotateAction`, `ArcAction`, `StopAction` | `core/action.py`, `actions/base_motion.py` |
| Skill | `Skill` → `BaseMotionSkill` | `core/skill.py`, `skills/base_motion_skill.py` |
| Driver | `Driver` → `DifferentialDriveDriver` → `TurtleBot3Driver` | `core/driver.py`, `drivers/` |
| Sensor | `Sensor` → `OdometrySensor`, `RGBCamera` | `core/sensor.py`, `sensors/ros_sensors.py` |
| Observation | `Observation` → `OdometryObservation`, `RGBObservation` | `core/observation.py`, `sensors/observations.py` |

`clair_agent/core`, the actions and the policy import no ROS code. Only
`TurtleBot3Driver`, the ROS sensors and `nodes/dance_node.py` do, and
`TurtleBot3Driver` is the only place that publishes `cmd_vel`.

Decisions taken where the design document left a choice open:

- `Skill.execute` **blocks** until the action completes, fails or is cancelled, and
  returns an `ExecutionResult` (`succeeded`, `cancelled`, `failed`).
- An Agent holds **one** Policy. `Policy.get_action` returning `None` ends the run.
- The Agent hands the Policy a `CompositeObservation` holding the latest reading of
  every Sensor by name; a Sensor with no data yet reads as `None`.
- Durations follow **simulation time**, so the dance is the same at any real-time factor.

## Changing the dance

Edit [clair_agent/config/dance.yaml](clair_agent/config/dance.yaml) or pass your own
file with `dance_file:=/path/to/dance.yaml`:

```yaml
dance:
  - {name: step forward, linear: 0.15, duration: 2.0}   # m/s, seconds
  - {name: spin,         angular: 2.0, duration: 3.14}  # rad/s
  - {name: pause,        duration: 0.5, repeat: 2}
```

## Tests

```bash
cd clair_agent && python3 -m pytest test        # no ROS or simulator needed
```

The tests drive the Agent with a fake Driver and clock and cover the full
Policy → Action → Skill → Driver path, velocity clamping, cancellation, repeat
runs, failure reporting and choreography parsing.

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
