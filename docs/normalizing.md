# analogy_gold: Normalizing Imported Material

State as of 2026-12-03. The nine AEH benchmarks have been normalized, with the classifications and relation annotations their sources supply. The tables and views are described in `analogy_data_dictionary.md`; this document describes the procedure that fills them, how it is checked, and what it produced.

## 1. In brief

- Normalizing reads the records already held in the import tables and writes questions, answer choices and mappings between systems into the analogy tables.
- It reads nothing else. It does not read the retained files, and it does not use AEH.
- It never changes an imported record. Every question and mapping names the imported record it came from.
- Every text is taken exactly as supplied. Nothing is trimmed, lower-cased, corrected or left out.
- It makes no assertions. A benchmark's designated answer is recorded as a designation on the choice, and as nothing more.
- It also stores what a source supplies about its questions beyond the questions themselves: the labels it classifies them by, and its relation annotations (section 10).
- A run is one transaction: it completes, or it changes nothing.
- A second run finds everything done and changes nothing.

## 2. Running it

At the shell prompt, in the `analogy_gold` folder, with the database server running (`operations.md`, section 1):

```bash
analogy-gold normalize               # about half a minute the first time
analogy-gold verify-normalization    # about twenty seconds; changes nothing
```

`normalize` lists each imported file as `normalized`, `information added`, `already normalized` or `NO PROCEDURE`, then what the run made, then what the analogy tables hold. `information added` means the file's questions were normalized in an earlier run and this run added source information to them (section 10). `NO PROCEDURE` means the file's record layout is one this procedure does not know; such a file is left alone and the others are still normalized.

`verify-normalization` compares the analogy tables with the imported records and prints one line per check, `ok` or `PROBLEM`, with the number of exceptions. It ends with the counts used for reconciliation (section 6). Its exit status is 1 if any check finds an exception.

## 3. What each record becomes

A file's `record_layout`, set when it was imported, decides how its records are read. There is one short reader for each layout, in `src/analogy_gold/normalizing/layouts.py`.

| Layout | Datasets | Base of the question | Choices | Designated answer | Source explanations |
|---|---|---|---|---|---|
| `relbert_question` | SAT, U2, U4, Google, BATS, SCAN | `stem`, as its two terms | Each item of `choice`, as its two terms. No labels. | `answer`, counted from 0 | None |
| `ekar_question` | E-KAR | `question`, divided at every colon | Each text of `choices`, divided at every colon, with its label | `answerKey` | `explanation`: the first for the question, the rest for the choices in order |
| `analobench_question` | AnaloBench | `Sentence`, whole | Each line of `Options`: the letter before the first `. ` is the label, the rest is the sentence | `Label` | None |
| `arn_question` | ARN | `query_narrative`, whole | `first_choice` and `second_choice`, whole. No labels. | `correct_answer`, `1` or `2` | `proverb`, word for word, on the question |
| `scan_term_pair` | SCAN, authors' file | — | — | — | — |
| `scan_mapping` | SCAN, repackaged file | — | — | — | — |

The last two make mappings, not questions (section 4).

**One record, one question.** Each question record becomes one row of `tbl_analogy_question`, one row of `tbl_question_choice` for each choice in its original position, and one `source` origin in `tbl_provenance` naming the record. Choices keep their order and their labels. A choice offered twice in one question is two choices on one pairing.

**Expressions.** Terms supplied separately are stored separately in `tbl_expression_term`, unaltered, and the expression's text is the terms joined by ` : `, by the rule in `analogy_data_dictionary.md`, section 2. A sentence or narrative is stored whole, with no terms. A text is looked up by its checksum and then compared character for character; two different texts with one checksum stop the run.

**E-KAR.** A text is divided at every colon, giving two or three terms, and the terms are kept exactly, spaces included. Nothing in E-KAR is repaired. Three things in it are irregular and are stored as supplied:

| What | Where | How it is stored |
|---|---|---|
| A choice that is only a line break | Record `328e33-en`, choice C | One expression whose whole text is the line break, with no terms. |
| A two-term choice in a three-term question | Record `27a640-en`, choice A | A two-term expression. |
| Terms with a space before or after | 7 terms | With the space. |

**What else a record supplies.** The category `prefix` of the word-pair benchmarks, E-KAR's `relation`, and ARN's `analogy_level` and `distractor_similarity` are stored as classifications and relation annotations (section 10). AnaloBench's `Index` is the record's original identifier. The shuffled list `target_random` of the repackaged SCAN file is not copied; `vw_system_analogies` shows it from the imported record. A record's own identifier, its file, its position and its split are not copied either; the views show them from the import tables. `source_field_audit.md` accounts for every field of the 19 files.

