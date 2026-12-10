# analogy_gold: Source Field Audit

An inventory of every field of the 19 imported benchmark files, and of what has become of each in the analogy repository.

Prepared 2026-12-03, before the source information was normalized. Revised the same day, after the changes it led to were approved and made (migration `0012`): the columns "Now", "Class", "In views" and "Outcome" state the position after those changes, and section 2 gives both.

This is an operational document. An audit of this kind is made for every dataset that is acquired, before its normalization is designed (`architecture.md`, section 1.1; `importing.md`; `normalizing.md`). Section 9 says how, and where the audit of a further dataset goes.

## 1. Scope and method

- **Covered.** All 19 files in `tbl_import_file` and all 10,219 records in `tbl_import_record`: six record layouts, 34 top-level fields, and the fields nested inside them.
- **How.** Every field was listed and counted from the imported records by read-only queries on the working database. Its handling was read from the layout readers (`src/analogy_gold/normalizing/layouts.py`) and checked against the analogy tables and views.
- **Meaning.** A field's meaning is given only where a document establishes it, and the document is named. "Retained" means the document is kept under `data/raw/`. Where the meaning comes from a paper that is not retained, or from the wording of the values, that is said.
- **Not changed.** No database, table or imported record was changed in preparing this audit.

## 2. Result in brief

| Class | Meaning | Top-level fields when audited | Now |
|---|---|---|---|
| Directly normalized | The value is held in an analogy table. | 25 | 29 |
| Accessible through views | Not copied into an analogy table, but shown by the research-facing views. | 4: the record identifiers `id` (E-KAR, ARN, repackaged SCAN) and `Index` | 5: those, and `target_random` |
| Reliably derivable | Can be computed exactly from what is normalized. | The original form of several normalized fields (section 5) | The same |
| Import layer only | Reachable only through `tbl_import_record.content`. | 5 fields, in 10 places: `prefix` (six datasets), `relation`, `analogy_level`, `distractor_similarity`, `target_random` | None |
| Not yet sufficiently understood | The meaning is not established. A field has this class in addition to one of the others. | SAT's `prefix`; `target_random`; SCAN's `alternatives`; the order of terms in E-KAR's `relation`; AnaloBench's `Index` | The same. Each is kept exactly as supplied. |

Findings of the audit, as made:

1. **The list of omissions in `normalizing.md` is complete for whole fields.** No top-level field other than those named there is confined to the import layer. One of those named, AnaloBench's `Index`, is in fact already held as the record's original identifier.
2. **One further omission was found, in the views rather than the tables.** The question views show a question's dataset, split and original identifier, but not its file or its position in the file. For AnaloBench that makes the identifier ambiguous: the two files both number their records from 0, so 340 identifiers each name two different questions, and the views do not say which file a question is from. The six word-pair datasets have no original identifier at all, so their questions can be told apart in the views only by content (section 4.7).
3. **The `reference` field of the repackaged SCAN file is normalized.** It was not mentioned in `normalizing.md`, but the reader takes the two system names from it.
4. **Three classifications of SCAN exist and they are three different things** (section 6.5): a label on each question, a label on each repackaged mapping, and a label on each of the authors' mappings. The first two agree with each other. They do not always agree with the third: one repackaged mapping, labelled `science`, holds one of the authors' scientific mappings together with one of their metaphorical mappings, and 75 questions labelled `science` rest partly or wholly on the metaphorical one. The last two were normalized and kept apart. The first was import-only.
5. **E-KAR's relation annotations are more irregular than its README suggests** (section 6.2). They are not always pairs, they do not always follow the order of the expression, 30% of expressions have none, and four name a term the expression does not have.

## 3. How to read the tables

Each table in section 4 has one row for each field.

| Column | Content |
|---|---|
| Field | The name as the source writes it. A nested field is written with its parent: `choices.label`. |
| Meaning | What the field holds, and where that is established. |
| Values | Representative values, with counts where they help. |
| Now | Where the information is in the analogy repository. |
| Class | One of the classes of section 2. |
| In views | Whether an ordinary research-facing view shows it, and which. |
| Outcome | "None": no change was needed. "Done": what the audit recommended, as approved and made by migration `0012`. For a later dataset still under review, the recommendation. |

"Research-facing views" are the seventeen `vw_` views of the analogy repository. `vw_import_records` and `vw_import_fields` are not counted: reading a value there requires knowing the field's name and writing a query on `content`.

## 4. Inventory

### 4.1 Word-pair questions: layout `relbert_question`

