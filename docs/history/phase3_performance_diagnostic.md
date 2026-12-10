# analogy_gold — Pilot performance & rejection diagnostic

**Date:** 2026-11-17  
**Scope:** Offline analysis of stored PostgreSQL records only. **No new live API calls.**  
**Policy note:** Pilot 1 ran under `sem_v1`. Pilot 2 (partial) ran under `sem_v2`. Offline reassessments of Pilot 1 accepts used `sem_v2` but did not rewrite original Pilot 1 decisions.

Machine-readable extract: `data/staging/diagnostics/full_diagnostic.json` (gitignored staging).

---

## Executive summary

| Question | Answer from stored evidence |
|---|---|
| **Why so slow?** | Almost entirely **provider-side latency on sequential Sol `high` construction calls**. Six Pilot-2 construction calls exceeded **10 minutes** (three ≈ **21 minutes**). Wall-clock duration was **not instrumented** (`created_at` ≈ `finished_at` at insert-after-completion); latency is inferred from gaps between successive `api_calls` rows. Correlation of proxy latency with reasoning-token count is only **r ≈ 0.29** — long waits are **not** explained by “more thinking tokens” alone. Suspected contributor: OpenAI queueing / variable response time under `high` effort + large structured schemas. Local Python/Postgres overhead is negligible relative to multi-minute API waits. Retries: essentially none on succeeded paths. Architecture is **fully sequential** (no concurrency). |
| **What share of rejects were bad ANALOGYKB source facts?** | **Small.** Pilot 1: **5 / 20** rejects with `factual_validity=fail` (~25% of rejects; ~17% of all 30). Pilot 2 done set: **2 / 19** non-accepts with `fact=fail` (~11% of non-accepts; **2 / 34** done ≈ 6%). Many more were **`uncertain`**, which is **not** the same as proven false. |
| **What drove most rejection?** | **Relational alignment / analogy construction**, not proven KB falsehood. Pilot 1 (reason-text refined): **14 / 20** primarily alignment/analogy. Pilot 2: **15 / 19** non-accepts tagged primarily as alignment defects under `sem_v2` gates; **11 / 34** done had `factual_validity=uncertain`. Training-suitability and multi-defensible answers appear as secondary tags. |
| **Change first?** | (1) **Instrument true request start/end + reasoning tokens already partially stored.** (2) **Split construction into cheaper stages** (pair-screen → construct only if aligned). (3) **Default Sol to `medium`** with escalation only on ambiguity. (4) **Add resume-skip** so interrupted pilots do not re-bill completed candidates. (5) **Sampler: pair-compatibility prefilter** before API. |
| **Best verifying experiment?** | A **fixed 12-item offline-labeled micro-benchmark** (known goods/bads from Pilot 1) comparing `high` vs `medium` construction+validation — **requires approval** before any spend. |

---

## 1. Verified state of the interrupted second pilot

| Field | Value |
|---|---|
| Run id | `pilot-20261118-s20261118-n50-prep` |
| DB status | `paused_cap` *(manual stop for investigation; note recorded — not a spend-cap trip)* |
| Mode | live |
| Created → finished | 2026-11-17 18:15 → 21:34 PT (~**199 minutes** calendar) |
| Spend (ledger / run) | **$1.428646** (cap was $26.42) |
| Live process | **Stopped** (no `pilot-run` worker) |

### Final candidate counts (authoritative)

| Status | Lifecycle | Count |
|---|---|---:|
| accepted | automated_accepted | **15** |
| rejected | automated_rejected | **15** |
| needs_human | human_review_required | **4** |
| sampled | candidate | **16** |
| **Done** | | **34 / 50** |

Earlier “26 done / $1.12” was a mid-run snapshot; **8 more candidates completed** before the stop.

### Resume readiness — **partial, with a gap**

- Completed candidates retain judgments, questions, `api_calls`, and `spend_ledger`.
- **16** remain `sampled` and could be processed later.
- **Gap:** `run_pilot` currently iterates **all** candidates for a run and does **not** skip already-accepted/rejected rows. A naive restart would **re-bill completed work**. Resume-safe skip logic is **not implemented** yet (recommendation below). First-pilot records were **not** altered by the stop.

---

## 2. Timing breakdown (proxy latency)

### Instrumentation limitation (fact)

`api_calls.finished_at` is set to `now()` at **insert-after-response**. `created_at` defaults to the same insert time. Therefore **true request duration is not stored**.

