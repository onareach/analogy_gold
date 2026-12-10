# analogy_gold: Proposed Data Dictionary for Analogical Assertions and Questions

> **Historical document.** This proposal was approved on 2026-11-30 and established as migrations `0010_analogy_core` and `0011_analogy_systems`, with one refinement decided at approval: an assertion carries the base of its pairing, so that a question built on an assertion is held to the same base. See `README.md` in this folder. The current schema is described in `../analogy_data_dictionary.md`. The counts and examples below are those of the trial made for the proposal, not of the working database.

A proposal for examination, revised 2026-11-26. It describes tables and views that do not exist yet.

## Status

- **Nothing has been implemented.** No table, view or migration was created in `analogy_gold` or `analogy_gold_test`. Nothing was normalized. AnalogyKB was not imported. AEH was not touched.
- The proposal is three files: this document, `proposed_analogy_schema.sql` (twelve tables) and `proposed_analogy_views.sql` (thirteen views).
- Each of the two SQL files has two parts. **Part 1 is the core analogy repository (Priority 1). Part 2 is the supporting structures for analogous systems (Priority 2).** Part 2 refers to Part 1. Nothing in Part 1 refers to Part 2.
- The proposal was examined against the 10,219 imported records, the four AnalogyKB files in AEH (read, not imported), and the earlier application preserved in Git. Section 2 gives what was found.
- The two SQL files were run to make sure they are correct, in a scratch database made from the backup of 2026-11-26, inside a transaction that was undone, and the scratch database was then deleted. All 1,794 SCAN questions, both SCAN supporting files and 14 other questions were loaded for the trial. The worked examples in section 7 are its results. The identifiers shown in them are those of the trial and mean nothing.
- Throughout, **[R]** marks a requirement you established and **[P]** marks a choice I propose for meeting it. Section 10 lists the changes from the previous proposal, and section 12 the decisions that are still yours.

## 1. The design in brief

```
PART 1. CORE

tbl_expression ──< tbl_expression_term
   │  │  └──< tbl_expression_provenance >───────────┐
   │  │  as base, as target                         │
   ▼  ▼                                             ▼
tbl_base_target ──< tbl_analogy_assertion >── tbl_provenance ── tbl_import_record
      │                      ▲                   │   └──< tbl_provenance_derivation
      │                      ┆ built on          │
      └──< tbl_question_choice >── tbl_analogy_question >──┘
                                   (has its base: tbl_expression)

PART 2. SUPPORTING

tbl_system_analogy ──< tbl_system_correspondence        both refer to tbl_expression
      └──< tbl_system_analogy_question >── tbl_analogy_question    and tbl_provenance
```

`──<` reads "has many". The four import tables are unchanged; `tbl_import_record` is the only one referred to.

| Part | Table | One row is |
|---|---|---|
| 1 | `tbl_expression` | One text that stands on one side of an analogy. |
| 1 | `tbl_expression_term` | One term of an expression that its source supplies as separate terms. |
| 1 | `tbl_base_target` | One pairing of two expressions, base then target. Not a claim. |
| 1 | `tbl_provenance` | One origin: an imported record, a person, or a program. |
| 1 | `tbl_provenance_derivation` | One earlier origin that an origin of ours drew on. |
| 1 | `tbl_expression_provenance` | One expression acquired in its own right from one origin. |
| 1 | `tbl_analogy_assertion` | One claim, by one origin, that a pairing is or is not analogous. |
| 1 | `tbl_analogy_question` | One multiple-choice question from one origin, with its base. |
| 1 | `tbl_question_choice` | One answer choice of one question, in its original position. |
| 2 | `tbl_system_analogy` | One mapping between two systems, as one origin gives it. |
| 2 | `tbl_system_correspondence` | One phenomenon of the base system set beside one of the target system. |
| 2 | `tbl_system_analogy_question` | One question derived from one mapping. |

The reasoning in five sentences:

1. An expression is stored once, however many analogies and questions use it, and whichever side it stands on.
2. A pairing is stored once, however many origins say something about it, so that everything said about it meets at one row.
3. What is *said* about a pairing is kept apart from the pairing: an assertion is a claim by one origin, and an answer choice is a designation inside one question. Neither overwrites the other, and neither is turned into the other.
4. Everything names its origin, and an origin that is an imported record leads on to its file, dataset and source without anything being copied.
5. A mapping between two systems is kept beside the core, built from the same expressions and origins, and nothing in the core depends on it.

## 2. What the material shows

### 2.1 The imported benchmark questions

The 19 imported files hold 9,723 questions and two supporting files for SCAN. Read as base, choices and designated answer, the questions come to 163,351 answer choices, 19,270 different expressions and 161,276 different pairings. These findings are unchanged from the previous proposal.

| Finding | Consequence |
|---|---|
| 2,826 expressions stand as a base in one question and as a target in another. | One expression table. **[R]** |
| 971 bases are used by more than one question (4,380 questions). 870 of them have different sets of choices, and 846 have different designated answers. | A question keeps its own grouping of choices. Several valid targets for one base is ordinary. **[R]** |
| 104 questions are identical in U2 and U4. | The same question from two sources is two questions sharing expressions and pairings. |
| One pairing is designated correct in U2 (record 391) and incorrect in U4 (record 859). | A designation belongs to its question, not to the pairing. |
| 1,553 pairs of expressions occur in both directions; in 1,261 both are designated correct. | Direction is kept as presented. |
| SCAN questions have up to 153 choices. 8 BATS questions offer a choice twice. 3 SCAN questions designate a choice identical to the base. | No limit on choices, no rule against a repeated choice, and an expression may be paired with itself. |
| E-KAR has two-term and three-term questions; one choice is only a line break. | Nothing assumes pairs. Defective material is stored as it stands. **[R]** |
| 2,159 Google terms have capitals. 550 SCAN terms have a space before or after. | Identity is exact. **[R]** |
| E-KAR supplies an explanation for the base and for each choice. ARN supplies a proverb for each question. | Source explanations are needed on the question and on the choice. **[R]** |
| No imported question record contains an assertion. | Normalizing the questions creates no assertions. **[R]** |

### 2.2 Rendering an expression from its terms

You asked whether joining terms with ` : ` can give the same text for different sequences of terms.

**It does not happen in the material.** I rendered every sequence of terms in the six word-pair benchmarks, E-KAR and all four AnalogyKB files: 1,036,511 different sequences. They give 1,036,511 different texts. No sentence or narrative in AnaloBench or ARN reads like the rendering of a sequence either.

**It could happen.** 22 AnalogyKB sequences have a term that itself contains ` : `, nearly all of them titles of works, such as `M.S.Dhoni : The Untold Story` paired with `Neeraj Pandey`. With plain joining, that pair and a three-term sequence `M.S.Dhoni`, `The Untold Story`, `Neeraj Pandey` would give the same text. As you expected, this is a weakness of the rendering and not a reason for further identity machinery.

**[P] The rendering rule.** Terms are joined by ` : `. Inside `content` only, a term that could be mistaken for the joining is marked:

- a backslash in a term is written `\\`;
- a colon that has a space, or the beginning or end of the term, on each side is written `\:`.

So `M.S.Dhoni : The Untold Story` with `Neeraj Pandey` is stored as `M.S.Dhoni \: The Untold Story : Neeraj Pandey`. The terms in `tbl_expression_term` are never marked. With this rule, two sequences give the same text only if they are the same sequence, and the terms can be read back from the text exactly. I checked both on all 1,036,511 sequences and on constructed hard cases (`A`, `B : C` against `A : B`, `C`; a term ending ` :`; a term that is only a colon).