**Answer checks.** A record whose answer does not name exactly one of its choices, or that lacks a field its layout promises, stops the run (section 5). None of the 9,723 question records did.

## 4. SCAN: two representations and the questions

SCAN was acquired in two forms. Both are normalized, each under its own origin, and they are not merged or reconciled.

| | Authors' file | Repackaged file |
|---|---|---|
| Source | `taczin/SCAN_analogies` | `relbert/scientific_and_creative_analogy` |
| Layout | `scan_term_pair` | `scan_mapping` |
| One record is | One correspondence: a term of one system beside a term of another | One whole mapping: two systems and two parallel lists of terms |
| Records | 451 | 45 |
| Mappings made | 65: the rows with the same two systems, in the file's order | 45: one per record |
| Correspondences made | 451: one per row, in row order | 496: one per position of the lists |
| Origin of a mapping | Its first row | Its record |
| Origin of a correspondence | Its own row | The mapping's record |
| Alternatives | `alternatives`, as text exactly as supplied; 66 rows have some | None supplied |
| Classification | `analogy_type`, as supplied: 11 `science`, 54 `metaphor` | `type`, as supplied: 11 `science`, 34 `metaphor` |

The 45 are not 45 of the 65. Every repackaged mapping begins with the two systems themselves as its first correspondence, which the authors' file has in one row only, and it can run several of the authors' mappings together: `mountain → career` in the repackaged file holds the correspondences of the authors' `mountain → career`, `hill → career`, `slope → career` and `journey → career`, with those that recur given again each time. Fifteen pairs of terms stand more than once in a repackaged mapping, in 4 of the 45. All of this is stored as supplied. The source's classifications are stored as supplied and are not judged.

**The 1,794 questions.** The SCAN questions come from the repackaged mappings, but no record says which question came from which mapping. The normalization works it out and records each result in `tbl_system_analogy_question`. A question is linked to a mapping when all of these hold, comparing terms exactly:

1. its two base terms stand at two positions of the mapping's base side;
2. its designated answer stands at the same two positions of the target side;
3. every choice is two terms of the target side;
4. no other mapping of the same file fits.

A question that fits no mapping, or several, is counted in the report and not linked. All 1,794 fitted exactly one.

These links are ours, not the source's, and say so: they carry one origin of kind `generated`, with the agent `analogy-gold normalize: term matching` and a description of the rule. A run that makes no links makes no such origin.

**Correspondences are not picked out.** A link names a mapping, not the two correspondences inside it. For 1,690 questions exactly one pair of correspondences fits. For 104 several do (from 2 to 9), because their mapping gives the same pair of terms more than once. No choice among them is made or stored.

Questions are linked only to the repackaged mappings. Nothing links them to the authors' 65.

## 5. Repeating a run, and failure

**Repeating.** A record counts as normalized when a question, or a mapping, already names it as its origin. Such records are passed over. Expressions and pairings are found by their content and used again, never made twice. A question already linked to a mapping is not linked again. A classification or a relation annotation that is already stored is not stored again (section 10). So a second run makes nothing, and records imported later are normalized without touching the earlier ones.

**While a run is in progress** it holds a lock on the tables it writes to that keeps PostgreSQL's background maintenance (autovacuum) away from them until the run is committed. Reading and writing by others are not held up. Without it, maintenance that happened to examine a table in the middle of a run recorded the table as having no rows, and the remainder of that run then took minutes instead of seconds. This was seen in the tests on 2026-12-03.

**Failure.** A run is one transaction. If a record is refused, if two texts share a checksum, or if the database refuses a row, the command stops with a message naming the file and record, and nothing of the run remains: no questions, no expressions, no origins. Correct the cause and run it again.

**Showing it.** `scripts/analogy_fingerprint.sql` prints the row count and a fingerprint of each analogy table; `scripts/import_fingerprint.sql` does the same for the import tables. Unchanged output before and after a second run shows that the run changed nothing:

```bash
source .env
psql "$ANALOGY_GOLD_DATABASE_URL" -X -A -F $'\t' -f scripts/analogy_fingerprint.sql
psql "$ANALOGY_GOLD_DATABASE_URL" -X -A -F $'\t' -f scripts/import_fingerprint.sql
```

## 6. Verification and present contents

`verify-normalization` is written separately from the procedure it checks, in SQL, and compares the analogy tables directly with the content of the imported records. It makes 29 checks. Six are for the source information and are described in section 10. The other 23 cover: one question for each question record and no others; the number and positions of choices; for each layout, that base, choices, labels, designated answer and explanations are the record's own; that an expression's text is its terms joined by the rule; that no record became an assertion; that both SCAN files became the mappings and correspondences their records give; that every mapping and correspondence names a record; and that every link is ours, joins a question to one mapping of its own dataset, and satisfies the rule of section 4.

