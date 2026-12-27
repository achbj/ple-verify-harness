# PLE Verify Harness

Autonomous agent harness for **Physical Engineering's Last Exam (PLE)**. Built around a single cache hot worker loop with deterministic preflight discovery, a two phase deliverable locked pacing gate, source grounded evidence tracking, protected feasible incumbent checkpoints, selective visual inspection, zero token structural engineering audits, four tier world application mutation safeguards, and a selective fresh context independent reviewer.

## Architecture

| File | Role |
|---|---|
| `serve.py` | WebSocket entry point running `taskbridge.run` |
| `taskbridge.py` | Unmodified competition serve protocol and MCP client |
| `harness.py` | Continuous cache hot worker loop, two phase deliverable locked pacing gate, streaming transport, retries, context compaction, and telemetry |
| `tools.py` | Preflight bootstrap, preserved shell output pagination, paginated file reads, selective visual inspection (`inspect_visual`), lazy MCP discovery with image preservation, evidence register (`record_evidence`), and incumbent snapshots (`checkpoint_incumbent`) |
| `verify.py` | Four tier pre action world mutation gate, counterfactual `v1` snapshots, zero token structural and spreadsheet checks (formula errors, constant numeric columns, sparse constraint registers, untouched starter templates), incumbent restoration, and fresh context independent review |
| `tests/` | 20 automated unit and mock Neon gateway tests covering parallel thought signatures, fragmented streams, `xhigh` effort defaults, cancellation, visual payloads, Excel auditing, untouched starter templates, and world action deduplication |
| `artifacts/` | Complete 29/29 public dev sweep (`28/29` usable, `12/12` World MCP tasks usable, `130 MiB` total repository size) |
| `scripts/lint_prose.py` | Markdown prose linter for documentation checks |

## Stage 2 Model Configuration and Dev Artifact Disclosure

`submission.yaml` targets `google-cloud/gemini-4-neon` with `REASONING_EFFORT: "xhigh"`, `MAX_OUTPUT_TOKENS: "65536"`, `COMPACT_AT_TOKENS: "280000"`, `MAX_MODEL_CALLS: "0"` (timeout paced from `limits.agent_timeout_sec`), and all four harness stages enabled (`ENABLE_BOOTSTRAP`, `ENABLE_VISION`, `ENABLE_VERIFIER`, `ENABLE_REVIEWER`).

Committed dev `artifacts/` were generated locally under a zero dollar student compute budget using free `openai-compatible/nvidia/nemotron-3.5-super-vl-120b-a12b` and free local proxy judges (`gemini-3.1-flash-lite`, then `nvidia/nemotron-3.5-lightning-30b-a3b`) before flipping `submission.yaml` to `google-cloud/gemini-4-neon` for Stage 2. Cross family portability and Gemini wire compatibility were verified live with zero code changes on `gemini/gemini-3.1-flash-lite` (three tier `Config A`, `Config B`, `Config C` paired ablation) and official Stage 2 model `gemini/gemini-helium` (`cooling-water-flush-plan` `0.0639` in 16 calls at `\$0.97` and `seismic-diaphragm-shear` `0.1529` in 9 calls at `\$0.51`).

## Local Verification

Run the 20 offline unit tests and prose linter from this repository:

```bash
uv run --with openai==3.26.1 --with websockets==15.0.1 python -m unittest discover -s tests -v
python3 scripts/lint_prose.py README.md
```

Run official kit validation and artifact review from the sibling `ple/` directory:

```bash
cd ../ple
uv run python -m kit validate ../ple-verify-harness
uv run python -m kit artifacts ../ple-verify-harness
```

## License

Licensed under the Apache License, Version 2.0. See `LICENSE`.
