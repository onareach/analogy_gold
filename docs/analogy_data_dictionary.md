# analogy_gold: Data Dictionary for the Analogy Repository

Describes the seventeen tables and seventeen views for analogy material in a common form: twelve tables and thirteen views established on 2026-11-30, and five tables and four views added on 2026-12-03 for what the sources supply about their questions (section 12). The four import tables are described in `import_data_dictionary.md`.

## Status

- The tables and views exist in both databases, `analogy_gold` and `analogy_gold_test`.
- They are in three parts. **The core analogy repository** is nine tables and nine views (migration `0010_analogy_core.sql`). **The supporting structures for analogous systems** are three tables and four views (migration `0011_analogy_systems.sql`). **The source information** is five tables and four views for classifications of questions and annotations of relations (migration `0012_source_information.sql`, section 12). The second and third parts refer to the core. Nothing in the core refers to them, and they do not refer to each other.
- The migrations create structures only. They put nothing in them and change nothing in the import tables.
- In `analogy_gold` they hold the nine AEH benchmarks, normalized on 2026-11-30, with their sources' classifications and relation annotations, added on 2026-12-03 (sections 8 and 12.6). `analogy_gold_test` is kept empty between test runs.
- How the tables are filled, and how that is checked, is in `normalizing.md`.
- The design was approved from `history/proposed_analogy_data_dictionary.md`, which gives the reasoning and what was found in the material. Section 9 lists what differs from it. The source information was approved from `history/proposed_source_information_refinement.md`; section 12.7 lists what differs from that.
- `database_schema.sql` is a dump of what the database actually holds.

## 1. The design in brief

```
CORE

tbl_expression ──< tbl_expression_term
   │  │  └──< tbl_expression_provenance >───────────┐
   │  │  as base, as target                         │
   ▼  ▼                                             ▼
tbl_base_target ──< tbl_analogy_assertion >── tbl_provenance ── tbl_import_record
      │                      ▲                   │   └──< tbl_provenance_derivation
      │                      ┆ built on          │
      └──< tbl_question_choice >── tbl_analogy_question >──┘
                                   (has its base: tbl_expression)

SUPPORTING

tbl_system_analogy ──< tbl_system_correspondence        both refer to tbl_expression
      └──< tbl_system_analogy_question >── tbl_analogy_question    and tbl_provenance
```

`──<` reads "has many". `tbl_import_record` is the only import table referred to.

| Part | Table | One row is |
|---|---|---|
| Core | `tbl_expression` | One text that stands on one side of an analogy. |
| Core | `tbl_expression_term` | One term of an expression that its source supplies as separate terms. |
| Core | `tbl_base_target` | One pairing of two expressions, base then target. Not a claim. |
| Core | `tbl_provenance` | One origin: an imported record, a person, or a program. |
| Core | `tbl_provenance_derivation` | One earlier origin that an origin of ours drew on. |
| Core | `tbl_expression_provenance` | One expression acquired in its own right from one origin. |
| Core | `tbl_analogy_assertion` | One claim, by one origin, that a pairing is or is not analogous. |
| Core | `tbl_analogy_question` | One multiple-choice question from one origin, with its base. |
| Core | `tbl_question_choice` | One answer choice of one question, in its original position. |
| Supporting | `tbl_system_analogy` | One mapping between two systems, as one origin gives it. |
| Supporting | `tbl_system_correspondence` | One phenomenon of the base system set beside one of the target system. |
| Supporting | `tbl_system_analogy_question` | One question derived from one mapping. |

The reasoning in five sentences:

1. An expression is stored once, however many analogies and questions use it, and whichever side it stands on.
2. A pairing is stored once, however many origins say something about it, so that everything said about it meets at one row.
3. What is *said* about a pairing is kept apart from the pairing: an assertion is a claim by one origin, and an answer choice is a designation inside one question. Neither overwrites the other, and neither is turned into the other.
4. Everything names its origin, and an origin that is an imported record leads on to its file, dataset and source without anything being copied.
5. A mapping between two systems is kept beside the core, built from the same expressions and origins, and nothing in the core depends on it.

## 2. Expressions and identity

**The rendering rule.** An expression supplied as separate terms is stored as one text, `content`, with the terms joined by ` : `. Inside `content` only, a term that could be mistaken for the joining is marked:

- a backslash in a term is written `\\`;
- a colon that has a space, or the beginning or end of the term, on each side is written `\:`.

So the terms `M.S.Dhoni : The Untold Story` and `Neeraj Pandey` give `M.S.Dhoni \: The Untold Story : Neeraj Pandey`. An ordinary colon, as in `Star Wars: Episode IV`, is left alone. With this rule two sequences of terms give the same text only if they are the same sequence. The terms in `tbl_expression_term` are never marked: they are exactly what the source supplied.

A sentence, a narrative or a single term is stored exactly as supplied, is never marked, and has no term rows.

**Four things that should not be confused.**

| Thing | What it is here |
|---|---|
| Persistent identifier | `expression_id`. Assigned once, never changed or reused. The only thing other tables refer to. |
| Content equality | The definition of "the same expression": `content` identical character for character, capitals, spaces and punctuation included. |
| Checksum equality | The means by which the database enforces it: a unique index on `md5(content)`. The same text can never be stored twice. A different text that happened to have the checksum of a stored one would be refused with an error; it would not be merged with it. A procedure that looks an expression up by its checksum compares the text itself as well. |
| Normalized search key | A tidied form for *finding* expressions that are nearly the same, such as `lower(content)`. It is computed in a query when wanted. It is not stored, and it is never identity. |

