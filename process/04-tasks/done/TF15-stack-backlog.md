# TF15 — A stack-wide backlog, ranked in one place

**Date Created:** 2026-12-06

Feature: `process/03-features/done/F15-stack-backlog.md`.

## Status

| Step | Title | Status |
|---|---|---|
| TF15.0 | Prototype the list by hand, from real data | done (2026-12-06) |
| TF15.1 | Settle the two process decisions | done (2026-12-06): Next lists defer; rule goes in the `j3` kit as *larger projects*; `[new]` by commit time |
| TF15.2 | Scan the packages for open items | done (2026-12-06); run on the Pi, tests in TF15.7 |
| TF15.3 | Rank file, mismatches, and `make backlog` | done (2026-12-06) |
| TF15.4 | Process text, spec and stack docs | done (2026-12-06) in dome2 and `~/j3` |
| TF15.5 | `/start`, `/close-feature` and `/checkpoint` use it | done (2026-12-06) in `~/j3`, dome2, dome_nav and dome_viz; the other seven packages' `.claude/` is older than the kit and waits for a full sync |
| TF15.6 | Per-package `### Next` lists (if TF15.1 says so) | done (2026-12-06): every package's CLAUDE.md names dome2; the `### Next` lists that had one point to the rank file. dome_nav's `current.md` not touched (another session's edits) |
| TF15.7 | Write the tests | done (2026-12-06): `test/test_backlog.py`, 15 tests; suite 220 passed, 14 skipped on the Pi |
| TF15.8 | Demo | done (2026-12-07): all four steps pass on the Pi; VM not run, accepted by the user on the Pi result |

## TF15.0 — Prototype the list by hand, from real data

**Description**: Before any code, write by hand:

- a first `stack/backlog-rank.md`, ranked from the 2026-12-06 survey of
  every package's `current.md`;
- the text `make backlog` would print for it: ranked section, the rest by
  package, and a mismatch example.

The user rearranges both until they say the format is settled.

**Settled 2026-12-06:** the rank file is one `###` block per item (`Kind`,
`What`, `Why`, `Now`) with a blank line between, because a table is hard to
edit by hand. The printed ranked section is a numbered table. The sample is
in `results/TF15-results.md`. This fixes
the line format, how plain lines (decisions, robot runs) are written, and
how long the ranked section is.

**Test**: none; it is made by hand. TF15.7's tests pin the settled format.

## TF15.1 — Settle the two process decisions

**Description**: Ask the user:

- Do the packages' `### Next` lists drop their own order and defer to the
  rank file? (Recommended: yes.)
- Does the *backlog* rule go into the `j3` kit's `process.md`, or only into
  the DOME packages' copies?

Also settle here how "new since the rank file changed" is decided.
Candidates: an item's `Date Created` against the rank file's last commit
date; or the item file's first commit date. Issues may have no
`Date Created`.

**Test**: none; decisions. Record them in the feature file.

## TF15.2 — Scan the packages for open items

**Description**: A new module (say `dome2/backlog.py`) that, given the
registry and the `src` directory, returns every open item: package, ID,
kind (feature or issue), title, file path.

- Packages come from `stack/packages.yaml`, read the way `stack_ops` reads
  it, not from a `dome*` glob.
- The title is the file's first `#` heading.
- A package that is not checked out is named in the output. One with no
  `process/` folder (the `*_msgs` packages) has no items and is not
  mentioned.

**Test will check**: on a fixture tree, the open features and issues are
found with the right IDs and titles; `done/` and `deferred/` items are not;
a missing package is reported, not an error.

## TF15.3 — Rank file, mismatches, and `make backlog`

**Description**:

- Parse `stack/backlog-rank.md`: ordered IDs and plain lines.
- Print the ranked items in order, then the unranked ones by package, in
  the format TF15.0 settled.
- Report ranked IDs with no open item, and new items (TF15.1's method).
- Add `make backlog` to dome2's Makefile. It writes no file.

**Test will check**: the output order follows the rank file; a ranked ID
whose item is closed is reported; an unranked item is listed under its
package; a plain line is printed unchanged; running it changes no file.

## TF15.4 — Process text, spec and stack docs

**Description**:

- `.claude/process.md`: a short *backlog* section (where TF15.1 says), with
  the rule that cross-package features are filed in dome2.
- `process/02-doc/spec.md`, *Cross-package operations*: add `make backlog`.
- `stack/README.md`: point to the rank file and the command.
- `README.md` and `make help`.

**Test**: not feasible for prose. `test_stack_registry.py` already checks
the spec and README tables; run it.

## TF15.5 — `/start`, `/close-feature` and `/checkpoint` use it

**Description**: Change the three skills so that:

- `/start` runs `make -C ~/ros2_ws/src/dome2 backlog` and shows the ranked
  section and mismatches;
- `/close-feature` and `/checkpoint` run it and, if the closed item is
  ranked, propose removing its line.

The skills live in each package's `.claude/`, copied from the kit, so where
the change is made follows TF15.1. If F16 lands first, the call is
`dm backlog`.

**Test**: not feasible; skills are prompts. Checked by running `/start` in
two packages (TF15.8).

## TF15.6 — Per-package `### Next` lists (if TF15.1 says so)

**Description**: In each package's `current.md`, replace the ranked
`### Next` list with an unordered one and a pointer to the rank file.
dome2's own `current.md` first; the other packages as each is next worked
on, not in one sweep.

**Test**: not feasible; prose in other repos.

## TF15.7 — Write the tests

**Description**: `test/test_backlog.py`, covering what TF15.2 and TF15.3
say their tests check, on a fixture tree under `tmp_path`. No ROS, no
network, no real package folders.

## TF15.8 — Demo

**Description**: Run the feature file's *How to Demo* on the Pi and on the
VM. Record the counts and any mismatch found.