**Proxy used:** seconds between consecutive `api_calls.created_at` within a run, attributed to the **preceding** call (includes tiny local overhead).

### Pilot 1 (`sem_v1`, n=30, completed, ~45 min, $0.81)

| Stage | n (with next event) | median | mean | p90 | max |
|---|---:|---:|---:|---:|---:|
| construction | 30 | **34 s** | 80 s | 61 s | **1252 s (~21 min)** |
| independent_validation | 10 | 21 s | 24 s | 38 s | 39 s |
| escalation (Astra) | 2 | 29 s | 29 s | 31 s | 31 s |

### Pilot 2 (`sem_v2`, 34/50 done, ~199 min calendar, $1.43)

| Stage | n | median | mean | p90 | max |
|---|---:|---:|---:|---:|---:|
| construction | 33 | **52 s** | **220 s** | **690 s** | **1299 s (~22 min)** |
| independent_validation | 19 | 40 s | 40 s | 48 s | 88 s |

**Throughput:** Pilot 2 ≈ **34 candidates / ~3.3 h active ≈ 10 candidates/hour** sequential — unacceptable for thousands of items.

---

## 3. Longest individual API calls

### ~20-minute construction calls (Pilot 2)

| api_call_id | Proxy duration | Reasoning tokens | Output tokens | Input tokens | Cost |
|---:|---:|---:|---:|---:|---:|
| **76** | **21.7 min** | 2908 | 4459 | 1536 | $0.048 |
| **47** | **21.0 min** | 1552 | 2914 | 1534 | $0.032 |
| **52** | **20.8 min** | 912 | 2250 | 1536 | $0.026 |

Pilot 1 longest: call **12**, construction, proxy **~20.9 min**, reasoning **1409**, output 2222, input 912, effort `high`.

**What logs show:** These are ordinary Sol `high` construction calls that eventually **succeeded** (not failed retries). Prompt user payloads are small (~300–330 chars); instruction text ~1.8–2.7 KB. Structured schema is large (~5.4 KB JSON schema).

**What we cannot prove from records:** queue wait vs model compute vs network stall.  
**What we can say:** Latency is **not** tightly tied to reasoning-token count (Pilot 2 corr ≈ **0.29**). Call 52 waited ~21 min with only **912** reasoning tokens.

**Retries / rate limits:** No failed API rows with rate-limit errors in these pilots’ succeeded ledgers; `attempt` stayed at 1 for the long calls. RPM throttle exists but would sleep seconds, not tens of minutes.

---

## 4. Token usage and retries

| Pilot | API calls | Prompt tokens (sum) | Completion tokens (sum) | Mean completion | Max completion | Mean reasoning | Max reasoning | Failed calls |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| P1 | 43 | 38.7k | 66.8k | 1553 | 4274 | 836 | 3489 | 0 in extract |
| P2 | 53 | 80.5k | 126.8k | 2392 | 5832 | 1128 | 4457 | 0 in extract |

- Reasoning tokens **are** present in stored `response_payload.raw.usage.output_tokens_details.reasoning_tokens`.
- `text_tokens` often absent in stored usage details.
- Pilot 2 inputs ~**1500** tokens/call vs Pilot 1 ~**900** — consistent with larger `sem_v2` instructions/schemas.

Cost reality: expensive in **time**, not dollars — **~$0.04/candidate** average on Pilot 2 so far, but **minutes** per construction.

---

## 5. Prompt / structured-output complexity

| Component | Size |
|---|---:|
| SYSTEM_COMMON | 1,218 chars |
| Construction instructions | 1,522 chars |
| Validation instructions | 1,195 chars |
| Construction JSON schema | 5,418 chars |
| Validation JSON schema | 5,243 chars |

Construction requires **20** top-level fields (axes + dual relation chars + alignment + full MC item + distractor essays). Validation requires **16**, including per-option relations.

**Essential for research quality:** independent per-pair characterization, alignment/abstraction class, unique-answer check, separation of construction vs blind validation.

**Likely over-weight for every candidate:** long distractor essays; bundling factual KB audit + analogy structure + full item writing in **one** `high` call; always-on `high`/`xhigh`.

**Redundant passes:** Construction already decides reject; validation still runs only when construction accepts — good. Escalation rare in P2 (none completed before stop). No evidence of retry storms.

---