Files 1 to 12: SAT, U2, U4, Google, BATS and SCAN, each with a `test` and a `valid` file, from `relbert/analogy_questions`. 5,448 records. The README (retained) describes `stem`, `choice` and `answer`. It does not mention `prefix`, and it does not mention SAT at all.

| Field | Meaning | Values | Now | Class | In views | Outcome |
|---|---|---|---|---|---|---|
| `stem` | The query word pair (README). Always two terms. | `["beauty", "aesthete"]` | `tbl_expression`, `tbl_expression_term`; `tbl_analogy_question.base_expression_id` | Directly normalized | Yes: `base_expression` | None |
| `choice` | The candidate word pairs (README). 3 to 153 pairs of two terms. | `[["pleasure", "hedonist"], …]` | One `tbl_question_choice` for each pair, in order (`choice_no`), with its pairing in `tbl_base_target` | Directly normalized | Yes: `vw_analogy_question_choices`, `vw_analogy_questions.choices` | None |
| `answer` | Position of the correct pair, counting from 0 (README). | `0` to `17` | `is_designated_correct` on the choice at that position. The number itself is `choice_no - 1` of that choice. | Directly normalized; original number derivable | Yes: `is_designated_correct`, `designated_answer` | None |
| `prefix` | Differs by dataset. See the next table. | | `tbl_question_classification.label`, exactly as written, under one scheme for each dataset (`tbl_classification_scheme`) and the origin of the question's record | Directly normalized | Yes: `source_classifications` in `vw_analogy_questions`; `vw_question_classifications` | Done. Six schemes: `SAT question note`, `U2 grade`, `U4 level`, `Google relation category`, `BATS relation file`, `SCAN question analogy type`. |

`prefix`, by dataset. The README's table has a column "Num of relation group". Its number matches the number of different `prefix` values for U2, U4 and SCAN and not for Google or BATS, so `prefix` is at least sometimes what the README calls the relation group. Nothing else about it is documented in the retained material.

| Dataset | Records | Different values | What the values are | Representative values | Significance |
|---|---|---|---|---|---|
| SAT | 374 | 185 | A note on where each question was taken from, some with an editorial remark. Three forms: `190 FROM REAL SATs` (190 records), `ML: …` followed by a web address or book and a number (116), `KS type: N` with N from 1 to 68, each once (68). **Not understood:** the abbreviations `ML`, `KS` and `PDT` are not explained in any retained document. | `190 FROM REAL SATs`; `ML: http://www.kagi.com/edicom/edu/sat_51.htm (2)`; `KS type: 52`; `ML: Kaplan, practice set 1 (3)  (PDT: _cease-fire_ --> _armistice_)` | Origin of each question: real tests against other material. Nine notes record that a word was corrected or changed, which bears on whether the question is as originally set. |
| U2 | 252 | 9 | `grade4` to `grade12`. Read as a school grade from the wording; the README says only that there are 9 groups. | `grade12` (24 records) | A graded difficulty scale. |
| U4 | 480 | 5 | `low-intermediate`, `low-advanced`, `high-beginning`, `high-intermediate`, `high-advanced`. Read as a level of difficulty from the wording. | `high-beginning` (100) | A graded difficulty scale. |
| Google | 550 | 14 | A category of relation. Five are semantic (`capital-common-countries`, `capital-world`, `city-in-state`, `currency`, `family`) and nine begin `gram1-` to `gram9-`. | `capital-world` (93); `gram3-comparative` (37) | The kind of relation the question tests. The README counts 2 groups, presumably semantic and grammatical; the file gives 14. |
| BATS | 1,998 | 40 | The path of the BATS file the question was built from. It names one of 4 categories and one of 40 relations. | `./cache/BATS_3.0/3_Encyclopedic_semantics/E05 [name - occupation].txt` (50) | The kind of relation, at two levels. The category and the relation are both inside the one text. The README counts 3 groups; the paths give 4 categories. |
| SCAN | 1,794 | 2 | `science` (389) or `metaphor` (1,405): the kind of analogy, as this source labels each question. | `science` | The scientific and metaphorical analogies are expected to behave differently. This is the classification the assignment names. |

### 4.2 E-KAR: layout `ekar_question`

Files 13 and 14: `test.json` (262 records) and `validation.json` (118), from `jiangjiechen/ekar_english`. The README (retained) describes every field in one line each.

