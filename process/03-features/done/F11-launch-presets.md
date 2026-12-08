# F11 — Launch presets, and strict checking of presets and options

**Priority**: High

**Date Created:** 2026-12-02

**Done:** yes

**Tasks File Created:** yes

**Tests Written:** yes

**Test Passing:** yes (dome2 222 passed, 9 skipped; robot and VM runs passed 2026-12-04)

**Description**: Starting a common run means remembering a list of
subsystem prefixes, which half goes on which machine, and which runs need
`--map_name`. This feature adds named *presets* for the common runs and makes
the launchers refuse a wrong selection instead of quietly skipping it.

Source: the architect analysis of 2026-12-02 (in that session's transcript).

## What changes

### Presets

- **One `PRESETS` table** in `dome2/launch_options.py`. Each preset has a
  robot half and a remote half; either may be empty.
- **`--preset "<names>"`** on both `robot.launch.py` and `remote.launch.py`.
  The operator types the same names on both machines and each launcher takes
  its own halves. Placement is fixed by the table, so a preset can't start a
  node twice.
- **Presets compose.** `--preset` takes a space-separated list; the selection
  is the union of each preset's half for this machine. A subsystem named by
  two presets starts once.
- **Two kinds of preset: *activity* and *service*.** An activity is what the
  robot is doing (explore, semantic mapping). A service is orthogonal to it
  (voice, the map view, Foxglove, battery telemetry). They are combined, not
  multiplied: there is no `explore-with-voice`. Help and error output list
  the two kinds separately.
- Services may be run in their own launch and left up while the activity is
  restarted. Across two launches on one machine nothing guards against a
  double start, as today.
- **Nothing is on by default.** Only what is named starts.
- A preset name may be shortened to any unambiguous prefix, like an option.
- **`--options` stays** for à-la-carte runs. Given with `--preset`, its
  subsystems are added to the presets'.
- When the selection for this machine comes out empty, the launcher says so
  and starts nothing.

### Strict checking

- **A wrong or ambiguous preset name prints the allowed presets and starts
  nothing.**
- **A wrong or ambiguous option token prints the allowed subsystems for that
  launcher and starts nothing.** Today such a token is logged and skipped,
  and the rest of the run starts.
- All bad tokens are reported in one message, not just the first.
- **A subsystem that needs `--map_name` fails before anything starts** when
  it is missing. Which subsystems need it is read from their launch files in
  TF11.4, not assumed.
- **`voice` on the remote computer fails before anything starts when
  `ANTHROPIC_API_KEY` is unset**, (TF11.5: the LLM node takes the key only from the environment).
- Running with no selection at all lists both the presets and the subsystems
  (F04's message, extended).

### Vocabulary

- Operator-facing text in dome2 uses one word, *subsystem*. "Unit" stays only
  where it names dome_nav's own `--unit` argument.

## Presets

Names approved by the user on 2026-12-02.

| Kind | Preset | Robot | Remote | Needs `--map_name` |
|---|---|---|---|---|
| activity | `pad` | `d c vo p` | `vo p` | no |
| activity | `explore` | `d sl n e` | — | yes |
| activity | `explore-split` | `d sl n` | `e` | yes |
| activity | `semantic` | `d b sl vi se` | — | yes |
| activity | `dev` | `d c vi` | — | no |
| activity | `drivers` | `d` | — | no |
| service | `voice` | `vo a` (speech in and out, nav announcements) | `vo` (LLM node) | no |
| service | `viz` | — | `vi` | no |
| service | `foxglove` | `f` | — | no |
| service | `battery` | `b` | — | no |

**`pad` carries voice itself**, because button A needs the LLM. The other
activities carry no services.

`explore` is a prefix of `explore-split`, so the name `explore` would only
ever match by being exact. The resolver treats an exact name as a match
before trying prefixes.

## Decisions (user, 2026-12-02)

1. **`--profile` is retired.** `--preset` and `--options` are the two ways to
   select subsystems. The spec's interface line changes in TF11.9.
2. **The preset names above are approved.**
3. **dome_nav's `announcer` joins the robot table**, per the placement rule
   in `stack/launch_conventions.md`.
4. **Presets compose, with service presets**, instead of services being on by
   default or having their own flag.
5. **`voice` includes `announcer` on the robot**, so nav events are spoken
   whenever voice is on.
6. **dome_nav F40** (rename `--unit` to `--options`) is out of scope and
   held. It clashes with the convention that targets don't declare `options`.

## Out of scope

- Starting both machines from one command.
- Adding dependencies automatically (`p` pulling in `c`). Presets carry them
  instead.
- Guarding against a double start across two separate launches.

## How to Demo

**Setup**: dome2 built on the Pi and the VM. The robot is on blocks or has
room to move: `drivers` powers the base.

**Steps**:
1. `bl dome2 robot.launch.py --preset bogus`
2. `bl dome2 robot.launch.py --options "d zz v"`
3. `bl dome2 robot.launch.py --preset explore`
4. `bl dome2 robot.launch.py --preset "explore-split voice viz" --map_name f11`
5. `bl dome2 remote.launch.py --preset "explore-split voice viz" --map_name f11`
   (on the VM, with `ANTHROPIC_API_KEY` set)

**Expected output**:
1. Lists the allowed presets; nothing starts.
2. Reports `zz` (unknown) and `v` (ambiguous) together and lists the allowed
   subsystems; nothing starts.
3. Says `--map_name` is required; nothing starts.
4. Drivers, slam, nav2, voice (speech) and the announcer start on the robot.
5. The explorer, the LLM node and viz start on the VM; no node runs on both
   machines.

## Process Gate

After creating this feature file and the corresponding task file, **stop and present the plan to the user**. Do not write any code or content until the user gives explicit approval to proceed.