The rule changes the text of 31 AnalogyKB sequences (the 22, and 9 with a backslash) and of nothing in the imported benchmarks. An ordinary colon, as in `Star Wars: Episode IV`, is left alone.

A text stored without terms is stored exactly as supplied and is never marked. If such a text ever read exactly like the rendering of a sequence, it would be the same expression as that sequence. No case exists.

**Four things that should not be confused.**

| Thing | What it is here |
|---|---|
| Persistent identifier | `expression_id`. Assigned once, never changed or reused. The only thing other tables refer to. |
| Content equality | The definition of "the same expression": `content` identical character for character, capitals, spaces and punctuation included. |
| Checksum equality | The means by which the database enforces it: a unique index on `md5(content)`. Equal texts always have equal checksums, so the same text can never be stored twice. That direction is exact. In the other direction, a different text that happened to have the checksum of a stored one would be refused with an error. It would not be merged or mistaken for it. A procedure that looks an expression up compares the text itself as well as the checksum. |
| Normalized search key | A tidied form used for *finding* expressions that are nearly the same: lower-cased, outer spaces removed. It is computed in a query when wanted. It is not stored, and it is never identity. Example in 7.2. |

### 2.3 AnalogyKB

Read from `../data/raw/analogykb/` in AEH. Not imported.

| Finding | Consequence |
|---|---|
| Four files, 943 records. Each record is one relation, or two relations judged analogous, with a list of items. The records list 1,224,360 items, which are 1,019,336 different sequences of terms: 903,084 of two terms and 116,252 of three. | AnalogyKB supplies **expressions, not analogies and not questions**. An item is acquired before it takes part in anything. This is what `tbl_expression_provenance` is for. **[R]** |
| 116,969 sequences are listed by more than one record. `black : white` is listed under ConceptNet `Antonym` and under Wikidata `opposite of`. | An expression has several origins. One row for each. |
| Three shapes of record: one relation with pairs (840 records); two relations, each with its own list of pairs (78); one derived relation with three-term items such as `humans`, `run`, `a dog` (25). | A three-term item is stored as the three-term expression the source supplies. Reading it as two pairs that share a term is a step of ours. |
| A record holds up to 10,000 items and 886 KB. Each item carries a number: a ConceptNet weight or a Wikidata page-view count. | Provenance names an imported record. How finely AnalogyKB is divided into import records is a decision for its import (decision 1). |
| Of the 15,762 different two-term expressions in the six word-pair benchmarks, 404 are identical to an AnalogyKB pair, and 597 if capitals are ignored. | Training material must be comparable with benchmark material. Shared expressions make it one query (7.2). |
| The earlier application (Git tag `pre-architecture-revision`) paired two items that share a relation label, had a model write a question and an explanation, had a second model call judge it, and queued the result for a person. It ran only as pilots: 116 candidates and 84 questions, many of them from mock runs and tests. No human judgment was recorded. | Each step is an origin of ours making an assertion or a question. Nothing of the earlier tables is needed (7.3, 7.4, 7.9). |
| The earlier import mis-read the 382,168 items of the two-relation records. Its questions were in term-completion form (`stop is to go as black is to: gray, dark, white, blackness`). | The two-relation shape needs care at import. Term completion is deferred **[R]**; see section 8. |

### 2.4 SCAN

All 451 rows of the authors' file and all 45 records of the repackaged file were examined, and all 1,794 questions were traced. The scientific soundness of the mappings was not assessed.

**The authors' file** (`taczin/SCAN_analogies`, `SCAN_dataset.csv`, imported records 9769 to 10219). One row is one correspondence: a source domain, a target domain, a word of each, optional alternatives, and a type.

- The 451 rows belong to **65 mappings** between a source domain and a target domain, of 2 to 14 correspondences each. 11 are typed `science` (78 rows) and 54 `metaphor` (373 rows). The type is the same for every row of a mapping.
- There are 93 domain names: 50 stand as a source and 45 as a target. `family` and `money` are both. They are of every kind: physical systems (`solar system`, `atom`), processes (`combustion`, `water flow`), activities (`war`, `journey`, `courtship`), artefacts (`computer`, `ship`, `building`), institutions (`family`, `state`, `government`) and abstractions (`argument`, `love`, `time`, `theory`).
- The same domain is described differently in different mappings. `journey` is the source of four mappings, to `education`, `illness`, `love` and `career`, with a different selection of words in each. `war` is the source of three.
- The words name whatever the authors found to correspond: things and parts (`sun`, `reels`), people and roles (`soldier`, `captain`), actions (`attracts`, `revolves`, `buying`), properties (`hot`, `heavy`, `solid`), quantities (`mass`, `pressure`) and outcomes (`victory`, `failure`). The file does not say which kind a word is. Words that name a relationship inside the system, such as `attracts`, are given as words like any other.
- A word may be set beside several words of the other domain: 48 source words within a mapping have more than one counterpart (`father` beside `president`, `governor` and `mayor`). 9 correspondences have the same word on both sides (`attracts`, `gravity`, `oxygen`).
- 66 rows carry `alternatives`: 84 words in all, such as `fall, abyss`. The file does not explain the column. By their content they are other words for the source-side phenomenon.
- Oddities kept as they are: three mappings to `innovation`, from `bloom`, `blossom` and `flower`, are word for word the same; 4 mappings are listed in two separate runs of rows; `public ` and `guide ` end in a space; `politician` is set beside `politician` in `machine` → `politics`.
- The pair of domain names is not itself a correspondence row, with one exception (`ship` → `nation`).

**The repackaged file** (`relbert/scientific_and_creative_analogy`, `data.jsonl`, records 9724 to 9768).

- Its 45 records are **not 45 mappings by the authors.** Each record is all the authors' rows that share a *target* domain, in file order, with one pair of names placed first: the target, and the source of the first of those rows. 45 pairs of names and 451 rows make its 496 pairs of terms. Every term agrees with the authors' file character for character.
- 32 records hold one authors' mapping. **13 records merge two, three or four different mappings** under the name of the first. The record named `mountain` → `career` also holds `hill`, `slope` and `journey` → `career`. The record named `computer` → `mind`, typed `science`, also holds the six rows of `machine` → `mind`, which the authors type `metaphor`.
- The alternatives are absent. A shuffled copy of the target terms (`target_random`) is added.

**The questions** (`relbert/analogy_questions`, 1,794 records).

- Every question fits exactly one repackaged record: its base is two source-side terms of the record, its designated answer is the two target-side terms at the same positions, and every one of its choices (133,302 in all) is a pair of target-side terms of the same record. The questions do not name their record; the association is found by matching terms, and it is unambiguous for all 1,794.
- Traced to the authors' own mappings, the picture is different:

| SCAN questions | Their two correspondences |
|---:|---|
| 924 | are both in one authors' mapping |
| 36 | are both in each of several identical authors' mappings (`bloom`, `blossom`, `flower`) |
| 509 | come from two different authors' mappings that the repackaging merged, such as `write : turned off` with `memorize : asleep` |
| 325 | include the pair of system names, which the authors do not list as a correspondence, such as `solar system : sun` with `atom : nucleus` |