## 3. Core tables

Types are PostgreSQL types. "Required" means the column cannot be empty. Every identifier is a number the database assigns and is never reused or changed.

### 3.1 `tbl_expression`

One row for each different text that stands on one side of an analogy: a word pair, a sequence of terms, a phrase, a sentence, a narrative.

| Column | Type | Required | Meaning |
|---|---|---|---|
| `expression_id` | bigint, generated | yes | Primary key. |
| `content` | text | yes | The expression as text. For a sentence, a narrative or a single term, the text exactly as supplied. For an expression supplied as separate terms, the terms joined by the rule in section 2. |

- Capitals, spaces and punctuation are preserved. `Beauty : Aesthete` and `beauty : aesthete` are two expressions, and so are `sun` and `sun `.
- The same text is stored once (unique index `tbl_expression_content_key` on `md5(content)`).
- The text cannot be empty (`tbl_expression_content_not_empty`). A text of spaces or line breaks only is not empty.
- A row is never edited. A corrected text is a new expression.

### 3.2 `tbl_expression_term`

The terms of an expression, in order, where the source supplies the expression as separate terms.

| Column | Type | Required | Meaning |
|---|---|---|---|
| `expression_id` | bigint | yes | The expression. Refers to `tbl_expression`. |
| `term_no` | integer | yes | Position of the term, counting from 1. |
| `term` | text | yes | The term, exactly as supplied. Never marked. |

- Primary key: `expression_id` and `term_no` together.
- Any number of terms. A sentence, a narrative or a single term has no rows here.
- This records how the source divided the expression. It records nothing about what the terms mean.

### 3.3 `tbl_base_target`

One row for each pairing of two expressions, in the order presented.

| Column | Type | Required | Meaning |
|---|---|---|---|
| `base_target_id` | bigint, generated | yes | Primary key. |
| `base_expression_id` | bigint | yes | The base. Refers to `tbl_expression`. |
| `target_expression_id` | bigint | yes | The target. Refers to `tbl_expression`. |

- A pairing is not a claim. It exists because an assertion was made about it or because a question offered it as a choice.
- The same two expressions the other way round are a different pairing. An expression may be paired with itself.
- Each ordered pairing is stored once (`tbl_base_target_pairing_key`).
- `tbl_base_target_id_base_key` (the identifier together with the base) adds no rule. It is what an answer choice and an assertion refer to, so that each is held to its pairing's base.

### 3.4 `tbl_provenance`

One row for each origin.

| Column | Type | Required | Meaning |
|---|---|---|---|
| `provenance_id` | bigint, generated | yes | Primary key. |
| `provenance_kind` | text | yes | `source`: taken from an imported record as the source supplied it. `authored`: written, revised or judged by a person. `generated`: produced by a program or a model. |
| `import_record_id` | bigint | for `source` | The imported record. Refers to `tbl_import_record`. Empty for the other kinds. |
| `agent` | text | unless `source` | The person, program or model responsible. |
| `description` | text | no | What was done, in a sentence. |
| `recorded_at` | timestamp with time zone | yes | When the row was made. |

- Supplied by a source, or established by us: `source` against the other two kinds (`tbl_provenance_kind_check`).
- A `source` origin has an imported record and no other kind has one (`tbl_provenance_source_has_record`). There is one origin for each imported record (`tbl_provenance_import_record_id_key`). An origin of ours names who or what produced it (`tbl_provenance_ours_has_agent`).
- An origin of ours stands for one act: one person's writing or judging, one run or one call of a program.
- The kinds say who is responsible. They are not a vetting status.

### 3.5 `tbl_provenance_derivation`

What an origin of ours drew on.

| Column | Type | Required | Meaning |
|---|---|---|---|
| `provenance_id` | bigint | yes | The origin that drew on earlier material. Refers to `tbl_provenance`. |
| `derived_from_provenance_id` | bigint | yes | The earlier origin it drew on. Refers to `tbl_provenance`. |

- Primary key: both columns together. An origin cannot be drawn from itself (`tbl_provenance_derivation_not_from_itself`).
- An origin may draw on any number of origins.
- This is one associative table. It is not a lineage system: it has no kinds of derivation, no steps and no history.

### 3.6 `tbl_expression_provenance`

An expression acquired in its own right from an origin.

| Column | Type | Required | Meaning |
|---|---|---|---|
| `expression_id` | bigint | yes | The expression. Refers to `tbl_expression`. |
| `provenance_id` | bigint | yes | The origin that supplied it. Refers to `tbl_provenance`. |

- Primary key: both columns together.
- A row is made only where an origin supplies the expression *by itself*: a pair listed in a knowledge base, an expression somebody writes down. An expression that an origin supplies only as part of a question, an assertion or a mapping gets no row, because the question, assertion or mapping already records it.
- `vw_expression_provenance` shows both kinds together.
- The benchmark questions need no rows here.

### 3.7 `tbl_analogy_assertion`

One row for each claim, made by one origin, about one pairing.

