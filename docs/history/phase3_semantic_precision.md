# Phase 3 — Relational precision (`sem_v2`)

Strengthens semantic validation on the existing analogy_gold workbench without rewriting the pipeline or touching AEH / Research_Studio.

## Policy version

| Version | Role |
|---|---|
| `sem_v1` | Phase 2 construction + independent validation |
| `sem_v2` | Per-pair relational characterization, alignment / abstraction classes, deterministic gates, separate lifecycle |

## Structured review fields

Each judgment records (when applicable):

1. **relation_ab / relation_cd** — independent characterizations (`relation_type`, directed interpretation, argument types, roles, modality, temporal/causal structure, qualifications).
2. **alignment** — types/directions/roles/modality match flags, omitted-participant flag, element mapping, shared-structure explanation, `abstraction_class`.
3. **abstraction_class** (top-level mirror):
   - `specific_relation_match`
   - `defensible_structural_abstraction` (allowed when roles/structure align)
   - `weak_broad_similarity` → must not auto-accept
   - `relation_mismatch` → must not auto-accept
   - `uncertain` → human review

## Deterministic gates

`review/gates.py` applies hard rejects that **override** a model `accept=true`:

| Code | Meaning |
|---|---|
| `RELATION_TYPE_MISMATCH` | Independently characterized types disagree (or abstraction = `relation_mismatch`) |
| `ROLE_ALIGNMENT_FAILURE` | Corresponding arguments play inconsistent roles |
| `OVERBROAD_RELATION` | `weak_broad_similarity` |
| `OMITTED_PARTICIPANT` | Missing participant materially changes the relation |
| `DIRECTION_MISMATCH` | Relationship directions disagree |
| `MULTIPLE_DEFENSIBLE_ANSWERS` | More than one MC option defensible |
| `UNSUPPORTED_SOURCE_ASSERTION` | Source facts fail |
| `TRAINING_SHORTCUT` | Solvable by surface cues / unsuitable for training |
| `MODALITY_MISMATCH` | Soft → `human_review_required` |
| `AMBIGUOUS_FACT` / `INSUFFICIENT_EVIDENCE` | Soft → review |

Both **model recommendation** and **gate decision** are stored. No weighted score can compensate for a material relation mismatch.

## Lifecycle statuses

Separate from legacy pilot `status` (which preserves original pilot outcomes):

`candidate` → `automated_rejected` | `automated_accepted` | `human_review_required` → `human_approved` | `human_rejected` → `released_for_training`

Automated acceptance is **not** release for training.

## Construction / validation separation

Unchanged: construction proposes the item; independent validation receives the stem **without** the intended answer and without the constructor’s rationale. Gates still apply after validation/escalation. Primary reviewer: GPT-6.1 Sol (`high`); escalation: GPT-6.2 Astra (`xhigh`).

## Migration

`migrations/0003_phase3_precision.sql` — lifecycle / gate columns, `policy_versions`, `rejection_codes`, extended judgment stages (`gate`, `policy_reassess`).

## Regression

- Unit: `tests/test_gates.py` (model accept overridden on mismatch; positive / structural controls).
- Fixture: `tests/fixtures/regression_controls.json`.
- Offline reassess of first-pilot accepts: `analogy-gold reassess-pilot`.

Live model regression remains optional and cost-bearing; do not run without spend approval.

## CLI additions

```bash
analogy-gold reassess-pilot --run-id pilot-20261117-s42-n30-live
analogy-gold pilot-prepare --n 50 --seed 20261118 --run-id pilot-20261118-s20261118-n50-prep
# excludes first live pilot keys by default
```

## First-pilot diagnostic

See `docs/phase3_first_pilot_reassess.md`. Original `status=accepted` rows are preserved; new `policy_reassess` judgments and lifecycle updates are append-only under `sem_v2`.

## Second pilot (prepared, not launched)

Sample `pilot-20261118-s20261118-n50-prep` (n=50, seed `20261118`, ~⅓ each category, Antonym capped, first-pilot keys excluded).

**Awaiting explicit cost/sample approval before any live run.**
