# Phase 4 plan — Fast, high-quality ANALOGYKB analogy generation

**Status:** Implementation landed (`sem_v3` code + migration `0004`).  
**Live Test B:** prepared as `fast-20261118-s20261118-n6-sem_v3` — **awaiting spend/sample approval** (`docs/phase4_fast_test_proposal.md`).  
**Evidence base:** `docs/phase3_performance_diagnostic.md` (Pilots 1–2).

Policy version for the redesigned path: **`sem_v3`** (new).  
Preserve `sem_v1` / `sem_v2` pilot records unchanged.

---

## 1. Executive summary

The current pipeline fails to scale because it asks GPT-6.1 Sol (`high`) to perform **full semantic audit + MC construction + long explanations** in one sequential call, with **~20 required structured fields** and **no hard timeouts**. That produced **median construction ~34–52 s** and **outliers of ~21 minutes**, while most rejections were **alignment/suitability**, not proven false KB facts.

**Proposed redesign (`sem_v3`):** a staged, instrumented, deadline-aware pipeline:

1. **Compatibility-aware sampling** (offline) — more than shared relation labels.  
2. **Lightweight LLM screen** (Sol `low`) — reject incompatible pairs before writing questions.  
3. **Compact construction** (Sol `medium`) — stem + 4 options + short rationale; no distractor essays.  
4. **Independent validation** (Sol `medium`) — blind answer uniqueness + structural check; escalate rarely.  
5. **Deterministic gates** (unchanged spirit of `sem_v2`) — material mismatches cannot be overridden by model `accept`.  
6. **Hard wall-clock budget** — **300 s** for a **6-candidate** live performance test, with per-call timeouts, concurrency **2**, resume-safe skip, and honest unfinished reporting.

**Success is dual:** all six previously unseen candidates reach terminal dispositions within 300 s **and** quality gates hold under human inspection. Speed alone is failure.

---

## 2. Revised workflow and architecture

```
ANALOGYKB assertions
        │
        ▼
[Stage 0] Offline sampler + compatibility prefilter   (no API)
        │  fixed seed; exclude prior pilot keys
        ▼
[Stage 1] Lightweight semantic screen                 Sol / low
        │  reject → automated_rejected (screen)
        ▼
[Stage 2] MC construction (survivors only)            Sol / medium
        │  reject → automated_rejected (construct)
        ▼
[Stage 3] Independent validation                      Sol / medium
        │  soft ambiguity → optional escalate         Astra / high (rare)
        ▼
[Stage 4] Deterministic gates + lifecycle update
        ▼
[Stage 5] Audit report (timings, cost, reason codes)
```

**Why not keep one mega-call?** Diagnostic: mega-construction at `high` caused the latency tails; most work was spent writing doomed questions. Screening first converts alignment failures into **cheap early exits**.

**Why not drop the LLM for screening alone?** Deterministic rules from Phase 3 caught **0/39** rejects. A minimal Sol `low` screen is still needed for relational judgment; keep it tiny.

**Simpler alternative considered and rejected for v3:** “medium-only single call” — faster than `high`, but still builds full questions for incompatible pairs and risks missing the 300 s budget if three outliers fire. Staging is the primary lever; effort reduction is secondary.

### Candidate lifecycle (unchanged semantics)

`candidate` → `automated_rejected` | `automated_accepted` | `human_review_required` → human → `released_for_training`.

Record **elimination stage**: `sample_prefilter` | `screen` | `construction` | `validation` | `gate` | `deadline`.

---

## 3. Model and reasoning settings

Verified (OpenAI docs, 2026-11): GPT-6.1 Sol supports `low` | `medium` (default) | `high` | `xhigh` | `max`. Does **not** support `none`/`minimal`. GPT-6.2 Astra remains escalation-only.