| Column | Type | Required | Meaning |
|---|---|---|---|
| `analogy_assertion_id` | bigint, generated | yes | Primary key. |
| `base_target_id` | bigint | yes | The pairing the claim is about. |
| `base_expression_id` | bigint | yes | The base of that pairing, repeated. |
| `provenance_id` | bigint | yes | Who or what makes the claim. Refers to `tbl_provenance`. |
| `is_analogous` | boolean | yes | True: claimed to be analogous. False: claimed not to be. |
| `is_bidirectional` | boolean | no | What the origin says about direction. See below. |
| `source_explanation` | text | no | Explanation supplied by the source of the claim. |
| `explanation` | text | no | Explanation developed by us. Its author is this row's origin. |

- `base_target_id` and `base_expression_id` together refer to `tbl_base_target` (`tbl_analogy_assertion_pairing_base_fkey`). So the base written on an assertion is always the base of its pairing; any other is refused.
- `tbl_analogy_assertion_id_base_key` (the identifier together with the base) adds no rule. It is what a question built on the assertion refers to (3.8).
- Claims are never merged or overwritten. One origin may make several claims about one pairing: a first judgment and a later one, or two explanations.
- `is_bidirectional`:

| Value | Meaning |
|---|---|
| true | The origin states that its claim holds in both directions. |
| false | The origin states its claim for the presented direction in particular. **This is not a denial of the other direction.** |
| empty | The origin says nothing about the other direction. |

- A denial of the other direction is a claim in its own right: a second row, on the reverse pairing, with `is_analogous` false. Nothing negative is ever inferred from `is_bidirectional`.
- A row from a source uses `source_explanation`; a row of ours uses `explanation`.
- A judgment of ours is an assertion like any other, told from a source's claim by its origin.

### 3.8 `tbl_analogy_question`

One row for each question.

| Column | Type | Required | Meaning |
|---|---|---|---|
| `analogy_question_id` | bigint, generated | yes | Primary key. |
| `provenance_id` | bigint | yes | Where the question came from. Refers to `tbl_provenance`. |
| `base_expression_id` | bigint | yes | The base the question asks about. Refers to `tbl_expression`. |
| `analogy_assertion_id` | bigint | no | The assertion the question was built on, where there is one. |
| `source_explanation` | text | no | Explanation the source supplies with the question. E-KAR: the explanation of the base. ARN: the proverb, in its original wording. |

- The base is a property of the question. A question has a base even before it has choices.
- A question does not need an assertion. An assertion does not need a question. Several questions may be built on one assertion.
- **A question built on an assertion has that assertion's base.** `analogy_assertion_id` and `base_expression_id` together refer to `tbl_analogy_assertion` (`tbl_analogy_question_assertion_base_fkey`). Where `analogy_assertion_id` is empty, nothing is checked. Nothing else is required of the assertion: it may be positive or negative, and it need not concern a designated answer.
- `tbl_analogy_question_id_base_key` (the identifier together with the base) adds no rule. It is what a choice refers to.
- There is no `explanation` column here. See section 6.2.

### 3.9 `tbl_question_choice`

One row for each answer choice.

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

**Every pairing of a question uses the question's base.** Two ordinary foreign keys do it, each of two columns:

| Foreign key | Says |
|---|---|
| `tbl_question_choice_question_base_fkey`: `analogy_question_id`, `base_expression_id` → `tbl_analogy_question` | The base written on the choice is the base of its question. |
| `tbl_question_choice_pairing_base_fkey`: `base_target_id`, `base_expression_id` → `tbl_base_target` | The base written on the choice is the base of its pairing. |

Both must hold, so the pairing's base is the question's base. A question's base cannot be changed while it has choices.

- Grouping and order are kept: one position holds one choice (`tbl_question_choice_question_choice_no_key`), and there is no limit on positions.
- **A designation is a fact about its question.** A choice designated incorrect is not an assertion that the pairing is not analogous, and a choice designated correct is not an assertion that it is. No designation creates an assertion.
- There is no rule that exactly one choice is designated correct, and no rule against the same pairing twice in a question.

### 3.10 Deleting

No foreign key deletes anything in another table. A row that is referred to cannot be deleted.

### 3.11 Indexes

Each primary key and unique constraint has its index. Besides those, and the unique index on `md5(content)`, there is one index for each foreign key that the others do not already serve:

| Table | Indexed |
|---|---|
| `tbl_base_target` | `target_expression_id` |
| `tbl_provenance_derivation` | `derived_from_provenance_id` |
| `tbl_expression_provenance` | `provenance_id` |
| `tbl_analogy_assertion` | `base_target_id`; `provenance_id` |
| `tbl_analogy_question` | `provenance_id`; `base_expression_id`; `analogy_assertion_id` |
| `tbl_question_choice` | `base_target_id` |
| `tbl_system_analogy` | `base_expression_id`; `target_expression_id`; `provenance_id` |
| `tbl_system_correspondence` | `base_expression_id`; `target_expression_id`; `provenance_id` |
| `tbl_system_analogy_question` | `analogy_question_id` |

## 4. Supporting tables for analogous systems

For what a source explicitly supplies about a mapping between two systems: the systems, the phenomena it names in each, and which phenomenon it sets beside which. Nothing is recorded about relationships inside a system.

### 4.1 `tbl_system_analogy`

One mapping between two systems, as one origin gives it.

