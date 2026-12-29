# Makefile — `dm`, the front door for running the robot and the whole stack
#
# `dm <target>` (a shell function in ~/rosutils) runs this file from any
# directory: `make -C ~/ros2_ws/src/dome2 <target>`. `dm help` lists the
# targets by computer. A run target is one `bl` line, echoed before it runs;
# `bl dome2 <file>` still works by hand.
#
# No logic here: a target names a launch file or a program in dome2/ and passes
# its options on. Only the checks that must come before any target are make's.
#
# `help` prints this file's special comments in order: `##@` starts a section,
# `##` after a target's colon describes it, and `##|` is printed as it is.
# To add a target: put it in its section with a `##` description, add it to
# .PHONY, to ROBOT_TARGETS or VM_TARGETS if it belongs to one computer, and
# give it an OPTIONS_<target> line if it takes options.

# ---- Shared settings -------------------------------------------------------

WS_DIR := $(abspath $(CURDIR)/../..)
REGISTRY := stack/packages.yaml
# The sim's ROS domain: the robot is on 0, and anything on 0 can drive it.
SIM_DOMAIN := 42
BASE_UNIT := dome-base.service

# bash, not make's default sh: the recipes `source` ROS's setup.bash.
SHELL := /bin/bash
.DEFAULT_GOAL := help

# ---- Checks, made before any target runs -----------------------------------

ROBOT_TARGETS := explore explore-start semantic slam discover nav2 bag pattern base-install \
	base-restart base-stop base-log check-cmd-vel
VM_TARGETS := station sim sim-go replay rviz

OPTIONS_explore := MAP LOW CLUTTER VOICE ARGS
OPTIONS_semantic := MAP VOICE ARGS
OPTIONS_slam := MAP LOW CLUTTER VOICE ARGS
OPTIONS_discover := MAP LOW CLUTTER VOICE NAMES ARGS
OPTIONS_nav2 := MAP LOW CLUTTER VOICE ARGS
OPTIONS_bag := CAMERA
OPTIONS_pattern := NAME SIZE DIR TURNS LAPS ARGS
OPTIONS_rviz := ARGS
OPTIONS_station := ARGS
OPTIONS_sim := WORLD MAP GUI
OPTIONS_replay := BAG
OPTIONS_test := PKG
ON_OFF_OPTIONS := LOW CLUTTER VOICE NAMES GUI CAMERA

GOALS := $(or $(MAKECMDGOALS),help)
KNOWN_OPTIONS := $(sort $(foreach goal,$(GOALS),$(OPTIONS_$(goal))))
GIVEN_OPTIONS := $(foreach name,$(.VARIABLES),$(if \
	$(filter command,$(firstword $(origin $(name)))),$(name)))
# make keeps its own command-line record under a name of this shape.
GIVEN_OPTIONS := $(filter-out -*,$(GIVEN_OPTIONS))

UNKNOWN_OPTIONS := $(filter-out $(KNOWN_OPTIONS),$(GIVEN_OPTIONS))
ifneq ($(UNKNOWN_OPTIONS),)
$(error Unknown option $(UNKNOWN_OPTIONS). `$(GOALS)` takes: $(or $(KNOWN_OPTIONS),no options))
endif

$(foreach name,$(filter $(ON_OFF_OPTIONS),$(GIVEN_OPTIONS)),$(if \
	$(filter 0 1,$($(name))),,$(error $(name) must be 0 or 1, not "$($(name))")))

# $(call need_computer,targets,DOME_MODE value,name)
need_computer = $(if $(filter $(1),$(GOALS)),$(if $(filter $(2),$(DOME_MODE)),,$(error \
	`$(filter $(1),$(GOALS))` runs on the $(3); $(if $(DOME_MODE),this computer \
	is "$(DOME_MODE)",DOME_MODE is not set, so this computer is unknown))))
$(call need_computer,$(ROBOT_TARGETS),robot,robot)
$(call need_computer,$(VM_TARGETS),remote,VM)

# $(call need_option,targets,option,example)
need_option = $(if $(filter $(1),$(GOALS)),$(if $($(2)),,$(error \
	`$(filter $(1),$(GOALS))` needs $(2), e.g. dm $(firstword $(filter $(1),$(GOALS))) $(2)=$(3))))
$(call need_option,explore semantic slam discover nav2,MAP,kitchen)
$(call need_option,pattern,NAME,square)
$(call need_option,test,PKG,dome_nav)

# ---- Running a launch file -------------------------------------------------

