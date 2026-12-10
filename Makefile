# Makefile — dome2's commands, and through `dm` the whole stack's
#
# `dm <target>` (a shell function in ~/rosutils) runs this file from any
# directory: `make -C ~/ros2_ws/src/dome2 <target>`. `dm help` lists the
# targets by section. Each target says which computer it is for.
#
# Launches stay with `bl`, except the sim, whose ROS domain must be set first.
# To add a target: put it in its section, with a `## description` after the
# colon, and add it to that section's .PHONY.

# ---- Shared settings -------------------------------------------------------

WS_DIR := $(abspath $(CURDIR)/../..)
REGISTRY := stack/packages.yaml
# The sim's ROS domain: the robot is on 0, and anything on 0 can drive it.
SIM_DOMAIN := 42

.DEFAULT_GOAL := help
.PHONY: help

help: ## List targets
	@awk 'BEGIN {FS = ":.*## "} \
		/^##@ / {printf "\n%s\n", substr($$0, 5)} \
		/^[a-zA-Z_-]+:.*## / {printf "  %-14s %s\n", $$1, $$2}' $(MAKEFILE_LIST)

##@ The repos (any computer)
.PHONY: clone pull status-repos backlog test

clone: ## git clone every registered DOME package that is missing
	python3 -m dome2.stack_ops clone --registry $(REGISTRY) --src ..

pull: ## git pull every DOME package in the registry, and ~/rosutils
	python3 -m dome2.stack_ops pull --registry $(REGISTRY) --src .. \
		--extra $(HOME)/rosutils

status-repos: ## Fetch, then print CLEAN or DIRTY for each DOME repo
	@python3 -m dome2.stack_ops status --registry $(REGISTRY) --src .. \
		--extra $(HOME)/rosutils

backlog: ## Print the stack's open work, ranked items first (stack/backlog-rank.md)
	@python3 -m dome2.backlog --registry $(REGISTRY) --src .. \
		--rank stack/backlog-rank.md

test: ## Run one package's tests: dm test PKG=dome_nav
	@test -n "$(PKG)" || { echo "Say which package: dm test PKG=dome_nav"; exit 1; }
	@test -d "../$(PKG)/test" || { echo "No test folder at ../$(PKG)/test"; exit 1; }
	cd ../$(PKG) && /usr/bin/python3 -m pytest test

##@ The robot's boot service, base (robot only)
# base.launch.py runs as systemd's dome-base.service, from systemd/; it starts
# at boot with nobody logged in.
.PHONY: base-install base-restart base-stop base-start base-status base-log check-cmd-vel
BASE_UNIT := dome-base.service

base-install: ## Once per robot: install and start the boot service (sudo)
	sed -e "s|@USER@|$(USER)|" -e "s|@WS@|$(WS_DIR)|" systemd/$(BASE_UNIT) \
		| sudo tee /etc/systemd/system/$(BASE_UNIT) > /dev/null
	sudo systemctl daemon-reload
	sudo systemctl enable --now $(BASE_UNIT)

base-restart: ## Restart base, e.g. after a pull and rebuild (sudo)
	sudo systemctl restart $(BASE_UNIT)

base-stop: ## Stop base until base-start or the next boot (sudo)
	sudo systemctl stop $(BASE_UNIT)

base-start: ## Start base again after base-stop (sudo)
	sudo systemctl start $(BASE_UNIT)

base-status: ## Say whether base is running
	@systemctl status $(BASE_UNIT) --no-pager || true

base-log: ## Follow base's log
	journalctl -u $(BASE_UNIT) -f

check-cmd-vel: ## With base up: check that twist_mux alone publishes /cmd_vel
	@python3 -m dome2.cmd_vel_check

##@ The simulation (VM only, on ROS domain 42)
# Both targets set the domain themselves; vm_sim.launch.py refuses domain 0
# too. Other terminals need `export ROS_DOMAIN_ID=42` to see the sim.
.PHONY: sim sim-explore
WORLD ?= house
MAP ?= $(WORLD)
# bash, not make's default sh: the recipes `source` ROS's setup.bash.
sim sim-explore: SHELL := /bin/bash

sim: ## The whole sim and station: dm sim WORLD=house MAP=house1 [GUI=1]
	@source $(WS_DIR)/install/setup.bash; \
	LIBGL_ALWAYS_SOFTWARE=1 ROS_DOMAIN_ID=$(SIM_DOMAIN) bl dome2 vm_sim.launch.py \
		--world_name $(WORLD) --map_name $(MAP)$(if $(GUI), --gui True)

sim-explore: ## Start exploring in the running sim, and wait for the result
	@source $(WS_DIR)/install/setup.bash; export ROS_DOMAIN_ID=$(SIM_DOMAIN); \
	python3 -m dome2.explore_server_up || exit 1; \
	ros2 action send_goal --feedback /explore_area dome_nav_msgs/action/ExploreArea "{map_name: ''}"

##@ The map page alone (dome_viz's own targets)
# Each runs the dome_viz target of the same name less `viz-`, in
# ../dome_viz/Makefile. Variables such as BAG= pass through.
VIZ_TARGETS := viz-view viz-drive viz-stop viz-replay
.PHONY: $(VIZ_TARGETS)

viz-view: ## Live robot only: the map page, no arrows
viz-drive: ## Live robot only: the map page with arrows; anyone with the page can drive
viz-stop: ## Stop the map page and any bag replay, and free the port
viz-replay: ## Replay a bag on sim time: dm viz-replay BAG=~/.dome/bags/viz01
$(VIZ_TARGETS):
	@$(MAKE) --no-print-directory -C ../dome_viz $(@:viz-%=%)
