# Makefile — commands for using dome2
#
# Mainly tool targets: what a user of the app runs. Development commands
# (sync, tests, ruff) run through `uv` directly (see CLAUDE.md); add targets
# for them only when something depends on them.

.PHONY: help

.DEFAULT_GOAL := help

help: ## List targets
	@awk 'BEGIN {FS = ":.*## "} \
		/^[a-zA-Z_-]+:.*## / {printf "  %-13s %s\n", $$1, $$2}' $(MAKEFILE_LIST)

# Add user-facing targets here as features land, each with a `## description`:
#   validate: ## Check a card
#   	uv run <app> check

.PHONY: clone pull status-repos backlog

clone: ## git clone every registered DOME package that is missing
	python3 -m dome2.stack_ops clone --registry stack/packages.yaml --src ..

pull: ## git pull every DOME package in the registry, and ~/rosutils
	python3 -m dome2.stack_ops pull --registry stack/packages.yaml --src .. \
		--extra $(HOME)/rosutils

status-repos: ## Fetch, then print CLEAN or DIRTY for each DOME repo
	@python3 -m dome2.stack_ops status --registry stack/packages.yaml --src .. \
		--extra $(HOME)/rosutils

backlog: ## Print the stack's open work, ranked items first (stack/backlog-rank.md)
	@python3 -m dome2.backlog --registry stack/packages.yaml --src .. \
		--rank stack/backlog-rank.md

# Other packages' targets, so that `dm` (in ~/rosutils) reaches them from any
# directory. Command-line variables such as BAG= pass through to the sub-make.
VIZ_TARGETS := viz-view viz-drive viz-stop viz-replay

.PHONY: $(VIZ_TARGETS) test

viz-view: ## LIVE ROBOT only: the map page (dome_viz's view)
viz-drive: ## LIVE ROBOT: as viz-view, plus the arrows: anyone with the page can drive
viz-stop: ## Stop the map page and any bag replay, and free the port
viz-replay: ## BAG REPLAY on sim time: make viz-replay BAG=~/.dome/bags/viz01
$(VIZ_TARGETS):
	@$(MAKE) --no-print-directory -C ../dome_viz $(@:viz-%=%)

test: ## Run one package's tests: make test PKG=dome_nav
	@test -n "$(PKG)" || { echo "Say which package: make test PKG=dome_nav"; exit 1; }
	@test -d "../$(PKG)/test" || { echo "No test folder at ../$(PKG)/test"; exit 1; }
	cd ../$(PKG) && /usr/bin/python3 -m pytest test

.PHONY: check-cmd-vel

check-cmd-vel: ## With base up: check that twist_mux alone publishes /cmd_vel
	@python3 -m dome2.cmd_vel_check

.PHONY: base-install base-restart base-stop base-start base-status base-log

BASE_UNIT := dome-base.service
WS_DIR := $(abspath $(CURDIR)/../..)

base-install: ## Robot only: install and start the boot service for base (sudo)
	sed -e "s|@USER@|$(USER)|" -e "s|@WS@|$(WS_DIR)|" systemd/$(BASE_UNIT) | sudo tee /etc/systemd/system/$(BASE_UNIT) > /dev/null
	sudo systemctl daemon-reload
	sudo systemctl enable --now $(BASE_UNIT)

base-restart: ## Robot only: restart base, e.g. after a pull and rebuild (sudo)
	sudo systemctl restart $(BASE_UNIT)

base-stop: ## Robot only: stop base until base-start or the next boot, e.g. for a sim run (sudo)
	sudo systemctl stop $(BASE_UNIT)

base-start: ## Robot only: start base again after base-stop (sudo)
	sudo systemctl start $(BASE_UNIT)

base-status: ## Robot only: say whether base is running
	@systemctl status $(BASE_UNIT) --no-pager || true

base-log: ## Robot only: follow the base service's log
	journalctl -u $(BASE_UNIT) -f