| Column | Type | Required | Meaning |
|---|---|---|---|
| `system_analogy_id` | bigint, generated | yes | Primary key. |
| `base_expression_id` | bigint | yes | The system mapped from, such as `solar system`. Refers to `tbl_expression`. |
| `target_expression_id` | bigint | yes | The system mapped onto, such as `atom`. Refers to `tbl_expression`. |
| `provenance_id` | bigint | yes | Who or what gives the mapping. Refers to `tbl_provenance`. |
| `source_analogy_type` | text | no | The kind of analogy as the source labels it: `science`, `metaphor`. Not a vocabulary of ours, and not corrected by us. |

- The same two systems mapped by another origin are another row. So are the same two systems with another selection of phenomena. Nothing makes two rows "the same mapping".
- The origin is the record that states the mapping. A source that states a mapping only through its correspondence rows has the first of those rows as the mapping's origin, and each correspondence names its own row.

### 4.2 `tbl_system_correspondence`

Within one mapping, a phenomenon of the base system set beside a phenomenon of the target system.

| Column | Type | Required | Meaning |
|---|---|---|---|
| `system_analogy_id` | bigint | yes | The mapping. Refers to `tbl_system_analogy`. |
| `correspondence_no` | integer | yes | Position in the mapping as the origin gives it, counting from 1. |
| `base_expression_id` | bigint | yes | The phenomenon of the base system, such as `sun`. Refers to `tbl_expression`. |
| `target_expression_id` | bigint | yes | The phenomenon of the target system, such as `nucleus`. Refers to `tbl_expression`. |
| `provenance_id` | bigint | yes | The record that supplies this correspondence. Refers to `tbl_provenance`. |
| `source_alternatives` | text | no | Alternative terms the source lists with the correspondence, as one text exactly as supplied: `fall, abyss`. Not split or interpreted. |

- Primary key: `system_analogy_id` and `correspondence_no` together.
- A correspondence is not a claim that the two phenomena are analogous on their own. It is a part of its mapping. It is not a pairing in `tbl_base_target` and not an assertion.
- The same phenomenon may stand in several correspondences, and the same word may stand on both sides.

### 4.3 `tbl_system_analogy_question`

A question derived from a mapping.

| Column | Type | Required | Meaning |
|---|---|---|---|
| `system_analogy_id` | bigint | yes | The mapping. Refers to `tbl_system_analogy`. |
| `analogy_question_id` | bigint | yes | The question. Refers to `tbl_analogy_question`. |
| `provenance_id` | bigint | yes | Who or what established the link. Refers to `tbl_provenance`. |

- Primary key: `system_analogy_id` and `analogy_question_id` together.
- This is deliberately not the question's `analogy_assertion_id`. That column names an assertion about the question's own base and target. This table traces the question to the mapping it was computed from.
- The link has an origin of its own, because a link may be established by us and not stated by the source.
- Which correspondences a question rests on is not stored.

## 5. Views

Each view puts the columns for reading first and identifiers last, and none is sorted. Values are shown as stored; `config/psqlrc` lays them out for reading. The definitions are in the migrations. Migration `0012` created four of the views below again with further columns; they are described in section 12.5, with the four views it added.

### 5.1 Core views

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

- **Granularity.** The first five have exactly one row for each row of one table. Wherever a view counts two things about a row, each count is made in a step of its own, so that neither multiplies the other.
- **Designations and assertions.** `is_designated_correct`, `times_designated_correct` and `times_designated_incorrect` come from the questions. `assertions_analogous` and `assertions_not_analogous` are counted from the assertions. They are separate columns everywhere and are never combined.
- **Direction.** `vw_analogy_conflicts` counts an assertion in its own direction, and in the other direction only if it is stated to hold both ways. A claim stated "for this direction in particular" is not counted against the reverse.
- **In `vw_analogy_questions`**, choices without labels are listed by their positions, and `designated_answer` lists every designated choice.

### 5.2 Supporting views

| View | One row is | Lets you examine |
|---|---|---|
| `vw_system_analogies` | One mapping. | A complete mapping in readable form: the two systems, the correspondences in order one to a line with their alternatives, the number of derived questions, and its origin. `correspondence_origins` is the number of different records behind its correspondences. |
| `vw_system_correspondences` | One correspondence. | Two systems and their correspondences, for analysis, each with the record that supplies it. |
| `vw_system_phenomena` | One phenomenon of one system in one mapping. | A system and its phenomena, with what each is set beside. Select on `system` for everything said of it, and on `system_analogy_id` as well for one representation. |
| `vw_system_analogy_questions` | One question derived from one mapping. | The questions of a mapping, with who established the link. |

Expressions used only by the supporting tables, such as `sun`, do not appear in `vw_expression_provenance`, because the core views read nothing from the supporting part.

## 6. Provenance and explanations

### 6.1 Provenance

| What | Kept as |
|---|---|
| The origin of a question and its supplied answers | `tbl_analogy_question.provenance_id`. |
| The origin of an assertion, a judgment or a developed explanation | `tbl_analogy_assertion.provenance_id`. One claim, one origin. |
| The origins of an expression acquired by itself | `tbl_expression_provenance`. |
| The origins of an expression that occurs in questions and assertions | Not stored again: `vw_expression_provenance`. |
| The occurrences of a pairing | Not stored again: `vw_base_target_provenance`. |
| The origin of a constructed analogy | The assertion's origin, `authored` or `generated`. |
| The particular material used, where known | `tbl_provenance_derivation`, from the construction's origin to the origins used. |
| The origin of a mapping, of each correspondence, and of a link to a question | `provenance_id` on each of the three supporting tables. |

Provenance stops at the imported record. It does not name a field within it.

