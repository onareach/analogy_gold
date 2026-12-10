# Second pilot proposal — awaiting approval

**Do not launch live processing until the spend cap and candidate selection below are explicitly approved.**

## Sample

| Field | Value |
|---|---|
| Run id | `pilot-20261118-s20261118-n50-prep` |
| Policy | `sem_v2` |
| n | 50 |
| Seed | `20261118` |
| Excluded prior run | `pilot-20261117-s42-n30-live` (30 keys) |

### Composition by category

| Category | Count |
|---|---:|
| Encyclopedic | 16 |
| Lexical-semantic | 17 |
| Conceptual | 17 |

### Composition by relation

| Relation | Count |
|---|---:|
| capital | 5 |
| Synonym | 5 |
| IsA | 5 |
| Antonym | 4 |
| Causes | 4 |
| HasPrerequisite | 4 |
| place of birth | 4 |
| shares border with | 4 |
| UsedFor | 3 |
| CapableOf | 3 |
| occupation | 3 |
| PartOf | 3 |
| HasSubevent | 3 |

Antonym is capped so it cannot dominate the sample.

Staging: `data/staging/pilot-20261118-s20261118-n50-prep/` (`sample_manifest.json`, `candidates.jsonl`).

## Cost estimate (conservative)

Models: **GPT-6.1 Sol** (construction + validation, effort `high`) and **GPT-6.2 Astra** (escalation ~25%, effort `xhigh`).

| Metric | USD |
|---|---:|
| Estimated base | ~$10.06 |
| With retry buffer (×1.5) | ~$15.10 |
| **Recommended enforceable spend cap** | **$26.42** |

Assumptions: 2 primary calls/candidate, ~4k in / 6k out tokens (reasoning billed as output), 25% escalation. First live pilot (n=30) actually spent **$0.81**, so realized cost may be lower — the cap is intentionally conservative.

Account monthly ceiling ($120) is **not** authorization to spend that amount on this experiment.

## Pre-flight checklist (completed offline)

- [x] Offline unit / gate tests (`pytest`: 34 passed)
- [x] Migration `0003_phase3_precision` applied
- [x] First-pilot reassessment under `sem_v2` recorded (append-only)
- [x] Sample prepared with fixed seed; first-pilot keys excluded
- [ ] API model access re-check (`analogy-gold openai-check`) — before live
- [ ] User approval of sample + spend cap
- [ ] Set `ANALOGY_GOLD_OPENAI_ENABLED=true` and `ANALOGY_GOLD_OPENAI_MAX_SPEND_USD=26.42` (or approved value)
- [ ] Live: `analogy-gold pilot-run --run-id pilot-20261118-s20261118-n50-prep --live --approve-spend --spend-cap 26.42`

## Approvals needed from you

1. Confirm the **50-candidate composition** above (or request a re-sample with a different seed).
2. Confirm the **spend cap** (recommended **$26.42**, or a lower approved ceiling).
3. Explicit go-ahead to run the live pilot after (1)–(2).