- A designated answer traces to one pair of correspondences in 1,687 questions. In the other 107 a term recurs in the record and several fit. A distractor is always two target-side terms of the record, but 29,082 of the 133,302 choices contain a term that stands at several positions, so they cannot be traced to particular correspondences.

**What follows for the design.**

- SCAN supplies systems, phenomena and correspondences between phenomena. It supplies nothing about relationships inside a system. The tables record the first three and nothing more. **[R]**
- A system is described only through a mapping, and differently in each. So phenomena belong to the mapping, not to the system in the abstract.
- The two files are two origins giving different mappings under the same names. Both can be recorded, each with its origin, without one overwriting the other.
- The questions derive from the repackaged records. That association is reliable but is ours, so the link carries an origin of its own.

## 3. Core tables (Part 1)

Types are PostgreSQL types. "Required" means the column cannot be empty. Every identifier is a number the database assigns and is never reused or changed.

### 3.1 `tbl_expression`

One row for each different text that stands on one side of an analogy: a word pair, a sequence of terms, a phrase, a sentence, a narrative. **[R]** approved.

| Column | Type | Required | Meaning |
|---|---|---|---|
| `expression_id` | bigint, generated | yes | Primary key. |
| `content` | text | yes | The expression as text. For a sentence, a narrative or a single term, the text exactly as supplied. For an expression supplied as separate terms, the terms joined by the rule in 2.2. |

- **[R]** Capitals, spaces and punctuation are preserved. `Beauty : Aesthete` and `beauty : aesthete` are two expressions, and so are `sun` and `sun `.
- **[P]** The same text is stored once (`tbl_expression_content_key`). What the rule establishes is set out in 2.2.
- **[P]** The text cannot be empty (`tbl_expression_content_not_empty`).
- **[P]** A row is never edited. A corrected text is a new expression.

### 3.2 `tbl_expression_term`

The terms of an expression, in order, where the source supplies the expression as separate terms. **[R]** approved, with its composite primary key.

| Column | Type | Required | Meaning |
|---|---|---|---|
| `expression_id` | bigint | yes | The expression. Refers to `tbl_expression`. |
| `term_no` | integer | yes | Position of the term, counting from 1. |
| `term` | text | yes | The term, exactly as supplied. Never marked. |

- Primary key: `expression_id` and `term_no` together.
- Any number of terms. A sentence, a narrative or a single term has no rows here.
- This records how the source divided the expression. It records nothing about what the terms mean. **[R]**

### 3.3 `tbl_base_target`

One row for each pairing of two expressions, in the order presented. **[R]** approved.

| Column | Type | Required | Meaning |
|---|---|---|---|
| `base_target_id` | bigint, generated | yes | Primary key. |
| `base_expression_id` | bigint | yes | The base. Refers to `tbl_expression`. |
| `target_expression_id` | bigint | yes | The target. Refers to `tbl_expression`. |

- **[R]** A pairing is not a claim. It exists because an assertion was made about it or because a question offered it as a choice.
- **[R]** The same two expressions the other way round are a different pairing.
- **[P]** Each ordered pairing is stored once (`tbl_base_target_pairing_key`).
- **[P]** `tbl_base_target_id_base_key` (the identifier together with the base) adds no rule. It exists so that an answer choice can be held to its question's base (3.9).

### 3.4 `tbl_provenance`

One row for each origin. **[R]** approved.

| Column | Type | Required | Meaning |
|---|---|---|---|
| `provenance_id` | bigint, generated | yes | Primary key. |
| `provenance_kind` | text | yes | `source`: taken from an imported record as the source supplied it. `authored`: written, revised or judged by a person. `generated`: produced by a program or a model. |
| `import_record_id` | bigint | for `source` | The imported record. Refers to `tbl_import_record`. Empty for the other kinds. |
| `agent` | text | unless `source` | The person, program or model responsible. |
| `description` | text | no | What was done, in a sentence. |
| `recorded_at` | timestamp | yes | When the row was made. |

- **[R]** Supplied by a source, or established by us: `source` against the other two kinds.
- **[P]** A `source` origin has an imported record and no other kind has one. One origin for each imported record. An origin of ours names who or what produced it.
- **[P]** An origin of ours stands for one act: one person's writing or judging, one run or one call of a program. How finely to divide is for the procedures to settle. Where the particular material used is to be recorded for each constructed analogy, each construction is its own origin.
- The kinds say who is responsible. They are not a vetting status. **[R]**

### 3.5 `tbl_provenance_derivation`

What an origin of ours drew on. **[P]** It replaces the single `derived_from_provenance_id` of the previous proposal.

| Column | Type | Required | Meaning |
|---|---|---|---|
| `provenance_id` | bigint | yes | The origin that drew on earlier material. Refers to `tbl_provenance`. |
| `derived_from_provenance_id` | bigint | yes | The earlier origin it drew on. Refers to `tbl_provenance`. |

- Primary key: both columns together. An origin cannot be drawn from itself.
- **Why a table and not a column.** An analogy built from two expressions taken from two records drew on two origins. A single column can name one. `black : white` alone has two origins in AnalogyKB, and the record of which one was used is exactly "the particular material used, where known". **[R]**
- This is one associative table. It is not a lineage system: it has no kinds of derivation, no steps and no history.

### 3.6 `tbl_expression_provenance`

An expression acquired in its own right from an origin. **[R]** the table; **[P]** its exact meaning.

| Column | Type | Required | Meaning |
|---|---|---|---|
| `expression_id` | bigint | yes | The expression. Refers to `tbl_expression`. |
| `provenance_id` | bigint | yes | The origin that supplied it. Refers to `tbl_provenance`. |

- Primary key: both columns together.
- **[P]** A row is made only where an origin supplies the expression *by itself*: a pair listed in AnalogyKB, an expression somebody writes down. An expression that an origin supplies only as part of a question or an assertion gets no row. Its occurrence is already recorded by the question or the assertion, and repeating it here would be the hundreds of thousands of redundant rows you do not want **[R]**.
- `vw_expression_provenance` shows both kinds together.
- The benchmark imports need no rows here. AnalogyKB would need about 1.2 million.

### 3.7 `tbl_analogy_assertion`

One row for each claim, made by one origin, about one pairing. **[R]** approved.

| Column | Type | Required | Meaning |
|---|---|---|---|
| `analogy_assertion_id` | bigint, generated | yes | Primary key. |
| `base_target_id` | bigint | yes | The pairing the claim is about. Refers to `tbl_base_target`. |
| `provenance_id` | bigint | yes | Who or what makes the claim. Refers to `tbl_provenance`. |
| `is_analogous` | boolean | yes | True: claimed to be analogous. False: claimed not to be. |
| `is_bidirectional` | boolean | no | What the origin says about direction. See below. |
| `source_explanation` | text | no | Explanation supplied by the source of the claim. |
| `explanation` | text | no | Explanation developed by us. Its author is this row's origin. |

- **[R]** Claims are never merged or overwritten.
- **[R]** There is no longer a rule of one assertion for each pairing and origin. One origin may make several claims about a pairing: a first judgment and a later one, or two explanations. I found no technical reason to keep the rule.
- **[R]** `is_bidirectional`, clarified:

| Value | Meaning |
|---|---|
| true | The origin states that its claim holds in both directions. |
| false | The origin states its claim for the presented direction in particular, for instance because it finds the analogy apt for explanation that way round. **This is not a denial of the other direction.** |
| empty | The origin says nothing about the other direction. |