### 6.2 Explanations

Two kinds are kept apart, and both can be read in these tables without going to the imported record.

| | `source_explanation` | `explanation` |
|---|---|---|
| What | Explanatory information the original source supplies. | Explanatory information developed afterwards, by a person or a model. |
| Where | On the question, on the choice, and on an assertion that a source makes. | On the assertion. |
| Whose | The source's: the origin of the row it is on. | Its author's: the origin of the assertion. |
| How many | One for each question, choice or source assertion, as supplied. | Any number. Each is its own assertion. None overwrites another. |

**A developed explanation is always on an assertion.** An explanation of ours says why two things are, or are not, analogous. That is a claim about a pairing by somebody, which is what an assertion is. So an explanation of why a question's answer is right is an assertion about the question's base and its designated target, and an explanation of why a choice is wrong is an assertion about the base and that choice's target, with `is_analogous` false. The question views show these explanations beside the question and each choice, with their authors. A developed explanation is about a pairing, so it appears beside every question that uses that pairing.

**Limitation.** An explanation about a question as a whole, which is not about any one pairing, has no place in these tables. Examples: "this question has two right answers", "the question is badly posed". This was accepted at approval; the architecture was not expanded for it.

## 7. What the database enforces and what it does not

**Enforced.** Each of these is refused, and `tests/test_analogy_schema.py` and `tests/test_analogy_systems.py` try each one: the same text twice; an empty text; a term at position 0, a term with no text, or two terms at one position; the same ordered pairing twice; a `source` origin without a record; an origin of ours with a record, or naming nobody; two origins for one record; an origin drawn from itself; the same derivation twice; the same expression and origin twice; an assertion whose base is not its pairing's; a question without a base; a choice whose pairing has another base than its question; a choice naming another base than its question; changing a question's base while it has choices; two choices at one position; a question built on an assertion with another base; two correspondences at one position of a mapping; the same question linked twice to one mapping; deleting any row that is referred to.

**Not enforced.** Two rules hold by the way rows are made. Each can be confirmed by one query.

| Rule | Why not a constraint |
|---|---|
| For an expression with terms, `content` is the terms joined by the rule in section 2. | It spans two tables. |
| `source_explanation` is filled only on rows from a source, and `explanation` only on assertions of ours. | It depends on the kind of origin, which is in another table. |

**Deliberately not constrained.** The number of designated answers in a question, the number of choices, the same pairing twice in a question, an expression paired with itself, the number of terms in an expression, the number of claims by one origin about one pairing, whether the assertion a question is built on is positive or concerns a designated answer, and the kinds of expression.

## 8. What the tables hold

The nine AEH benchmarks, normalized on 2026-11-30 from the 10,219 imported records. The five tables of the source information are in section 12.6.

These are the figures for the nine benchmarks. On 2026-12-04 the training split of E-KAR added 868 questions; the figures before and after are in `normalizing.md`, section 14.

| Table | Rows | What they are |
|---|---|---|
| `tbl_expression` | 19,929 | 16,850 of two terms, 754 of three terms, 2,325 whole texts. 19,270 are used by questions; 659 are systems and terms used only by mappings. |
| `tbl_expression_term` | 35,962 | The terms of the 17,604 expressions supplied as terms. |
| `tbl_base_target` | 161,276 | Every pairing offered as a choice. All come from questions. |
| `tbl_provenance` | 10,220 | One `source` origin for each imported record, and one `generated` origin for the links between questions and mappings. |
| `tbl_provenance_derivation` | 0 | |
| `tbl_expression_provenance` | 0 | No benchmark supplies an expression in its own right. |
| `tbl_analogy_assertion` | 0 | Designated answers are not assertions. |
| `tbl_analogy_question` | 9,723 | One for each question record. |
| `tbl_question_choice` | 163,351 | 133,302 of them are SCAN's. |
| `tbl_system_analogy` | 110 | 65 from the authors' SCAN file and 45 from the repackaged file. |
| `tbl_system_correspondence` | 947 | 451 and 496. |
| `tbl_system_analogy_question` | 1,794 | Every SCAN question, linked to one repackaged mapping. |

The counts by dataset, the checks made, and example queries are in `normalizing.md`, sections 6 and 7.

## 9. Changes from the approved proposal

The proposal is `history/proposed_analogy_data_dictionary.md`, with `history/proposed_analogy_schema.sql` and `history/proposed_analogy_views.sql`. One refinement was decided at approval (decision 3.7 of the sign-off): where a question names the assertion it was built on, that assertion must concern a pairing with the question's base. The proposal had left this to the procedures. It is now enforced with ordinary foreign keys. What that changed:

| Object | Proposal | As built | Reason |
|---|---|---|---|
| `tbl_analogy_assertion.base_expression_id` | No such column. | Required column: the base of the assertion's pairing. | The question's foreign key needs the assertion's base in the assertion table. |
| `tbl_analogy_assertion` → `tbl_base_target` | Foreign key on `base_target_id`. | `tbl_analogy_assertion_pairing_base_fkey` on `base_target_id`, `base_expression_id`. | Keeps the repeated base true to the pairing. It replaces the single-column key and still requires the pairing to exist. |
| `tbl_analogy_assertion_id_base_key` | Not present. | Unique on `analogy_assertion_id`, `base_expression_id`. | The compound key the question refers to. It adds no rule, since the identifier is unique by itself. |
| `tbl_analogy_question` → `tbl_analogy_assertion` | Foreign key on `analogy_assertion_id`. | `tbl_analogy_question_assertion_base_fkey` on `analogy_assertion_id`, `base_expression_id`. | The refinement itself. With no assertion named, nothing is checked. |
| `tbl_analogy_question_analogy_assertion_id_idx` | Not present. | Index on `analogy_assertion_id`. | So that the questions built on an assertion are found without reading every question. |
| `vw_analogy_assertions.base_expression_id` | Read from the pairing. | Read from the assertion. | The same value; the column is now on the assertion. |

