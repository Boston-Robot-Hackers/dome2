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

.PHONY: clone pull status-repos

clone: ## git clone every registered DOME package that is missing
	python3 -m dome2.stack_ops clone --registry stack/packages.yaml --src ..

pull: ## git pull every DOME package in the registry
	python3 -m dome2.stack_ops pull --registry stack/packages.yaml --src ..

status-repos: ## Fetch, then print CLEAN or DIRTY for each DOME repo
	@python3 -m dome2.stack_ops status --registry stack/packages.yaml --src ..

.PHONY: check-cmd-vel

check-cmd-vel: ## With base up: check that twist_mux alone publishes /cmd_vel
	@python3 -m dome2.cmd_vel_check

.PHONY: base-install base-restart base-log

BASE_UNIT := dome-base.service
WS_DIR := $(abspath $(CURDIR)/../..)

base-install: ## Robot only: install and start the boot service for base (sudo)
	sed -e "s|@USER@|$(USER)|" -e "s|@WS@|$(WS_DIR)|" systemd/$(BASE_UNIT) | sudo tee /etc/systemd/system/$(BASE_UNIT) > /dev/null
	sudo systemctl daemon-reload
	sudo systemctl enable --now $(BASE_UNIT)

base-restart: ## Robot only: restart base, e.g. after a pull and rebuild (sudo)
	sudo systemctl restart $(BASE_UNIT)

base-log: ## Robot only: follow the base service's log
	journalctl -u $(BASE_UNIT) -f