| Field | Meaning | Values | Now | Class | In views | Outcome |
|---|---|---|---|---|---|---|
| `id` | Identifier of the question (README). Unique. | `8e69db-en` | `tbl_import_record.original_record_id` | Accessible through views | Yes: `original_record_id` | None |
| `question` | The query: two or three terms separated by colons (README). 229 have two terms, 151 three. | `alarm clock:clockwork:time` | Divided at each colon into `tbl_expression_term`; the expression is the question's base. The original text is the terms joined by `:`. | Directly normalized; original text derivable | Yes: `base_expression` | None |
| `choices.label` | The letters of the four choices (README). Always `A`, `B`, `C`, `D`. | `["A", "B", "C", "D"]` | `tbl_question_choice.choice_label` | Directly normalized | Yes: `choice_label` | None |
| `choices.text` | The four candidate answers, written like `question` (README). | `air conditioner:compressor:cooling` | As `question`: terms, expression, pairing, one choice each | Directly normalized; original text derivable | Yes: `target_expression`, `choices` | None |
| `answerKey` | The letter of the correct choice (README). | `C` | `is_designated_correct` on the choice with that label | Directly normalized | Yes: `designated_answer` | None |
| `explanation[0]` | Free-text explanation of the query (README). Never empty. | `the "clockwork" is part of the "alarm clock", and the "alarm clock" can "time".` | `tbl_analogy_question.source_explanation` | Directly normalized | Yes: `source_explanation` | None |
| `explanation[1]` to `[4]` | Free-text explanation of each choice, in order (README). Never empty. | | `tbl_question_choice.source_explanation` | Directly normalized | Yes: `source_explanation`, `choice_source_explanations` | None |
| `relation` | "Annotated relations for terms in the query (1st) and candidate answers (2nd-5th)" (README). | See section 6.2 | `tbl_expression_relation`, `tbl_expression_relation_term`, `tbl_relation_label` | Directly normalized | Yes: `source_base_relations` and `choice_source_relations` in `vw_analogy_questions`; `source_target_relations` in `vw_analogy_question_choices`; `vw_expression_relations` | Done |
| `relation[i]` | The annotations of one expression: a list of none, one or two. The first entry is for the question, the others for the choices in order. | `[["clockwork", "alarm clock", "R2.3"], ["alarm clock", "time", "R3.3"]]` | The place of each annotation: `analogy_question_id` for the question's base, `question_choice_id` for that choice | Directly normalized | Yes: `question_role`, `choice_no`, `choice_label` | Done. An annotation belongs to the question or to the one choice it was given for. |
| `relation[i][j]` | One annotation: one to three terms, then a code. 110 are empty lists. | `["clockwork", "alarm clock", "R2.3"]` | One `tbl_expression_relation` for each annotation that says something, at its position (`relation_no`); its terms in `tbl_expression_relation_term`, in the order given | Directly normalized | Yes: `annotated_terms`, `relation_no` | Done. The 110 empty annotations supply nothing and are not rows (section 8). |
| `relation[i][j]`, last text | A code for a kind of relation. 27 different codes, all of the form `R3.7`. The README gives no key to them. The key is in the E-KAR paper, Appendix B, Table 5 (retained since 2026-12-03). | `R3.10` (396 annotations) | `tbl_relation_label.source_label`, with the paper's name, group and definition, the paper named in `documented_in`, and what is our reading in `interpretation_note` | Directly normalized | Yes: `source_label`, `relation_name`, `relation_group`; `vw_relation_labels` | Done. All 28 relations of Table 5 are held, the one that no record uses included. |
| `relation[i][j]`, order of terms | **Not understood.** Whether the order of the terms in an annotation says which way the relation runs is not stated, and the files are not consistent (section 6.2). | | `tbl_expression_relation_term.term_no` | Directly normalized; not yet sufficiently understood | Yes: `annotated_terms`; `term_positions` shows where the terms stand in the expression | Done. The order is kept as given. No conclusion is drawn from it. |

### 4.3 AnaloBench: layout `analobench_question`

Files 15 and 16: `AnaloBench-T1-Subset-S1.csv` (340 records) and `AnaloBench-T1-Full-S1.csv` (2,460), from `jhu-clsp/AnaloBench`. The README (retained) defines `Sentence`, `Options` and `label`. It does not mention `Index`.

