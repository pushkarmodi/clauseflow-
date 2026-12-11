# ClauseFlow

Checks what your **code** does with customer data against what your **contracts** promise.
Pipeline: extract obligations (Claude, verbatim-quote verified) -> deterministic scan of SDKs, hosts and Terraform -> Claude classifies data categories per call site -> checker joins flows, `registry/vendors.yaml` (illustrative, verify before production use) and obligations -> Markdown and JSON report.

## Status
- M1 fixtures, M2 scanner and config-only mode, M3/M4 code and tests with mocked LLM: done.
- LLM stages have **not been run against the real API** (no `ANTHROPIC_API_KEY` was available). M6 demo PR and benchmark numbers for full ClauseFlow are pending.
- The fixture is **synthetic** (14 seeded violations, 6 decoys). Config-only mode is our own re-implementation of configuration-only scope, not the ClauseOps product.
- All numbers come from `bench/results.json` (`python -m bench`); none are quoted here by hand. Currently that file holds the config-only result only.

## Use
    pip install -r requirements.txt
    python -m clauseflow scan fixtures/acme-app --contracts fixtures/contracts            # needs ANTHROPIC_API_KEY
    python -m clauseflow scan fixtures/acme-app --contracts fixtures/contracts --config-only --obligations fixtures/contracts/obligations.reference.json
    python -m bench
    pytest
Model, runs and paths: `config.yaml` (`CLAUDE_MODEL` env overrides).

## Demo script
1. Show the DPA clause (`fixtures/contracts/*.md`, section 4.2): "Customer Personal Data shall be processed only within the EEA..." and Annex 3.
2. Run config-only mode. It catches 5 of 14 seeded violations, all configuration-level (Terraform), and none of the 9 code-level ones. It reports nothing about `api/src/errors.ts:14`, where Sentry has a US DSN and `user.email` is attached.
3. Run full ClauseFlow (needs `ANTHROPIC_API_KEY`) to surface the code-level violations with clause and `file:line` evidence, then show the benchmark table from `bench/results.json`.