- **[R]** A denial of the other direction is a claim in its own right: a second row, on the reverse pairing, with `is_analogous` false. Nothing negative is ever inferred from `is_bidirectional`.
- **[P]** No further directional field. The four values above, with the ordered pairing, keep all five of your distinctions (7.4), and no source in the material states anything about direction.
- **[P]** A row from a source uses `source_explanation`; a row of ours uses `explanation`. This holds by the way rows are made (section 8).
- A judgment of ours is an assertion like any other, told from a source's claim by its origin. **[R]**

### 3.8 `tbl_analogy_question`

One row for each question. **[R]** approved.

| Column | Type | Required | Meaning |
|---|---|---|---|
| `analogy_question_id` | bigint, generated | yes | Primary key. |
| `provenance_id` | bigint | yes | Where the question came from. Refers to `tbl_provenance`. |
| `base_expression_id` | bigint | yes | The base the question asks about. Refers to `tbl_expression`. **[R]** |
| `analogy_assertion_id` | bigint | no | The assertion the question was built on, where there is one. Refers to `tbl_analogy_assertion`. Empty for every benchmark question. **[R]** |
| `source_explanation` | text | no | Explanation the source supplies with the question. E-KAR: the explanation of the base. ARN: the proverb, in its original wording. **[R]** |

- **[R]** The base is a property of the question. A question has a base even before it has choices.
- **[R]** A question does not need an assertion. An assertion does not need a question. Several questions may be built on one assertion.
- **[P]** `tbl_analogy_question_id_base_key` (the identifier together with the base) adds no rule. It is what a choice refers to.
- **[P]** No `explanation` column here. See section 6.

### 3.9 `tbl_question_choice`

One row for each answer choice. **[R]** approved.

| Column | Type | Required | Meaning |
|---|---|---|---|
| `question_choice_id` | bigint, generated | yes | Primary key. |
| `analogy_question_id` | bigint | yes | The question. |
| `choice_no` | integer | yes | Position among the choices as presented, counting from 1. |
| `choice_label` | text | no | The label the source gives the choice, such as `A`. |
| `base_target_id` | bigint | yes | The question's base paired with this choice's target. |
| `base_expression_id` | bigint | yes | The question's base, repeated. |
| `is_designated_correct` | boolean | no | True: the answer the question's origin designates. False: not the designated answer. Empty: nothing is designated. |
| `source_explanation` | text | no | Explanation the source supplies for this choice. |

**[R] Every pairing of a question uses the question's base.** Two ordinary foreign keys do it, each of two columns:

| Foreign key | Says |
|---|---|
| `analogy_question_id`, `base_expression_id` → `tbl_analogy_question` | The base written on the choice is the base of its question. |
| `base_target_id`, `base_expression_id` → `tbl_base_target` | The base written on the choice is the base of its pairing. |

Both must hold, so the pairing's base is the question's base. The trial confirmed that a choice with any other base is refused, and that a question's base cannot be changed while it has choices.

- **[R]** Grouping and order are kept: one position holds one choice, and there is no limit on positions.
- **[R]** A choice marked incorrect is a fact about its question. It is not an assertion and creates none.
- **[R]** No rule that exactly one choice is designated correct. No rule against the same pairing twice in a question.

### 3.10 Deleting

No foreign key deletes anything in another table. A row that is referred to cannot be deleted.

## 4. Supporting tables for analogous systems (Part 2)

**[R]** What a source explicitly supplies about a mapping between two systems is preserved for later research. **[P]** Three tables do it.

### 4.1 `tbl_system_analogy`

One mapping between two systems, as one origin gives it.

| Column | Type | Required | Meaning |
|---|---|---|---|
| `system_analogy_id` | bigint, generated | yes | Primary key. |
| `base_expression_id` | bigint | yes | The system mapped from, such as `solar system`. Refers to `tbl_expression`. |
| `target_expression_id` | bigint | yes | The system mapped onto, such as `atom`. Refers to `tbl_expression`. |
| `provenance_id` | bigint | yes | Who or what gives the mapping. Refers to `tbl_provenance`. |
| `source_analogy_type` | text | no | The kind of analogy as the source labels it: `science`, `metaphor`. Not a vocabulary of ours. |

- The same two systems mapped by another origin are another row. So are the same two systems with another selection of phenomena.
- The origin is the record that states the mapping. The repackaged file states each mapping in one record. The authors' file states a mapping only through its correspondence rows, so the origin is the first of them, and each correspondence names its own row.

### 4.2 `tbl_system_correspondence`

Within one mapping, a phenomenon of the base system set beside a phenomenon of the target system.

| Column | Type | Required | Meaning |
|---|---|---|---|
| `system_analogy_id` | bigint | yes | The mapping. Refers to `tbl_system_analogy`. |
| `correspondence_no` | integer | yes | Position in the mapping as the origin gives it, counting from 1. |
| `base_expression_id` | bigint | yes | The phenomenon of the base system, such as `sun`. Refers to `tbl_expression`. |
| `target_expression_id` | bigint | yes | The phenomenon of the target system, such as `nucleus`. Refers to `tbl_expression`. |
| `provenance_id` | bigint | yes | The record that supplies this correspondence. Refers to `tbl_provenance`. |
| `source_alternatives` | text | no | Alternative terms the source lists with the correspondence, exactly as supplied: `fall, abyss`. |

- Primary key: `system_analogy_id` and `correspondence_no` together.
- A correspondence is not a claim that the two phenomena are analogous on their own. It is a part of its mapping.
- The same phenomenon may stand in several correspondences, and the same word may stand on both sides.
- `source_alternatives` is kept as one text. Splitting it into terms would be an interpretation of a column the source does not explain (decision 3).

### 4.3 `tbl_system_analogy_question`

A question derived from a mapping. **[R]**

| Column | Type | Required | Meaning |
|---|---|---|---|
| `system_analogy_id` | bigint | yes | The mapping. Refers to `tbl_system_analogy`. |
| `analogy_question_id` | bigint | yes | The question. Refers to `tbl_analogy_question`. |
| `provenance_id` | bigint | yes | Who or what established the link. Refers to `tbl_provenance`. |

- Primary key: `system_analogy_id` and `analogy_question_id` together.
- **[R]** This is deliberately not the question's `analogy_assertion_id`. That column names an assertion about the question's own base and target. This table traces the question to the mapping whose correspondences it was computed from. The two cannot be confused, because they are different columns in different tables.
- The link has an origin because, for SCAN, it is ours: found by matching terms, not stated by the source.
- Which correspondences a question rests on is not stored. It is found from the terms by a query (7.8), and for some questions it has no single answer (2.4).

### 4.4 Why these tables and not others

You offered `tbl_system`, `tbl_system_element`, `tbl_system_analogy` and `tbl_system_analogy_mapping` as an illustration. What the existing structures can carry, and what they cannot:

