# F25 — The backlog ranks ten future features, and no issues

**Priority**: Medium

**Date Created:** 2026-12-18

**Done:** no

**Tasks File Created:** yes

**Tests Written:** no

**Test Passing:** no

**Description**: The stack backlog becomes the user's high-level priority
list of future features (user, 2026-12-18). It changes F15's backlog.

## What changes

- **The rank file holds features only.** No issue blocks. Issues are
  technical debt, and each package tracks its own in its `current.md`.
- **The rank file holds at most 10 blocks.** A feature not among them is
  unranked; `make backlog` still lists it by package.
- **`make backlog` prints no issues anywhere.** `dome2/backlog.py` stops
  reading `process/05-issues/open/`. The first line counts features only.
- **The tool checks both rules.** An issue ID in the rank file, or an 11th
  block, is a `CHECK` line. It is not an error: the rest still prints.

## What stays

- The four lines of a block (`Kind`, `What`, `Why`, `Now`), the numbered
  table, the `[new]` mark and the other `CHECK` lines.
- **Only the user ranks.** The ten blocks kept at the start are the first
  ten features in the order of 2026-12-17; the user changes them from there.

## What follows from it

- The spec's *Stack backlog* paragraph, the rank file's header, and the
  *larger projects* section of `.claude/process.md` say "features and
  issues" today. Each is updated.
- `Kind: fix` has no use in a list of features. TF25.0 settles it.

## Out of scope

- How a package lists its own issues. That stays as it is.
- An order among issues across packages. There is none after this.

## How to Demo

**Setup**: the dome2 checkout on any computer, with the sibling packages
beside it.

**Steps**:
1. `make -C ~/ros2_ws/src/dome2 backlog`
2. Add an issue block (`### dome2/I02`) to `stack/backlog-rank.md`, run it
   again, then take the block out.
3. Add an 11th feature block, run it again, then take the block out.

**Expected output**: step 1 prints a table of at most 10 rows, all
features, then the other open features by package, and no issue anywhere.
Step 2 adds a `CHECK` line naming the issue. Step 3 adds a `CHECK` line
saying the rank file has 11 blocks, over the limit of 10.

## Process Gate

After creating this feature file and the corresponding task file, **stop and present the plan to the user**. Do not write any code or content until the user gives explicit approval to proceed.
