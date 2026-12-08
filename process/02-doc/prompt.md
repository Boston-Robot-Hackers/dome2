# Is Dome a solid foundation for a hierarchical semantic map?

## What this is

Dome is my differential-drive robot, built for learning and experimentation, not as a product. It runs ROS 2 on a Raspberry Pi 5 with 16 GB of memory, with an ESP32-based Waveshare driver board, an LD19 lidar, wheel encoders, and an OAK-D Lite camera. The base driver, EKF and URDF come from linorobot2 (`linorobot2_bringup`).

The robot runs ROS 2 Kilted today. Changing distribution is easy, so moving to Lyrical Luth, the release after it, is an option if there is a reason to. The repos mention Kilted most often, with some Jazzy and older references left over. Establish what the code actually builds against, and tell me if the repos disagree with each other.

The robot is in working order. The hardware is built and calibrated, the OAK-D Lite works, and the software pretty much works today. So this is a review of a running system, not a rescue.

I have two other machines on the same network. The main one is an M4 Mac mini with 48 GB of memory, and it is fine to offload as much computation to it as is useful. It is Apple silicon running macOS, so models can use Metal (PyTorch MPS, MLX, Core ML), but it has no NVIDIA GPU and cannot run anything that needs CUDA. The second is an old Mac Pro running Omarchy (Arch Linux): an Intel Xeon W3520 (4 cores, 8 threads, from about 2009, with no AVX instructions), 24 GB of memory, and an AMD Radeon RX 580 with 8 GB of VRAM on the `amdgpu` driver. It is quite slow. Its GPU is AMD, so it cannot run CUDA either; Vulkan workloads such as llama.cpp do work on it. The lack of AVX means many prebuilt machine-learning binaries will not run there without a custom build. Treat it as a fallback for software that needs Linux, not as a compute resource.

The software is split into separate repos, all cloned as sibling directories under `~/mydev`:

- `dome2`: the top-level package. It is launch orchestration only, composing the full system from the subsystem packages below. It replaced an older `dome` package, which is no longer on this machine.
- `dome_control`: high-level robot control and CLI
- `dome_nav`: navigation and exploration, on top of Nav2
- `dome_mission`: mission sequencing, a pure FSM that composes `dome_nav` primitives and Nav2 `NavigateToPose`
- `dome_semantic`: semantic map of confirmed object targets in the SLAM map frame
- `dome_vision`: OAK-D Lite camera and YOLO inference
- `dome_voice`: wake word, speech-to-text, intent
- `dome_telemetry`: telemetry
- `dome_nav_msgs`, `dome_semantic_msgs`, `dome_telemetry_msgs`: interface packages

Ignore `dome3_hardware` and anything else in `~/mydev`; they are not part of this review.

`~/mydev/dome_review` is not a subsystem. It holds this prompt and is where everything this analysis produces goes.

Most subsystem repos have their own `CLAUDE.md`, a `README.md`, and numbered folders (`01-literate`, `02-doc`, `03-features`, `04-tasks`, `05-issues`) that record the design intent, feature history and open problems. Read these as well as the code. They tell you what I was trying to do, which matters as much as what the code does. Feature numbers such as F33 and F35 in the docs refer to entries in those folders.

## Where I am trying to go

This is experimental, research-style work, so the goal is deliberately loose. I want the robot to survey a space with several rooms, collect information as it goes, and put the interesting objects it finds on a map. An object is interesting if it is something I could pick up. The robot operates only at ground level, so it is looking for objects on the floor, not on tables or shelves.

The map I have in mind is a hierarchical semantic map: a representation of the space with levels, for example objects, the places or regions they sit in, and rooms, linked to each other and to the metric SLAM map.

I am keeping the scenarios vague on purpose. Do not ask me to pin down requirements, and do not invent precise ones to judge against. Because the uses will change as I experiment, favour a foundation that stays flexible over one tuned to a single task.

What exists today is flatter than that. `dome_semantic` tracks confirmed object targets with label-constrained association, fed by YOLO detections from `dome_vision`, and `dome_mission` and `dome_nav` use it to locate and go to targets.

