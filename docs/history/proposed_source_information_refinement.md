# analogy_gold: Proposed Refinement for Source-Supplied Information

> **Historical document.** This proposal was approved on 2026-12-03, with refinements, and established the same day as migration `0012_source_information`. What was built differs from what is described below in these respects: a relation annotation belongs to one place (the base of a question, one answer choice, or an expression by itself) and not to an expression's text; a relation label has an `interpretation_note`; all 28 of E-KAR's documented labels are stored, not the 27 that occur; and `vw_expression_relations` shows every position at which an annotated term stands, not the first. See `README.md` in this folder. The current schema is described in `../analogy_data_dictionary.md`, section 12, and the procedure in `../normalizing.md`, section 10. The statement under "Status" that nothing has been implemented was true when this was written.

A proposal for examination, 2026-12-03. It follows the audit in `source_field_audit.md`.

## Status

- **Nothing has been implemented.** No migration was written or applied. Neither database was changed. Nothing was normalized again. AEH was not touched. AnalogyKB was not imported.
- The proposed SQL is in `proposed_source_information_schema.sql` (tables) and `proposed_source_information_views.sql` (views).
- **The SQL was tried, outside the project.** A copy of the working database was loaded into a temporary PostgreSQL server in `/tmp`, the two files were run there, and the new tables were filled by `proposed_source_information_trial.sql`. The server and the copy were then deleted. The working database was only read. The examples in section 6 are the output of that trial.
- The architectural principle of the assignment has been added to `architecture.md`, as section 1.1. That is the only existing document changed, apart from a pointer in `normalizing.md`.

## 1. In brief

The audit found five fields that can be reached only through the imported record, and one gap in the views. The proposal closes all of them with **five new tables, five new views and added columns in four existing views**. No existing table, column, constraint or row is altered.

| Information | Proposed home | New storage |
|---|---|---|
| `prefix` of the six word-pair datasets | A classification of the question, one scheme for each dataset | Yes |
| ARN `analogy_level` and `distractor_similarity` | Two classifications of the question, in two schemes | Yes |
| E-KAR `relation` | Relation annotations of the expressions, with a table of E-KAR's relation labels | Yes |
| AnaloBench `Index`, and every question's file and position | Columns added to the two question views | No |
| SCAN `target_random` | A column added to `vw_system_analogies`, read from the imported record | No |

## 2. The principle

`architecture.md`, section 1.1, now states it. In short: the import layer preserves; the analogy repository is where research is done; so whatever a source supplies that may matter must be reachable from the repository's tables and views, without knowing which record or field it is in. Where a field is not yet understood, it is brought forward in a provisional form and marked as such. A view is enough where it gives reliable access; copying is not required.

## 3. What is proposed

### 3.1 Classifications of questions

Two tables.

| Table | One row is | Columns |
|---|---|---|
| `tbl_classification_scheme` | One way of classifying questions. | `scheme_name` (ours), `import_dataset_id` and `source_field_name` (the dataset and field that supply the labels; both empty for a scheme of ours), `description` |
| `tbl_question_classification` | One label, given to one question, under one scheme, by one origin. | `analogy_question_id`, `classification_scheme_id`, `provenance_id`, `label` (exactly as given) |

Points of design:

- **One field of one dataset is one scheme.** `prefix` in U2 and `prefix` in SCAN are two schemes, because they are two different things. Schemes are not related to one another.
- **The label is the source's wording.** `grade12`, `science`, the whole BATS path, the whole SAT note. Nothing is trimmed or shortened.
- **The origin says whose label it is.** A label the source supplies has the origin of the question's own imported record. A label of ours has an origin of ours. They are separate rows, and neither replaces the other. If we come to think an ARN question is mislabelled, our label is a second row under the same scheme; the source's row stays as it is. This is the distinction already made between `source_explanation` and `explanation`.
- **The scheme names the field.** Until now, provenance stopped at the imported record and did not name a field. That remains true of `tbl_provenance`. The scheme adds the field's name once, for all its labels, so that a label can be traced to the field it was read from.
- **The scheme's name and description are ours.** The description says what is established about the labels and where.