**Results on 2026-11-30, in `analogy_gold`.** All 23 checks found no exceptions. Every figure below agrees with the figure expected beforehand; none was adjusted to agree.

| Dataset | Files | Records | Questions | Choices | Linked to a mapping |
|---|---|---|---|---|---|
| SAT | 2 | 374 | 374 | 1,870 | 0 |
| U2 | 2 | 252 | 252 | 1,079 | 0 |
| U4 | 2 | 480 | 480 | 1,998 | 0 |
| Google | 2 | 550 | 550 | 2,200 | 0 |
| BATS | 2 | 1,998 | 1,998 | 7,992 | 0 |
| SCAN | 2 | 1,794 | 1,794 | 133,302 | 1,794 |
| E-KAR | 2 | 380 | 380 | 1,520 | 0 |
| AnaloBench | 2 | 2,800 | 2,800 | 11,200 | 0 |
| ARN | 1 | 1,095 | 1,095 | 2,190 | 0 |
| **Total** | **17** | **9,723** | **9,723** | **163,351** | **1,794** |

Every question has exactly one designated answer.

| SCAN file | Records | Mappings | Correspondences | Questions linked |
|---|---|---|---|---|
| Authors' (`taczin/SCAN_analogies`) | 451 | 65 | 451 | 0 |
| Repackaged (`relbert/scientific_and_creative_analogy`) | 45 | 45 | 496 | 1,794 |

Two sets of totals must be kept apart. The first counts only what the benchmark questions use. The second counts everything in the tables, which also holds the systems and terms of the SCAN mappings.

| | Benchmark questions only | Whole repository |
|---|---|---|
| Different expressions | 19,270 | 19,929 |
| Different pairings | 161,276 | 161,276 |

The 659 further expressions are systems and terms that occur in mappings and in no question. Mappings make no pairings, so that figure is the same in both columns.

| Table | Rows |
|---|---|
| `tbl_expression` | 19,929: 16,850 of two terms, 754 of three, 2,325 whole texts |
| `tbl_expression_term` | 35,962 |
| `tbl_base_target` | 161,276 |
| `tbl_provenance` | 10,220: one for each of the 10,219 imported records, and one of ours for the links |
| `tbl_analogy_question` | 9,723 |
| `tbl_question_choice` | 163,351 |
| `tbl_system_analogy` | 110 |
| `tbl_system_correspondence` | 947 |
| `tbl_system_analogy_question` | 1,794 |
| `tbl_analogy_assertion`, `tbl_expression_provenance`, `tbl_provenance_derivation` | 0 |
| `tbl_classification_scheme` | 8 (since 2026-12-03; section 10) |
| `tbl_question_classification` | 7,638 |
| `tbl_relation_label` | 28 |
| `tbl_expression_relation` | 1,492 |
| `tbl_expression_relation_term` | 3,114 |

No assertions were made. `tbl_expression_provenance` is for expressions acquired in their own right and `tbl_provenance_derivation` for origins of ours that draw on earlier ones; the benchmarks supply neither.

**Repetition and the imported records.** A second run reported everything already normalized and made nothing; the fingerprints of all twelve analogy tables were identical before and after it. The fingerprints of the four import tables were identical before the normalization, after it, and to those recorded before the analogy tables were built. `verify-imports` still finds all 19 files in agreement with their retained files.

**Two further confirmations.** Each of the 23 checks was shown to report damage: in a scratch copy of the database, rows were altered inside transactions that were then undone, and every check reported the alteration it is there to catch. The tests repeat this on small made-up files. And the links were worked out a second time in SQL alone, straight from the imported records: each of the 1,794 questions fits exactly one repackaged mapping, the one it is linked to.

## 7. Looking at the results

`scripts/analogy_examples.sql` holds fourteen queries. Run them all at the shell prompt:

```bash
source .env
PSQLRC=config/psqlrc psql "$ANALOGY_GOLD_DATABASE_URL" -f scripts/analogy_examples.sql
```

or open `psql` as in `importing.md`, section 8.1, and paste any one. They only read.