Nothing else differs. The supporting tables and all other views are as proposed. No business rule was added about the assertion a question is built on.

## 10. Limitations

1. **An explanation about a whole question has no place** (section 6.2).
2. **Identity is exact.** Comparing material by identity misses differences of capitals and spacing. A comparison that matters should use a search key computed in the query.
3. **Term completion is not represented.** A question presented as a completion can be stored as whole pairs, but that it was presented so is not recorded.
4. **There is no selection, split or release structure.** That belongs to corpus construction and export, which are not designed.
5. **Which correspondences a question rests on is not stored.** A link names a question and a mapping. For 104 of the 1,794 SCAN questions the correspondences could not be picked out uniquely in any case (`normalizing.md`, section 4).

## 11. Left out on purpose

Relationships inside a system and correspondences between relationships; any semantic graph, ontology or taxonomy; any statement that a label of one scheme or vocabulary means the same as, or falls under, a label of another; vetting and review status; duplicate and overlap analysis; stored search keys; term completion; classification of datasets by purpose; structures particular to AnalogyKB; analogy discovery; question generation; corpus construction and export. None is needed to catalogue the material in hand, and each can be added beside these tables without changing them.

## 12. Source information: classifications and relation annotations

Added on 2026-12-03 by migration `0012_source_information.sql`, under the principle of `architecture.md`, section 1.1. It holds what a source supplies about its questions and expressions beyond the questions themselves, so that none of it has to be fetched from an imported record.

```
tbl_classification_scheme ──< tbl_question_classification >── tbl_analogy_question
        │                               └──────────────────>── tbl_provenance
        └─>── tbl_import_dataset   (a source's scheme only)

tbl_relation_label ──< tbl_expression_relation ──< tbl_expression_relation_term
                            │        └────────────>── tbl_provenance
                            └─>── exactly one of:  tbl_analogy_question   its base is annotated
                                                   tbl_question_choice    its target is annotated
                                                   tbl_expression         the expression by itself
```

Four rules hold throughout:

1. **Whose statement a row is, is said by its origin.** A label or an annotation that a source supplies has the origin of an imported record. One of ours has an origin of ours. They are separate rows; neither replaces the other.
2. **Labels are kept exactly as given.** Nothing is trimmed, divided, grouped or translated.
3. **Schemes and vocabularies are not related to one another.** Two schemes with similar labels are two schemes. A label belongs to one vocabulary. Nothing says that one label means the same as another.
4. **Neither a classification nor an annotation is an assertion.** No row here says that two expressions are analogous.

### 12.1 `tbl_classification_scheme`

One way of classifying questions, with its own set of labels: "the school grade of a U2 question".

| Column | Type | Required | Meaning |
|---|---|---|---|
| `classification_scheme_id` | bigint, generated | yes | Primary key. |
| `scheme_name` | text | yes | Our name for the scheme, such as `U2 grade`. Unique, not empty. |
| `import_dataset_id` | bigint | no | The dataset whose records supply the labels. Empty for a scheme of ours. |
| `source_field_name` | text | no | The field of those records that holds the label, as the source names it: `prefix`. Empty for a scheme of ours. |
| `description` | text | no | What the labels say, as far as is established, and from what. Ours. |

- A scheme names a dataset and a field together, or neither (`tbl_classification_scheme_dataset_with_field`).
- One field of one dataset is one scheme (`tbl_classification_scheme_dataset_field_key`). The field `prefix` holds a school grade in U2 and a kind of analogy in SCAN; these are two schemes.
- The name and the description are ours. The labels are the source's and are in the next table.

### 12.2 `tbl_question_classification`

One label, given to one question, under one scheme, by one origin: "the source labels this question `science`".

| Column | Type | Required | Meaning |
|---|---|---|---|
| `question_classification_id` | bigint, generated | yes | Primary key. |
| `analogy_question_id` | bigint | yes | The question classified. |
| `classification_scheme_id` | bigint | yes | The scheme the label belongs to. |
| `provenance_id` | bigint | yes | Who or what gives the label. |
| `label` | text | yes | The label exactly as given. Not empty. |

- One origin gives a question one label under one scheme (`tbl_question_classification_question_scheme_origin_key`). A question may have labels under several schemes, and under one scheme from several origins.
- **A source's label** has the origin of the question's own imported record. **A label of ours** has an origin of ours. A correction of a source's label is a second row; the source's row stays.
- Indexed besides: `classification_scheme_id` with `label`, for finding the questions that have a label; `provenance_id`.

### 12.3 `tbl_relation_label`

One label of one vocabulary of relations: "E-KAR's `R3.7`".