The eight schemes the imported material needs:

| Scheme | Dataset | Field | Questions | Different labels |
|---|---|---|---|---|
| SAT question note | SAT | `prefix` | 374 | 185 |
| U2 grade | U2 | `prefix` | 252 | 9 |
| U4 level | U4 | `prefix` | 480 | 5 |
| Google relation category | Google | `prefix` | 550 | 14 |
| BATS relation file | BATS | `prefix` | 1,998 | 40 |
| SCAN question analogy type | SCAN | `prefix` | 1,794 | 2 |
| ARN analogy level | ARN | `analogy_level` | 1,095 | 2 |
| ARN distractor similarity | ARN | `distractor_similarity` | 1,095 | 2 |

That is 7,638 classifications.

**SCAN.** The question's label goes here, as a classification of the question from `relbert/analogy_questions`. The two mapping-level types stay where they are, in `tbl_system_analogy.source_analogy_type`, each under the origin of its own file. So the three are held in three places, each with its own source, and no view merges them. `vw_system_analogy_questions` shows the question's label and its linked mapping's type side by side, in two columns.

**ARN.** Two schemes, two rows for each question. They can be selected on separately or together. No joined category is stored.

**SAT.** The note is not really a classification. It is kept in this table because that is the simplest place that makes it accessible, and its scheme description says that it is provisional and not understood. See decision 2.

### 3.2 Relation annotations

Three tables.

