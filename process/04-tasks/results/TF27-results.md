# TF27 results: a reference data set on GitHub

## TF27.0 — Where the data lives (2026-12-28)

**Decided by the user (2026-12-28):** a new data repo, **private**, named
`dome_data`, with the bags as release files.

GitHub's limits, read from its documentation
on 2026-12-28:

| | A file | In all | Transfer |
|---|---|---|---|
| Plain git | warning over 50 MiB, **blocked over 100 MiB** | "ideally less than 1 GB, and less than 5 GB is strongly recommended"; no hard limit stated | not limited |
| Release files | under 2 GiB; up to 1000 files a release | "no limit on the total size of a release" | "nor bandwidth usage" |
| Git LFS, free plan | 2 GB | 10 GiB storage included | 10 GiB a month included; over it with no payment method, LFS is disabled until the next month |

Sources: `docs.github.com` pages *About large files on GitHub*, *About
releases*, *About Git Large File Storage*, and the Git LFS billing page.
The pages give no price for LFS over the quota.

**What that means for our bags:**

- **The bags since 2026-12-18 are cut into files of about 10 MB**
  (`disc1` to `disc3`, `hard01`, `room2`, `sun01`): any of the three
  holds them.
- **The older bags are one file each, 50 MB to 1.47 GB** (`firstfloor3`
  719 MB, `upstairs` 1.1 GB, `low6` 1.47 GB). Plain git refuses every one
  over 100 MiB. Release files take them all as they are.
- **The four discovery sets alone are 2.0 GB**, twice what GitHub calls
  ideal for a repo, and git keeps every version for ever.
- **LFS** would hold about 10 GiB in all, and a month's fetching counts
  against the same 10 GiB. Git LFS is not installed on the robot.

**Recommendation: a new data repo, with the bags as release files.**

- The repo itself holds what is small and read by people: the list of
  sets, each set's card, sheets, crops and maps. A clone is a few tens
  of MB.
- Each set is one release (`room2`, `hard01`, ...), its bag files
  attached. No size or transfer limit, and one set is fetched alone with
  `gh release download`.
- A set can be replaced or withdrawn without rewriting history.
- Works the same for a private repo.

**Still the user's:** the repo's name (proposed: `dome_data`, in
`Boston-Robot-Hackers`), and **public or private**. The colour pictures
show the inside of the house.

## TF27.1 — What is on the robot (2026-12-28)

`~/.dome/bags/`: 27 bags and one log file, 10 GB. "Named in" counts the
Markdown files under any DOME repo's `process/` that name the bag; it
includes F27's own two files where they name it.

### With full depth and colour: usable for discovery

| Bag | Date | Length | Size | Files | Map | Named in | Scored sheet |
|---|---|---|---|---|---|---|---|
| `disc1` | 12-18 | 282 s | 284 MB | 29 | yes | 19 | no |
| `disc2` | 12-18 | 511 s | 453 MB | 52 | yes | 3 | no; abandoned (`current.md`) |
| `disc3` | 12-18 | 539 s | 527 MB | 54 | yes | 24 | yes |
| `sun01` | 12-20 | 345 s | 644 MB | 35 | yes | 17 | yes |
| `f22a` | 12-22 | 175 s | 833 MB | 1 | yes | 9 (`dome_viz`) | no |
| `hard01` | 12-23 | 784 s | 542 MB | 79 | yes | 10 | yes |
| `room2` | 12-23 | 286 s | 286 MB | 29 | yes | 11 | yes |
| `f38dry2` | 12-18 | 121 s | 124 MB | 13 | yes | 1 | no |
| `wall1a`, `wall1b` | 12-19 | 20 s each | 18, 20 MB | 2 each | no | 5, 1 | no |

### Exploration and navigation runs (reduced depth only)