| No. | Shows | View |
|---|---|---|
| 1 | An ordinary proportional question: SAT, `beauty : aesthete`, five choices. | `vw_analogy_questions` |
| 2 | A BATS question that offers `vulture : pony` twice: two choices, one pairing. | `vw_analogy_question_choices` |
| 3 | The base `legend : map` in three questions of three datasets, with two different designated targets. One expression. | `vw_analogy_questions` |
| 4 | An E-KAR question of three terms, with its terms as stored, and the explanation its source gives for the question and for each choice. | `vw_analogy_questions`, `vw_analogy_question_choices` |
| 5 | An ARN question: the narrative, the two narratives to choose from, and the proverb as the source explanation. | `vw_analogy_questions` |
| 6 | `doctor : nurse` with its four origins, in four datasets from two sources. | `vw_expression_provenance` |
| 7 | The one pairing designated correct in one question and incorrect in another: `castigate : criticize` with `dishevel : destroy`, in U2 and U4. | `vw_base_targets`, `vw_analogy_question_choices` |
| 8 | A mapping as the authors give it: `solar system → atom`, six rows of their file. | `vw_system_correspondences` |
| 9 | The repackaged `mountain → career`, one record of 27 correspondences, and for each the authors' mappings that hold the same pair. | `vw_system_correspondences` |
| 10 | Three SCAN questions with the repackaged mapping each was matched to, and the origin that says the match is ours. | `vw_system_analogy_questions`, `vw_provenance` |
| 11 | An E-KAR question with the relation annotations its source gives the base and each choice. | `vw_analogy_questions` |
| 12 | The six relation annotations whose terms do not each stand at one position of the expression: two name a term the expression has twice, four a term it does not have. | `vw_expression_relations` |
| 13 | The labels a source classifies its questions by: U4's five levels counted, and the two labels of one ARN question. | `vw_question_classifications`, `vw_analogy_questions` |
| 14 | E-KAR's three most used relation labels, and the one its authors document that no record uses. | `vw_relation_labels` |

A few shorter ones, at the `psql` prompt:

```sql
-- One question with everything known about it, one column per line
SELECT * FROM vw_analogy_questions WHERE dataset_name = 'E-KAR' LIMIT 1;

-- The choices of one question
SELECT choice_no, choice_label, target_expression, is_designated_correct
FROM vw_analogy_question_choices
WHERE analogy_question_id = 1
ORDER BY choice_no;

-- Questions and choices by dataset
SELECT dataset_name, count(*) AS questions, sum(choice_count) AS choices
FROM vw_analogy_questions
GROUP BY dataset_name
ORDER BY dataset_name;

-- Every mapping between systems, from both SCAN files
SELECT source_name, base_system, target_system, source_analogy_type, correspondence_count, question_count
FROM vw_system_analogies
ORDER BY system_analogy_id;
```

`vw_analogy_question_choices` has 163,351 rows and `vw_base_targets` 161,276, so add a `WHERE` or a `LIMIT` when reading them at the terminal. The display settings change only what `psql` prints; nothing stored is altered for display.

## 8. What normalization does not do

- It does not turn designated answers into assertions, and makes no assertion of any kind.
- It does not split a sentence, a narrative or a single term into parts, or interpret SCAN's alternatives.
- It does not interpret, divide, group or translate a source's label, and does not relate one classification scheme or one vocabulary of relations to another.
- It does not decide which of two positions an annotated term refers to, or what the order of an annotation's terms means.
- It does not correct, repair or vet anything, and does not compare or merge the two SCAN files.
- It does not normalize AnalogyKB or any source other than these nine benchmarks.
- It does not select, partition or export anything.

Limitations of the tables themselves are listed in `analogy_data_dictionary.md`, section 10.

## 9. Code and tests

| File | Purpose |
|---|---|
| `src/analogy_gold/normalizing/layouts.py` | One reader for each record layout, and the readers of classifying fields and of E-KAR's relation annotations. Touches no database. |
| `src/analogy_gold/normalizing/source_information.py` | Reads and checks `config/source_information.toml`. |
| `config/source_information.toml` | The scheme for each classifying field, and what the authors of E-KAR document of its 28 relation labels. |
| `src/analogy_gold/normalizing/rendering.py` | The rule that joins terms into an expression's text. |
| `src/analogy_gold/normalizing/normalizer.py` | The procedure: one transaction, file by file. |
| `src/analogy_gold/normalizing/linking.py` | Links questions to repackaged mappings by matching terms. |
| `src/analogy_gold/normalizing/verify.py` | The independent verification and the reconciliation counts. |
| `tests/test_normalizing_layouts.py` | The readers and the rendering rule, including records of the wrong shape. |
| `tests/test_normalizing_procedure.py` | The procedure on small made-up files: repetition, refusal, later records, the links, the verification and that it reports damage, and the two commands. |
| `tests/test_source_information.py` | The source information: the tables and views, the normalization for questions new and old, repetition, refusal, the verification and that it reports damage, and the configuration. |
| `tests/test_normalizing_benchmarks.py` | The 19 retained files imported and normalized in the test database, against the totals of sections 6 and 10. Skipped where `data/raw/` is absent. Takes over a minute. |