| Stage | Model | Effort | Max output tokens (target) | Rationale |
|---|---|---|---:|---|
| Screen | `gpt-6.1-sol` | **`low`** | 400 | Binary compatibility; short reason code |
| Construction | `gpt-6.1-sol` | **`medium`** | 800 | Write MC item without essays |
| Validation | `gpt-6.1-sol` | **`medium`** | 600 | Blind uniqueness + structure |
| Escalation | `gpt-6.2-astra` | **`high`** (not `xhigh`) | 800 | Only if validation = uncertain **and** budget ≥ 45 s remain |
| Gates | local | — | — | Override material defects |

**Not used in the 6-item performance test:** Sol `high`/`xhigh`/`max`, Astra `xhigh`. Those remain available for later research runs under a different policy version.

**Justification:** Prior pilots used Sol `high` for everything; median was already tens of seconds and tails hit 20+ min. OpenAI positions `medium` as the balanced default and `low` for classification-like tasks. Quality is protected by (a) staging, (b) `sem_v2`-style gates, (c) human Test C — not by always-on `high`.

---

## 4. Simplified structured-output schemas (`sem_v3`)

Keep JSON Schema structured outputs (Responses API). Cut required prose.

### 4.1 `SCREEN_SCHEMA` (~8 fields)

```
compatible: boolean
shared_relation_type: string          # specific paraphrase, not KB label alone
abstraction_class: enum[specific_relation_match, defensible_structural_abstraction,
                        weak_broad_similarity, relation_mismatch, uncertain]
direction_ok: boolean
roles_ok: boolean
reason_code: enum[OK, RELATION_TYPE_MISMATCH, ROLE_ALIGNMENT_FAILURE,
                  OVERBROAD_RELATION, AMBIGUOUS_FACT, UNSUPPORTED_SOURCE_ASSERTION,
                  INSUFFICIENT_EVIDENCE, OTHER]
short_reason: string                  # ≤240 chars
decision: enum[pass, reject, uncertain]
```

No distractors, no MC prompt, no per-axis essays.

### 4.2 `CONSTRUCTION_SCHEMA_V3` (~12 fields)

```
relation_ab_type, relation_cd_type: string
stem: [a,b,c]
options: [A,B,C,D]
answer_index: 0..3
answer_letter: A|B|C|D
correct_explanation: string           # ≤200 chars
distractor_tags: {A,B,C,D: short strategy tag}   # not paragraphs
prompt: string
decision: accepted|rejected|needs_review
overall_reason: string                # ≤240 chars
```

Drop: four axis objects with evidence arrays; dual full `RELATION_CHAR` blobs; long `distractor_explanations`; duplicate alignment object (screen already did alignment).

### 4.3 `VALIDATION_SCHEMA_V3` (~10 fields)

```
defensible_answer_letters: [A..D]
chosen_answer_letter: A..D|null
structure_ok: boolean
abstraction_class: enum[...]
defect_codes: [reason_code...]
short_reason: string                  # ≤240 chars
decision: accepted|rejected|needs_review|escalate
```

Intended answer **omitted** from the user payload (unchanged principle).

### 4.4 Gates

Reuse `review/gates.py` logic mapped onto v3 fields (abstraction_class, defect_codes, multiple defensibles). Version as `POLICY_VERSION=sem_v3`. Material mismatch still forces reject even if model accepts.

---

## 5. Sampling improvements

### 5.1 Eligibility for “new” pairs

A pair is **ineligible** if its `candidate_key` appears in any prior `analogy_candidates` row for runs:

- `pilot-20261117-s42-n30-live`
- `pilot-20261118-s20261118-n50-prep`
- (and any future runs)

Also exclude assertion-id pairs already used (same ab/cd ids regardless of key). Query via existing `candidate_keys_for_runs` + assertion id set.

### 5.2 Compatibility prefilter (offline, before API)

Beyond shared `relation_label` + collection:

