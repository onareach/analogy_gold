# Phase 4 — Six-candidate live Test B proposal (awaiting approval)

**Implementation of `sem_v3` is complete offline. Do not run live until approved.**

## Frozen sample

| Field | Value |
|---|---|
| Run id | `fast-20261118-s20261118-n6-sem_v3` |
| Seed | `20261118` |
| Policy | `sem_v3` |
| Deadline | **300 s** wall-clock |
| Concurrency | 2 |
| Excluded prior runs | first live pilot + interrupted second pilot |
| Recommended spend cap | **$5.00** |
| Est. with buffer | ~$0.63 |

### Candidates

| # | Category | Relation | Pair AB | Pair CD |
|---|---|---|---|---|
| 1 | encyclopedic | occupation | Phemia Molkenboer : book design | Alexander Borodin : medicine |
| 2 | encyclopedic | occupation | Swami Vivekananda : monk | Julius Caesar : augur |
| 3 | lexical | IsA | workday : weekday | whistle stop : railway station |
| 4 | lexical | IsA | xyphophorus : fish genus | white : a colour |
| 5 | conceptual | CapableOf | brokers : be trading stocks | a passenger : board a bus |
| 6 | conceptual | CapableOf | bombs : destroy a city | meditation : change your subjective consciousness |

## How to run (after approval)

```bash
export ANALOGY_GOLD_OPENAI_ENABLED=true
export ANALOGY_GOLD_OPENAI_MAX_SPEND_USD=5
analogy-gold fast-pilot-run \
  --run-id fast-20261118-s20261118-n6-sem_v3 \
  --live --approve-spend --spend-cap 5
```

## Offline status

- Migration `0004_phase4_fast` applied
- `pytest`: **38 passed** (includes mock fast pilot + resume-skip)
- Mock path meets performance criteria under the 300 s rule

## Approvals needed

1. Accept this frozen sample (or request re-sample with a different seed).
2. Approve **$5** spend cap for the live 300 s Test B.
3. Explicit go-ahead to run `fast-pilot-run --live`.