To normalize a new layout, first make the source-field audit (section 11). Then add a reader to `layouts.py` and name it in `QUESTION_READERS` or `MAPPING_READERS`, with tests. A field that classifies the questions needs an entry in `config/source_information.toml` and nothing else. Relation annotations need a reader named in `RELATION_READERS`, and a check in `verify.py` written from the records. Material that is not a multiple-choice question or a mapping between systems needs its own design first.

## 10. Classifications and relation annotations supplied by the sources

Added on 2026-12-03 (migration `0012`). The tables are described in `analogy_data_dictionary.md`, section 12.

### 10.1 Classifications of questions

`config/source_information.toml` lists, for a dataset, each field of its records that classifies the question, and gives the scheme our name and a description. The label is never taken from the configuration. For each question of the dataset, and each such field:

- the value of the field in the question's own imported record is stored as one row of `tbl_question_classification`, exactly as written: not trimmed, shortened, divided or translated;
- the row carries the scheme of that field and the origin of the question's record, so it is the source's label and is shown as such;
- a record that lacks the field, or has it empty, gets no row. A value that is not text stops the run.

One field of one dataset is one scheme. `prefix` is six schemes, because it holds six different things in six datasets. ARN's two properties are two schemes, and a question has a label under each.

| Scheme | Dataset | Field | Questions labelled | Different labels | What the labels are |
|---|---|---|---|---|---|
| `SAT question note` | SAT | `prefix` | 374 | 185 | A note on where the question was taken from. Provisional: `ML`, `KS` and `PDT` are not explained in any material we hold. |
| `U2 grade` | U2 | `prefix` | 252 | 9 | `grade4` to `grade12` |
| `U4 level` | U4 | `prefix` | 480 | 5 | `high-beginning` to `high-advanced` |
| `Google relation category` | Google | `prefix` | 550 | 14 | Such as `capital-world`, `gram3-comparative` |
| `BATS relation file` | BATS | `prefix` | 1,998 | 40 | The path of the BATS file the question was built from, whole. Not divided into category and relation. |
| `SCAN question analogy type` | SCAN | `prefix` | 1,794 | 2 | `science` 389, `metaphor` 1,405. RelBERT's label of the question; see `source_field_audit.md`, section 6.5, for how it stands to the authors' classification. |
| `ARN analogy level` | ARN | `analogy_level` | 1,095 | 2 | `far` 548, `near` 547 |
| `ARN distractor similarity` | ARN | `distractor_similarity` | 1,095 | 2 | `high` 507, `low` 588 |
| **Total** | | | **7,638** | | |

Every one of the 7,638 records that has such a field has it as non-empty text, so every question of these seven datasets has its label, and ARN's have two. E-KAR and AnaloBench supply no classifying field.

A classification of ours, when there is one, is a further row with an origin of ours, under the same scheme or a scheme of ours. It does not replace the source's row. None exists yet.

### 10.2 E-KAR's relation annotations

E-KAR's field `relation` is a list with one entry for the question and one for each choice, in order. Each entry is a list of annotations, and each annotation is a list of texts: one to three terms, then a code.

- **One annotation, one row** of `tbl_expression_relation`, with its terms in `tbl_expression_relation_term` in the order the annotation gives them, exactly as written. An annotation with nothing in it supplies nothing and is not a row; the annotations after it keep their positions (`relation_no`).
- **Each belongs to one place.** The annotation of the question is stored against the question, as an annotation of its base. The annotation of a choice is stored against that choice. It is not stored against the expression's text. So where a question offers the same expression as two choices, each choice has its own annotations, and the same expression in another question has none of them. An annotation carries the origin of its question's record.
- **The code** is stored as written, as a label of the vocabulary `E-KAR` in `tbl_relation_label`. A code that the configuration does not document would be stored with the code alone.
- **The 28 documented labels.** The first time E-KAR is met, all 28 relations of Table 5 of the E-KAR paper are stored from the configuration, each with the authors' name, group and definition and the paper as `documented_in`, whether or not any record uses it. `interpretation_note` says what in the row is ours: the records write codes such as `R3.7`; the paper's table heads its groups `R1` to `R5` and numbers the relations in each from 1, but never writes such a code; reading `R3.7` as the seventh relation of group R3 is our reading. `sufficient_to`, the third relation of R5, occurs in no imported record. Its label `R5.3` was formed by us on that pattern, and its row says so.
- **A record of the wrong shape stops the run:** a `relation` that does not have one entry for the question and one for each choice, or an annotation that is not terms followed by a code.