| Field | Meaning | Values | Now | Class | In views | Outcome |
|---|---|---|---|---|---|---|
| `Index` | Not documented. In both files it is the record's position counting from 0: `0` to `339` and `0` to `2459`. The same number in the two files names two different questions. | `0` | `tbl_import_record.original_record_id` | Accessible through views; purpose not understood | Yes: `original_record_id`, which with `stored_path` identifies a question (finding 2) | Done. No new storage. `stored_path` and `record_no` were added to the question views. |
| `Sentence` | "A single story gist"; in these one-sentence files it is the story itself (README). 340 different sentences in each file. | `All that glitters is not gold.` | The question's base | Directly normalized | Yes: `base_expression` | None |
| `Options` | Four candidate stories, one to a line, each beginning with a letter, a full stop and a space (README, and the files). | `A. Don't trust everything…\nB. They think…` | Divided into four choices: `choice_label` and the sentence. The original text is the four joined again. | Directly normalized; original text derivable | Yes: `choices`, `choice_label`, `target_expression` | None |
| `Label` | The letter of the analogous story (README, as `label`). | `A` | `is_designated_correct` | Directly normalized | Yes: `designated_answer` | None |

The file name is information too. "Subset" and "Full" are two sets of questions on the same 340 sentences, and no question of one occurs in the other. See section 4.7.

### 4.4 ARN: layout `arn_question`

File 17: `arn.csv` (1,095 records), from Zenodo record 11044026. No documentation is retained with the file. Meanings are from the ARN paper (Sourati et al., arXiv:2310.00996), which is not retained.

| Field | Meaning | Values | Now | Class | In views | Outcome |
|---|---|---|---|---|---|---|
| `id` | Identifier. `1` to `1096`; `753` is absent. | `1` | `tbl_import_record.original_record_id` | Accessible through views | Yes: `original_record_id` | None |
| `query_narrative` | The query narrative. 399 different narratives; each occurs in 1 to 4 questions. | `Johnny was having a very hard time at work…` | The question's base | Directly normalized | Yes: `base_expression` | None |
| `first_choice`, `second_choice` | The two candidate narratives: one analogous, one a distractor (paper). | | Two choices, `choice_no` 1 and 2, without labels | Directly normalized | Yes: `target_expression`, `choices` | None |
| `correct_answer` | `1` or `2`: which choice is the analogous one. | `1` (553), `2` (542) | `is_designated_correct` | Directly normalized | Yes: `designated_answer` | None |
| `proverb` | The proverb the query narrative illustrates (paper: narratives that share a proverb are the far analogies). 175 proverbs; each query has one. | `April showers bring forth May flowers` | `tbl_analogy_question.source_explanation` | Directly normalized | Yes: `source_explanation` | None. See section 7, point 3. |
| `analogy_level` | `far` or `near` (paper: a far analogy shares a system of relations with the query without surface similarity; a near one shares both). It describes the analogous choice. | `far` (548), `near` (547) | `tbl_question_classification`, scheme `ARN analogy level` | Directly normalized | Yes: `source_classifications`; `vw_question_classifications` | Done |
| `distractor_similarity` | `high` or `low`: how much surface similarity the distractor has to the query. The paper speaks of near and far distractors; reading `high` as near is ours. It describes the other choice. | `high` (507), `low` (588) | `tbl_question_classification`, scheme `ARN distractor similarity` | Directly normalized | Yes: `source_classifications`; `vw_question_classifications` | Done. The two properties are two labels of the question, each under its own scheme. |

The two fields vary independently: far/high 254, far/low 294, near/high 253, near/low 294. A query narrative occurs under one of these four combinations (15 narratives), two (369) or all four (15).

### 4.5 SCAN, repackaged: layout `scan_mapping`

File 18: `data.jsonl` (45 records), from `relbert/scientific_and_creative_analogy`. Its README is not retained. Meanings are read from the records.

| Field | Meaning | Values | Now | Class | In views | Outcome |
|---|---|---|---|---|---|---|
| `id` | A running number, `0` to `44`. | `30` | `tbl_import_record.original_record_id` | Accessible through views | Yes: `original_record_id` in `vw_system_analogies` | None |
| `reference` | The two systems: always the first term of `source` and the first of `target`. | `["artificial selection", "natural selection"]` | `tbl_system_analogy.base_expression_id` and `target_expression_id` | Directly normalized | Yes: `base_system`, `target_system` | None |
| `source`, `target` | Two lists of the same length. The term at a position of one is set beside the term at the same position of the other. | `["artificial selection", "breeds", …]`, `["natural selection", "species", …]` | One `tbl_system_correspondence` for each position, in order | Directly normalized | Yes: `vw_system_correspondences`, `vw_system_phenomena` | None |
| `type` | `science` (11) or `metaphor` (34). | `science` | `tbl_system_analogy.source_analogy_type` | Directly normalized | Yes: `source_analogy_type` | None |
| `target_random` | The terms of `target` in another order. In all 45 records it holds exactly the same terms as `target`, never in the same order. **Not understood:** what it was made for is not documented. It is not the order of the choices in the SCAN questions, which follow `target`. | `["wild", "competition", "fitness", …]` | Not copied. `vw_system_analogies` reads it from the imported record. | Accessible through views; not yet sufficiently understood | Yes: `source_shuffled_targets` in `vw_system_analogies` | Done. No new storage. |

