# TF17 The rest of the stack in sim: mission, vision and voice, for Feature F17

**Date Created:** 2026-12-09

## Status

| Step | Title | Status |
|---|---|---|
| TF17.0 | Survey the three packages for sim, settle the decisions | not done |
| TF17.1 | A pose source for mission in sim | not done |
| TF17.2 | Mission in sim: an intent drives the robot and reports | not done |
| TF17.3 | A camera and objects in the world | not done |
| TF17.4 | Detections in sim | not done |
| TF17.5 | The semantic map in sim | not done |
| TF17.6 | Voice in sim: LLM and speech, turns fed in | not done |
| TF17.7 | One command for every stage | not done |
| TF17.8 | Write the F17 test suite | not done |
| TF17.9 | End-to-end demo on the VM | not done |

## TF17.0 — Survey the three packages for sim, settle the decisions

**Description**:

- Read what `dome_mission`, `dome_vision`, `dome_semantic` and `dome_voice`
  need at startup: their topics, their parameters, and every piece of
  hardware they touch. Write down which of those a sim can supply.
- Check the VM for what is installed: the `ros_gz` camera bridge, and
  whatever the detection decision needs.
- Settle F17's four decisions with the user: mission's pose source, where
  sim detections come from, how believable they must be, and how much of
  voice belongs in sim.

Record the results here.

**No code before this step is approved.**

**Test**: none — a survey and decisions.

## TF17.1 — A pose source for mission in sim

**Description**: Apply TF17.0's pose decision, so `mission_node` has the
pose it subscribes to. This closes or advances dome_mission/I02, whose
changes are committed in that package.

**Test**:

- **Manual on the VM:** `/amcl_pose` (or its replacement) publishes, and
  `mission_node` starts without warning about a missing pose.
- **Automated:** deferred to TF17.8, since it needs the sim running.

## TF17.2 — Mission in sim: an intent drives the robot and reports

**Description**: Add `dome_mission` to the sim launch as its own stage, so
a go-to intent drives the sim robot to a pose and reports the outcome.

**Test**: manual on the VM. An `/intent` moves the robot and the mission
reports a result; a `stop` intent ends the motion.

## TF17.3 — A camera and objects in the world

**Description**: Add a camera sensor to the sim robot model and its bridge,
and put objects in the Gazebo world for it to see.

- The sensor goes in whichever model TF06.2 settled on, not in a new copy.
- The objects go in a `dome_nav` world, committed there.

**Test**:

- **Automated:** the sim model parses and declares the camera sensor and
  the frames the bridge needs.
- **Manual on the VM:** the image and depth topics publish, and an object
  is visible in them.

## TF17.4 — Detections in sim

**Description**: Apply TF17.0's detection decision, so detections publish
on the same topics and in the same messages that `dome_vision` publishes on
the robot — whichever source produces them.

**Test**:

- **Automated:** a detection message from the sim source validates against
  the same schema as the robot's, so consumers cannot tell them apart.
- **Manual on the VM:** an object in the world appears as a detection with
  a plausible range.

## TF17.5 — The semantic map in sim

**Description**: Add `dome_semantic` as a stage, recording targets from
TF17.4's detections, and show them on the map page.

**Test**: manual on the VM. Driving past an object records a target once,
and the page shows it in the right place. Watch for duplicates along one
line of sight (dome_semantic/I01).

## TF17.6 — Voice in sim: LLM and speech, turns fed in

**Description**: Add the LLM node and speech output as a stage, with turns
fed in rather than spoken, per TF17.0's scope decision. No microphone is
assumed.

**Test**: manual on the VM. A fed-in turn produces an `/intent` that the
mission stage acts on, and speech plays on the VM.

## TF17.7 — One command for every stage

**Description**: Make every F06 and F17 stage selectable from the one dome2
sim launch, following F06's launch shape. Update the README's launch table
and `stack/launch_inventory.md`.

**Test**:

- **Automated:** F05's convention test covers the launch; a test that every
  stage named in the README exists as a selectable stage.
- **Manual:** each stage starts alone, and all of them start together.

## TF17.8 — Write the F17 test suite

**Description**: Collect and finish F17's automated tests in dome2: the sim
model's camera test, the detection-schema test, and the launch's stage
tests. Run them with `/usr/bin/python3 -m pytest`.

**Test**: this task is the test suite.

## TF17.9 — End-to-end demo on the VM

**Description**: Run F17's demo by hand — explore, record an object, then
go to it by name, all in sim. Record the commands and results in the
feature file.

**Test**: manual only. It needs Gazebo and a browser.