| | Annotations | Terms |
|---|---|---|
| Of the bases of questions | 396 | |
| Of the targets of choices | 1,096 | |
| **Total** | **1,492** | **3,114** |

1,018 are from `test.json` and 474 from `validation.json`. 27 of the 28 labels are used. No annotation is of an expression by itself; the tables allow such annotations for sources that supply them without a question.

**Where the annotated terms stand.** `vw_expression_relations.term_positions` compares each annotated term with the stored terms of the expression. This is worked out by the view, is ours, and is stored nowhere.

| `term_positions` | Meaning | Annotations |
|---|---|---|
| `1, 2` and the like | Each term stands at one position. `2, 1` names the two terms the other way round. | 1,486 |
| With `1 or 3` | The expression has the term at each of those positions, and the annotation does not say which. `term_positions_ambiguous` is true. | 2: both of record `07d665-en`, choice D, `bucket : iron bucket : bucket` |
| With `?` | The expression has no such term. | 4: records `36a3b2-en` A, `75aad0-en` A, `8e5317-en` D, `a2ca10-en` D |

Nothing is corrected. The irregular annotations are stored exactly as supplied.

### 10.3 Questions normalized earlier, and repetition

Questions already in the repository get this information without being touched. For each file of questions the procedure reads every question the file has, old or new, works out from its imported record what the source supplies, and stores whatever of that is not yet stored. It writes only to the five tables of migration `0012`. A row that is stored is never changed or removed. A scheme stored under one name and listed in the configuration under another stops the run; it is not renamed.

On 2026-12-03 the first run in `analogy_gold` added the 7,638 classifications, the 1,492 annotations with their 3,114 terms, the 8 schemes and the 28 labels, and made no question, choice, expression, pairing, origin or mapping. The fingerprints of the twelve analogy tables that existed, and of the four import tables, were the same after it as before the migration. A second run added nothing, and the fingerprints of all seventeen analogy tables were the same before and after it.

### 10.4 Verification

Six of the 29 checks of `verify-normalization` are for this information. The first five are SQL on the imported records and the tables; they do not use the normalization's readers.

| Check | Catches |
|---|---|
| Every classifying field of a question's record is stored as that question's label, exactly as written, under the record's origin | A label missing, altered, or under another origin |
| Every label stored as a source's is the value of its scheme's field in the question's own record | A label the record does not give, or given to another question |
| E-KAR: every relation annotation of a record is stored at its own place, with its terms in order and its code | An annotation missing, at another choice, at another position, or with other terms or another code |
| Every relation annotation stored as a source's is one that the record of its own question gives for that place | An annotation the record does not give for that place |
| The terms of every relation annotation are at positions 1, 2, 3 ... | A term missing or misnumbered |
| Every classification scheme and documented relation label that the configuration lists for normalized questions is stored as listed | A scheme or a documented label missing, or stored otherwise than the configuration has it |

On 2026-12-03 all 29 checks found no exceptions in `analogy_gold`. Counted from the imported records alone, the 17 question files hold 7,638 non-empty classifying values and 1,492 non-empty annotations with 3,114 terms and 27 different codes, which are the figures stored. Before the first run the third and sixth checks reported the 1,492 annotations and the 36 schemes and labels as missing, as they should.

The fourth check takes every annotation with a source's origin to belong to a question. When a source of annotations without questions is normalized, that source needs its own check, and this one is to be limited to annotations of questions.

### 10.5 Reading it

The ordinary question views show it:

```sql
-- A question with its source's classifications and relation annotations
SELECT base_expression, choices, source_classifications, source_base_relations, choice_source_relations
FROM vw_analogy_questions
WHERE dataset_name = 'E-KAR' AND original_record_id = '8e69db-en';

-- Each choice with the annotations given for it
SELECT choice_label, target_expression, is_designated_correct, source_target_relations
FROM vw_analogy_question_choices
WHERE dataset_name = 'E-KAR' AND original_record_id = '8e69db-en'
ORDER BY choice_no;

-- Questions by a source's label
SELECT label, count(*) FROM vw_question_classifications
WHERE scheme_name = 'SCAN question analogy type' GROUP BY label;

-- What schemes and what relation labels there are
SELECT * FROM vw_classification_schemes;
SELECT relation_vocabulary, source_label, relation_name, relation_group, annotation_count FROM vw_relation_labels;

-- One row for each annotation
SELECT expression, question_role, choice_label, annotated_terms, source_label, relation_name, term_positions
FROM vw_expression_relations
WHERE relation_name = 'made_of';
```