### 4.6 SCAN, authors' file: layout `scan_term_pair`

File 19: `SCAN_dataset.csv` (451 records), from `taczin/SCAN_analogies`. The README (retained) describes the project, not the fields. The records have no identifier.

| Field | Meaning | Values | Now | Class | In views | Outcome |
|---|---|---|---|---|---|---|
| `source`, `target` | The two systems. 65 different pairings of 50 source systems and 45 target systems. | `solar system`, `atom` | `tbl_system_analogy`: the rows naming the same two systems are one mapping | Directly normalized | Yes: `base_system`, `target_system` | None |
| `src_word`, `targ_word` | One term of each system, set beside each other. | `sun`, `nucleus` | One `tbl_system_correspondence` for each row | Directly normalized | Yes: `base_phenomenon`, `target_phenomenon` | None |
| `alternatives` | Empty in 385 rows. Otherwise one or more terms separated by commas. **Not understood:** the README does not say what they are alternatives to. The values read as alternatives to the source word (`blossom` → `idea`, alternatives `flower`). | `fall, abyss` | `tbl_system_correspondence.source_alternatives`, as the one text supplied | Directly normalized; meaning not established | Yes: `source_alternatives` | None. Not divided into separate terms until its meaning is settled. |
| `analogy_type` | `science` (78 rows, 11 mappings) or `metaphor` (373 rows, 54 mappings). The same in every row of a mapping. | `science` | `tbl_system_analogy.source_analogy_type` | Directly normalized | Yes: `source_analogy_type` | None |

### 4.7 Information that is not a field

The sources also supply information through where a record is, not through what is in it.

| Information | Supplied by | Now | In views | Outcome |
|---|---|---|---|---|
| Split | The file a record is in: `test`, `valid`, `validation`. Twelve relbert files and two E-KAR files have one. | `tbl_import_file.split_label` | Yes: `split_label` in the question views | None |
| Which of several files of a dataset | The file name. For AnaloBench, `Subset` or `Full`: two different sets of questions. | `tbl_import_file.stored_path` | Yes: `stored_path` in the question views, as in `vw_provenance`, `vw_system_analogies` and `vw_system_correspondences` | Done. `stored_path` was added to `vw_analogy_questions` and `vw_analogy_question_choices`. |
| Position of the record in its file | The order of the file. The only identifier the 5,448 word-pair questions have. | `tbl_import_record.record_no` | Yes: `record_no` in the same views | Done. `record_no` was added to the same two views. |
| Order of the choices | The order within the record | `tbl_question_choice.choice_no` | Yes | None |
| Order of the correspondences | The order within the record or file | `tbl_system_correspondence.correspondence_no` | Yes | None |
| Dataset, source, revision, citation, license, notes | The import configuration | `tbl_import_dataset`, `tbl_import_source`, `tbl_import_file` | Dataset and source names in every view; the rest in `vw_import_files` | None |

## 5. What is reliably derivable

Nothing in this section needs storing. Each can be computed exactly from the analogy tables.

| Original form | Derived from |
|---|---|
| relbert `answer` (a position from 0) | `choice_no - 1` of the designated choice |
| E-KAR `question` and `choices.text` (terms joined by colons) | The terms in `tbl_expression_term`, joined by `:` |
| AnaloBench `Options` (one text of four lines) | `choice_label`, a full stop, a space and the target text, joined by line breaks |
| ARN `correct_answer` | `choice_no` of the designated choice |
| SCAN `reference` | The first correspondence of the mapping, which is the two systems themselves |
| Whether a SCAN question is `science` or `metaphor`, for the 1,794 questions | The `source_analogy_type` of the repackaged mapping each question is linked to. The two agree for every question. But the link is ours, made by matching terms, so this is a derivation through an inference of ours, not the source's own label. The source's label is therefore recorded in its own right (scheme `SCAN question analogy type`). Neither says what the authors' classification of the underlying correspondences is (section 6.5). |

