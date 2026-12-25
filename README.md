# PLE Verify Harness

Autonomous agent harness for **Physical Engineering's Last Exam (PLE)**. Built around one continuous worker loop with deterministic preflight discovery, source grounded evidence tracking, protected feasible incumbent checkpoints, selective visual inspection, world application mutation safeguards, and independent post completion review.

## Architecture

| File | Role |
|---|---|
| `serve.py` | WebSocket entry point running `taskbridge.run` |
| `taskbridge.py` | Unmodified competition serve protocol and MCP client |
| `harness.py` | Continuous worker loop, streaming transport, retries, context compaction, call budgeting, and telemetry |
| `tools.py` | Preflight bootstrap, preserved shell output, paginated file reads, visual inspection, lazy MCP discovery with image preservation, evidence register, and incumbent snapshots |
| `verify.py` | Pre action world mutation gate, counterfactual first completion snapshots, deterministic file and Excel checks, incumbent restoration, and fresh context independent review |
| `tests/` | Unit and mock gateway regression tests covering parallel thought signatures, fragmented streams, cancellation, visual payloads, Excel auditing, and world action deduplication |
| `scripts/lint_prose.py` | Markdown prose linter for documentation and writeup checks |

## Quick local verification

Run the offline regression test suite and prose linter from this repository:

```bash
python3 -m unittest discover -s tests -v
python3 scripts/lint_prose.py README.md
```

Run the official kit validation from the sibling `ple/` directory:

```bash
cd ../ple
uv run python -m kit validate ../ple-verify-harness
uv run python -m kit check ../ple-verify-harness --env-file local.env --rebuild --cancel-test
```

## Model configuration

`submission.yaml` defaults to `gemini/gemini-helium` with `MAX_MODEL_CALLS: "35"` for zero cost development through Google AI Studio. Before final Kaggle submission, update `model_api` to `google-cloud/gemini-4-neon` (or `google-cloud/gemini-helium`) and set `MAX_MODEL_CALLS` to `"0"` so Stage 2 runs without artificial call caps.

## License

Licensed under the Apache License, Version 2.0. See `LICENSE`.