In `vw_analogy_questions`, `source_classifications` holds the source's labels and `classifications` holds ours; `source_base_relations` and `choice_source_relations` hold the annotations given by the question's own origin. `stored_path` and `record_no` say which file a question is from and where in it, which is what tells apart the two AnaloBench questions that share an `original_record_id`.

## 11. Before normalizing a new dataset: the source-field audit

Under `architecture.md`, section 1.1, a dataset's normalization is not complete until every field it supplies is accounted for. The audit is made after the import is verified and before the normalization is designed. `source_field_audit.md`, section 9, gives the steps, and its sections 4 to 8 are the audit of the 19 benchmark files.

`vw_import_fields` gives a first list:

```sql
SELECT stored_path, field_name, value_types, records_with_field, empty_values, distinct_values, example_value
FROM vw_import_fields
WHERE dataset_name = 'E-KAR'
ORDER BY stored_path, field_name;
```

**It lists the outermost fields only.** A field that holds a list or an object is one row, with `value_types` `array` or `object`, and the view says nothing of what lies inside it. It does not replace reading the nested structures of the records. E-KAR's `relation` is one row there, and everything irregular about it lies two levels down. There is no general facility for inspecting nested structures; they are examined by queries on `tbl_import_record.content`.

After the normalization, `verify-normalization` must compare the new information with the imported records, as section 10.4 does.

## 12. Performance notes (2026-12-03)

Measured on this Mac. Times are for reading a whole view unless a selection is named.

| View | Before migration `0012` | After |
|---|---|---|
| `vw_analogy_questions` (9,723 rows) | 0.46 s | 0.53 s |
| `vw_analogy_question_choices` (163,351 rows) | 0.47 s | 0.61 s |
| `vw_system_analogies` | 0.03 s | 0.03 s |
| `vw_system_analogy_questions` | 0.59 s | 0.62 s |
| `vw_analogy_questions`, one question | 1 ms | 1 ms |
| `vw_analogy_question_choices`, one question | 28 ms | 32 ms |
| `vw_question_classifications` (7,638 rows) | | 0.07 s |
| `vw_expression_relations` (1,492 rows) | | 0.12 s |
| `vw_classification_schemes`, `vw_relation_labels` | | under 0.02 s |
| `vw_import_fields` (88 rows, from 10,219 records) | | 0.44 s |

`normalize` takes about 4 seconds when only source information is to be added, and `verify-normalization` about 20. Nothing here is a problem at the present size.

**With many annotations of expressions by themselves.** To see what a source such as AnalogyKB might bring, 1.2 million expressions of two terms were added to a scratch copy of the database, each annotated once by itself under the origin of an imported record of its own. The copy was then removed. Nothing was changed in consequence; these are observations for the design of that normalization.

| What | Time in the scratch copy | Why |
|---|---|---|
| The question views, one question | 1 ms and 40 ms | Unaffected. |
| The question views, whole | About 1.9 s, 1.0 s and 1.2 s | One step of `vw_analogy_questions` passes over every annotation to find those of choices. |
| `vw_question_classifications`, `vw_classification_schemes`, `vw_relation_labels` | 0.3 s or less | Unaffected, or nearly. |
| `vw_expression_relations`, counted | 5.6 s | |
| `vw_expression_relations`, whole (1.2 million rows) | 65 s | The positions of the terms are worked out for every row. |
| `vw_expression_relations`, any selection: one label, one question, one expression | 2 to 6 s | Two causes. The view finds an annotation's expression through the place the annotation names, so a selection by question or by expression cannot use an index. And in the plans PostgreSQL chose, `vw_provenance`, which most views of the repository read, was worked out for every origin in the database before the selection was applied. The view is as it was built on 2026-11-30; this costs seconds once there are a million origins. |
| `vw_expression_relations WHERE term_positions_ambiguous` | 54 s | Must work the positions out for every row. |
| `vw_import_fields`, a dataset of 1.2 million records | 37 s | It reads every record of the dataset and compares every value. It is run once for an audit. Other datasets stay fast. |

So the tables take annotations in such numbers without difficulty, and reading one question is not affected. Reading relation annotations through `vw_expression_relations` would be slow, for the two reasons given. Both should be settled, from the real material, when AnalogyKB's normalization is designed. Nothing was optimized in advance.

## 13. Performance and the lock, with the training sources imported (2026-12-04)

Measured on this Mac after AnalogyKB (943 records), StoryAnalogy (24,388) and ProPara-Logy (713) were imported. None of them is normalized, so the analogy tables are as they were. PostgreSQL's own plans (`EXPLAIN ANALYZE`) were read for each case.

