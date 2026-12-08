# F15 — A stack-wide backlog, ranked in one place

**Priority**: Medium

**Date Created:** 2026-12-06

**Done:** yes

**Tasks File Created:** yes

**Tests Written:** yes

**Test Passing:** yes

**Description**: One list of all open work in the DOME stack, with **one
ranking**. `make backlog` prints it. Only the ranking is kept by hand;
everything else is read from the packages each time.

## Why

Priority lives in each package's `current.md`, ranked inside that package
only. Nothing ranks one package's work against another's.

On 2026-12-06 the stack had 35 open features and 25 open issues across ten
packages. The same work appeared in several lists: the slam run was item 1
in both dome2 and dome_nav; the `/intent` stop was dome_mission F08,
dome_control F19 and dome2 F02.

## What is built

- **`stack/backlog-rank.md`**, committed, edited by hand. An ordered list of
  IDs such as `dome_nav/I33`. It may also hold plain lines for work with no
  feature or issue file: a decision, a robot run.
- **`make backlog`**, which only reads. For every package in
  `stack/packages.yaml` it scans `process/03-features/notdone/` and
  `process/05-issues/open/`, and prints:
  1. the ranked items, in the rank file's order;
  2. every other open item, unranked, grouped by package;
  3. mismatches: ranked IDs that are no longer open, and open items that
     are new since the rank file was last changed.
- **Nothing generated is stored.** The list can't go stale; only the rank
  file changes, when priorities change or a ranked item closes.

## IDs

An item's ID is its package and its number in that package: `dome_viz/F08`,
`dome_nav/I33`. Numbering inside each package stays as it is.

## Process changes

- **The rank file is the only cross-package ranking.** Each package's
  `### Next` list gives up its own order and points to it (decided
  2026-12-06).
- **A feature that spans packages is filed in dome2**, as F14 was.
- `/start` in any package shows the ranked section and the mismatches.
- `/close-feature` and `/checkpoint` run the mismatch check, and propose
  removing a ranked line whose item has closed. The user approves it.
- The rule is in the `j3` kit's `.claude/process.md`, under a new concept,
  *larger projects*: several repos, one lead repo, a rank file and a
  backlog command (decided 2026-12-06). Each DOME package's CLAUDE.md names
  dome2 as the lead repo.
- Unranked items that became open after the rank file last changed are
  marked `[new]` (decided 2026-12-06).

## Out of scope

- Moving existing features or issues into dome2.
- Merging the `dome_*` repos (dome_mission's `repo-consolidation.md`). This
  feature works with or without it.
- Size estimates, a stored "seen" list.
- Fetching from the remotes. The list shows the local checkouts.

## Spec

The spec's *Cross-package operations* names three tools. This adds a
fourth; TF15.4 updates the spec.

## How to Demo

**Setup**: every DOME package checked out under `~/ros2_ws/src`. No ROS
nodes are needed; nothing is launched.

**Steps**:
1. Pi or VM: `cd ~/ros2_ws/src/dome2 && make backlog`.
2. Move a line in `stack/backlog-rank.md` and run it again.
3. Add an ID to the rank file whose feature is in a `done/` folder, and run
   it again.
4. Start a session in another package (say dome_nav) and run `/start`.

**Expected output**:
1. The ranked items in order, then every other open feature and issue by
   package. The counts match the folders.
2. The order follows the file.
3. That ID is reported as no longer open.
4. `/start` shows the same ranked section.

## Process Gate

After creating this feature file and the corresponding task file, **stop and present the plan to the user**. Do not write any code or content until the user gives explicit approval to proceed.