## 6. The known omissions, examined

### 6.1 `prefix`

Section 4.1 gives the values. Three points bear on how it should be kept:

- **It is six different things under one field name.** A school grade, a level, a category of relation, a file path, a kind of analogy, and a note of origin. They must not be gathered under one heading as if they were one classification.
- **SAT's is not a classification.** It is a note with 185 different values. It should be kept in its original wording until someone has worked out what it says. Grouping it (real test, preparation book) would be an interpretation of ours. AEH makes such a grouping; it is not the source's.
- **BATS's holds two things in one text.** The category and the relation can be read out of the path, but doing so is ours.

### 6.2 E-KAR's `relation`

**Structure.** Every one of the 380 records has five entries: one for the question and one for each of the four choices, in order. That is 1,900 expressions. Each entry is a list of annotations. Each annotation is a list of texts: terms, then a code.

| What an entry holds | Entries |
|---|---|
| One annotation | 1,170 |
| Two annotations | 161 |
| Nothing: `[]` | 476 |
| Only empty annotations: `[[]]` (81) or `[[], []]` (12) | 93 |

So 1,331 of 1,900 expressions (70%) are annotated: 340 of the 380 questions (89%) and 991 of the 1,520 choices (65%). 23 records have no annotation at all. The paper says that every query and 76% of the candidates were annotated; the files retained hold less. Five annotated entries also hold an empty annotation after the real one.

There are 1,492 annotations that say something, and 110 empty ones.

| Terms in the annotation | Annotations | Example |
|---|---|---|
| Two | 1,344 | `["clockwork", "alarm clock", "R2.3"]` |
| Three | 139 | `["bees", "flower blush", "collecting honey", "R3.10"]` |
| One | 9 | `["bow", "R3.8"]`, for the expression `bow:gun:war` |

**Vocabulary.** 27 codes occur, always as the last text of the annotation, all of the form `R`, a number, a full stop, a number. The retained README shows the codes in an example and gives no key. The E-KAR paper (Chen et al., 2022, Appendix B, Table 5; retained as `data/raw/ekar_english/documentation/2022.findings-acl.311.pdf`) defines five groups, R1 to R5, and numbers the relations within each: 28 relations in all. Reading `R3.7` as the seventh relation of group R3 (`made_of`) is ours, but it fits the README's own example (`plant`, `coal`, `R3.7`) and all 27 codes fall inside the table. The 28th, `sufficient_to`, does not occur, and the paper gives its coverage as zero. It is held in `tbl_relation_label` all the same, under the code `R5.3`, which no record writes and which was formed by us on the pattern of the others; its row says so.

| Group, as the paper names it | Codes that occur | Annotations |
|---|---|---|
| R1: Semantic | R1.1 synonym_of, R1.2 antonym_of | 60 |
| R2: Extension | R2.1 identical_to, R2.2 is_a, R2.3 part_of, R2.4 juxtaposition_to, R2.5 contradictory_to, R2.6 contrary_to, R2.7 intersection_to, R2.8 utterly_different | 602 |
| R3: Intension | R3.1 attribute_of, R3.2 probabilistic_attribute, R3.3 has_function, R3.4 metaphor, R3.5 takes_place_in, R3.6 located_in, R3.7 made_of, R3.8 tool_of, R3.9 target_of, R3.10 corresponds_to | 626 |
| R4: Grammar | R4.1 subject-predicate, R4.2 verb-object, R4.3 head-modifier, R4.4 subject-object | 104 |
| R5: Association | R5.1 result_of, R5.2 follow, R5.4 necessary_to | 100 |

The commonest is `R3.10 corresponds_to` (396), which the paper defines as "terms generally correspond to each other".

**Several relations in one expression.** 161 expressions have two annotations. In 138 of them the expression has three terms and the two annotations between them cover all three: `alarm clock:clockwork:time` is annotated `clockwork, alarm clock, R2.3` and `alarm clock, time, R3.3`. Three annotate the same two terms twice with different codes.

**Expressions of three terms.** They are annotated in three ways: by one annotation naming all three terms under one code (139 annotations), by annotations of two of the three terms (545), or by an annotation naming one term (7). What one code means for three terms is not stated.

**Order of terms.** An annotation often gives the terms in another order than the expression has them. Of the 1,344 annotations of two terms, 924 name the expression's first and second terms in that order and 170 name them the other way round. Another 245 name a different two of an expression's three terms, 42 of them against the expression's order. Five are irregular (below). This looks like a way of stating the direction of the relation, but the files do not bear that out. `milk:yogurt` is annotated `milk, yogurt, R3.7` in record `982f17-en` and `yogurt, milk, R3.7` in record `e28448-en`. The paper's own example for `made_of` puts the product first (`door : wood`); the README's puts the material first (`plant`, `coal`).