| Column | Type | Required | Meaning |
|---|---|---|---|
| `relation_label_id` | bigint, generated | yes | Primary key. |
| `relation_vocabulary` | text | yes | Whose labels these are: `E-KAR`. Not empty. |
| `source_label` | text | yes | The label as the source's records write it: `R3.7`. Not empty. Unique within its vocabulary. |
| `relation_name` | text | no | The name the vocabulary's authors give it: `made_of`. |
| `relation_group` | text | no | The group its authors place it in, as they name the group: `R3: Intension`. |
| `definition` | text | no | Its authors' definition, in their wording. |
| `documented_in` | text | no | The document the name, group and definition were taken from. |
| `interpretation_note` | text | no | What in this row is our reading and not the authors' statement. |

Three kinds of statement are kept in separate columns:

| Whose | Columns |
|---|---|
| The source's records | `source_label` |
| The vocabulary's authors, in the document named | `relation_name`, `relation_group`, `definition`, `documented_in`. Empty where nothing is documented. |
| Ours | `interpretation_note`: how the label was matched to the documented entry, and whether the label occurs in the source's records at all. Empty where nothing in the row is ours. |

- `relation_group` is a text. It does not refer to another row; there is no hierarchy of labels.
- A label that its authors document and no record uses is a row all the same. E-KAR's `sufficient_to` is one: no record writes a code for it, so `R5.3` was formed by us, and its note says so.

### 12.4 `tbl_expression_relation` and `tbl_expression_relation_term`

One annotation: an origin says that terms of an expression stand in a labelled relation. "E-KAR record `8e69db-en`: in the base `alarm clock : clockwork : time`, `clockwork` and `alarm clock`, `R2.3`."

| Column | Type | Required | Meaning |
|---|---|---|---|
| `expression_relation_id` | bigint, generated | yes | Primary key. |
| `analogy_question_id` | bigint | one of three | The question whose base is annotated. |
| `question_choice_id` | bigint | one of three | The answer choice whose target is annotated. |
| `expression_id` | bigint | one of three | The expression annotated by itself, outside any question. |
| `provenance_id` | bigint | yes | Who or what says so. |
| `relation_no` | integer | yes | Position among the origin's annotations of that place, counting from 1. Positions the origin leaves empty are not rows, so there may be gaps. |
| `relation_label_id` | bigint | yes | The relation the terms are said to stand in. |

**An annotation belongs to one place, and names it.** Exactly one of the three columns is filled (`tbl_expression_relation_one_place`).

- A question's source annotates the question and each choice. The annotation is stored against that question or that choice, not against the text. Where a question offers the same expression as choices A and C, A and C are two rows of `tbl_question_choice`, and each has its own annotations.
- The expression is not written a second time beside the question or choice. It is the question's base, or the choice's target, and the views find it there. So an annotation cannot disagree with the place it names.
- An annotation acquired without a question names the expression itself. None exists yet.
- One origin gives one place one annotation at each position: three unique constraints, one for each kind of place, each on the place, `provenance_id` and `relation_no`.
- The same expression annotated at two places, or by two origins, is annotated more than once, and the annotations need not agree.
- Indexed besides: `provenance_id`; `relation_label_id`.

`tbl_expression_relation_term` holds the terms the annotation names:

| Column | Type | Required | Meaning |
|---|---|---|---|
| `expression_relation_id` | bigint | yes | The annotation. |
| `term_no` | integer | yes | Position in the annotation, counting from 1. With the annotation, the primary key. |
| `term` | text | yes | The term exactly as the annotation writes it. |

- The terms are in the annotation's order, which may differ from the expression's.
- `term` is not held to the terms of the expression. An annotation may name one term or three, a term the expression has twice, or a term the expression does not have. All of these occur in E-KAR and are stored as supplied.
- An annotation with no terms is about the expression as a whole.
- Where the annotated terms stand in the expression is not stored. `vw_expression_relations` works it out.

### 12.5 Views

**Four views added.**

| View | One row is | Purpose |
|---|---|---|
| `vw_classification_schemes` | One scheme. | What classifications there are: the scheme, its dataset and field, its description, and how many questions, different labels, source's labels and labels of ours it has. |
| `vw_question_classifications` | One label given to one question. | For analysis in SQL: the question, the scheme, the label, whose label it is (`provenance_kind`, `agent`), and the question's dataset, split, file and record. |
| `vw_relation_labels` | One relation label, used or not. | The label, what its authors say of it, what is our reading, and `annotation_count`. |
| `vw_expression_relations` | One annotation. | For analysis in SQL: the expression, the place (`question_role` `base` or `choice`, with `choice_no`, `choice_label`, `is_designated_correct`; all empty for an expression by itself), the annotated terms in the annotation's order, the label with its name and group, where the terms stand, and the origin. |

`vw_expression_relations` has exactly one row for each annotation. It reaches the expression through the place the annotation names, so an annotation is never shown at another choice or another question.

`term_positions` says where each annotated term stands in the expression, in the annotation's order, separated by commas:

| Written | Meaning |
|---|---|
| `2` | The one position at which the expression has exactly that term. |
| `1 or 3` | Every such position, where the expression has the term more than once. The source does not say which is meant, and none is chosen. |
| `?` | The expression has no such term. |

`2, 1` is an annotation that names the expression's two terms the other way round. `term_positions_ambiguous` is true where any term has more than one possible position. The positions are found by exact comparison with the expression's stored terms. They are ours, not the annotation's, and are worked out each time; nothing of them is stored. `term_count` is the number of terms the annotation names.

**Four views given further columns.** Every column they had keeps its name, meaning and values, and each view has the rows it had.

