# F20 — `dm` is the front door for running the robot

**Priority**: Medium

**Date Created:** 2026-12-12

**Done:** no

**Tasks File Created:** yes

**Tests Written:** yes

**Test Passing:** yes

**Description**: Every normal run starts with `dm <target>`: the station, the
sim, an explore run on the robot. Each run target is one line that calls
`bl`. **The launch files stay, and `bl` still works by hand.** `dm help` is
the one place that says what can be run, on which computer, with which
options.

### Why

**The user** (2026-12-12): "I want to think about making it the master entry
point for running the robot. previously i had made a decision to have
straight lanching of nodes be bl and other things in make. But now I think
make's ability to answer help is better than the bl approach. typical needs
would be launch the station on vm, run a sim on vm, launch an explore run on
real robot, launch nav2 on an existing map. crosscutting maybe would be to
enable to sound logging of whats going on; enable all the buttons on the
pad."

A target can also do what a bare `bl` cannot: source the workspace, refuse on
the wrong computer, and catch a misspelt option.

### Decided by the user (2026-12-12)

| Question | Answer |
|---|---|
| Is `dm` the front door, with `bl` underneath? | "yes" |
| Should a target refuse on the wrong computer? | "yes" |
| What "sound logging" means | "when surveying for example it says 'going for target 3'": spoken announcements. dome_nav's announcer does this today. |
| Pad keys: F18 first, and no `PAD` option here | "ok" |
| The help screen below | "help is accepted" |
| Unknown option, wrong computer and missing option: each stops with one line | "OK", each |
| `VOICE=1` turns the microphone on too for now, and the help says so | "ok" |
| `DOME_MODE` unset | "Add them to bashrc_robot and bashrc remote in rosutils". Both files already set it; a run target without it stops. |
| The spec and style-guide lines | "Agreed" |
| `nav`: dome_nav's TF36.3 first | "Ok"; its place in the rank file is not chosen |

**The accepted screen also settles** the names `go` and `sim-go`, `semantic`
in the list, `ARGS`, and F19's folds of the old targets.

**Every open decision below is now settled,** as recommended.

### The `dm help` screen

**Accepted by the user, 2026-12-12.**
As seen on the robot:

```
DOME   dm <target> [OPTION=value ...]        this computer: robot

On the robot (base must be up: dm base-log)
  explore       Get ready to map a new space: slam, Nav2, the explorer
                    dm explore MAP=kitchen
  semantic      Map and label what the camera sees: slam, vision, semantic map
                    dm semantic MAP=kitchen
  go            Start exploring. THE ROBOT MOVES.
  maps          List the saved maps

On the VM
  station       The map page with drive arrows, the LLM, the pad's keys
  sim           The whole stack in Gazebo, on ROS domain 42
                    dm sim WORLD=house MAP=house1 [GUI=1]
  sim-go        Start exploring in the sim
  replay        Replay a bag on the map page
                    dm replay BAG=~/.dome/bags/viz01

Options on explore and semantic
  VOICE=1       Say what is going on: "Goal 3, 1.2 meters", "Goal 3 reached"
  ARGS="..."    Anything else, passed to bl: ARGS="--foxglove True"

The robot's boot service (robot only, sudo)
  base-restart  Restart base, e.g. after a pull and rebuild
  base-stop     Stop base until base-restart or the next boot
  base-log      Say whether base is running, then follow its log
  base-install  Once per robot: install and start the service
  check-cmd-vel With base up: check that twist_mux alone publishes /cmd_vel

The repos (either computer)
  pull          git pull every DOME package and ~/rosutils; clone what is missing
  status-repos  Fetch, then print CLEAN or DIRTY for each repo
  backlog       Print the stack's open work, ranked items first
  test          Run one package's tests: dm test PKG=dome_nav

Not yet: nav (drive on a saved map). It waits on dome_nav F36's TF36.3.
```

> **Note, 2026-12-14:** F21 (`F21-dm-nav2-and-slam.md`) adds `slam` and
> `save-map`, and changes the last line to *Not yet: nav2 ... F21's TF21.4*:
> `nav2` locates by slam_toolbox, so it no longer waits on TF36.3.

On the VM the first line says `remote`.

### What changes

- **New run targets:** `explore`, `semantic`, `go`, `maps`, `station`.
  `sim` is unchanged. Each echoes the `bl` command it runs, so what starts
  is never hidden.
- **A required option that is missing stops the target** with one line, as
  `test` does for `PKG` today.
- **An unknown option stops the target.** Make ignores `MPA=kitchen`
  silently; the Makefile checks every option given against the list it
  knows and prints `Unknown option MPA`.
- **A target on the wrong computer stops** with one line naming the right
  one. It reads `DOME_MODE` (`robot` or `remote`), which `~/rosutils` sets.
- **`VOICE=1` speaks without listening:** the announcer and `speech_output`,
  no microphone. That needs a launch change, since `--voice True` starts
  `voice_input` too. See *Order*.
- **The make list is settled here**, not in F19: the folds F19 proposed
  (`clone` into `pull`, `base-start` into `base-restart`, `base-status` into
  `base-log`, `viz-view`/`viz-drive`/`viz-stop` dropped, `viz-replay` to
  `replay`) are in the draft screen.