| Signal | Use |
|---|---|
| Argument arity / token-count similarity | Prefer similar surface complexity (not identical vocabulary) |
| Type cues | Crude heuristics: person-like, place-like, artifact, event, property — prefer matching roles across pairs |
| Direction | Same subject→object pattern for directed relations |
| Source score | Prefer mid/high `source_score` when present |
| Anti-dupe | Reject identical/near-duplicate terms across the four slots |
| Anti-trivial | Cap Antonym/Synonym share (e.g. ≤1 of 6 in the live test) |
| Cross-domain keep | Do **not** require same domain; allow place↔org etc. when roles align |

Record prefilter rejects under stage `sample_prefilter` with reason codes — **no API cost**.

### 5.3 Six-candidate composition (Test B)

| Category | Target n | Example relation mix |
|---|---:|---|
| Encyclopedic | 2 | capital / occupation / border (at most one border) |
| Lexical-semantic | 2 | IsA, PartOf, or Synonym (Antonym ≤1 total) |
| Conceptual | 2 | Causes, HasPrerequisite, UsedFor, CapableOf |

- Seed: **`20261118`** (or approved alternative), recorded in `pilot_runs`.  
- Persist selected candidate IDs **before** the clock starts for API work.  
- **No mid-run substitution** of easier pairs.

### 5.4 Four quality measures (reporting)

Always report separately: source validity ≠ pair compatibility ≠ constructed analogy ≠ MC uniqueness ≠ training suitability. Do **not** treat reject rate as ANALOGYKB error rate.

---

## 6. Timing, timeouts, and the 300-second rule

### 6.1 Clocks

- **Overall deadline:** `time.monotonic()` budget **300.0 s** from Test B start (after sample freeze).  
- **Per API call:** record `request_started_at` (wall), `t0=monotonic()`, on return `t1`, store `duration_ms = (t1-t0)*1000`.  
- Separate `db_write_ms` around judgment inserts.

### 6.2 Per-stage hard timeouts (SDK / HTTP)

| Stage | Timeout | On expiry |
|---|---:|---|
| Screen | **25 s** | mark candidate `deadline` / unfinished; **no retry** |
| Construction | **45 s** | same |
| Validation | **45 s** | same |
| Escalation | **40 s** | skip escalate; leave `human_review_required` if time remains, else unfinished |

Overall: if remaining budget `<` next stage timeout + 5 s slack, **do not schedule** that call; mark unfinished.

### 6.3 Retries

- Max **1** retry only for clear transient network/5xx; **no** retry on timeout.  
- Backoff ≤ 1 s.  
- Disable retry when remaining budget < 15 s.

### 6.4 Interruption semantics

- Stop scheduling new work at budget exhaustion.  
- Cancel local waiters where the client supports timeout (do **not** assume provider cancels billing).  
- Persist partial judgments; set run status `paused_deadline` (new allowed status) or `failed` with notes.  
- Report unfinished candidates explicitly in the summary JSON.

### 6.5 Resume safety (required before any continue)

`run_pilot` / new `run_fast_pilot` **must skip** candidates whose `status ∉ {sampled}` or that already have a terminal screen/construct/validate judgment for this `run_id` + `policy_version`. Idempotency key = `(run_id, candidate_id, stage, prompt_version)`.

---

## 7. Concurrency

**Recommend concurrency = 2** candidate workers for Test B.

- 6 candidates × (screen + optional construct + validate) sequential at even 20–40 s/call cannot reliably fit 300 s.  
- Two workers process independent candidates; each call still timed individually.  
- Shared `SpendTracker` + DB connection pool (or one connection per worker with short transactions).  
- RPM throttle retained.  
- **Do not** use >3 workers for this test; do not hide per-call latency in aggregate-only metrics.

Optional micro-pipeline: finish all screens (parallel 2), then construct/validate survivors (parallel 2) — improves early-exit efficiency.

---

## 8. Database and audit implications

### Migration `0004_phase4_fast.sql` (proposed)