| Responsibility | Carried by | Reason |
|---|---|---|
| The identity of a system | `tbl_expression` | SCAN identifies a system by its name and nothing else. A `tbl_system` would hold one column, the expression. |
| A phenomenon | `tbl_expression` | The same. No text is duplicated: `sun` is stored once, however many mappings use it. |
| A phenomenon's membership of a system | `tbl_system_correspondence` | SCAN names a system's phenomena only inside a mapping, and differently in each. A `tbl_system_element` apart from the mapping would have to decide that `soldier` in `war` → `argument` and `soldier` in `war` → `sport` are one element of one system. The source does not say so. `vw_system_phenomena` lists a system's phenomena, mapping by mapping or all together. |
| A representation of a system, as against the system in the abstract | `system_analogy_id` | The system in the abstract is its expression. A representation of it is one side of one mapping from one origin. |
| The mapping and its correspondences | `tbl_system_analogy`, `tbl_system_correspondence` | New. Nothing in the core has this shape. |
| Origins | `tbl_provenance` | As everywhere else. |

Two existing structures were considered and not used:

- **`tbl_analogy_assertion`.** A correspondence is not an assertion that `sun` is analogous to `nucleus`. Recording it as one would attribute a claim the source does not make, and would put 451 such "analogies" among the material for training. A mapping could be recorded as an assertion about the two system names, but then a question would have two links to the assertion table with two meanings, which is the conflation you ruled out.
- **`tbl_base_target`.** A correspondence could refer to a pairing instead of to two expressions. It would then fill `vw_base_targets` with pairings about which nothing is asserted and no question asks, and the core's statement that a pairing exists because of an assertion or a choice would stop being true. Referring to the two expressions directly keeps Part 2 out of the core.

If anyone later claims that `solar system` is analogous to `atom`, that is an ordinary assertion about that pairing. It needs nothing from Part 2.

When relationships inside a system come to be recorded (Priority 3), a table of system elements will be wanted for them to refer to. It can be added then, beside these tables.

## 5. Views

**[R]** Views are part of the design. Each puts the columns for reading first and identifiers last, and none is sorted. Values are shown as stored; `config/psqlrc` lays them out for reading.

### 5.1 Core views (Part 1)

| View | One row is | Purpose |
|---|---|---|
| `vw_provenance` | One origin. | The origin with its dataset, source, file and record, and the origins it drew on, one to a line in `derived_from`. |
| `vw_analogy_assertions` | One assertion. | Base, target, what is claimed, directionality, both kinds of explanation, who claims it, what it drew on. |
| `vw_analogy_question_choices` | One answer choice. | For analysis in SQL: the question's base, the target, position, label, the designation, the source's explanation, and beside them the number of assertions about the pairing and the explanations we have developed. |
| `vw_analogy_questions` | One question. | For reading: the base, the choices in order one to a line, the designated answer and its text, the source's explanations of question and choices, the explanations we have developed, the assertion built on, the origin. |
| `vw_base_targets` | One pairing. | Every known target of every base. Separate counts of assertions for and against, and of times offered, designated correct and designated incorrect. |
| `vw_analogy_directionality` | Two expressions about which there is at least one assertion. | Counts of assertions presented one way, the other way, and stated to hold both ways. |
| `vw_analogy_conflicts` | One direction (base to target) in which assertions disagree. | Contradictory assertions only. |
| `vw_expression_provenance` | One expression in one origin. | Where each expression comes from: supplied directly, used as a base, used as a target. |
| `vw_base_target_provenance` | One pairing in one origin. | What each origin does with a pairing: offers it, designates it, asserts about it. |

What changed, against your list:

| Requirement | How the views meet it |
|---|---|
| The question's explicit base | `vw_analogy_questions` and `vw_analogy_question_choices` read the base from the question. A question without choices still shows its base. |
| Complete questions and individual choices | The two views above, unchanged in purpose. |
| Assertions against designations | `is_designated_correct` is the question's. `assertions_analogous` and `assertions_not_analogous` are counted from the assertions. They are separate columns everywhere and are never combined. |
| Both kinds of explanation | `source_explanation` and `explanation` in `vw_analogy_assertions`. `source_explanation`, `choice_source_explanations` and `explanations` in the question views. |
| Direct and derived expression provenance | `vw_expression_provenance` has one row for each expression and origin, whichever way the origin has it. `directly_recorded` says whether the origin supplied the expression by itself. An origin that did both is one row, not two. |
| Distinct and conflicting claims | `vw_analogy_assertions` has one row for each claim. `vw_base_target_provenance` used to reduce an origin's claims about a pairing to one; it now counts them for and against. |
| Accurate directionality | `vw_analogy_conflicts` counts an assertion in its own direction, and in the other direction only if it is stated to hold both ways. It no longer treats "this direction in particular" as a denial of the other. |
| Clear granularity, no inflated counts | The first five views have exactly one row for each row of one table. Wherever a view counts two things about a row, each count is made in a step of its own. The trial confirmed equal row counts, and that the choices counted through three different views all come to the same 133,363. |

### 5.2 Supporting views (Part 2)

| View | One row is | Lets you examine |
|---|---|---|
| `vw_system_analogies` | One mapping. | A complete mapping in readable form: the two systems, the correspondences in order one to a line with their alternatives, the number of derived questions, and its origin. |
| `vw_system_correspondences` | One correspondence. | Two systems and their correspondences, for analysis, each with the record that supplies it. |
| `vw_system_phenomena` | One phenomenon of one system in one mapping. | A system and its phenomena, with what each is set beside. Select on `system` for everything said of it, and on `system_analogy_id` as well for one representation. |
| `vw_system_analogy_questions` | One question derived from one mapping. | The questions of a mapping, with who established the link. |

The provenance of mappings and correspondences is in the first two: `vw_system_analogies` gives the mapping's origin and `correspondence_origins`, the number of different records behind its correspondences; `vw_system_correspondences` gives each correspondence's record.

Expressions used only by Part 2, such as `sun`, do not appear in `vw_expression_provenance`, because the core views read nothing from Part 2.

## 6. Provenance and explanations

### 6.1 Provenance

**[R]** What must be distinguishable, and where each is kept:

| What | Kept as |
|---|---|
| The origin of a question and its supplied answers | `tbl_analogy_question.provenance_id`. |
| The origin of an assertion, a judgment or a developed explanation | `tbl_analogy_assertion.provenance_id`. One claim, one origin. |
| The origins of an expression acquired by itself | `tbl_expression_provenance`. |
| The origins of an expression that occurs in questions and assertions | Not stored again: `vw_expression_provenance`. |
| The occurrences of a pairing | Not stored again: `vw_base_target_provenance`. |
| The origin of a constructed analogy | The assertion's origin, `authored` or `generated`. |
| The origins of its constituent expressions | Each expression's own rows, as above. They are independent of the analogy. |
| The particular material used, where known | `tbl_provenance_derivation`, from the construction's origin to the origins used. |
| The origin of a mapping, of each correspondence, and of a link to a question | `provenance_id` on each of the three Part 2 tables. |

### 6.2 Explanations

**[R]** Two kinds are kept apart, and both can be read in the normalized tables without going to the imported record.

| | `source_explanation` | `explanation` |
|---|---|---|
| What | Explanatory information the original source supplies. | Explanatory information developed afterwards, by a person or a model. |
| Where | On the question, on the choice, and on an assertion that a source makes. | On the assertion. |
| Whose | The source's: the origin of the row it is on. | Its author's: the origin of the assertion. |
| How many | One for each question, choice or source assertion, as supplied. | Any number. Each is its own assertion. None overwrites another. |

**[P] A developed explanation is always on an assertion.** An explanation of ours says why two things are, or are not, analogous. That is a claim about a pairing by somebody, which is what an assertion is. So:

