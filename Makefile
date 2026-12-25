# Commands for the marketplace. `make` alone lists them.
#
# Every command has the same shape: `make <verb>` works on all plugins, `make <verb>-<plugin>` on one.
# A new folder in plugins/ gets all of them without a change here. What only one plugin needs is in
# dev/<plugin>/plugin.mk.

PLUGINS := $(sort $(patsubst plugins/%/.claude-plugin/plugin.json,%,$(wildcard plugins/*/.claude-plugin/plugin.json)))
PY      ?= python3
OUT     ?= .
V       ?=
CASE    ?=
RUNS    ?= 1
JOBS    ?= 3
COST    ?= 5
ABLATION ?= none

each = $(addprefix $(1)-,$(PLUGINS))

.DEFAULT_GOAL := help
.PHONY: help check format lint test test-repo validate validate-marketplace package versions release \
        marketplace install update uninstall clean \
        $(foreach verb,check test validate package bump release install update uninstall eval,$(call each,$(verb)))

help:
	@echo "make <command> works on every plugin, make <command>-<plugin> on one, for example make test-wolfpack."
	@echo "Plugins: $(PLUGINS)"
	@awk '/^##@ /{sub(/^##@ /,""); printf "\n%s\n",$$0} /^## /{sub(/^## /,""); split($$0,part," : "); printf "  %-34s %s\n",part[1],part[2]}' $(MAKEFILE_LIST)

##@ Check (free)
## check  check-<plugin> : Everything that CI runs
check: lint test-repo validate-marketplace $(call each,check)
$(call each,check): check-%: test-% validate-%

## lint : Layout of the .md and LICENSE files, and the version numbers
lint:
	$(PY) dev/style.py --check
	$(PY) dev/plugins.py check-versions

## format : Fix the layout of the .md and LICENSE files
format:
	$(PY) dev/style.py

## test  test-<plugin> : Unit tests (make -j4 test runs them at the same time)
test: test-repo $(call each,test)
test-repo:
	$(PY) -m unittest discover -s tests
$(call each,test): test-%:
	@if [ -d dev/$*/tests ]; then echo "$(PY) -m unittest discover -s dev/$*/tests"; $(PY) -m unittest discover -s dev/$*/tests; \
	else echo "$*: no code to test; make test-repo checks its files"; fi

## validate  validate-<plugin> : claude plugin validate --strict
validate: validate-marketplace $(call each,validate)
validate-marketplace:
	claude plugin validate --strict .
$(call each,validate): validate-%:
	claude plugin validate --strict plugins/$*

##@ Package and release
## package  package-<plugin> : <plugin>-<version>.zip in this folder, or in OUT=<folder>
package: $(call each,package)
$(call each,package): package-%:
	@$(PY) dev/plugins.py package $* --out "$(OUT)"

## versions : Version of each plugin, and whether it is released
versions:
	@$(PY) dev/plugins.py versions

## bump-<plugin> V=<step> : New version everywhere; <step> is major, minor, patch or X.Y.Z
$(call each,bump): bump-%:
	@test -n "$(V)" || { echo "Set V, for example: make bump-$* V=patch"; exit 2; }
	@$(PY) dev/plugins.py bump $* "$(V)"

## release  release-<plugin> : GitHub release for each new version (CI does this after a merge into main)
release:
	$(PY) dev/plugins.py release
$(call each,release): release-%:
	$(PY) dev/plugins.py release $*

##@ Your own Claude Code
## install  install-<plugin> : Install from this folder
install: $(call each,install)
marketplace:
	claude plugin marketplace add "$(CURDIR)"
$(call each,install): install-%: marketplace
	claude plugin install $*@mstfcck --scope user

## update  update-<plugin> : Update after a new version here, then restart Claude Code
update: $(call each,update)
$(call each,update): update-%:
	claude plugin marketplace update mstfcck
	claude plugin update $*@mstfcck --scope user

## uninstall  uninstall-<plugin> : Remove; without a name, also removes the marketplace
uninstall:
	-@for plugin in $(PLUGINS); do claude plugin uninstall $$plugin@mstfcck --scope user; done
	claude plugin marketplace remove mstfcck
$(call each,uninstall): uninstall-%:
	claude plugin uninstall $*@mstfcck --scope user

##@ Evals (call Claude and cost money)
## eval-<plugin> : CASE=<name> RUNS=1 JOBS=3 COST=<max USD, 5> ABLATION=none|with-without
$(call each,eval): eval-%:
	@test -d plugins/$*/evals || { echo "$* has no evals"; exit 2; }
	claude plugin eval plugins/$* --ablation $(ABLATION) --trust-plugin --no-publish $(EVAL_FLAGS_$*) \
	  $(if $(CASE),--case $(CASE)) --runs $(RUNS) -j $(JOBS) --max-cost-usd $(COST)

-include $(wildcard dev/*/plugin.mk)

##@ Clean
## clean : Remove the zip files, caches and local eval output
clean:
	rm -f $(foreach plugin,$(PLUGINS),$(plugin)-[0-9]*.zip)
	find . -name __pycache__ -type d -prune -exec rm -rf {} +
	rm -rf dev/*/bench/out plugins/*/evals/results
