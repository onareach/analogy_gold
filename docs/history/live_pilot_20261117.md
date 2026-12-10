# Live pilot report — `pilot-20261117-s42-n30-live`

- Status: **completed**
- Models: `gpt-6.1-sol` (effort `high`), escalation `gpt-6.2-astra` (`xhigh`)
- Candidates: **30** (seed 42; stratified 10 encyclopedic / 10 lexical / 10 conceptual)
- Accepted: **10** | Rejected: **20** | Other: **0**
- API cost: **$0.8107** of $16.42 cap

## Category acceptance

| Category | Accepted | Rejected | Other | Rate |
|---|---:|---:|---:|---:|
| encyclopedic | 1 | 9 | 0 | 10% |
| lexical_semantic | 5 | 5 | 0 | 50% |
| conceptual | 4 | 6 | 0 | 40% |

## Cost by stage

| Model | Stage | Calls | Cost USD | Avg in | Avg out |
|---|---|---:|---:|---:|---:|
| gpt-6.1-sol | construction | 30 | 0.6012 | 907 | 1823 |
| gpt-6.1-sol | independent_validation | 11 | 0.1222 | 864 | 938 |
| gpt-6.2-astra | escalation | 2 | 0.0873 | 1015 | 889 |

## Accepted questions

### candidate 39 — shares border with (encyclopedic)
- Source pairs: `['Pas-de-Calais', 'Nord']` :: `['Khmer Republic', 'Republic of Vietnam']`
- Answer: **B** `Republic of Vietnam (South Vietnam)`
```
Complete the analogy by choosing the best answer.

Pas-de-Calais (French department) is to Nord (French department) as Khmer Republic (Cambodia, 1970–1975) is to:

A. Democratic Republic of Vietnam (North Vietnam)
B. Republic of Vietnam (South Vietnam)
C. Burma (present-day Myanmar)
D. Malaysia

Answer:
```
- Why correct: Pas-de-Calais and Nord share a land border. Likewise, the Khmer Republic, occupying Cambodia, shared a land border with the Republic of Vietnam, or South Vietnam.

### candidate 44 — Antonym (lexical_semantic)
- Source pairs: `['stop', 'go']` :: `['black', 'white']`
- Answer: **C** `white`
```
Complete the analogy by choosing the best answer.

stop is to go as black is to:

A. gray
B. dark
C. white
D. blackness

Answer:
```
- Why correct: 'Go' is the conventional opposite of 'stop'; similarly, 'white' is the conventional opposite of 'black'.

### candidate 45 — Antonym (lexical_semantic)
- Source pairs: `['profit', 'loss']` :: `['always', 'never']`
- Answer: **C** `never`
```
Complete the analogy by choosing the best answer.

profit is to loss as always is to:

A. usually
B. forever
C. never
D. sometimes

Answer:
```
- Why correct: Profit contrasts with loss as opposing financial outcomes. Similarly, always contrasts with never as opposing frequency extremes: every occasion versus no occasion.

### candidate 46 — Antonym (lexical_semantic)
- Source pairs: `['fix', 'break']` :: `['high', 'low']`
- Answer: **B** `low`
```
Complete the analogy by choosing the best answer.

fix is to break as high is to:

A. tall
B. low
C. height
D. above

Answer:
```
- Why correct: 'Fix' and 'break' have opposing meanings when they mean repairing something and damaging it. Likewise, 'high' and 'low' have opposing meanings.

### candidate 47 — Antonym (lexical_semantic)
- Source pairs: `['danger', 'safe']` :: `['shade', 'sunny']`
- Answer: **C** `sunny`
```
Complete the analogy by choosing the best answer.

danger is to safe as shade is to:

A. shady
B. cool
C. sunny
D. leafy

Answer:
```
- Why correct: Safe describes a condition contrasting with danger. Similarly, sunny describes a location receiving sunshine, contrasting with shade. Both pairs express contextual opposition with a noun followed by an adjective.

### candidate 50 — IsA (lexical_semantic)
- Source pairs: `['marble', 'stone']` :: `['words per minute', 'rate']`
- Answer: **B** `rate`
```
Complete the analogy by choosing the best answer.

marble is to stone as words per minute is to:

A. duration
B. rate
C. word count
D. typing

Answer:
```
- Why correct: Rate is the intended answer under informal usage: words per minute expresses a rate. However, this does not establish the same strict kind-to-category relation as marble to stone.