- An explanation of why a question's answer is right is an assertion about the question's base and its designated target.
- An explanation of why a choice is wrong is an assertion about the base and that choice's target, with `is_analogous` false.
- Three people explaining the same pairing are three assertions with three origins.

This uses the existing assertion and provenance structures and adds no explanation subsystem. The question views show the developed explanations beside the question and each choice, each with its author and what the author claims (7.5). A developed explanation is about a pairing, so it appears beside every question that uses that pairing.

E-KAR's explanations go to `source_explanation`: the first to the question, the others to their choices. ARN's proverb goes to the question's `source_explanation`, in its original wording.

## 7. Worked examples

Results of the trial. Records are named by their `import_record_id`. Rows marked *illustration* were written for the trial; everything else is real material. The AnalogyKB records were placed in the scratch transaction only.

### 7.1 An ordinary imported multiple-choice question (SAT, record 1)

The record: `{"stem": ["beauty", "aesthete"], "answer": 0, "choice": [["pleasure", "hedonist"], ["emotion", "demagogue"], ...]}`.

It becomes 1 origin (`source`, record 1), 1 question with its base, 6 expressions with 2 terms each, 5 pairings and 5 choices. No assertion.

`vw_analogy_questions`, one row:

```
base_expression    beauty : aesthete
choice_count       5
choices            1. pleasure : hedonist
                   2. emotion : demagogue
                   3. opinion : sympathizer
                   4. seance : medium
                   5. luxury : ascetic
designated_answer  1
designated_target  pleasure : hedonist
```

`vw_analogy_question_choices` has five rows for it, each with `base_expression` `beauty : aesthete`.

Other imported forms are the same structure: AnaloBench (a sentence as base, four labelled sentences as choices), ARN (a narrative as base, two narratives as choices), E-KAR (7.5). Record 5470 of E-KAR has a choice C that is only a line break; it is stored as it stands.

### 7.2 Independently acquired expressions with provenance (AnalogyKB)

Three real items. `stop : go` is item 36 of the ConceptNet record `Antonym`. `black : white` is item 102 of the same record and item 149 of the Wikidata record `opposite of`. `algebra : mathematics` is in the ConceptNet record `HasContext`.

Each is one expression with two term rows, and one row of `tbl_expression_provenance` for each record that lists it. No pairing, assertion or question is involved.

`vw_expression_provenance`:

| expression | directly_recorded | occurs_as_base | questions | provenance_kind | dataset_name | the record (described) |
|---|---|---|---|---|---|---|
| stop : go | true | false | 0 | source | AnalogyKB | ConceptNet, `Antonym` |
| black : white | true | false | 0 | source | AnalogyKB | ConceptNet, `Antonym` |
| black : white | true | false | 0 | source | AnalogyKB | Wikidata, `opposite of` |
| algebra : mathematics | true | false | 0 | source | AnalogyKB | ConceptNet, `HasContext` |
| algebra : mathematics | false | true | 1 | source | U2 | 458 |
| algebra : mathematics | false | true | 1 | source | U4 | 672 |

The last three rows are the comparison of training material with benchmarks: the same expression was acquired from AnalogyKB and is the base of a question in U2 and in U4. Expressions found both ways are those with a `directly_recorded` row and a row from a benchmark dataset. Exact identity finds 404 such pairs; a search key that ignores capitals (`lower(content)`) finds 597, the extra ones being pairs such as `Athens : Greece` and `athens : greece`.

The relation label and the item's number stay in the imported record (decision 1).

### 7.3 An analogy constructed from expressions of different origins

Candidate 44 of the earlier pilot paired `stop : go` with `black : white`, both from the `Antonym` record. In these tables:

- one pairing, `stop : go` → `black : white`;
- one origin, `generated`, agent `gpt-6.1-sol`, described as the pilot's construction step, with one derivation row to the `Antonym` record;
- one assertion by that origin: analogous, with the model's explanation.

A second, *illustrative* analogy takes its expressions from two records: `stop : go` from ConceptNet `Antonym` and `multiplayer video game : single-player video game` from Wikidata `opposite of`. Its origin is `authored` and has two derivation rows.

`vw_provenance`:

| provenance_kind | agent | description | derived_from_count | derived_from |
|---|---|---|---|---|
| generated | gpt-6.1-sol | Pilot of 2026-11-17, candidate 44, construction: two pairs listed under Antonym. | 1 | AnalogyKB, import record 10220 (provenance 2306) |
| authored | D. Long | Pairs taken from two knowledge-base records. *(illustration)* | 2 | AnalogyKB, import record 10220 (provenance 2306)<br>AnalogyKB, import record 10222 (provenance 2308) |

The four things you asked to keep apart are four different places: the expressions' origins are their own rows (7.2); the analogy's origin is the assertion's; the material used is the derivation rows; later judgments are further assertions (7.4). `black : white` has two origins, and the derivation says which one this analogy used.

### 7.4 Multiple claims about the same pairing

After construction, the pilot's second model call judged the analogy, and a person reviews it and later changes his mind (*illustration*). `vw_analogy_assertions`:

| analogy_assertion_id | base_expression | target_expression | asserted | explanation | provenance_kind | agent | derived_from |
|---|---|---|---|---|---|---|---|
| 1 | stop : go | black : white | analogous | 'Go' is the conventional opposite of 'stop'; similarly, 'white' is the conventional opposite of 'black'. | generated | gpt-6.1-sol | AnalogyKB, import record 10220 (provenance 2306) |
| 2 | stop : go | black : white | analogous | | generated | gpt-6.1-sol | generated, gpt-6.1-sol (provenance 2311) |
| 3 | stop : go | black : white | analogous | Both pairs are plain opposites. | authored | D. Long | generated, gpt-6.1-sol (provenance 2311) |
| 4 | stop : go | black : white | not analogous | On reflection: stop and go are commands, black and white are colours. | authored | D. Long | generated, gpt-6.1-sol (provenance 2311) |

- Four claims, four rows. Rows 3 and 4 are by the same origin: the removed uniqueness rule would have refused row 4.
- `vw_base_targets` shows the pairing with `assertions_analogous` 3 and `assertions_not_analogous` 1. `vw_base_target_provenance` shows three rows, one for each origin, the person's with 1 and 1. `vw_analogy_conflicts` lists the pairing, 3 against 1, and decides nothing.

**Direction.** Your five-source table (A : B with C : D) gives the same two conflict rows as before. Two further *illustrations* show the clarified meaning:

| Assertions | `vw_analogy_conflicts` |
|---|---|
| Source 6: `Snow-covered hills` → `A white blanket`, analogous, stated for this direction in particular. Source 7: `A white blanket` → `Snow-covered hills`, analogous. | No row. Source 6 did not deny the reverse. |
| The same, and Source 8: `A white blanket` → `Snow-covered hills`, not analogous. | One row for blanket → hills: 1 for, 1 against. The claim against is Source 8's own. |

The five distinctions:

| Distinction | How it is recorded |
|---|---|
| The direction presented | Which expression is the base and which the target. |
| Explicitly bidirectional | `is_bidirectional` true. |
| Particularly useful for explanation in one direction | `is_bidirectional` false. Not a denial. |
| Explicit denial of the reverse | A second assertion on the reverse pairing, `is_analogous` false. |
| Reverse unspecified | `is_bidirectional` empty. |

### 7.5 A source explanation and a developed explanation (E-KAR, record 5449)

