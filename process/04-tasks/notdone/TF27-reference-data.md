# TF27 A reference data set on GitHub (F27)

**Date Created:** 2026-12-28

## Status

| Step | Title | Status |
|---|---|---|
| TF27.0 | Decide where the data lives | done (2026-12-28): a new private repo `dome_data`, bags as release files. Created empty 2026-12-28. `TF27-results.md` |
| TF27.1 | Choose the sets | done (2026-12-28): eight sets, about 5 GB, accepted by the user. Open: which empty purposes get a recording. `TF27-results.md` |
| TF27.2 | The layout and the card, agreed from one set | done (2026-12-29): the user agreed the layout and the card (D18). `TF27-results.md` |
| TF27.3 | Record what is missing | not done |
| TF27.4 | Put the sets on GitHub | in part (2026-12-29, the user's D26): `room2` and the new set `object-labels` pushed, release `room2` made, the fetch checked from a fresh clone. The other sets are not made yet. `TF27-results.md` |
| TF27.5 | The fetch command | not done |
| TF27.6 | Spec, README and pointers from the other repos | not done |
| TF27.7 | Write the tests | not done |

- **TF27.0 and TF27.1 are decisions for the user.** Nothing is uploaded
  before both.
- Nothing on the robot is deleted in any step.

## TF27.0 — Decide where the data lives

**Description**: Put the choices before the user with numbers:

- A new data repo in plain git, GitHub release files, or Git LFS. Look up
  GitHub's present limits (a file, a repo, a release file, LFS storage
  and transfer) instead of recalling them.
- What a clone costs in each, and whether one set can be fetched alone.
- Public or private: the pictures show the inside of the user's house.
- The repo's name.

**The user decides.** Creating a repo in the organisation is the user's
act, or done on the user's explicit say.

**Test**: none; a decision.

## TF27.1 — Choose the sets

**Description**: List every bag in `~/.dome/bags/` with its date, length,
size, topics, and which results files in any DOME repo name it. Do the
same for the telemetry folders and the run folders in
`dome_semantic/process/07-runs/`. From that, propose the sets by
purpose, starting from the table in F27, and the total size.

- Say which purposes have no good recording.
- Say which bags no result names; those are candidates for neither the
  set nor, later, for keeping.

**The user decides** the list.

**Test**: none; a survey and a decision.

## TF27.2 — The layout and the card, agreed from one set

**Description**: Make one set by hand, `room2`: its folder, its bag, map,
run folder and telemetry, and its card. The card is something a person
reads, so its form is agreed with the user from this one before the
others are made (`process.md`, *agree the output before building it*).

The card holds: what the recording is; date; room; length; topics and
message counts; what was placed in the room; the start pose if known;
what the set is for; the results that used it; a checksum for each file.

**Test**: none; a prototype for agreement.

## TF27.3 — Record what is missing

**Description**: For each purpose TF27.1 left empty, write a recipe (the
room, what is placed where, the robot's start mark, the commands, how
long) and make the recording with the user at the robot. Record with
`dm bag` if F22 is done by then, so the topics match.

**Test**: none; recordings made at the robot. Each is checked with
`ros2 bag info` against its recipe's topics.

## TF27.4 — Put the sets on GitHub

**Description**: Make each chosen set in the agreed layout and push it to
the place decided in TF27.0. Then, on a second machine, fetch one set by
hand and compare checksums.

Attach `bag/metadata.yaml` to each set's release beside its `.mcap` files,
as well as keeping it in git, so that a downloaded release is a complete
bag (the user, 2026-12-29, D18).

**Test**: none here; the check by checksum is run by hand. The fetch
command's test covers it afterwards.

## TF27.5 — The fetch command

**Description**: One command, by a `dm` target, that fetches a named set
to where the tools read from (`~/.dome/bags/<name>`,
`~/.dome/slam_maps/`, and so on), checks every file against the card,
and lists the sets when given no name. A set already present and whole
is left alone; a local file that differs is reported and not
overwritten.

**Test**: against a small made-up set in a temporary folder: a fetch
puts every file in place; a second fetch does nothing; a damaged file is
reported; a differing local file is not overwritten; an unknown name
gives the list of sets.

## TF27.6 — Spec, README and pointers from the other repos

**Description**: Add to dome2's `spec.md` where reference data is kept
and how it is fetched. Add the command to the README and the `dm` help.
In each repo whose results name a set, add one line to its `notes.md`
saying where the set is. `dome_semantic` F42's task file says its
recordings are on another machine; correct that line.

**Test**: none; documents.

## TF27.7 — Write the tests

**Description**: Write the tests named in TF27.5 and run the suite.

**Test**: the suite passes.
