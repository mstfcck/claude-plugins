# Wolfpack development

Everything here supports the plugin in [plugins/wolfpack](../../plugins/wolfpack) and does not ship with it. Run the `make` commands from the repository root.

| Path | What it is |
|---|---|
| [SPEC.md](SPEC.md) | The design |
| `tests/` | Unit tests (Python stdlib `unittest`) |
| `fixtures/` | Sample repositories for evals and benchmarks; `manifest.json` lists their seeded defects |
| `bench/token_bill.py` | Measures what the plugin costs in context; CI fails when it goes over `bench/budgets.json` |
| `bench/build_scaffolds.py` | Turns fixtures and `bench/states/` into the eval `fixture.sh` scripts |
| `bench/feature_compare.py` | The cost of one feature with Wolfpack and with plain Claude (costs money) |
| `plugin.mk` | The `make` commands that only Wolfpack has |

The eval cases are in `plugins/wolfpack/evals/`, because `claude plugin eval` needs them inside the plugin. After you change the CLI, a fixture or the plugin version, run `make scaffolds-wolfpack`.

```bash
make eval-wolfpack CASE=done-gate RUNS=3
```