| Bag | Date | Length | Size | Map | Named in |
|---|---|---|---|---|---|
| `low4` | 12-13 | 124 s | 136 MB | yes | 3 |
| `low5` | 12-13 | 444 s | 393 MB | yes | 10 |
| `low6` | 12-14 | 1411 s | 1.4 GB | yes | 21 |
| `low7` | 12-14 | 1203 s | 1.2 GB | yes | 23 |
| `truth1` | 12-13 | 264 s | 227 MB | yes | 3 |
| `stuck1` | 12-13 | 93 s | 60 MB | no | 1 |
| `i38` | 12-15 | 495 s | 49 MB (no camera) | yes | 6 |
| `upstairs` | 12-16 | 1844 s | 1.1 GB | no | 3 |
| `firstfloor2` | 12-16 | 1020 s | 815 MB | yes | 2 |
| `firstfloor3` | 12-16 | 979 s | 686 MB | yes | 8 |
| `thu03` to `thu06` | 12-17 | 83 to 215 s | 55 to 133 MB | yes | 3, 1, 2, 0 |
| `f38dry-20261218-1006` | 12-18 | 134 s | 96 MB | yes | 2 |

Each of these is one `.mcap` file.

### Odd ones

- `i42`: 14 MB, **no `metadata.yaml`**; not readable as a bag as it is.
- `f38dry-extra`: 228 KB, detections only.
- `cmdwatch-20261218-1729.log`: a log file, not a bag.
- `thu06`: named in no file.

### Not bags

- **Telemetry** (`~/.dome/telemetry/`, 33 MB): 30 day files
  `MM-DD-telemetry` (battery and power, one JSON object a line, 4 KB to
  2.7 MB), 106 `explore-*` files (the explorer's decisions and
  snapshots, from 2026-11-24), and one old CSV.
