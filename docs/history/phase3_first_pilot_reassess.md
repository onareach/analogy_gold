# First-pilot reassessment under `sem_v2`

Source run: `pilot-20261117-s42-n30-live`. Original `status` values are preserved; new judgments appended under policy `sem_v2`. Automated acceptance is **not** training release.

| Question | Original decision | New decision | Reason |
|---|---|---|---|
| Pas-de-Calais : Nord :: Khmer Republic : Republic of Vietnam | accepted | automated_accepted | Specific border relation; roles align |
| stop : go :: black : white | accepted | automated_accepted | Clean antonym |
| profit : loss :: always : never | accepted | automated_accepted | Clean antonym |
| fix : break :: high : low | accepted | automated_accepted | Clean antonym |
| danger : safe :: shade : sunny | accepted | automated_rejected | OVERBROAD_RELATION, RELATION_TYPE_MISMATCH, ROLE_ALIGNMENT_FAILURE |
| marble : stone :: words per minute : rate | accepted | automated_rejected | RELATION_TYPE_MISMATCH (subtype vs measurement) |
| taking the bus : getting to your destination :: giving a gift : happy | accepted | automated_rejected | OMITTED_PARTICIPANT, ROLE_ALIGNMENT_FAILURE |
| watching a movie : having a good time :: making people laugh : popularity | accepted | automated_rejected | OVERBROAD_RELATION |
| seeing exhibits : you learn :: tickling : giggling | accepted | automated_rejected | OVERBROAD_RELATION (weak causal abstraction) |
| cooking dinner : feeding a family :: washing your clothes : making them smell good | accepted | human_review_required | MODALITY_MISMATCH (purpose strength) |

Candidate ids for audit: 39, 44–47, 50–53, 60.

## Detail

- **39** `['Pas-de-Calais', 'Nord']` :: `['Khmer Republic', 'Republic of Vietnam']` → automated_accepted ()
- **44** `['stop', 'go']` :: `['black', 'white']` → automated_accepted ()
- **45** `['profit', 'loss']` :: `['always', 'never']` → automated_accepted ()
- **46** `['fix', 'break']` :: `['high', 'low']` → automated_accepted ()
- **47** `['danger', 'safe']` :: `['shade', 'sunny']` → automated_rejected (OVERBROAD_RELATION, RELATION_TYPE_MISMATCH, ROLE_ALIGNMENT_FAILURE, TRAINING_SHORTCUT)
- **50** `['marble', 'stone']` :: `['words per minute', 'rate']` → automated_rejected (INSUFFICIENT_EVIDENCE, RELATION_TYPE_MISMATCH, ROLE_ALIGNMENT_FAILURE, TRAINING_SHORTCUT)
- **51** `['taking the bus', 'getting to your destination']` :: `['giving a gift', 'happy']` → automated_rejected (INSUFFICIENT_EVIDENCE, MODALITY_MISMATCH, OMITTED_PARTICIPANT, RELATION_TYPE_MISMATCH, ROLE_ALIGNMENT_FAILURE, TRAINING_SHORTCUT)
- **52** `['watching a movie', 'having good time']` :: `['making people laugh', 'popularity']` → automated_rejected (OVERBROAD_RELATION, RELATION_TYPE_MISMATCH, TRAINING_SHORTCUT)
- **53** `['seeing exhibits', 'you learn']` :: `['tickling', 'giggling']` → automated_rejected (MODALITY_MISMATCH, OVERBROAD_RELATION, RELATION_TYPE_MISMATCH, TRAINING_SHORTCUT)
- **60** `['cooking dinner', 'feeding a family']` :: `['washing your clothes', 'making them smell good']` → human_review_required (MODALITY_MISMATCH)