- `api_calls`: add `request_started_at`, `request_finished_at`, `duration_ms`, `reasoning_tokens`, `text_tokens`, `timeout` bool, `retry_backoff_ms`. Fix insert so `created_at` = start or keep start in new columns (do not reuse broken finished=created pattern).  
- `analogy_candidates`: add `elimination_stage`, `policy_version` already present; ensure resume fields.  
- `pilot_runs.status` check: add `paused_deadline`, `failed_deadline`.  
- `semantic_judgments.stage`: add `screen`.  
- `policy_versions`: insert `sem_v3`.  
- Optional `pilot_stage_metrics` table for rollups.

**Preserve:** all prior pilots, assertions, review_events, releases. No AEH / Research_Studio changes.

---

## 9. Modules to modify (implementation map)

| Module | Change |
|---|---|
| `review/client.py` | Start/end timing; timeouts; reasoning token columns; no retry-on-timeout; optional `max_output_tokens` |
| `review/schemas.py` | Add v3 screen/construct/validate schemas; keep v2 intact |
| `review/prompts.py` | `PROMPT_PACK_VERSION=sem_v3`; short stage prompts |
| `review/gates.py` | Map v3 fields; keep hard overrides |
| `review/reason_codes.py` | `POLICY_VERSION=sem_v3`; stage tags |
| `pipeline/sampler.py` | Compatibility prefilter; category quotas for n=6; exclude prior keys |
| `pipeline/stages.py` | `run_screen`, slim construct/validate; elimination_stage |
| `pipeline/pilot.py` | New `run_fast_pilot` with deadline, concurrency 2, resume-skip |
| `cli.py` | `fast-pilot-prepare`, `fast-pilot-run`, `fast-pilot-report` |
| `settings.py` | Timeouts, concurrency, effort defaults, spend cap |
| `migrations/0004_*.sql` | Instrumentation + statuses |
| `tests/test_gates.py`, new `tests/test_fast_pipeline.py`, `tests/test_deadline.py` | Offline |
| `docs/` | Update after implementation (not now) |

---

## 10. Implementation steps (after approval)

1. Land migration 0004 + client instrumentation (mock-tested).  
2. Add v3 schemas/prompts/gates; unit tests with mocks.  
3. Sampler prefilter + offline eligibility queries.  
4. `run_fast_pilot` with deadline + concurrency + resume-skip.  
5. Test A (offline regression) green.  
6. Present Test B sample + cost cap for **live approval**.  
7. Execute Test B only after approval.  
8. Test C human review sheet from DB.  
9. Write results doc; decide whether to scale.

---

## 11. Test A — Offline regression (no paid API)

**Fixtures:** `tests/fixtures/regression_controls.json` + Pilot 1 known goods/bads from `pipeline/reassess.py` / diagnostic examples.

| Expect reject / fail screen | Expect pass path |
|---|---|
| danger:safe :: shade:sunny | stop:go :: black:white |
| marble:stone :: wpm:rate | profit:loss :: always:never |
| bus/gift/happy role shift | fix:break :: high:low |
| movie/laugh/popularity overbroad | water/pipe :: current/wire (structural) |

**Checks:** mock screen rejects known bads; gates still override model accept; deadline logic marks unfinished correctly in simulated slow mocks; resume-skip does not re-queue completed IDs.

Mock tests **do not** prove semantic accuracy.

---

## 12. Test B — Six-candidate live performance benchmark

| Parameter | Value |
|---|---|
| Run id pattern | `fast-2026XXXX-s{seed}-n6-sem_v3` |
| n | **6** (2 encyclopedic, 2 lexical, 2 conceptual) |
| Seed | fixed, recorded |
| Novelty | no prior pilot `candidate_key` / assertion-pair |
| Policy | `sem_v3` |
| Concurrency | 2 |
| Wall-clock | **`time.monotonic()` ≤ 300 s** |
| Substitution | **forbidden** |

### Workload honesty

Terminal disposition ∈ {`automated_accepted`, `automated_rejected`, `human_review_required`} counts as complete.  
`unfinished` / `deadline` / timed-out **do not** count as success.