- **Maps** (`~/.dome/slam_maps/`, 515 MB, 72 names): 5 to 18 MB each.
- **Run folders** (`dome_semantic/process/07-runs/`, about 44 MB on 2026-12-29;
  `room2`'s is 2.6 MB): the
  scored ones are `disc3-baseline`, `sun01-baseline`, `name01`, `hard01`
  and `room2`.
- **`~/.dome/discovery_runs/`**: `hard01` and `room2`, the live runs'
  crops and object lists (also copied into the run folders).

### Proposed sets

| Set | What for | Bag | With it |
|---|---|---|---|
| `room2` | discovery, free-standing objects, scored | 286 MB | map, run folder, battery telemetry of 12-23 |
| `hard01` | discovery, hard cases, scored | 542 MB | map, run folder |
| `disc3` | discovery, first room, scored | 527 MB | map, baseline run folder, crops |
| `sun01` | discovery with the robot standing still; the slowdown | 644 MB | map, baseline run folder |
| `low7` | exploration with low obstacles; the most cited bag | 1.2 GB | map, `explore-*` telemetry of that run |
| `firstfloor3` | a whole-floor exploration | 686 MB | map, `explore-*` telemetry |
| `upstairs` | the second floor; the longest run | 1.1 GB | no map of that name: to be found or noted |
| `wall1a` | a wall and nothing else: a 20 s smoke test | 18 MB | none |

**About 5.0 GB in eight sets**, of the 10 GB on the robot.

**Purposes with no good recording:**

- **Can/cup detection with a scored sheet.** The `disc` bags hold
  `/oak/detections_3d`, but no sheet says what was a can or a cup.
- **Hard cases in the second room** (TF39.12's next recording): record it
  once, to the recipe, and it goes straight into the set.
- **A removed object:** none of the recordings has one taken away.
- **A whole day's telemetry with its run named:** the day files exist,
  but nothing says which run each stretch belongs to.

**The user accepted the list of eight sets (2026-12-28).** Still for the
user: which of the empty purposes are
worth a recording; and whether `low6` should stand beside or in place of
`low7`.

## TF27.2 — `room2` assembled by hand (2026-12-29)

**Assembled, waiting on the user's agreement of the form.** Built in a
clone of `Boston-Robot-Hackers/dome_data` at
`~/ros2_ws/src/dome_data`. Nothing committed, pushed or uploaded.

    README.md                   the list of sets
    .gitignore                  sets/*/bag/*.mcap
    sets/room2/
      README.md                 the card
      SHA256SUMS                65 files
      sheet.csv
      bag/metadata.yaml         git
      bag/room2_0..28.mcap      release `room2`, ignored by git (298.8 MB)
      map/room2.{yaml,pgm,posegraph,data}        6.8 MB
      run/{results.md,objects.json,names.jsonl,
           names_qwen3_5.json,crops_names.png,crops/}   1.4 MB
      telemetry/{battery,slam}.jsonl             10 KB

About 8.5 MB would go into git. Left out of the run folder, as they can
be remade: `objects_replay.json`, `crops.png`, `objects.png`. The
checksums verify, and the bag copies match the originals.

**Found while assembling:**

- The saved map is from 18:01, 43 minutes after the recording ended; it
  replaced the save made at 17:18.
- `room2`'s `results.md` words the fitted start pose the wrong way round
  (it gives the grid's origin as seen from the robot). The scoring
  command is right; the card says which to use.

**For the user to agree:**

- The layout and the card.
- Maps in git, `posegraph` and `data` included (6.9 MB here, up to 18 MB
  a set), or those two as release files.
- Whether the hand labels of TF43 (`07-runs/tf43-labels/`, which cover
  four recordings) belong to the sets or to a set of their own.

**Added the same day (the user: the data repo needs a README explaining
each set, and the sets should be in good usable shape):**

- The front `README.md` describes each set and how to clone, fetch, check,
  play and score.
- `room2` checked as a new user would: checksums, `ros2 bag info`, a short
  isolated `ros2 bag play`, and the card's scoring command from a fresh
  clone of `dome_semantic`, all as stated. Added `run/NOTES.md`.
- A second set, `sets/object-labels/`: the TF43 hand labels (650 tiles,
  87 object, 563 not), one table `labels.csv`, the source JSON and a card.
  No bag, so all in git, 6 MB. It is beyond the eight sets of TF27.1.
  This answers the question above on where the TF43 labels belong, subject
  to the user's agreement.
- Fetching by `gh release download` cannot be tried until TF27.4.

**TF27.2 done (2026-12-29): the user agreed the layout and the card from
`room2` (D18),** with four choices, applied the same day:

- `map/room2.posegraph` and `map/room2.data` stay in git.
- Checksums stay in a separate `SHA256SUMS`.
- `bag/metadata.yaml` is in git and is also to be attached to the release
  (an instruction for TF27.4).
- The battery extract `telemetry/battery.jsonl` is dropped, the bag having
  the same quantity at 2 Hz; `telemetry/slam.jsonl` stays. `room2`'s
  `SHA256SUMS` now lists 65 files.

`object-labels` follows the same layout where it applies (card,
`SHA256SUMS`); it has no bag or telemetry.

## TF27.4, in part — two sets uploaded (2026-12-29)

The user's decision D26 (2026-12-29): upload the two finished sets now, not
after all are made, because the hand labels existed only on the robot.

- **Pushed to `Boston-Robot-Hackers/dome_data` (private), branch `main`:**
  the front page, `sets/room2/` and `sets/object-labels/`, about 14.5 MB.
  Before the push every file was searched for keys, passwords, email
  addresses and the robot's home paths; none found.
- **Release `room2`:** 30 files (29 MCAP files and `metadata.yaml`),
  298,785,710 bytes.
- **`object-labels` also holds the scripts that made its tiles** (D25), in
  `scripts/`: prototype code copied from dome_semantic's
  `prototypes/proto-6/` and `proto-1/`.
- **Checked from a fresh clone:**
  `gh release download room2 --dir sets/room2/bag --skip-existing` fetches
  the bag files, and `sha256sum -c SHA256SUMS` passes in both sets.

Left for TF27.4: the other sets, once made (TF27.3).