SOURCE_WS := source $(WS_DIR)/install/setup.bash
VOICE_ARG = $(if $(filter 1,$(VOICE)), --announcer True)
# LOW is on unless it is 0: the lidar misses whatever is below it.
LOW_ARG = $(if $(filter 0,$(LOW)),, --low_obstacles True)
CLUTTER_ARG = $(if $(filter 1,$(CLUTTER)), --floor_clutter True)
# Naming is on unless NAMES=0; it sends crops of the objects to Roboflow.
NAMES_ARG = $(if $(filter 0,$(NAMES)), --naming False)
EXTRA_ARGS = $(if $(ARGS), $(ARGS))
# explore.launch.py as slam and discover run it: a person sends the goals.
BY_HAND_ARGS = --map_name $(MAP) --explorer False --camera True --goals person --detector False
BY_HAND_OPTIONS = $(LOW_ARG)$(CLUTTER_ARG)$(VOICE_ARG)$(EXTRA_ARGS)

# $(call launch,arguments of `bl dome2`): say what runs, then run it
define launch
@echo 'bl dome2 $(1)'
@$(SOURCE_WS) && bl dome2 $(1)
endef

.PHONY: help
help:
	@echo "DOME   dm <target> [OPTION=value ...]        this computer: $(or $(DOME_MODE),unknown (DOME_MODE is not set))"
	@awk 'BEGIN {FS = ":.*## "} \
		/^##@ / {printf "\n%s\n", substr($$0, 5)} \
		/^##\| / {print substr($$0, 5)} \
		/^[a-zA-Z0-9_-]+:.*## / {printf "  %-13s %s\n", $$1, $$2}' $(MAKEFILE_LIST)

##@ On the robot (base must be up: dm base-log)
.PHONY: explore explore-start semantic slam discover nav2 bag maps pattern

explore: ## Get ready to map a new space: slam, Nav2, the explorer
##|                     dm explore MAP=kitchen [LOW=0] [CLUTTER=1]
	$(call launch,explore.launch.py --map_name $(MAP) --detector False$(LOW_ARG)$(CLUTTER_ARG)$(VOICE_ARG)$(EXTRA_ARGS))

explore-start: ## Start exploring. THE ROBOT MOVES.
	@$(SOURCE_WS) && python3 -m dome2.explore_start

semantic: ## Map and label what the camera sees: slam, vision, semantic map
##|                     dm semantic MAP=kitchen
	$(call launch,semantic.launch.py --map_name $(MAP)$(VOICE_ARG)$(EXTRA_ARGS))

slam: ## Map by hand: slam, Nav2, camera (detector off), no explorer
##|                     dm slam MAP=kitchen [LOW=0] [CLUTTER=1]
	@$(SOURCE_WS) && python3 -m dome2.saved_maps slam $(MAP)
	$(call launch,explore.launch.py $(BY_HAND_ARGS)$(BY_HAND_OPTIONS))

discover: ## As slam, plus label-free discovery and naming
##|                     dm discover MAP=kitchen [LOW=0] [CLUTTER=1] [NAMES=0]
##|                 SENDS A CROP OF EACH OBJECT TO ROBOFLOW; NAMES=0 does not.
	@$(SOURCE_WS) && python3 -m dome2.saved_maps slam $(MAP)
	$(call launch,explore.launch.py $(BY_HAND_ARGS) --discovery True$(NAMES_ARG)$(BY_HAND_OPTIONS))

nav2: ## Drive to goals set in rviz2, on a saved map; camera (detector off)
##|                     dm nav2 MAP=kitchen [LOW=0] [CLUTTER=1]
##|                 Set the robot's pose in rviz2 before the first goal.
	@$(SOURCE_WS) && python3 -m dome2.saved_maps nav2 $(MAP)
	$(call launch,navigate.launch.py --map_name $(MAP) --detector False$(LOW_ARG)$(CLUTTER_ARG)$(VOICE_ARG)$(EXTRA_ARGS))

bag: ## Record the running map to a bag, until Ctrl-C
##|                     dm bag [CAMERA=0]
	@$(SOURCE_WS) && python3 -m dome2.record_bag$(if $(filter 0,$(CAMERA)), --no-camera)

maps: ## List the saved maps
	@$(SOURCE_WS) && python3 -m dome2.saved_maps list

PATTERN_ARGS = $(if $(SIZE), --size $(SIZE))$(if $(DIR), --dir $(DIR))$(if \
	$(TURNS), --turns $(TURNS))$(if $(LAPS), --laps $(LAPS))$(EXTRA_ARGS)

pattern: ## Drive a test pattern: line, spin, square or circle. THE ROBOT MOVES.
##|                     dm pattern NAME=square SIZE=1 [DIR=cw] [LAPS=3]
##|                     dm pattern NAME=line SIZE=2 | NAME=spin [TURNS=10]
##|                 SIZE is metres: a length, a side, a circle's diameter.
##|                 ARGS="--linear 0.2 --angular 0.7" sets the speeds.
	@$(SOURCE_WS) && python3 -m dome2.drive_pattern $(NAME)$(PATTERN_ARGS)