### Report fields (required)

- Total wall-clock; pass/fail vs 300 s.  
- Per-candidate stage timeline.  
- Per-call duration p50/p90/max by stage.  
- Tokens (in/out/reasoning), cost, retries.  
- Elimination stage counts.  
- Gate overrides.  
- Unfinished list (must be empty for performance success).

---

## 13. Explicit 300-second acceptance test

```
PERFORMANCE PASS iff all of:
  (1) elapsed_monotonic_s <= 300.0
  (2) every one of the 6 frozen candidates has a terminal disposition
  (3) no call retried after timeout; retry count within policy
  (4) timing rows exist for every attempted API call (start, end, duration_ms)
  (5) no re-billing of previously completed (run_id, candidate_id, stage)
  (6) spend_usd <= approved_cap

PERFORMANCE FAIL if any of (1)–(6) fail.
Do not extend the deadline. Do not redefine unfinished as rejected.
```

**Quality PASS (separate):** after Test C, no silent accept of clear source falsehoods or material alignment failures; each auto-accept has exactly one defensible answer; cross-domain structural items not blanket-banned. Six items cannot establish population rates.

---

## 14. Estimated API cost and spending cap

Assumptions (conservative): Sol screen `low` ~$0.01–0.03; construct/validate `medium` ~$0.02–0.06 each; rare Astra ≤1 call ~$0.10–0.30.

| Scenario | Est. calls | Est. USD |
|---|---:|---:|
| All 6 screen-reject | 6 | ~$0.10–0.20 |
| Typical (3 construct+validate) | ~12–15 | ~$0.40–0.90 |
| Worst (6 full + 1 escalate) | ~19 | ~$1.20–2.00 |

**Recommended enforceable cap for Test B: $5.00**  
(Principal risk is latency, not dollars.)

Live execution still requires explicit approval of sample IDs + cap.

---

## 15. Risks and limitations

| Risk | Mitigation |
|---|---|
| Provider tails still exceed 45 s at `medium` | Hard timeout → unfinished → **performance FAIL** (informative) |
| `low` screen too harsh / too soft | Offline mocks + human Test C; tune reason codes, not effort first |
| Compatibility prefilter biases to trivial antonyms | Quotas + cross-domain role matching; report relation mix |
| Timeout still billed by provider | Budget accounting assumes possible charge; cap protects account |
| Concurrency races | Short transactions; candidate-level locking |
| Six-item sample underpowered | Treat as latency + qualitative quality only |
| Cancel ≠ provider abort | Document; prefer not starting calls near deadline |

---

## 16. Decisions requiring your approval

1. **Adopt `sem_v3` staged design** (screen → construct → validate) as described.  
2. **Default efforts:** screen `low`, construct/validate `medium`, Astra escalate `high` only.  
3. **Concurrency = 2** and per-call timeouts (25/45/45 s).  
4. **Test B:** n=6, 300 s hard fail, seed choice, $5 spend cap.  
5. **Authorize implementation** of code/migrations (still no live calls until Test B approval).  
6. **Later:** approve the concrete 6 candidate IDs + live `fast-pilot-run`.

---

## Appendix A — Mapping to diagnostic recommendations

| Diagnostic item | Plan response |
|---|---|
| Instrument true durations | §6, migration 0004, client.py |
| Screen before construct | Stages 1–2 |
| Medium default | §3 |
| Resume-skip | §6.5 |
| Sampler compatibility | §5 |
| No concurrency until latency fixed | Concurrency only with timeouts + small n; measure per-call |

## Appendix B — What this plan deliberately does not do

- Resume the unfinished 16 Pilot-2 candidates under `sem_v2`/`high` (wrong tool for a 5-minute test).  
- Change AEH, Research_Studio, or frozen benchmarks.  
- Declare ANALOGYKB “mostly wrong” from reject rates.  
- Implement or spend before your approval.