Record `bb6b40-en` asks `paddy:rice`, offers four labelled choices, designates `B`, and supplies five explanations. A person then adds a remark on choice C (*illustration*). `vw_analogy_question_choices`:

| choice_label | target_expression | is_designated_correct | source_explanation | assertions_not_analogous | explanations |
|---|---|---|---|---|---|
| A | walnut : walnut crisp | false | the ingredient of "walnut crisp" is "walnut". | 0 | |
| B | cotton : cotton seed | true | "cotton seed" is part of "cotton". | 0 | |
| C | watermelon : melon seeds | false | "melon seeds" are not necessarily part of "watermelon". | 1 | D. Long (not analogous): Melon seeds also come from other melons, so the part-whole relation is loose. |
| D | peanut : peanut butter | false | the ingredient of "peanut butter" is "peanut". | 0 | |

- The question's own `source_explanation` is E-KAR's explanation of the base: *"rice" is a part of the "paddy", and "rice" is obtained by removing the husk from the "paddy".*
- The remark is an assertion with an `authored` origin derived from record 5449. The source's row is untouched, and a second remark by anyone would be a second assertion.
- For ARN record 8629 the question's `source_explanation` is `April showers bring forth May flowers`.

### 7.6 A SCAN system-level mapping

`solar system` → `atom`, as each of the two origins gives it. `vw_system_analogies`:

| base_system | target_system | source_analogy_type | correspondence_count | question_count | source_name | correspondence_origins | import_record_id |
|---|---|---|---|---|---|---|---|
| solar system | atom | science | 6 | 0 | taczin/SCAN_analogies | 6 | 9769 |
| solar system | atom | science | 7 | 21 | relbert/scientific_and_creative_analogy | 1 | 9727 |

The `correspondences` column of the first row:

```
1. sun → nucleus
2. planet → electron
3. mass → charge
4. attracts → attracts
5. revolves → revolves
6. gravity → electromagnetism
```

The second row has the same six after `1. solar system → atom`, which is how the repackaged record lists its terms. The questions belong to the second, because they were computed from it.

Over all of SCAN, the trial recorded 65 mappings with 451 correspondences from the authors' file, and 45 with 496 from the repackaged file.

### 7.7 Its constituent correspondences

`vw_system_correspondences`, the authors' mapping:

| correspondence_no | base_phenomenon | target_phenomenon | source_alternatives | record_no | import_record_id |
|---|---|---|---|---|---|
| 1 | sun | nucleus | | 1 | 9769 |
| 2 | planet | electron | | 2 | 9770 |
| 3 | mass | charge | | 3 | 9771 |
| 4 | attracts | attracts | | 4 | 9772 |
| 5 | revolves | revolves | | 5 | 9773 |
| 6 | gravity | electromagnetism | | 6 | 9774 |

Each correspondence names the row that supplies it. An example with an alternative: in `theatre` → `life`, `role` → `fate` has `source_alternatives` `script` (record 9902).

A system and its phenomena, from `vw_system_phenomena`. The system `journey` has four representations in the authors' file:

| system | other_system | phenomena |
|---|---|---|
| journey | education | stop, station, vehicle, landscape, destination, traveller, guide, driver, fuel, conductor |
| journey | illness | traveler, vehicle, station, path, milestone, destination, fuel |
| journey | love | traveler, road, destination, progress, milestone, obstacle |
| journey | career | fuel, transport, baggage, traveller, destination, car, guide , ticket |

A phenomenon set beside several is one row: in `hunger` → `ambition`, `food` has `correspondence_count` 2 and `corresponds_to` `recognition`, `nourishment`.

### 7.8 A question derived from that mapping (SCAN, record 3913)

The question's base is `sun : planet`, it has 21 choices, and its designated answer is `nucleus : electron`. It is an ordinary question in the core tables, exactly like 7.1. One row of `tbl_system_analogy_question` links it to the repackaged mapping. `vw_system_analogy_questions`:

| base_system | target_system | base_expression | designated_target | choice_count | link_provenance_kind | link_agent |
|---|---|---|---|---|---|---|
| solar system | atom | sun : planet | nucleus : electron | 21 | generated | term matching |

- The question's `analogy_assertion_id` is empty. Nobody has asserted that `sun : planet` is analogous to `nucleus : electron`; the question was computed. If somebody does assert it, that is an assertion in the core, and it is a different thing from the link above. **[R]**
- The correspondences the question rests on are found from its terms: term 1, `sun` with `nucleus`, is correspondence 2 of the mapping; term 2, `planet` with `electron`, is correspondence 3.
- The same matching against the authors' mappings gave, in SQL, the 924 and 36 of the table in 2.4.

### 7.9 The training corpus workflow

Each step of constructing training material, and where it is recorded. No step requires another.

| Step | Recorded as | Example |
|---|---|---|
| Acquire expressions from a source | `tbl_expression`, `tbl_expression_term`, `tbl_expression_provenance` | 7.2 |
| Find which of them also occur in benchmarks | `vw_expression_provenance` | 7.2 |
| Construct an analogy from two of them, by a person or a model | A pairing, an assertion with an `authored` or `generated` origin, derivation rows to the material used | 7.3 |
| Explain it | `explanation` on that assertion, or a further assertion by another author | 7.4 |
| Judge it, any number of times | Further assertions; conflicts shown, not resolved | 7.4 |
| Build a question on it | A question with `analogy_assertion_id`, and its choices | below |
| Draw assertion-derived training examples | `vw_analogy_assertions`: base, target, what is claimed, explanation, origin | |
| Draw multiple-choice training examples | `vw_analogy_questions` and `vw_analogy_question_choices` | |

The question the pilot built on assertion 1, in `vw_analogy_questions`:

```
base_expression       stop : go
choices               A. black : gray
                      B. black : dark
                      C. black : white
                      D. black : blackness
designated_answer     C
designated_target     black : white
explanations          gpt-6.1-sol (analogous): 'Go' is the conventional opposite of 'stop'; ...
                      D. Long (analogous): Both pairs are plain opposites.
                      D. Long (not analogous): On reflection: stop and go are commands, ...
analogy_assertion_id  1
provenance_kind       generated
```

The three distractors are pairings with no assertion. Nothing says they are not analogous. **[R]** Which claims qualify an analogy for a corpus is a selection made when the corpus is drawn. Nothing in the tables fixes it.

## 8. Structural points

**Enforced by the database.** Every refusal below was tried: a choice whose pairing has another base than its question; a choice naming another base than its question; a question without a base; changing a question's base while it has choices; the same text twice; an empty text; the same ordered pairing twice; two choices at one position; an origin drawn from itself; the same derivation twice; the same expression and origin twice; a `source` origin without a record; an origin of ours naming nobody; two origins for one record; two correspondences at one position; deleting an expression in use; deleting an imported record that an origin names.

**Not enforced by the database.** Three rules hold by the way rows are made. Each is confirmed by one query, and the trial found no exceptions.

| Rule | Why not a constraint |
|---|---|
| For an expression with terms, `content` is the terms joined by the rule in 2.2. | It spans two tables. |
| An assertion named by a question is about a pairing with that question's base. | The column is optional and rarely filled. The same two-column device could enforce it if wanted. |
| `source_explanation` is filled only on rows from a source, and `explanation` only on assertions of ours. | It depends on the kind of origin, which is in another table. |