##@ On the VM
# The sim targets set the domain themselves; vm_sim.launch.py refuses domain 0
# too. Other terminals need `export ROS_DOMAIN_ID=42` to see the sim.
.PHONY: station sim sim-go replay rviz

station: ## The map page with drive arrows, and the LLM (the pad's Joke key)
	$(call launch,station.launch.py$(EXTRA_ARGS))

sim: WORLD ?= house
sim: ## The whole stack in Gazebo, on ROS domain 42
##|                     dm sim WORLD=house MAP=house1 [GUI=1]
	@$(SOURCE_WS); \
	LIBGL_ALWAYS_SOFTWARE=1 ROS_DOMAIN_ID=$(SIM_DOMAIN) bl dome2 vm_sim.launch.py \
		--world_name $(WORLD) --map_name $(or $(MAP),$(WORLD))$(if $(filter 1,$(GUI)), --gui True)

sim-go: ## Start exploring in the sim
	@$(SOURCE_WS) && ROS_DOMAIN_ID=$(SIM_DOMAIN) python3 -m dome2.explore_start

replay: ## Replay a bag on the map page
##|                     dm replay BAG=~/.dome/bags/viz01
	@$(MAKE) --no-print-directory -C ../dome_viz replay

rviz: ## rviz2 for nav2 and slam: set the pose, send goals. In the sim: ROS_DOMAIN_ID=42
	@echo 'rviz2 -d $(CURDIR)/config/dome_nav.rviz$(EXTRA_ARGS)'
	@$(SOURCE_WS) && rviz2 -d $(CURDIR)/config/dome_nav.rviz$(EXTRA_ARGS)

##@ While Nav2 is running (either computer)
.PHONY: clear-costmap

clear-costmap: ## Wipe Nav2's local obstacle marks; it marks again what it sees
	@$(SOURCE_WS) && python3 -m dome2.clear_costmap

##@ While slam is running (either computer)
.PHONY: save-map

save-map: ## Save the map now, and say whether it worked
	@$(SOURCE_WS) && python3 -m dome2.save_map

##@ Options on explore, slam, discover and nav2 (the lidar misses what is below it, about 17 cm)
##| All four start the camera, if they start it, with its can/cup detector off.
##|   LOW=0         Do not steer around things 4 to 30 cm high, seen by the
##|                 camera (on by default; it starts the camera)
##|   CLUTTER=1     Steer around flat things on the floor, seen by the camera

##@ Options on explore, semantic, slam, discover and nav2
##|   VOICE=1       Say what is going on: "Goal 3, 1.2 meters", "Goal 3 reached"
##|                 (spoken by the speech output that base runs)
##|   ARGS="..."    Anything else, passed to bl: ARGS="--foxglove True"

##@ The robot's boot service (robot only, sudo)
# base.launch.py runs as systemd's dome-base.service, from systemd/; it starts
# at boot with nobody logged in.
.PHONY: base-restart base-stop base-log base-install check-cmd-vel

base-restart: ## Restart base, e.g. after a pull and rebuild
	sudo systemctl restart $(BASE_UNIT)

base-stop: ## Stop base until base-restart or the next boot
	sudo systemctl stop $(BASE_UNIT)

base-log: ## Say whether base is running, then follow its log
	@systemctl status $(BASE_UNIT) --no-pager --lines 0 || true
	journalctl -u $(BASE_UNIT) -f

base-install: ## Once per robot: install and start the service
	sed -e "s|@USER@|$(USER)|" -e "s|@WS@|$(WS_DIR)|" systemd/$(BASE_UNIT) \
		| sudo tee /etc/systemd/system/$(BASE_UNIT) > /dev/null
	sudo systemctl daemon-reload
	sudo systemctl enable --now $(BASE_UNIT)

check-cmd-vel: ## With base up: check that twist_mux alone publishes /cmd_vel
	@python3 -m dome2.cmd_vel_check

##@ The repos (either computer)
.PHONY: pull status-repos backlog test

pull: ## git pull every DOME package and ~/rosutils; clone what is missing
	python3 -m dome2.stack_ops pull --registry $(REGISTRY) --src .. \
		--extra $(HOME)/rosutils

status-repos: ## Fetch, then print CLEAN or DIRTY for each repo
	@python3 -m dome2.stack_ops status --registry $(REGISTRY) --src .. \
		--extra $(HOME)/rosutils

backlog: ## Print the stack's open features, the ranked ten first
	@python3 -m dome2.backlog --registry $(REGISTRY) --src .. \
		--rank stack/backlog-rank.md

test: ## Run one package's tests: dm test PKG=dome_nav
	@test -d "../$(PKG)/test" || { echo "No test folder at ../$(PKG)/test"; exit 1; }
	cd ../$(PKG) && /usr/bin/python3 -m pytest test