**Irregular annotations.**

| Irregularity | Count | Records |
|---|---|---|
| Names a term the expression does not have | 4 | `a2ca10-en` D (`watermelon, swan` for `watermelon:glass`); `8e5317-en` D (`law, restriction` for `policy:environment protection`); `75aad0-en` A (`organism, genetic` for `organism:heredity:code`); `36a3b2-en` A (`rural  areas`, with two spaces, for `rural areas`) |
| Names the same term twice | 2 | `b6d257-en` A (`dolphin, dolphin` for `dolphin:sea fish`); `07d665-en` D (`bucket, iron bucket, bucket`, where the expression itself is `bucket:iron bucket:bucket`) |
| Names a term the expression has twice | 2 | Both annotations of `07d665-en` D: `bucket` is the first and the third term of `bucket:iron bucket:bucket`, and the annotation does not say which is meant |
| Names one term only | 9 | For instance `acca4c-en`, question and choice A |
| Empty annotation | 110 | In 98 entries |

The first group looks like annotations left behind when the English wording was revised. That is a conjecture; the files do not say.

**The same expression annotated differently.** 16 expression texts occur in two records. Nine of them are annotated differently in the two. So an annotation belongs to the expression as one record presents it, not to the text in general. No E-KAR record offers the same expression as two of its choices, but other datasets do, so an annotation is stored against the question, or the one choice, it was given for.

**Annotations and the designated answer.** Of the 340 annotated questions:

| | Designated answer (340) | Other choices (1,020) |
|---|---|---|
| Same codes as the question | 323 | 147 |
| Some code in common | 5 | 69 |
| No code in common | 3 | 406 |
| Not annotated | 9 | 398 |

The designated answer nearly always carries the question's codes, but so do one in seven of the other choices. The codes alone do not settle the answer; the order of terms and the explanations do the rest.

**Annotations and explanations.** Every question and every choice has an explanation, whether or not it is annotated. The explanations are free text and name no codes. The two are separate accounts of the same expression, one in words and one as a code, and they need not say quite the same thing. For choice C of record `8e69db-en`, `air conditioner:compressor:cooling`, the explanation says that "the function of an air conditioner is cooling", while the annotation gives `compressor, cooling, R3.3`.

### 6.3 AnaloBench's `Index`

It is the record's position in its file, counting from 0, in both files, and it is already held as `original_record_id`. It carries nothing that `record_no` does not. It is not an identifier across the two files, and the README does not mention it. What is missing is not the number but the file it belongs to (finding 2).

### 6.4 ARN's `analogy_level` and `distractor_similarity`

Two independent properties of a question, about two different choices: the first about the analogous narrative, the second about the distractor. The source supplies each as a field of the record, not as a property of a choice. All four combinations occur in nearly equal numbers. AEH joins them into one category (`far/high`); the source does not.

### 6.5 SCAN's classifications and `target_random`

| Classification | Where | Whose | Values | Now |
|---|---|---|---|---|
| Of each question | `prefix` in `relbert/analogy_questions` | RelBERT's question files | science 389, metaphor 1,405 | Import layer only |
| Of each repackaged mapping | `type` in `relbert/scientific_and_creative_analogy` | RelBERT's repackaging | science 11, metaphor 34 | `tbl_system_analogy.source_analogy_type`, origin: that file's record |
| Of each of the authors' mappings | `analogy_type` in `taczin/SCAN_analogies` | SCAN's authors | science 11, metaphor 54 | `tbl_system_analogy.source_analogy_type`, origin: that file's record |

The three can be compared in three ways, and the comparisons do not come out alike.

| Comparison | Result |
|---|---|
| The label of each question with the label of the repackaged mapping the question is linked to | They agree for all 1,794 questions. The link is ours, made by matching terms (`normalizing.md`). |
| The label of each repackaged mapping with the authors' label of the mapping that has the same two system names | They agree for all 45. |
| The label of each repackaged mapping, and of its questions, with the authors' labels of all the mappings whose correspondences it holds | They do not always agree. |