| View | Selection | Time | What the plan shows |
|---|---|---|---|
| `vw_provenance` | whole, 10,220 rows | 18 ms | |
| `vw_provenance` | one origin | 0.2 ms | Index look-ups throughout. |
| `vw_provenance` | one dataset | 1.5 ms | |
| `vw_expression_relations` | one question, or one expression | 50 to 60 ms | Every one of the 163,351 choices is read, and `vw_provenance` is worked out for all 10,220 origins, before the selection is applied. The selection is on a value the view computes from three tables, which no index can serve. |
| `vw_import_fields` | whole, 137 rows | 0.9 s | |
| `vw_import_fields` | AnalogyKB, 17 rows | 2.7 s | It reads 62 MB of lists and compares whole lists with one another to count distinct values. |
| `vw_import_fields` | SAT | 3 ms | Other datasets are unaffected. |

**Conclusions.**

- `vw_provenance` is not a problem by itself. It is slow only where another view works it out for every origin, and the number of origins is what matters. Keeping AnalogyKB as 943 records, and so 943 origins when it is normalized, keeps it small. The seconds reported in section 12 came from a trial that gave each of 1.2 million items an origin of its own.
- `vw_expression_relations` reads more than it needs for one question. At 60 ms it is not worth changing. It would become slow if AnalogyKB's items were stored as relation annotations; the proposal in `proposed_source_items_schema.sql` stores them in a table of their own and leaves this view alone.
- `vw_import_fields` is for a source-field audit, which is done once for a dataset. 2.7 seconds is acceptable.

Nothing was changed.

**The lock that `normalize` takes.**

| | |
|---|---|
| Statement | `LOCK TABLE ... IN SHARE UPDATE EXCLUSIVE MODE`, the first statement of the run |
| Tables | The 14 tables the normalization writes to: `tbl_expression`, `tbl_expression_term`, `tbl_base_target`, `tbl_provenance`, `tbl_analogy_question`, `tbl_question_choice`, `tbl_system_analogy`, `tbl_system_correspondence`, `tbl_system_analogy_question`, `tbl_classification_scheme`, `tbl_question_classification`, `tbl_relation_label`, `tbl_expression_relation`, `tbl_expression_relation_term` |
| How long | The whole run, which is one transaction. It is released at commit or rollback. |
| What waits | Autovacuum and `VACUUM`, `ANALYZE`, building an index, changing a table's definition, and a second `normalize`. Autovacuum does not wait: it skips the table and comes back later. |
| What does not wait | Reading and writing rows, by anyone. Backups with `pg_dump`. |

It is the right lock for runs of the present size, which take seconds. For a run that writes a million rows and takes minutes, three things follow, and all are acceptable for a single-user repository:

- The tables get no maintenance and no fresh statistics until the run commits. A long run should be followed by `ANALYZE`, as the present runs are by autovacuum.
- A second `normalize` started meanwhile waits for the first, which is wanted.
- A migration cannot be applied during a run.

The import tables are not locked. Importing during a normalization is not held up.

## 14. The E-KAR training split (2026-12-04)

The figures in the sections above are for the nine benchmarks as they stood on 2026-12-03. On 2026-12-04 the training split of E-KAR (`ekar_english/train.json`, 868 records) was imported and normalized with the same procedure as the other two E-KAR files. Nothing in the schema, the procedure or the configuration of layouts changed.

| | Before | Added | Now |
|---|---|---|---|
| Questions | 9,723 | 868 | 10,591 |
| Choices | 163,351 | 3,472 | 166,823 |
| Expressions | 19,929 | 4,076 | 24,005 |
| Pairings | 161,276 | 3,468 | 164,744 |
| Origins | 10,220 | 868 | 11,088 |
| Relation annotations | 1,492 | 3,479 | 4,971 |
| Terms of relation annotations | 3,114 | 7,291 | 10,405 |
| Classifications of questions | 7,638 | 0 | 7,638 |
| Mappings, correspondences, links | 110, 947, 1,794 | 0 | unchanged |

E-KAR now has 3 files, 1,248 records and 1,248 questions with 4,992 choices. The training questions use 27 relation codes, all of which were already stored.

Checks made afterwards:

- `verify-imports`: 27 files and 37,131 records agree with their retained files.
- `verify-normalization`: all 29 checks found no exceptions.
- The 9,723 items AEH evaluates still match their questions exactly, text for text (`scripts/aeh_item_correspondence.py`), so the earlier questions were not altered.
- A dump was made and listed with `pg_restore -l`: `backups_analogy_gold/analogy_gold_20261204_ekar_train_normalized.dump`, with the two fingerprint files beside it.

These questions are training material. AEH does not evaluate them, and `training_corpus.md` describes how they are used.