I also have a draft proposal in my Google Drive, "2026-11 Open-Ended Object Discovery for a Mobile Robot – Proposed Architecture", for cataloguing objects without a fixed class list. Read it as context for the direction I am considering. It is broader than the goal above, since it also covers objects on tables and shelves. It is not the subject of this review; the existing code is.

## What I want

Look at the existing code first, and answer one question: is it a solid foundation that will lead to a hierarchical semantic map, or do newer developments suggest I should change course?

That breaks into two parts.

1. **Assess what exists.** How the subsystems are divided, what each owns, how they talk to each other (topics, actions, services, message packages), and where the boundaries are clean or leaky. Pay most attention to the path that a hierarchical semantic map would be built on: vision, the semantic map and its messages, how map-frame positions are obtained and kept correct, how navigation and missions consume semantic information, and how the data is stored and persisted. For each piece, say whether it can grow into a hierarchical map as it stands, needs rework, or would be in the way.

2. **Compare with the state of the field.** I have built much of this from my own ideas, and I expect there are well-known algorithms, and possibly whole packages, that I do not know about. Find them. The area includes 3D scene graphs and hierarchical maps, open-vocabulary and object-level mapping, semantic SLAM, room and place segmentation, and the ROS 2 packages and libraries that implement these. Treat that list as a starting point and search more widely. For each one that matters, say what it does, how mature and maintained it is, whether it runs on ROS 2 and on my hardware (a Pi 5 and an OAK-D Lite on the robot, with a 48 GB M4 Mac mini over Wi-Fi for anything heavy, and a slow older Linux machine as a fallback; neither has an NVIDIA GPU, so CUDA-only software is ruled out), and how it would fit with or replace what I have.

Then bring the two together. For each major piece of my design, recommend one of: keep it, adapt it, or replace it with an existing algorithm or package, and say why. Where a package would replace my code, be concrete about what I would give up and what the integration would involve.

Judge everything against my situation: a learning robot maintained by one person. A heavyweight research system that needs an NVIDIA GPU and a week of build fixes may be the wrong answer even if it is the state of the art. Equally, I do not want to keep hand-written code out of attachment if a well-supported package does the job better.

Only two things are fixed: the hardware, and the use of linorobot2. Everything else is open to change, including the subsystem boundaries, the choice of SLAM and navigation components, where computation runs, and the ESP32 firmware if a change there is needed.

## How to work

This is a review only. Do not change any code, configuration or docs in the dome repos, and do not commit or push anything.

Read the actual code before forming a view. Do not judge a subsystem by its README alone, because some READMEs lag the code. Where the docs and the code disagree, say so and trust the code.

Use web search for the comparison side, and search for recent work, since this field moves quickly and I am specifically asking about things I may have missed. Check that any package you recommend still exists, is maintained, and supports Kilted or Lyrical, or say which distribution it does support and what porting would take; do not recommend one from memory. Cite what you rely on.

Keep what you verified separate from what you inferred. If you could not determine something by reading, for example behaviour that only shows up on the running robot, say that instead of guessing. I can run things on the robot and report back if you tell me what you need to know.

## What to hand back

Write the review to `~/mydev/dome_review/dome_architecture_review.md`. Put anything else you produce along the way that is worth keeping, such as survey notes, diagrams or source lists, in `~/mydev/dome_review` as well, and nothing in the dome repos. Structure the review so I can read the top and stop:

- Start with your answer to the main question, solid foundation or change course, and the handful of findings that matter most, ranked.
- Then a description of the architecture as it actually is: the subsystems, what each owns, and the interfaces between them, with a diagram of the dependencies and data flow.
- Then the assessment of the existing code in detail, each finding with the evidence (file and line) that supports it.
- Then the survey of relevant algorithms and packages, with sources, and for each a verdict on whether it suits Dome.
- Then the keep, adapt or replace recommendation for each major piece.
- End with a short ordered path from where the code is now to a hierarchical semantic map, with a rough sense of the size of each step.

Be direct. If something is poorly designed, or I have reinvented something that already exists, say so and say why. I would rather have a few well-supported findings than a long list of small ones, so leave out style nits and anything a linter would catch.