**Deliberately not constrained.** **[R]** The number of designated answers in a question, the number of choices, the same pairing twice in a question, an expression paired with itself, the number of terms in an expression, the number of claims by one origin about one pairing, and the kinds of expression.

**Limits that could affect corpus construction now.**

1. **AnalogyKB is not imported, and its import is not designed.** How its 943 records are divided into import records decides how exactly an expression's origin can be stated, and where the relation label is found (decision 1).
2. **The imports contain no assertions.** Every analogy in a training corpus will be an assertion of ours, or a decision to treat a benchmark's designated answers as assertions (decision 4).
3. **Term completion is deferred. [R]** The earlier pilot wrote its questions in that form. Such a question can be stored now as whole pairs, as in 7.9, but that it was *presented* as a completion is not recorded until the deferred column is added.
4. **Identity is exact.** Comparing training material with benchmarks by identity misses differences of capitals and spacing (404 against 597 in 2.3). A comparison that matters should use a search key.
5. **A developed explanation needs a claim.** A remark about a question that is not about any one pairing, such as "this question has two right answers", has no place in these tables.
6. **There is no selection, split or release structure.** That belongs to corpus construction and export, which are deferred.

Smaller points: counts of questions include repetitions between sources; provenance stops at the imported record and does not name a field within it; `tbl_base_target` is large because of SCAN (133,301 of 161,276 pairings).

## 9. Priorities

| Priority | What | In this proposal |
|---|---|---|
| 1 | The core analogy repository: expressions, pairings, assertions, questions, choices, origins, explanations, and their views. | Part 1 of both SQL files. Complete in itself. |
| 2 | What a source explicitly supplies about a mapping between systems. | Part 2 of both SQL files. |
| 3 | Relationships inside a system, correspondences between relationships, vetting, duplicate analysis, term completion, corpus construction and export. | Not proposed. Section 13. |

**Could Priority 2 delay Priority 1?** These are the points where it could, and how each is avoided.

| Possible delay | Avoided by |
|---|---|
| SCAN's 1,794 questions waiting for the mappings to be settled. | They do not wait. They are ordinary questions in Part 1 and need nothing from Part 2. |
| A column for the mapping on the question table. | The link is a table of its own in Part 2. The question table is the same with or without it. |
| Deciding which of the two SCAN files is "the" mapping. | Both can be recorded, each with its origin. The decision is not needed to build either part. |
| Establishing the link between questions and mappings, which needs a matching procedure. | The link table can be filled at any later time. Nothing reads it but one Part 2 view. |
| Deciding whether systems and their elements need tables of their own. | Not needed for what SCAN supplies (4.4). If needed later, they are added beside Part 2. |
| Core views that read Part 2. | None does. |

**Practical means:** establish Part 1 and Part 2 as two separate migrations, Part 1 first. Part 1 can be populated, examined and used for corpus construction before the second migration exists.

## 10. Changes from the previous proposal

| Previous | Now | Reason |
|---|---|---|
| The question had no base column; its base was read from its choices. | `base_expression_id` on the question, required, with two foreign keys holding every choice to it. | **[R]** Your decision. |
| One assertion for each pairing and origin. | No such rule. | **[R]** One origin may make several claims. |
| `is_bidirectional` false meant "holds in the presented direction only", and `vw_analogy_conflicts` counted it against the reverse. | False means "stated for this direction in particular" and is not a denial. The view infers nothing. | **[R]** |
| One `explanation` column on assertion, question and choice. | `source_explanation` on all three; `explanation` on the assertion. | **[R]** Section 6.2. |
| ARN's proverb left in the imported record. | The question's `source_explanation`. | **[R]** |
| Expression provenance derived only. | `tbl_expression_provenance` for expressions acquired by themselves; the view shows both. | **[R]** AnalogyKB supplies expressions that take part in nothing. |
| A single `derived_from_provenance_id`. | `tbl_provenance_derivation`. | An analogy may draw on several origins. |
| Terms joined by ` : `. | The same, with two marks that make the rendering exact. | 2.2. |
| The 45 SCAN records as assertions between seven-term expressions; the authors' file left in the import tables. | Part 2. Both files recorded as mappings with correspondences. | **[R]** And the 45 records turned out not to be 45 mappings (2.4). |
| `vw_base_target_provenance` showed one assertion for each pairing and origin. | It counts them. | **[R]** Distinct claims are not collapsed. |
| Seven tables, nine views. | Nine core tables and nine core views; three supporting tables and four supporting views. | |

Settled since the previous proposal and no longer decisions: the base of a question; `tbl_expression_term`; exact text, not trimmed.

## 11. Requirements and where each is met

| Requirement | Met by |
|---|---|
| Import records are never altered. | Nothing writes to the import tables. The only link is `tbl_provenance.import_record_id`. |
| A common representation; no simple and complex kinds. | One expression table for everything from a single term to a narrative. |
| Expressions, pairings, assertions, questions and designations kept distinct. | Five tables, 3.1, 3.3, 3.7, 3.8, 3.9. |
| The question's base, with integrity. | 3.8 and 3.9. |
| Directionality, conflicting claims, provenance preserved. | Ordered pairings; one row for each claim; an origin on everything. |
| Source-supplied information kept apart from later interpretation. | The kind of origin; `source_explanation` against `explanation`; assertions of ours as rows of their own. |
| Nothing has to be vetted to be recorded. | No status or review column anywhere. |
| Multiple valid targets, repeated choices, defective material, questions without assertions, assertions without questions. | Nothing constrains them (section 8). |
| Denormalized views in the forms researchers think in. | Section 5. |
| AEH independent of analogy_gold. | Nothing here refers to AEH. Its files were read, not changed. |
| No premature semantic decomposition. | Terms and correspondences are the source's own divisions. No relation, type or category of ours. |
| System structures do not burden ordinary analogies. | Part 1 does not refer to Part 2. |

## 12. Decisions for you

Only what is still open.

1. **How AnalogyKB is divided into import records, and where its relation labels are kept.** One import record for each line (943 records) keeps each line whole, but an expression's origin then says only "somewhere in this record", and for the two-relation records it does not say under which of the two relations the pair is listed. One import record for each listed item (about 1.22 million) lets an origin name the item, its relation and its number. I recommend the second. Either way these tables are the same. Related: the relation label (`Antonym`) is the most useful thing AnalogyKB says about a pair, and here it is reachable only through the imported record. If you want it in the normalized tables, one optional column on `tbl_expression_provenance` would hold it. I recommend deciding this when the import is designed, with the records in front of us. The same question applies to E-KAR's relation codes, the category prefix of the word-pair benchmarks and ARN's analogy level, which also remain in the imported records.
2. **Which SCAN mappings to record.** I recommend both files: the authors' 65 mappings, because they are the mappings as authored and carry the alternatives, and the 45 repackaged records, because the questions were computed from them. The alternative records only one.
3. **SCAN's alternatives.** I recommend keeping them as the text supplied. The alternative splits them at commas into separate terms.
4. **Benchmark answers as assertions.** Whether the designated answers of benchmark questions should at some point be recorded as assertions, and with what origin. The design allows it and does not do it. Carried over from the previous proposal.

## 13. Left out on purpose

Relationships inside a system and correspondences between relationships; any semantic graph, ontology or taxonomy; vetting and review status; duplicate and overlap analysis; stored search keys; term completion; classification of datasets by purpose; analogy discovery; question generation; corpus construction and export. None is needed to catalogue the material, and each can be added beside these tables without changing them.