- **The README's *Running the robot*** is rewritten around `dm`.

### Not in this feature

- **`nav`.** Nothing in dome2 starts Nav2 on a saved map, and dome_nav has no
  `localization` unit until TF36.3. The old `robot_nav.launch.py` needs a
  `basement1` map that is not on the robot.
- **`PAD=1`.** F18 puts voice in base, and perhaps `dome_control`; the pad's
  Joke and Status keys then work from boot. Until then they need
  `bl dome2 pad.launch.py` on the robot and `dm station` on the VM.
- **A saved default for an option.** A stored setting would change what
  `dm explore` starts with nothing on screen saying so.
- **Voice in the sim.** `vm_sim.launch.py` has no voice argument.

### Order: F18, F19 and F16

| Feature | Still owns | What F20 changes in it |
|---|---|---|
| F19 | Part 1 (package launch files named for what they start, no `--unit`) and Part 2 (dome2's activity files) | Part 3, the make list, moves here, with TF19.5 and TF19.0's decision 6. Its rule "`bl` starts nodes; `make` does everything else" is reversed. |
| F18 | Voice in base, and whether `dome_control` joins it | Nothing. It is why there is no `PAD` option. |
| F16 | `dm` itself; its VM demo (TF16.6) is still open | Its out-of-scope line "Replacing `bl`, or wrapping launch commands" is reversed. |

- **F20 needs neither F18 nor F19 first.** The activity files it calls
  (`explore`, `semantic`, `station`, `vm_sim`) keep their names in F19.
- **`VOICE=1` is the one overlap.** Speech without the microphone needs
  either F19's `speak` file or F18's voice in base. With F18 done, `VOICE=1`
  only adds the announcer. The order is an open decision.

### Lines elsewhere that need the user's agreement

- **`spec.md`, *Launch files*:** "Where a file is run is the operator's
  choice... dome2 does not check it." The wrong-computer check, which the
  user approved, changes this for `dm` targets. `bl` by hand stays unchecked.
- **`spec.md`, *One entry point*:** lists the `viz-*` targets; it would list
  the run targets.
- **`.claude/style_guide.md`, *Makefile*:** "Applies to non-ROS 2 projects
  only. A ROS 2 package... needs no Makefile." It needs a sentence excepting
  a stack's lead repo. It is a `j3` kit file, so the edit is the user's.
- **`Makefile` line 7:** "Launches stay with `bl`, except the sim".

### Open decisions (TF20.0)

1. **The help screen above.** *Settled 2026-12-12:* accepted.
2. **`VOICE=1` leaves the microphone off.** *Recommended:* yes.
3. **Which feature makes that launch change.** *Recommended:* until F18 or
   F19 lands, `VOICE=1` runs `--voice True`, microphone included, and the
   help line says so; no extra launch change here. The accepted screen does
   not mention the microphone, so this would add a few words to it.
4. *Settled by the accepted screen; `go` became `explore-start` on 2026-12-13 (user).* **`go` and `sim-go`**, renaming `sim-explore`. The explore launch only
   gets ready; the robot waits for a goal. *Recommended:* these names.
   The alternative is `explore-go` beside `sim-explore`.
5. *Settled by the accepted screen.* **`semantic` in the short list.** The user's four needs did not name it.
   *Recommended:* include it.
6. *Settled by the accepted screen.* **`ARGS="..."`** as the way to reach other `bl` arguments.
   *Recommended:* yes. **Its spelling is not checked by anyone:** better_launch
   accepts unknown arguments and ignores them (TF20.1).
7. **With `DOME_MODE` unset** (a script, an agent's shell): *recommended:*
   the run targets stop and say to set it.
8. **`nav`:** approve dome_nav's TF36.3 as its prerequisite and place it in
   the rank file; the target is then a small follow-on feature.
   *Recommended:* yes.
9. **The spec and style-guide lines** above.
10. *Settled by the accepted screen.* **F19's folds** of the old targets, as in the draft screen.

## How to Demo

**Setup**: both computers pulled and built; `~/rosutils` pulled, and a new
terminal opened; base running on the Pi. The robot in free space for step 4.

**Steps**:

1. Pi and VM, from `~`: `dm help`.
2. Pi: `dm station`. VM: `dm explore MAP=f20`.
3. Pi: `dm explore MPA=f20`, then `dm explore`.
4. Pi: `dm explore MAP=f20 VOICE=1`; in a second terminal, `dm explore-start`.
5. VM: `dm station`.
6. VM: `dm sim WORLD=house MAP=f20sim`, then `dm sim-go`.

**Expected output**:

1. The settled screen, saying `robot` on the Pi and `remote` on the VM.
2. Each refuses with one line naming the right computer. Nothing starts.
3. `Unknown option MPA`, then a line asking for `MAP`. Nothing starts.
4. The `bl` line is echoed, slam, Nav2 and the explorer start, and the robot
   says each goal as it explores.
5. The map page, the LLM node and the pad's button node start.
6. The sim runs and explores, as before.

## Process Gate

After creating this feature file and the corresponding task file, **stop and present the plan to the user**. Do not write any code or content until the user gives explicit approval to proceed.