### candidate 51 — Causes (conceptual)
- Source pairs: `['taking the bus', 'getting to your destination']` :: `['giving a gift', 'happy']`
- Answer: **C** `happy`
```
Complete the analogy by choosing the best answer.

taking the bus is to getting to your destination as giving a gift is to:

A. generous
B. wrapped
C. happy
D. expensive

Answer:
```
- Why correct: Taking the bus can result in getting to your destination; similarly, giving a gift can result in its recipient becoming happy. Both connect an action with a typical favorable outcome, without implying that the outcome is guaranteed.

### candidate 52 — Causes (conceptual)
- Source pairs: `['watching a movie', 'having good time']` :: `['making people laugh', 'popularity']`
- Answer: **B** `popularity`
```
Complete the analogy by choosing the best answer.

watching a movie is to having a good time as making people laugh is to:

A. a joke
B. popularity
C. a comedian
D. an audience

Answer:
```
- Why correct: Watching a movie can lead to having a good time; similarly, making people laugh can lead to popularity. Both are possible positive consequences, not guaranteed results.

### candidate 53 — Causes (conceptual)
- Source pairs: `['seeing exhibits', 'you learn']` :: `['tickling', 'giggling']`
- Answer: **B** `giggling`
```
Complete the analogy by choosing the best answer.

seeing exhibits is to learning as tickling is to:

A. touching
B. giggling
C. ticklishness
D. curating

Answer:
```
- Why correct: Seeing exhibits can lead to learning, just as tickling can elicit giggling. Both pairs proceed from an activity to an effect it can produce; neither effect is inevitable.

### candidate 60 — UsedFor (conceptual)
- Source pairs: `['cooking dinner', 'feeding a family']` :: `['washing your clothes', 'making them smell good']`
- Answer: **B** `making them smell good`
```
Complete the analogy by choosing the best answer.

cooking dinner is to feeding a family as washing your clothes is to:

A. repairing torn seams
B. making them smell good
C. sorting them by color
D. producing laundry detergent

Answer:
```
- Why correct: Cooking dinner can serve the purpose of feeding a family. In the same way, washing your clothes can serve the purpose of making them smell good by removing unpleasant odors.

## Rejected candidates (construction reasons)

