# What only Wolfpack needs. The root Makefile includes this file.

ARM  ?= wolfpack
PART ?=
EVAL_FLAGS_wolfpack = --scaffold --allow-tools Bash Edit Write

.PHONY: bill-wolfpack scaffolds-wolfpack scaffolds-check-wolfpack ablation-wolfpack compare-wolfpack mod-wolfpack

check-wolfpack: bill-wolfpack scaffolds-check-wolfpack
eval-wolfpack ablation-wolfpack: scaffolds-check-wolfpack

##@ Wolfpack only
## bill-wolfpack : What it costs in context, against the budgets
bill-wolfpack:
	$(PY) dev/wolfpack/bench/token_bill.py --json dev/wolfpack/bench/out/token-bill.json

## scaffolds-wolfpack : Rebuild the eval fixtures after a change to a fixture, the CLI or the version
scaffolds-wolfpack:
	$(PY) dev/wolfpack/bench/build_scaffolds.py
scaffolds-check-wolfpack:
	$(PY) dev/wolfpack/bench/build_scaffolds.py --check

## ablation-wolfpack PART=<path> : Evals with one component in and out (costs money), e.g. PART=agents
ablation-wolfpack:
	@test -n "$(PART)" || { echo "Set PART to a path in plugins/wolfpack, for example PART=skills/wolfpack/packs"; exit 2; }
	bash dev/wolfpack/bench/component_ablation.sh $(PART) $(if $(CASE),--case $(CASE)) --runs $(RUNS) -j $(JOBS) --max-cost-usd $(COST)

## compare-wolfpack ARM=wolfpack|plain : The export feature with Wolfpack or plain Claude (costs money)
compare-wolfpack:
	$(PY) dev/wolfpack/bench/feature_compare.py $(ARM) $(RUNS)

## mod-wolfpack : Test the pane and the row above the prompt (needs Claude Code; no model, no cost)
mod-wolfpack:
	@d=$$(mktemp -d) && trap 'rm -rf "$$d"' EXIT && cp -R plugins/wolfpack "$$d/wolfpack" && \
	cp -R dev/wolfpack/tests/mod "$$d/wolfpack/tests" && claude plugin validate "$$d/wolfpack" && claude plugin test "$$d/wolfpack"
