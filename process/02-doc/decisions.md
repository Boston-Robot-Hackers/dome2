# Decisions

**Every question asked of the user that applies to dome2, in one list.** Each has an id, `D` and a number. To answer, name it: "D23: yes".

- **Open** questions come first, oldest first. *Blocks* says what cannot go ahead until the answer comes, or "Nothing".
- **Answered** ones follow, in number order, each with the answer and its date.
- A question moves from the first table to the second when it is answered. Nothing is deleted.
- **Ids are this repo's own, from D1** (user, 2026-12-30). An id is never reused. **The next id is D25.** A decision in another repo's list is written with the repo: "dome2 D5".

**The rule** is in `.claude/process.md`, under *decisions for the user* (user, 2026-12-30).

**Also here, dome2 being the lead repo:** questions that span repos, those about the robot as a whole, about `dome_data` (dome2 F27) and about the j3 kit.

***Asked as* is the id a question had before 2026-12-30,** in the one sequence dome_semantic kept for all of DOME. Feature and task files written before then use those ids. The definitions, measurements and options behind them are in `~/ros2_ws/src/dome_semantic/process/07-runs/decisions-2026-12-29.md` (local to the Pi, gitignored).

Not yet gathered here: questions that sit as prose in this repo's `current.md` or feature files without an id.

## Open (3)

| Id | Asked as | Asked | Question | Repo | Recommended | Blocks |
|---|---|---|---|---|---|---|
| D20 | D57 | 2026-12-29 | `dm discover` records a bag of each run into the run folder, so a live run can be replayed and scored | dome2 | No recommendation; the cost on the Pi is unmeasured | Replaying and scoring a live `dm discover` run: `disc4` had no bag and could not be scored |
| D22 | D63 | 2026-12-30 | Commit the rank file change in dome2 (F43's block deleted, F39's "Now" rewritten), without pushing? | dome2 | Yes | Nothing. dome2 has one uncommitted file until then |
| D24 | | 2026-12-30 | dome_semantic F39 is closed and still first in the rank file `stack/backlog-rank.md`, so the backlog prints a `CHECK`. Delete its block? And should dome_semantic F45 (the hard cases F39 left open; nothing approved in it) be ranked, and where? | dome2 | Delete the block. No recommendation on ranking F45: it is the user's order | Nothing; the backlog prints a `CHECK` until then |

## Answered (21 rows)

| Id | Asked as | Question | Repo | Recommended | Answer |
|---|---|---|---|---|---|
| D1 | D4 | Start `pad.launch.py` on the robot now | dome2 | Yes | **Yes** (29 Dec) |
| D2 | D5 | Move the mission node from `pad.launch.py` into `base.launch.py` | dome2 | b. Mission node in base | **b** (29 Dec) |
| D3 | D6 | Output folder of a `dm discover` run | dome2 | a. One dated folder per run | **a** (29 Dec); built as dome2 TF26.6, uncommitted |
| D4 | D7 | Start the camera with the can/cup detector off in `dm explore` and `dm nav2` | dome2 | Yes | **Yes, off** (29 Dec) |
| D5 | D8 | Three functions that stop when the can/cup detector is off | dome_viz, dome_mission | a. Leave them | **b. Write features** (29 Dec) |
| D6 | D9 | Commit the uncommitted work in four repos | all four | Yes, one commit per piece of work, no push | **a** (29 Dec) |
| D7 | D10 | Continue with dome2 TF27.2, the first reference data set | dome2 | Yes | **Yes** (29 Dec) |
| D8 | D11 | Which feature takes the free tenth place in the rank file | dome2 rank file | dome_semantic F43 | **a. F43** (29 Dec) |
| D9 | D14 | Add the "decisions for the user" rules to `~/j3/.claude/process.md` so every DOME repo gets them | j3 | Yes | **Yes** (29 Dec); done in `~/j3` |
| D10 | D17 | Approve the three draft features from D5 | dome_viz, dome_mission | No recommendation on order; see D10 | **Approve all three** (29 Dec), with each draft's recommended choices; in hand |
| D11 | D18 | Form of the `room2` set and its card | dome_data | Agree as assembled, with the choices in D11 | **Approved** with the four recommended choices (29 Dec); applied, dome2 TF27.2 done |
| D12 | D19 | Where your 650 hand labels go in `dome_data` | dome_data | a. A set of their own | **"dome_data should have a README explaining each data set, and the data sets should be in good usable shape"** (29 Dec). Done locally: README rewritten, `room2` checked end to end, new set `object-labels` |
| D13 | D20 | Commit this round's work (no push) | four repos | Yes | **Yes** (29 Dec); 6 commits in four repos, none pushed. Left out: dome2's TF27 files (still being edited) and `design-object-discovery.md` |
| D14 | D21 | Leave `pad.launch.py` (listening) running | robot | Your call on the microphone: no recommendation | **b. Stopped** (29 Dec); `voice_input` is not running |
| D15 | D25 | Add the scripts that made the label tiles to the `object-labels` set | dome_data | a. Yes, copy them in | **a** (29 Dec); 8 script files added in `sets/object-labels/scripts/`, pushed |
| D16 | D26 | Upload the two finished sets to the private repo `dome_data` now | dome_data | a. Upload now | **a. Upload now** (29 Dec); done: both sets pushed, release `room2` made (30 files), fetch and checksums verified from a fresh clone |
| D17 | D27 | Did the robot say "Battery 99 percent. I am idle." when a status request was sent by hand (asked in chat) | robot | none: a question of fact | **Yes, heard** (29 Dec). The user added: the pad's button node should run whenever speaking and the pad are running. In hand: `pad_buttons` moves into base |
| D18 | D43 | Commit this round's work in four repos (dome_viz F25, F26; dome_mission F10; dome_pad F03, F04; dome2 TF18.8, TF27 notes), one commit per piece, no push (asked in chat) | four repos | Yes | **Yes** (29 Dec); done, six commits |
| D19 | D50 | Push today's 24 commits to GitHub in six repos (dome2, dome_semantic, dome_mission, dome_viz, dome_pad, dome_voice), each to `main` (asked in chat) | six repos | Yes | **Yes** (29 Dec: "commit and push everything"); done, seven repos |
| D21 | D62 | Delete F43's block from the rank file `stack/backlog-rank.md`, leaving nine ranked | dome2 | Yes | **Yes: "update the rank file"** (30 Dec); block deleted and F39's "Now" rewritten, uncommitted in dome2 |
| D23 | D75 | Each DOME repo now keeps its own list, but the ids so far (1 to 74) were one sequence, begun in dome_semantic. How are new ids given: (a) one sequence across DOME; or (b) each repo its own sequence, with the repo in the id (for example `viz-D1`)? | dome2 (all DOME repos) | a. One sequence: an answer such as "dome_semantic D54: a" then needs no repo named, and the ids already in feature files stay right | **b, with no prefix: "each repo starts at 1 for their Dxx"** (30 Dec); every list but dome_semantic's renumbered from dome_semantic D1, the old id kept under *Asked as* |
