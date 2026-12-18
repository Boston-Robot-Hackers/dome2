# TF25 Tasks for Feature F25: the backlog ranks ten future features, and no issues

**Date Created:** 2026-12-18

## Status

| Step | Title | Status |
|---|---|---|
| TF25.0 | Settle the open decisions | done (2026-12-18) |
| TF25.1 | Prototype the printout by hand | done (2026-12-18) |
| TF25.2 | Cut the rank file to ten features | done (2026-12-18) |
| TF25.3 | `backlog.py`: no issues, two new checks | done (2026-12-18) |
| TF25.4 | The rules text: spec, process.md, skills | done (2026-12-18), but the `j3` kit's copy is not changed |
| TF25.5 | Tests | done (2026-12-18), 21 pass |

## TF25.0 — Settle the open decisions

**Description**: Three questions for the user, each with a proposal.

- **`DECIDE` and `RUN` blocks.** The rank file allows a block with no
  feature file. None exists today. *Proposal:* remove them, so every block
  is a feature.
- **`Kind`.** Today `new`, `finish`, `fix` or `tooling`. *Proposal:* keep
  the line and drop `fix`; dome_mission/F08 becomes `finish`.
- **Which ten.** *Proposal:* the first ten features in the order of
  2026-12-17: dome_nav/F36, dome2/F21, dome_nav/F55, dome_nav/F53,
  dome_nav/F41, dome_mission/F04, dome_mission/F07, dome_mission/F06,
  dome2/F23, dome_mission/F08.

**Test**: none; these are decisions.

**Decided (user, 2026-12-18):** all three proposals. The unranked list is
printed in full.

## TF25.1 — Prototype the printout by hand

**Description**: Write the new `make backlog` output by hand from today's
real items: the first line, the table of ten, the unranked features (about
48) by package, and the two new `CHECK` lines. Change it with the user
until it is settled. The unranked list gets much longer, so its layout is
the part to look at.

**Test**: none; the user approves the prototype.

## TF25.2 — Cut the rank file to ten features

**Description**: In `stack/backlog-rank.md`, delete the 14 issue blocks and
every feature block after the tenth. Rewrite the header: features only, at
most ten, issues live in each package.

**Test**: checked by running `make backlog`: ten rows, no `CHECK` line.

## TF25.3 — `backlog.py`: no issues, two new checks

**Description**: In `dome2/backlog.py`:

- `ITEM_FOLDERS` keeps only `03-features/notdone`; the first line of the
  output counts features only.
- A ranked heading that is an issue ID gives the `CHECK` line
  `an issue is ranked: <ID>`, and no "ranked but not open" line.
- More than 10 blocks gives the `CHECK` line
  `<N> ranked, over the limit of 10`. The limit is one named constant.
- What TF25.0 decides for `DECIDE`/`RUN`.
- The module docstring.

**Test**: will check that an open issue file appears nowhere in the output
and in no count; that a ranked issue ID gives its `CHECK` line; that 11
blocks give the limit line and 10 give none.

## TF25.4 — The rules text: spec, process.md, skills

**Description**: Update what describes the old behaviour:

- `process/02-doc/spec.md`, *Stack backlog*.
- `.claude/process.md`, *larger projects*: the rank file is ten features;
  an item's ID is `<repo>/<FNN>`; each repo's `current.md` lists its own
  open issues. **This file comes from the `j3` kit**, so the change is
  also proposed there, or dome2's copy drifts from it.
- Any of `/start`, `/close-feature` and `/checkpoint` that mentions ranked
  issues.
- `process/02-doc/current.md` and `notes.md`, where they call an issue
  ranked.

**Test**: not feasible; these are documents. Checked by a grep for
"feature and issue" and "issues" near "backlog" or "rank".

## TF25.5 — Tests

**Description**: In `test/test_backlog.py`, write the tests named in
TF25.3, and correct the existing ones that put an issue in the rank file
or expect one in the output. Run with `uv run pytest test/test_backlog.py`
(no stack may be up).

**Test**: the file passes.