## 6–7. Rejection taxonomy (separate quality measures)

### Definitions used

| Code | Meaning |
|---|---|
| **A** Source-data defect | `factual_validity=fail` or clear unsupported/wrong assertion |
| **B** Relational-alignment defect | Valid-or-uncertain facts but mismatch / overbroad / role issues |
| **C** Question-construction defect | Multiple defensible answers / bad key / distractors |
| **D** Training suitability | Obscure recall, shortcuts, uninformative |
| **E** Uncertainty | Insufficient evidence; not proven false |

Multiple tags allowed; **primary** assigned with priority A→B→C→D→E.

### Pilot 1 rejects (n=20) — refined from stored reasons + ratings (`sem_v1`)

| Primary | Count | Share of rejects |
|---|---:|---:|
| **B alignment / analogy** | **14** | 70% |
| **A source fail** | **5** | 25% |
| **D training** | **1** | 5% |

By category (primary):

| Category | A | B | D |
|---|---:|---:|---:|
| Encyclopedic | 0 | 9 | 0 |
| Lexical-semantic | 1 | 3 | 1 |
| Conceptual | 4 | 2 | 0 |

`factual_validity` on Pilot 1 done set: pass 21, uncertain 4, **fail 5**.

### Pilot 2 non-accepts among done (15 rejected + 4 needs_human = 19)

From automated `sem_v2` reason codes / abstraction (primary heuristic):

| Primary | Count |
|---|---:|
| **B alignment** | **15** |
| **A source** | **2** |
| **E uncertainty** | **2** |

`factual_validity` on **all 34 done**:

| Rating | Count | Note |
|---|---:|---|
| pass | 21 | Includes all 15 accepts + 4 needs_human + 2 rejects |
| **uncertain** | **11** | All ended **rejected** — **not counted as proven KB errors** |
| **fail** | **2** | Clearest source defects |

Abstraction among done: specific_match 15, defensible_abstraction 7, relation_mismatch 7, uncertain 4, weak_broad 1.

### Four quality measures (do **not** equate reject rate with “% bad ANALOGYKB”)

| Measure | Pilot 1 evidence | Pilot 2 done evidence |
|---|---|---|
| **Source assertion validity** | 5/30 fail (~17%); 4 uncertain | **2/34 fail (~6%)**; **11/34 uncertain (~32%)** |
| **Analogy validity** | Majority of rejects are alignment/analogy | Dominant reject driver under `sem_v2` |
| **Question validity** | Rare explicit multi-answer in P1 | Present via codes but usually co-occurs with B |
| **Training suitability** | Often tagged fail alongside other issues | Frequent secondary tag; not usually sole cause |

### Concrete examples

**A — source fail (P2):** `Ramon Gener Sala : baritone :: Abdul Karim Ghaznavi : princely state` (occupation) — second “occupation” not parallel; model marked fact fail + relation_mismatch.

**B — alignment (P1 style):** encyclopedic capital/border pairs that share a **label** but not a clean, fair training analogy (obscure polities / historical scope).

**E — uncertain ≠ false (P2):** `Fairfax County : Fairfax :: Moscow Oblast : Krasnogorsk` — structure possibly defensible; factual seat status uncertain → rejected/escalated path, **not** proof Wikidata is wrong.

---

## 8. Sampling bias

Sampler pairs two assertions that share a **relation_label** (+ collection), with length filters — **no compatibility check** beyond that.

| Observation | Evidence |
|---|---|
| Label match ≠ analogy | High B-primary rejects |
| Encyclopedic hard | P1 encyclopedic accept **1/10**; P2 encyclopedic **6/16** among done (better but still weak on borders: **0/4** shares-border accepted) |
| Antonym easy | P1 Antonym **4/4**; P2 **3/4** |
| Conceptual barely started in P2 | Only **1** conceptual done before stop (Causes reject) |
| Broad ConceptNet | Causes/UsedFor/IsA produce many weak or mismatched alignments even when facts “pass” |
| Obscurity | Proper-name encyclopedic items drive uncertainty and training-suitability concerns |

**How much rejection is sampling vs bad facts?** Stored evidence supports: **most rejection is pair incompatibility / weak analogy under a shared label**, plus **uncertainty on obscure entities** — **not** a majority of demonstrably false KB triples in these samples.

**Proposed sampling (design only; not implemented):**