| Table | One row is | Columns |
|---|---|---|
| `tbl_relation_label` | One label of one vocabulary of relations. | `relation_vocabulary` (whose labels: `E-KAR`), `source_label` (as written: `R3.7`), `relation_name`, `relation_group`, `definition` (what the vocabulary's authors say, where documented), `documented_in` |
| `tbl_expression_relation` | One annotation: one origin says that terms of one expression stand in one labelled relation. | `expression_id`, `provenance_id`, `relation_no` (position among that origin's annotations of the expression), `relation_label_id` |
| `tbl_expression_relation_term` | One term the annotation names. | `expression_relation_id`, `term_no`, `term` (as the annotation writes it) |

Points of design:

- **An annotation is about an expression, as one origin presents it.** The same text is annotated differently in different E-KAR records (nine of the sixteen texts that occur twice), so the annotation carries its origin. Which place in the question the expression stands at, base or a particular choice, follows from the question of the same origin, and `vw_expression_relations` shows it. It is not stored a second time.
- **The terms are kept as the annotation gives them, in its order.** They are not held to the terms of the expression, because the source does not hold them to it: annotations reverse the order, name one term or three, and four name a term the expression does not have. The view reports where each term stands in the expression, and marks one that is not there with `?`. That comparison is ours and is made in the view, not stored.
- **No direction is recorded.** The order of terms is kept, and nothing is concluded from it (audit, section 6.2).
- **Nothing is filled in.** An expression the source does not annotate has no rows. An empty annotation is not a row. No relation is inferred for anything.
- **A label belongs to one vocabulary.** `relation_vocabulary` is part of its identity. Two vocabularies may both write `R3.7`, or both write `is_a`, and they remain different rows with no link between them. There is no hierarchy: `relation_group` is one text, as the authors name the group.
- **Names and definitions are attributed.** E-KAR's files give codes only. The names and definitions come from the E-KAR paper and are recorded as the paper's, with the reference in `documented_in`. See decision 1.

The imported material gives 27 labels, 1,492 annotations and 3,114 annotation terms.

### 3.3 Source identifiers and files

No new storage. `vw_analogy_questions` and `vw_analogy_question_choices` gain `stored_path` and `record_no`, which `vw_provenance` already has. With these:

- AnaloBench's `Index` (shown as `original_record_id`) identifies a question, because the file is beside it.
- The 5,448 word-pair questions, which have no identifier of their own, are identified by file and position.
- "Subset" and "Full" can be selected on directly.

### 3.4 SCAN's `target_random`

No new storage. `vw_system_analogies` gains `source_shuffled_targets`: the list as the imported record holds it, one term to a line, in the order given.

Reasoning: the list holds exactly the mapping's target terms in another order, so the only new information is the order, and what the order was made for is not documented. A table for it would give a permanent place to something not understood. A view column makes it readable beside the mapping it belongs to, costs nothing, and can be replaced by a table if the order turns out to matter. The column is read from the imported record through the mapping's origin, so it cannot drift from the source.

### 3.5 Views

New:

| View | One row is | Use |
|---|---|---|
| `vw_classification_schemes` | One scheme, with its dataset, field, description and counts. | To see what classifications there are. |
| `vw_question_classifications` | One label given to one question. | To select and count questions by label. |
| `vw_relation_labels` | One relation label, with its name, group, definition and number of annotations. | To read a vocabulary. |
| `vw_expression_relations` | One annotation, with its expression, terms, label, and the place of the expression in its question. | To analyze annotations. |
| `vw_import_fields` | One field of one imported file, with its kind of value and how varied it is. | To see at any time what fields the import layer holds. Optional: decision 5. |

Revised. Every existing column keeps its name, meaning and values; the trial confirmed that the existing columns of all four views are identical, row for row, before and after.

| View | Columns added |
|---|---|
| `vw_analogy_questions` | `source_classifications`, `classifications` (ours), `source_base_relations`, `choice_source_relations`, `stored_path`, `record_no` |
| `vw_analogy_question_choices` | `source_target_relations`, `stored_path`, `record_no` |
| `vw_system_analogies` | `source_shuffled_targets` |
| `vw_system_analogy_questions` | `source_analogy_type` (of the mapping), `question_source_classifications` (of the question) |

### 3.6 What is not changed

- The twelve analogy tables, their columns, constraints and rows.
- The import tables and every imported record.
- The three principles: the imported record is never altered; a pairing, a claim and a designation are three things; identity is exact.
- The core still does not depend on the supporting structures for analogous systems.
- **One consequence to note.** The five tables describe questions and expressions, so they would belong to the core. No core table refers to them. But the two core question views would read them, so that a question is shown with its labels and annotations. For a question that has none, the added columns are empty and the rest of the row is as now.
- No assertion is made. A relation annotation is not an analogy assertion, and a classification is not a claim about any pairing.

## 4. How the distinctions are kept

| Kind of information | Where it is held | What keeps it apart |
|---|---|---|
| Question classifications | `tbl_question_classification` | Its own table, keyed to the question. |
| Expression-level relation annotations | `tbl_expression_relation`, `tbl_expression_relation_term`, `tbl_relation_label` | Their own tables, keyed to the expression and the origin. |
| Choice-specific annotations | `tbl_question_choice`: `choice_label`, `is_designated_correct`, `source_explanation` (already there) | The audit found no other choice-specific field. E-KAR's annotation of a choice is an annotation of that choice's expression, shown against the choice by the views. ARN's two properties are about particular choices in meaning but are supplied as fields of the record, and are kept as the source supplies them (decision 4). |
| Source identifiers | `tbl_import_record.original_record_id`, `record_no`; `tbl_import_file.stored_path` | Never copied. Shown by the views from the import tables. |
| Experimental metadata | Split, file, positions: the import tables, shown by the views. `target_random`: a view column. | Not mixed with classifications or annotations. |
| Our classifications and interpretations | The same tables as the source's, under an origin of ours; our scheme names and descriptions; the positions computed in `vw_expression_relations` | `provenance_kind` on every row. The question views show the source's and ours in separate columns. |

## 5. How the tables would be filled

By the normalization procedure, in the same run and the same transaction as the questions, and checked by `verify-normalization` against the imported records. `proposed_source_information_trial.sql` states the rules in SQL:

1. **Classifications.** For each question and each scheme of its dataset: the value of the scheme's field in the question's own record, exactly as it stands.
2. **E-KAR annotations.** The first entry of `relation` belongs to the question's base, and each later entry to the target of the choice at that position. Each annotation with anything in it becomes one row: its last text is the label, the texts before it are the terms, in order, and its position in the entry is `relation_no`. A record whose `relation` did not have one entry for the question and one for each choice would be refused, as other ill-formed records are.

**Interpretations of ours.** The proposal contains these, and only these:

| Interpretation | Basis | Where it is visible |
|---|---|---|
| The last text of an E-KAR annotation is the code, and the others are terms. | The README's example; all 1,492 annotations fit, and no term has the form of a code. | The filling rule. |
| Code `R3.7` is the seventh relation of group R3 in the paper's Table 5, and so for the other codes. | The table's numbering; the README's example. | `tbl_relation_label.documented_in` says so. |
| Where an annotation's terms stand in the expression. | Exact comparison of texts. | `term_positions` in the view only. Not stored. |
| The names and descriptions of the eight schemes. | The wording of the values, and for ARN the paper. | `tbl_classification_scheme`. Each description says what is and is not established. |

Nothing else is interpreted. No relation is inferred, no irregular annotation is corrected, no direction is assigned, and no label is grouped or renamed.

## 6. Worked examples

All from the trial, on actual records.

### 6.1 Scientific and metaphorical analogies

SCAN's questions by the source's label, without reading any JSON:

```sql
SELECT split_label, label, count(*)
FROM vw_question_classifications
WHERE scheme_name = 'SCAN question analogy type'
GROUP BY split_label, label;
```

| split_label | label | count |
|---|---|---|
| test | metaphor | 1,265 |
| test | science | 351 |
| valid | metaphor | 140 |
| valid | science | 38 |

One question, the first record of `scan/test.jsonl`, in `vw_system_analogy_questions`:

| Column | Value |
|---|---|
| `base_system` → `target_system` | artificial selection → natural selection |
| `source_analogy_type` | science *(the repackaged mapping's own label)* |
| `base_expression` | conformance : breeding |
| `designated_target` | adaptation : mating |
| `question_source_classifications` | SCAN question analogy type: science *(the question's own label)* |
| `link_provenance_kind`, `link_agent` | generated, analogy-gold normalize: term matching |

And the two mappings of the same systems in `vw_system_analogies`, one from each source, each with its own label:

| source_name | source_analogy_type | correspondence_count | question_count |
|---|---|---|---|
| relbert/scientific_and_creative_analogy | science | 8 | 28 |
| taczin/SCAN_analogies | science | 7 | 0 |

### 6.2 ARN: two independent properties

ARN record `1` in `vw_analogy_questions`:

| Column | Value |
|---|---|
| `base_expression` | Johnny was having a very hard time at work. … |
| `designated_answer` | 1 |
| `source_explanation` | April showers bring forth May flowers |
| `source_classifications` | ARN analogy level: far<br>ARN distractor similarity: high |

Each on its own, or both together:

```sql
SELECT l.label AS analogy_level, d.label AS distractor_similarity, count(*)
FROM vw_question_classifications l
JOIN vw_question_classifications d USING (analogy_question_id)
WHERE l.scheme_name = 'ARN analogy level'
  AND d.scheme_name = 'ARN distractor similarity'
GROUP BY 1, 2;
```

| analogy_level | distractor_similarity | count |
|---|---|---|
| far | high | 254 |
| far | low | 294 |
| near | high | 253 |
| near | low | 294 |

### 6.3 The source's label and ours, side by side

*Illustration.* For the trial only, a person's judgment that the same ARN question is a near analogy was added, with a label under a scheme of our own. `vw_question_classifications` for that question:

| scheme_name | label | provenance_kind | agent |
|---|---|---|---|
| ARN analogy level | far | source | |
| ARN analogy level | near | authored | D. Long |
| ARN distractor similarity | high | source | |
| Illustration: our own scheme | example label | authored | D. Long |

The source's `far` is untouched. In `vw_analogy_questions` the first and third rows appear under `source_classifications` and the other two under `classifications`.

### 6.4 The other word-pair datasets

`vw_analogy_questions`:

| dataset_name | base_expression | designated_target | source_classifications |
|---|---|---|---|
| SAT | beauty : aesthete | pleasure : hedonist | SAT question note: 190 FROM REAL SATs |
| U2 | lie : prevaricate | waver : falter | U2 grade: grade12 |
| U4 | whale : ocean | tiger : jungle | U4 level: high-beginning |
| Google | Beirut : Lebanon | Belgrade : Serbia | Google relation category: capital-world |
| BATS | hitler : dictator | strauss : composer | BATS relation file: ./cache/BATS_3.0/3_Encyclopedic_semantics/E05 [name - occupation].txt |

### 6.5 E-KAR: a question with its annotations

Record `8e69db-en` in `vw_analogy_questions`:

| Column | Value |
|---|---|
| `base_expression` | alarm clock : clockwork : time |
| `choices` | A. microorganisms : bacteria : decomposition<br>B. tool : pliers : repair<br>C. air conditioner : compressor : cooling<br>D. potatoes : carbohydrates : nutrition |
| `designated_answer` | C |
| `source_base_relations` | clockwork : alarm clock — R2.3 part_of<br>alarm clock : time — R3.3 has_function |
| `choice_source_relations` | A. bacteria : microorganisms — R2.2 is_a<br>B. pliers : tool — R2.2 is_a<br>C. compressor : air conditioner — R2.3 part_of<br>C. compressor : cooling — R3.3 has_function |

The same in `vw_expression_relations`, one row for each annotation:

| question_role | choice_label | is_designated_correct | expression | relation_no | annotated_terms | term_positions | source_label | relation_name | relation_group |
|---|---|---|---|---|---|---|---|---|---|
| base | | | alarm clock : clockwork : time | 1 | clockwork : alarm clock | 2, 1 | R2.3 | part_of | R2: Extension |
| base | | | alarm clock : clockwork : time | 2 | alarm clock : time | 1, 3 | R3.3 | has_function | R3: Intension |
| choice | A | false | microorganisms : bacteria : decomposition | 1 | bacteria : microorganisms | 2, 1 | R2.2 | is_a | R2: Extension |
| choice | B | false | tool : pliers : repair | 1 | pliers : tool | 2, 1 | R2.2 | is_a | R2: Extension |
| choice | C | true | air conditioner : compressor : cooling | 1 | compressor : air conditioner | 2, 1 | R2.3 | part_of | R2: Extension |
| choice | C | true | air conditioner : compressor : cooling | 2 | compressor : cooling | 2, 3 | R3.3 | has_function | R3: Intension |

Two relations in one expression are two rows. Choice D has no annotation in the source and has no row. The base's second annotation and choice C's second annotation carry the same code but name different positions (1, 3 against 2, 3); that is recorded as it is.

### 6.6 E-KAR: irregular annotations, kept as supplied

| original_record_id | Place | expression | annotated_terms | term_positions | source_label |
|---|---|---|---|---|---|
| 1d704b-en | base | flower blush : bees : collecting honey | bees : flower blush : collecting honey | 2, 1, 3 | R3.10 |
| acca4c-en | base | bow : gun : war | bow | 1 | R3.8 |
| a2ca10-en | choice D | watermelon : glass | watermelon : swan | 1, ? | R2.8 |
| 982f17-en | choice C | milk : yogurt | milk : yogurt | 1, 2 | R3.7 |
| e28448-en | choice A | milk : yogurt | yogurt : milk | 2, 1 | R3.7 |

Three terms under one code, one term under a code, a term the expression does not have, and one expression annotated in both orders by two records. None is corrected.

### 6.7 E-KAR: analysis across annotations

```sql
SELECT relation_group,
       count(*)                                              AS annotations,
       count(*) FILTER (WHERE question_role = 'base')        AS of_bases,
       count(*) FILTER (WHERE is_designated_correct)         AS of_designated_choices,
       count(*) FILTER (WHERE is_designated_correct = false) AS of_other_choices
FROM vw_expression_relations
GROUP BY relation_group;
```

| relation_group | annotations | of_bases | of_designated_choices | of_other_choices |
|---|---|---|---|---|
| R1: Semantic | 60 | 15 | 16 | 29 |
| R2: Extension | 602 | 137 | 134 | 331 |
| R3: Intension | 626 | 189 | 185 | 252 |
| R4: Grammar | 104 | 22 | 22 | 60 |
| R5: Association | 100 | 33 | 33 | 34 |

### 6.8 AnaloBench: the identifier with its file

```sql
SELECT analogy_question_id, original_record_id, stored_path, record_no, designated_answer
FROM vw_analogy_questions
WHERE dataset_name = 'AnaloBench' AND original_record_id = '0';
```

| analogy_question_id | original_record_id | stored_path | record_no | designated_answer |
|---|---|---|---|---|
| 5829 | 0 | analobench/AnaloBench-T1-Subset-S1.csv | 1 | A |
| 6169 | 0 | analobench/AnaloBench-T1-Full-S1.csv | 1 | B |

Today the view returns the same two rows with nothing to tell them apart.

### 6.9 SCAN: the shuffled list beside its mapping

Repackaged record `30` in `vw_system_analogies`:

| Column | Value |
|---|---|
| `base_system` → `target_system` | artificial selection → natural selection |
| `correspondences` | 1. artificial selection → natural selection<br>2. breeds → species<br>3. selection → competition<br>4. conformance → adaptation<br>5. artificial → natural<br>6. popularity → fitness<br>7. breeding → mating<br>8. domesticated → wild |
| `source_shuffled_targets` | wild<br>competition<br>fitness<br>adaptation<br>natural selection<br>species<br>mating<br>natural |

The column is filled for the 45 repackaged mappings and empty for the authors' 65, whose file has no such field.

### 6.10 What the trial confirmed

| Check | Result |
|---|---|
| Rows written | 8 schemes, 7,638 classifications, 27 labels, 1,492 annotations, 3,114 annotation terms. Each agrees with the count made independently from the imported records. |
| Existing columns of the four revised views | Identical before and after, row for row: 9,723 questions, 163,351 choices, 110 mappings, 1,794 linked questions. |
| `vw_expression_relations` | 1,492 rows for 1,492 annotations. None is multiplied, and each finds its place in its question. |
| Every source label comes from the question's own record | Yes: no exception. |
| Refused by the database | A second label from one origin under one scheme; an empty label; a scheme naming a dataset without a field; a second scheme for one field of one dataset; the same label twice in one vocabulary; a second annotation at one position; deleting a label that is in use. |
| Accepted | The same label text in another vocabulary, as a separate row. |
| Naming conventions | The project's own checks (`tests/test_naming_conventions.py`) report no departure in the copy: 22 tables, 20 views. |

## 7. Recommended to remain in the import layer only

| Information | Justification |
|---|---|
| Whether an unannotated E-KAR entry is written `[]`, `[[]]` or `[[], []]`, and an empty annotation after a real one | All say that no relation is supplied. The form used says nothing about the expression. |
| The original packaging of normalized values: `answer` counted from 0, AnaloBench's `Options` as one text, expressions written with colons | Exactly derivable from what is held. |
| The order of fields in a record, and spacing between them | Packaging. The retained file is the reference. |

Nothing with any bearing on the content of an analogy, a question, or a classification is left there.

## 8. Implications for AnalogyKB

From what was found when the AnalogyKB files were read for the proposal approved on 2026-11-30 (they are not imported): four files, 943 records; each record is one relation, or two relations judged analogous, with a list of items; labels such as ConceptNet's `Antonym` and Wikidata's `opposite of`; each item carries a number.

- **Its relation labels can use the same two structures.** A pair listed under a relation is an expression, a label and an origin: one row of `tbl_expression_relation`, naming a row of `tbl_relation_label`. This answers the question that proposal left open, of where AnalogyKB's relation labels should be kept, and it replaces the optional column on `tbl_expression_provenance` that was then suggested.
- **Its labels would be a vocabulary of their own**, or two, one for each knowledge base it draws on. That is to be decided with the records in hand. Either way they are separate rows from E-KAR's. E-KAR's `antonym_of` and ConceptNet's `Antonym` would not be merged, linked or placed under a common heading. Comparing vocabularies would be later research of ours, with its own origin, and is not built.
- **Annotation terms would not be needed.** Where a source says that a pair as a whole stands in a relation, the annotation has no term rows, and the table already means that: the expression's terms in their own order. That avoids more than two million rows that would repeat `tbl_expression_term`.
- **Scale.** About 1.2 million annotations and under a thousand labels. Ordinary for these tables.
- **Not covered, and not to be built now:**
  - *Two relations judged analogous.* That is a statement about two labels, with an origin. It would be a small table of its own, pairing two rows of `tbl_relation_label`. It is not an equivalence and not a hierarchy, and it should be designed when AnalogyKB is analyzed.
  - *The number each item carries.* It is a source-supplied value attached to a pair under a relation. Under the principle of section 2 it should be made accessible. Where it goes is a question for AnalogyKB's own audit.
  - *Three-term items.* As decided on 2026-11-30, a three-term item is stored as the three-term expression supplied. An annotation of it would name the whole expression.
- **The same audit should be made for AnalogyKB before it is normalized**: every field, with its disposition. `vw_import_fields` would list its fields as soon as it is imported.

## 9. Decisions for you

1. **E-KAR's relation names and definitions.** The retained files give codes only. The names, groups and definitions are in the E-KAR paper, which we do not hold. I recommend recording them in `tbl_relation_label`, attributed to the paper, so that `R3.7` reads as `made_of` in every view. I also recommend retaining a copy of the paper, or of its Table 5, with the source files. The alternative is to store the codes alone.
2. **SAT's `prefix`.** I recommend keeping it as a provisional scheme, `SAT question note`, in its original wording. The alternative is to leave it in the import layer until `ML`, `KS` and `PDT` are identified. If you know what they stand for, the scheme's description should say so.
3. **BATS's path.** I recommend storing the path exactly as supplied and adding nothing now. When a category or relation column is wanted, the right form is two classifications of ours, produced by a program from the path and marked as generated, beside the source's label. The alternative is to do that now.
4. **ARN's two properties: on the question or on the choices.** The source supplies them as fields of the record. In meaning, `analogy_level` is about the analogous choice and `distractor_similarity` about the other. I recommend keeping them on the question, as supplied. Attaching them to choices would be our reading, and nothing would be gained that the designated answer does not already give.
5. **`vw_import_fields`.** An optional view listing every field of every imported file. It adds nothing to the repository; it is a standing check that no field is overlooked, for AnalogyKB in particular. I recommend including it. It can be left out without affecting anything else.
6. **Scheme names.** The eight names in section 3.1 are mine. Change any of them freely; nothing depends on the wording.

## 10. What approval would involve

Not done, and not to be done before your review:

| Step | Content |
|---|---|
| Migration `0012` | The five tables and the views, as proposed or as amended. |
| Normalization | Readers return the classifications and annotations with each question; the normalizer writes them in the same transaction; `verify-normalization` compares them with the imported records. A further run adds the new rows to the questions already there and changes nothing else. |
| Tests | For the new tables and views; the column lists of the four revised views; the reconciled totals of section 6.10. |
| Documents | `analogy_data_dictionary.md`, `normalizing.md` and `architecture.md` brought up to date; `database_schema.sql` regenerated; this proposal and its SQL moved to `history/`. |