The third comparison differs because the repackaging holds more than the 45 mappings its names suggest. The authors' file has 65 mappings on 45 target systems. Each repackaged mapping holds every correspondence of every one of the authors' mappings with its target system: the 45 with the same name, and 20 more under another name. 19 of those 20 are metaphorical mappings inside repackaged mappings labelled `metaphor`. One is not: the repackaged `computer → mind`, labelled `science`, holds the authors' scientific `computer → mind` (14 correspondences) and their metaphorical `machine → mind` (6).

A question takes its base from two correspondences of a repackaged mapping and its designated answer from the same two. Classifying each question by the authors' mappings those two correspondences come from:

| Label of the question | The authors' mappings its correspondences come from | Questions (test) | Questions (valid) |
|---|---|---|---|
| `metaphor` | metaphorical only | 1,265 | 140 |
| `science` | scientific only | 282 | 32 |
| `science` | one scientific and one metaphorical | 60 | 5 |
| `science` | metaphorical only (`machine → mind`) | 9 | 1 |

So the label `science` on a question, and on the repackaged mapping, is RelBERT's classification of a list of terms. It is not the SCAN authors' classification of the correspondences the question rests on, and for 75 of the 389 questions labelled `science` the two differ. This table is a reconstruction of ours, made by matching terms; no source states it. Nothing is stored for it, and no architecture for reconciling the classifications has been built. The three classifications are stored as three things: the question's label in `tbl_question_classification`, and each mapping's label in `tbl_system_analogy.source_analogy_type` under that mapping's own origin. `vw_system_analogy_questions` shows the first two side by side.

`target_random` is described in section 4.5.

## 7. Other observations

1. **What the READMEs say and what the files hold do not always match.** The relbert README counts 2 relation groups for Google and 3 for BATS; the files give 14 and 40 values. The AnaloBench README defines a field `Story` that these files do not have, and writes `label` for `Label`. The E-KAR paper reports fuller annotation than the files hold. None of this affects what is stored. It is a reason to describe fields from the files and to say where each meaning comes from.
2. **Field documentation is outside the database.** What a field means is in READMEs, of which two are not retained, and in papers, of which one, E-KAR's, is now retained. The scheme descriptions (`tbl_classification_scheme.description`) and the relation-label definitions (`tbl_relation_label`) bring the part that matters into the database, each with its attribution.
3. **ARN's proverb is stored as an explanation.** It is accessible, and the approved design is not reopened here. But it is more than an explanation: in ARN, narratives that share a proverb are analogous by construction, so the proverb is a grouping key for 399 query narratives. It can be used as one now, by selecting on `source_explanation` within ARN.
4. **Nothing was found in the import layer that should be removed from it or that is recorded wrongly.** The audit found omissions of access, not errors.

## 8. Information that remains in the import layer only

| Information | Why it need not be brought forward |
|---|---|
| The difference between an E-KAR entry of `[]`, `[[]]` and `[[], []]`, and an empty annotation after a real one | All four say the same thing: no relation is supplied. Which of them the file happens to use says nothing about the expression. The counts are in section 6.2. |
| The original packaging of normalized values: `answer` counted from 0, `Options` as one text, expressions joined by colons | Exactly derivable (section 5). Storing them again would duplicate what is held. |
| The order of the fields within a record, and spacing between them | Packaging. Not kept by the import tables either; the retained file is the reference. |

Everything else a source supplies is in the analogy repository or is shown by its views.

## 9. Auditing a further dataset

The audit is made after a dataset's files are imported and verified, and before its normalization is designed. Nothing is normalized until the audit has been reviewed.

1. **List the outermost fields.** `SELECT * FROM vw_import_fields WHERE dataset_name = '…'` gives each field of each file with the kinds of value it holds, how many records have it, how many leave it empty and how many different values it has.
2. **Read the nested structures.** `vw_import_fields` lists the outermost fields only. A field that holds a list or an object is one row there, and what lies inside it has to be examined by queries on `tbl_import_record.content`: its levels, the number of entries at each, the kinds of value, the empty and irregular entries. E-KAR's `relation` was three levels deep, and all of its irregularities were below the first.
3. **Establish what each field means, and from what.** The retained README, a paper, or the values themselves. Say which. Retain the document where its licence allows. Mark what is not understood, and keep it as supplied.
4. **Note the information that is not a field:** the file a record is in, its position, the order of entries.
5. **Decide what becomes of each field,** in the classes of section 2: normalized, shown by a view, derivable, or left in the import layer with a reason.
6. **Write the result down** as a section of this document, or as a document of its own beside it for a large source, in the form of section 4.

After normalization, the verification compares what was stored with the imported records, field by field (`normalizing.md`).