1. Prefer mid-frequency concepts; optional familiarity priors **without** eliminating all proper names.
2. Pair-compatibility score: similar string length, shared POS/pattern, overlapping type cues, reject identical/near-duplicate terms.
3. Stratify **within** relation by difficulty band; cap Antonym; upsample clean PartOf/Synonym/IsA with type checks.
4. Optional cheap deterministic **pair screen** before any API call.
5. Keep some cross-domain structural candidates deliberately (do not filter only to “easy English”).

---

## 9. Deterministic checks vs stored pilots

Prototype flags tested offline (identical terms, repeated entities, tiny/long strings, incomplete surfaces, a few vague effect words):

| Pilot | Rejects with any flag | Accepts with any flag (FP) |
|---|---:|---:|
| P1 | 0 / 20 | 2 / 10 (`vague_effect_term` FP on accepted Causes) |
| P2 | 0 / 19 | 0 / 15 |

**Conclusion:** These naive rules **do not** catch current failures and can FP on legitimate items. Better candidates (for later isolated tests): historical-entity density for encyclopedic; antonym POS mismatch patterns; IsA measurement-unit cues (`per`, `/`, `%`); occupation object not in person-role lexicon — **evaluate before enabling**.

---

## 10. Cheaper reasoning configurations (proposal only — no live run)

| Config | Model | Effort | Calls / item | Intent |
|---|---|---|---|---|
| **A (current)** | Sol | high | construct + validate; Astra xhigh escalate | Max diligence; too slow |
| **B (proposed default)** | Sol | **medium** | same split | Cut tail latency; keep structure |
| **C (staged)** | Sol | medium screen → medium construct only if aligned | 1–2 | Avoid writing MC for doomed pairs |
| **D (escalation)** | Astra | xhigh **only** if uncertain / gate soft | rare | Preserve hard cases |

Do **not** swap to weaker model families for speed alone.

### Proposed micro-benchmark (needs approval)

**Set:** 12 fixed items from Pilot 1 (3 known-bad alignment, 2 source-fail, 3 accepted positives, 2 uncertain encyclopedic, 2 structural).  
**Compare:** Config A vs B (and optionally C screen-only).  
**Metrics:** agreement with human/Pilot labels; gate override rate; **wall-clock**; cost; false accept on known bads.  
**Budget guess:** ≲ **$2–4** if capped tightly.  
**Do not run until approved.**

---

## 11. Architecture findings

| Topic | Finding |
|---|---|
| Concurrency | **None** — one candidate, one API call at a time |
| DB | Fine for this scale; not the bottleneck |
| Cache | Request-hash cache exists; new candidates don’t hit it |
| Retries | Exponential backoff ≤8s; not the 20-min cause |
| Interruption | Manual stop preserved rows; status forced to `paused_cap` |
| Resume | **Unsafe without skip-completed** |
| Concurrency recommendation | **Do not add** until single-call latency is reduced; parallelizing 20-min tails would multiply spend variance without fixing root cause |

---

## 12. Prioritized recommendations

1. **Add timing instrumentation** — `request_started_at`, `request_finished_at`, store reasoning/text tokens in columns, log queue vs SDK elapsed.  
2. **Implement resume-skip** for non-`sampled` candidates before any continue.  
3. **Stage the pipeline** — cheap alignment screen before full MC construction.  
4. **Lower default effort to `medium`**; keep `high`/`xhigh` for escalation only.  
5. **Slim structured outputs** — shorten distractor essays; keep relation_ab/cd + alignment.  
6. **Sampler prefilter** for pair compatibility (versioned).  
7. **Run approved micro-benchmark** before another 50-wide live pilot.  
8. **Treat reject rate ≠ ANALOGYKB error rate** in all writeups.

---

## What remains unknown

- Exact OpenAI-side cause of ~20 min tails (queue vs compute).  
- Whether `medium` preserves reject quality on known-bad items (**untested live**).  
- True prevalence of false ANALOGYKB assertions outside these small stratified samples.  
- Conceptual-category behavior in Pilot 2 (almost unsampled before stop).  
- Whether human judges would accept some `uncertain` encyclopedic items after lookup.

---

## Approvals needed before further paid work

1. Resume remaining 16 Pilot-2 candidates **after** resume-skip + (recommended) medium effort — or abandon and start a new versioned run.  
2. Micro-benchmark budget and item list.  
3. Any production policy/prompt change (must be versioned as e.g. `sem_v2.1`).