- **capital** `['Province of Cuenca', 'Cuenca']` / `['Magadan Oblast', 'Magadan']` — The facts and directed relation are sound, and the displayed candidate has one correct answer. Nevertheless, the item should be rejected for training because identical-name matching makes it solvable without analogical reasoning. The candidate question is included for diagnostic illustration only.
- **capital** `['Irkutsk Oblast', 'Irkutsk']` / `['Epsom and Ewell', 'Epsom']` — The pairs form a valid administrative-territory-to-seat analogy, and the displayed question has one correct answer. Nevertheless, it is rejected for general analogy-recognition training because its difficulty rests predominantly on specialized geographical recall.
- **capital** `['Tochigi Prefecture', 'Utsunomiya']` / `['Spokane County', 'Spokane']` — The proposed question is factually valid, relationally consistent, and uniquely answerable. It is rejected for training suitability: specialized geographical recall and an obvious name-matching shortcut make it a poor test of analogy recognition.
- **capital** `['Vienne', 'Poitiers']` / `['Grisons', 'Chur']` — The candidate is factually valid, relationally consistent, and uniquely answerable, but it is rejected for general analogy training because success depends primarily on specialized geographic recall rather than relational recognition.
- **place of birth** `['Keir Starmer', 'Southwark']` / `['George Orwell', 'Motihari']` — The pairs form a factually sound analogy, and the candidate has one correct answer. Nevertheless, it is not recommended for analogy-recognition training because success depends heavily on comparatively obscure birthplace knowledge.
- **place of birth** `['Basta', 'Rostov-on-Don']` / `['Marcheline Bertrand', 'Blue Island']` — The pairs form a factually valid birthplace analogy, but the proposed item is unsuitable for analogy-recognition training because it depends on obscure biographical recall. No multiple-choice question was constructed, so option uniqueness was not assessed.
- **place of birth** `['Barry White', 'Galveston']` / `['Kelsey Asbille', 'Columbia']` — The factual pairs form a valid birthplace analogy, but the item is unsuitable for the stated training goal because answering it would primarily require obscure biographical recall.
- **shares border with** `['Bremen', 'Delmenhorst']` / `['Frankfurt (Oder)', 'Oder-Spree District']` — The asserted relation matches precisely, but the proposed item depends on obscure boundary facts rather than transferable analogy recognition. No multiple-choice question is constructed. Factual verification would still be necessary before reusing these assertions.
- **shares border with** `['Bern', 'Ostermundigen']` / `['Chiba Prefecture', 'Saitama Prefecture']` — The assertions support a valid border-sharing analogy, and the illustrative question has one defensible answer. Nevertheless, the item is rejected for general-purpose training because it chiefly tests specialized geographic recall, especially knowledge of the Bern–Ostermundigen boundary.
- **Synonym** `['worn', 'worm-eaten']` / `['worm salamander', 'slender salamander']` — (no reason stored)
- **Synonym** `['winter fern', 'hemlock']` / `['william thompson', 'first baron kelvin']` — Reject as supplied: the Kelvin pair uses the wrong surname, the botanical equivalence remains unverified and ambiguous, and the proposed analogy relies on obscure aliases rather than a robust lexical-semantic relationship.
- **Synonym** `['yardbird parker', 'charles christopher parker']` / `['wind scale', 'beaufort scale']` — Rejected for training-design weaknesses independent of the unresolved factual details. A four-option illustration is provided with the intended answer, but it is not suitable for acceptance: the generic phrase 'wind scale' and the obscure personal-name correspondence prevent a clear analogy-recognit
- **IsA** `['yam bean', 'vine']` / `['anorexia', 'an eating disorder']` — Clarify whether 'anorexia' means appetite loss or anorexia nervosa before constructing an answerable item. The pairs support the intended IsA analogy only conditionally, and the current wording is unsuitable for training.
- **IsA** `['wood pulp', 'pulp']` / `['wisp', 'package']` — No multiple-choice question is constructed. The wisp → package assertion is unverified and sense-dependent; regardless of whether a narrow taxonomy supports it, this pairing is unsuitable for a clear, fair analogy-recognition item.
- **HasPrerequisite** `['sit on a chair', 'bend your knees']` / `['hit the bottle', 'go to a liquor store']` — The liquor-store visit is optional, not a prerequisite to drinking alcohol. The pairs therefore fail the intended relation, making the source analogy unsuitable for training.
- **HasPrerequisite** `['walking around a lake', 'time']` / `['check vital signs', 'check their pulse']` — The first pair concerns a required resource; the second concerns a component action. Their shared KB label does not establish a sufficiently specific analogy.
- **HasPrerequisite** `['eat in a restaurant', 'make a reservation']` / `['staying fit', 'exercise']` — A reservation is not generally required for restaurant dining, and optional advance preparation does not match exercise's ongoing role in maintaining fitness. The supplied pairs therefore do not support a sound prerequisite analogy.
- **HasSubevent** `['walking', 'stumble']` / `['commit genocide', 'kill people']` — Although both source assertions are plausible under a weak possible-subevent interpretation, the pairs do not support a sufficiently specific, meaningful analogy.
- **HasSubevent** `['drinking alcohol', 'start singing']` / `['take a break', 'stop working']` — Reject: a contingent association between drinking alcohol and singing does not match the constitutive relationship between taking a work break and stopping work.
- **UsedFor** `['music', 'relax yourself']` / `['swimming', 'moving in the water']` — Both assertions are individually reasonable, but their shared relation is too coarse: music has relaxation as a possible benefit, whereas movement through water characterizes swimming itself.

## Notes

- Live run used Responses API structured outputs; no AEH code/data were modified.
- Encyclopedic acceptance was low: models often rejected obscure place-name pairs as unsuitable for training fairness.
- One IsA item was escalated to Astra and accepted after conflict resolution.
- Model agreement is not proof of factual correctness; human review remains appropriate before training use.
