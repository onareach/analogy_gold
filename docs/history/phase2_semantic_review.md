# Phase 2 — API-assisted semantic review

## Goal

Transform ANALOGYKB assertions into high-quality analogy-recognition training questions
with auditable construction and independent validation stages.

## Credential loading (Research_Studio compatible)

Research_Studio (`~/main_projects/research_studio`) supplies `OPENAI_API_KEY` via environment /
dotenv and uses the official OpenAI SDK plus `POST /v1/responses` in places.

analogy_gold does **not** import Research_Studio. It resolves credentials in this order:

1. `ANALOGY_GOLD_OPENAI_API_KEY`
2. `OPENAI_API_KEY` (same variable name as Research_Studio)
3. `ANALOGY_GOLD_OPENAI_DOTENV` → external dotenv path
4. Known Research_Studio dotenv paths (read-only), if present
5. Local gitignored `.env`

Never commit keys. Prefer `export OPENAI_API_KEY=...` in the shell.

## Models (verified against OpenAI docs, 2026-11)

| Role | Model ID | Pricing (std, /1M tokens) | Reasoning effort |
|---|---|---|---|
| Primary | `gpt-6.1-sol` | $2 in / $10 out | `high` (configurable) |
| Escalation | `gpt-6.2-astra` | $8 in / $40 out | `xhigh` (configurable) |

Both support the Responses API and Structured Outputs. There is no public model named
exactly `gpt-6-astra`; the documented escalation identifier is **`gpt-6.2-astra`**.

Models are configurable via env (`ANALOGY_GOLD_OPENAI_PRIMARY_MODEL`,
`ANALOGY_GOLD_OPENAI_ESCALATION_MODEL`). The code does **not** silently fall back to a
smaller model if Sol/Astra are inaccessible — it reports `ModelUnavailableError`.

## Judgment axes

Each structured judgment records separate fields for:

- Factual validity
- Relational consistency / specificity
- Analogy quality
- Answer uniqueness (validation stage)
- Training suitability

Plus decision + overall reason. Confidence alone is never treated as proof.

## Pipeline stages

1. **Deterministic triage** (existing) — structural only.
2. **Stratified sampling** — encyclopedic / lexical-semantic / conceptual (includes Antonym stress items).
3. **Stage A construction** — relation check + MCQ generation (knows source pairs).
4. **Stage B independent validation** — sees question without intended answer key.
5. **Escalation** — Astra on conflicts / ambiguity (live mode only).
6. **Human review** — `needs_human` status for unresolved cases.

PostgreSQL tables: `pilot_runs`, `analogy_candidates`, `semantic_judgments`, `spend_ledger`,
plus existing append-only `review_events` / `api_calls`.

## Spend control

- Default `ANALOGY_GOLD_OPENAI_MAX_SPEND_USD=0` and `OPENAI_ENABLED=false`.
- Live runs require `--approve-spend` and a positive cap.
- Cap is enforced in code before/after calls; interrupted runs resume via request-hash cache.

## CLI

```bash
analogy-gold openai-check          # auth + model retrieve (no generation)
analogy-gold pilot-estimate --n 30
analogy-gold pilot-prepare --n 30 --seed 42
analogy-gold pilot-run --run-id ... --mock
# live only after explicit spend approval:
analogy-gold pilot-run --run-id ... --live --approve-spend --spend-cap 15
```

## Limitations

- Separate API calls do not guarantee independent judgments.
- Models can be factually wrong; uncertain facts must be escalated or human-reviewed.
- AEH receives only frozen JSONL exports — no DB coupling.