| View | Added column | Shows |
|---|---|---|
| `vw_analogy_questions` | `source_classifications` | The labels the question's source supplies, one to a line: scheme, then label. |
| | `classifications` | The labels we have given it, one to a line: scheme, label, and who gave it. Kept apart from the source's. |
| | `source_base_relations` | The annotations the question's own origin gives its base, one to a line: the terms as the annotation gives them, then the label and its name, as `clockwork : alarm clock — R2.3 part_of`. |
| | `choice_source_relations` | Those it gives the choices, one to a line, each under the label of the choice it was given for. |
| | `stored_path`, `record_no` | The file the question's record is in, and the record's position there. |
| `vw_analogy_question_choices` | `source_target_relations` | The annotations the question's own origin gives this choice, and no other. |
| | `stored_path`, `record_no` | As above. |
| `vw_system_analogies` | `source_shuffled_targets` | The list the mapping's imported record holds in its field `target_random`, one term to a line, in the order given. Read from the record each time; not stored again. What the source made the list for is not documented. |
| `vw_system_analogy_questions` | `source_analogy_type` | The kind of analogy, as the mapping's source labels the mapping. |
| | `question_source_classifications` | The labels the question's source supplies with the question. The two are shown side by side and are not merged. |

- The relation columns of the question views show the annotations given by the question's own origin. An annotation of ours, or of an expression by itself, is not shown there; it is in `vw_expression_relations`.
- `stored_path` and `record_no` identify a question where `original_record_id` does not: the two AnaloBench files both number their records from 0, and the word-pair files give no identifier.

`vw_import_fields`, also added by this migration, is a view of the import tables and is described in `import_data_dictionary.md`.

### 12.6 What the tables hold

Normalized on 2026-12-03 from the imported records. Everything is the sources'; nothing is ours yet.

| Table | Rows | What they are |
|---|---|---|
| `tbl_classification_scheme` | 8 | Six for the field `prefix` of SAT, U2, U4, Google, BATS and SCAN; two for ARN's `analogy_level` and `distractor_similarity`. |
| `tbl_question_classification` | 7,638 | One for each question of SAT (374), U2 (252), U4 (480), Google (550), BATS (1,998) and SCAN (1,794), and two for each of ARN (1,095). |
| `tbl_relation_label` | 28 | The 28 relations of E-KAR's paper. 27 are used; `R5.3 sufficient_to` is not. |
| `tbl_expression_relation` | 1,492 | E-KAR's annotations: 396 of the bases of questions and 1,096 of the targets of choices. None of an expression by itself. |
| `tbl_expression_relation_term` | 3,114 | Their terms: 1,344 annotations name two, 139 three, 9 one. |

The schemes, with their labels and what is not understood about them, are in `normalizing.md`, section 10.1.

### 12.7 Changes from the approved proposal

The proposal is `history/proposed_source_information_refinement.md`, with `history/proposed_source_information_schema.sql`, `history/proposed_source_information_views.sql` and the trial `history/proposed_source_information_trial.sql`. It was approved on 2026-12-03 with refinements. The first four rows are those refinements; the rest were decided in building it.

| Object | Proposal | As built | Reason |
|---|---|---|---|
| `tbl_expression_relation`: the place | `expression_id` required, and one annotation for each expression, origin and position. | Three columns, of which exactly one is filled: `analogy_question_id`, `question_choice_id`, `expression_id`. One annotation for each place, origin and position. | Required at approval. The proposal assumed that an expression occurs once in a question. Eight BATS questions already offer one expression as two choices. |
| `tbl_relation_label.interpretation_note` | Not present. | Added. | Required at approval: to keep what the authors state apart from our reading of how the codes match their table. |
| `tbl_relation_label`, E-KAR | The 27 labels that occur. | All 28 documented, `sufficient_to` included, under a code formed by us and marked as such. | Required at approval. |
| `vw_expression_relations.term_positions` | The first matching position of each term. | Every matching position, joined by ` or `; and the column `term_positions_ambiguous`. | Required at approval: the first position is not the source's. |
| `vw_expression_relations` | One row for each annotation of an expression, joined to the questions and choices that use the expression. | One row for each annotation, reached through its own place; `question_choice_id` and `analogy_question_id` are the annotation's own. | Follows from the first row. The proposed join would have shown an annotation at every place its expression stands. |
| Relation lines in the question views | Joined by expression and origin. | Joined by the annotation's own question or choice, and the question's origin. | The same. |
| `source_classifications` in `vw_analogy_questions` | Lines ordered by scheme name. | Ordered by scheme name and then by the order stored. | So that the lines read in the same order each time. |
| `classifications` in `vw_analogy_questions` | Each line names the agent. | Each line names the agent, or the kind of origin where no agent is recorded. | A line without an agent would otherwise have been dropped. |
| Where the scheme names and label definitions are kept | Written into the trial's SQL. | `config/source_information.toml`, read by `normalize`; a sixth check compares the tables with it. | They are ours or the paper's, not the records', so they cannot be read from the import tables. |
| `relation` of an E-KAR record | Read as it stands. | It must have one entry for the question and one for each choice; otherwise the run stops. | An annotation is stored against a choice by its position, so the positions must be certain. All 380 records satisfy it. |

The five tables are otherwise as proposed, and the columns of the other new views are as proposed, with `interpretation_note` added to `vw_relation_labels`.
