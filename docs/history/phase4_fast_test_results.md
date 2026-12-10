# Phase 4 live Test B results — `fast-20261118-s20261118-n6-sem_v3`

## Performance verdict: **PASS**

| Metric | Value |
|---|---|
| Wall-clock | **51.4 s** / 300 s |
| Performance pass | `True` |
| Status | `completed` |
| Accepted / Rejected / Unfinished | **4** / **2** / 0 |
| Spend | **$0.0439** (cap $5) |
| Policy | `sem_v3` |

### Latency by stage (measured `duration_ms`)

| Stage | n | p50 | p90 | max |
|---|---:|---:|---:|---:|
| screen | 6 | 4.7s | 5.6s | 5.8s |
| construction | 4 | 11.8s | 14.0s | 14.0s |
| independent_validation | 4 | 6.9s | 9.2s | 9.2s |

Max single call ≈ **14.0 s** (construction) — vs prior pilots’ ~21-minute outliers.

## Outcomes

| # | Category | Relation | Result | Stage out | Codes |
|---|---|---|---|---|---|
| 1 | encyclopedic | occupation | **accepted** | validation | — |
| 2 | encyclopedic | occupation | **accepted** | validation | — |
| 3 | lexical_semantic | IsA | **accepted** | validation | — |
| 4 | lexical_semantic | IsA | **accepted** | validation | — |
| 5 | conceptual | CapableOf | **rejected** | screen | OVERBROAD_RELATION, RELATION_TYPE_MISMATCH |
| 6 | conceptual | CapableOf | **rejected** | screen | OVERBROAD_RELATION, RELATION_TYPE_MISMATCH |

## Test C — Human review queue (auto-accepted)

Automated acceptance is **not** training release. Please judge each item.

### Candidate 111 — occupation

- Source AB: `Phemia Molkenboer` → `book design`
- Source CD: `Alexander Borodin` → `medicine`
- Intended answer: **B**
- Explanation: Molkenboer practiced book design; Borodin practiced medicine. Both pairs link a person to a field of professional practice.

```
Phemia Molkenboer : book design :: Alexander Borodin : ?
A. architecture
B. medicine
C. jurisprudence
D. archaeology
```

| Human judgment | (accepted / rejected / revise) |
|---|---|
| Notes | |

### Candidate 112 — occupation

- Source AB: `Swami Vivekananda` → `monk`
- Source CD: `Julius Caesar` → `augur`
- Intended answer: **B**
- Explanation: Vivekananda was a monk; Caesar held the Roman religious office of augur. Both pairs link a person to a religious role they held.

```
Complete the analogy by matching each person to a religious role they held: Swami Vivekananda : monk :: Julius Caesar : ?
```

| Human judgment | (accepted / rejected / revise) |
|---|---|
| Notes | |

### Candidate 113 — IsA

- Source AB: `workday` → `weekday`
- Source CD: `whistle stop` → `railway station`
- Intended answer: **B**
- Explanation: A workday is a kind of weekday; a whistle stop is a kind of railway station.

```
Workday is to weekday as whistle stop is to which of the following?
A. train journey
B. railway station
C. locomotive
D. railway timetable
```

| Human judgment | (accepted / rejected / revise) |
|---|---|
| Notes | |

### Candidate 114 — IsA

- Source AB: `xyphophorus` → `fish genus`
- Source CD: `white` → `a colour`
- Intended answer: **B**
- Explanation: Xyphophorus is a fish genus; white is a colour. Both pairs place the first term in its category.

```
Complete the analogy: xyphophorus : fish genus :: white : ?
```

| Human judgment | (accepted / rejected / revise) |
|---|---|
| Notes | |

## Rejected at screen

- **115** `['brokers', 'be trading stocks']` :: `['a passenger', 'board a bus']` — Both link an agent to a possible action, but occupational stock trading and passenger boarding share no sufficiently specific relational structure beyond generic capability.
- **116** `['bombs', 'destroy a city']` :: `['meditation', 'change your subjective consciousness']` — Physical destruction by bombs and alteration of subjective consciousness through meditation share only a broad capacity to cause change, not a sufficiently specific relational structure.

## Comparison to prior pilots

| | Pilot 1 (n=30) | Pilot 2 partial (n=34) | **Test B (n=6)** |
|---|---|---|---|
| Wall time | ~45 min | ~3+ h (stopped) | **51 s** |
| Max call | ~21 min | ~22 min | **~14 s** |
| Cost | $0.81 | $1.43 | **$0.044** |

Six items cannot establish population quality. Treat auto-accepts as candidates for human review before any training use.

