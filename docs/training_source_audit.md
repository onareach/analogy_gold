# analogy_gold: Audit of Prospective Training Sources

Made on 2026-12-04. It covers the four sources acquired as prospective analogy-training material: AnalogyKB, StoryAnalogy, ProPara-Logy (ParallelPARC) and the training split of E-KAR.

The purpose is narrow: to say what each source holds, how far it can be trusted, how it overlaps the benchmarks AEH evaluates on, and what has and has not been done with it. It is not a design for normalizing these sources in full.

Longer notes on two of the sources are in `training_source_audit/`. The programs that produced every figure are in `scripts/one_time/training_source_audit_20261204/`, and their outputs are in `data/exports/training_source_audit/` (not in Git).

## 1. In brief

| Source | Retained | Imported | Normalized | Usable for training |
|---|---|---|---|---|
| AnalogyKB | 7 files | 4 files, 943 records | no | Yes, after filtering. Items are uneven in quality. |
| StoryAnalogy | 11 files | 1 file, 24,388 records | no | Three of its four domains. **The fourth was made from SAT, U2, U4 and SCAN questions and must be excluded.** |
| ProPara-Logy | 94 files | 2 files, 713 records | no | Yes, 713 pairs, less 4 that coincide with SCAN. Its distractors should not be used as given. |
| E-KAR, training split | 1 file | 1 file, 868 records | yes, 868 questions | Yes. 722 questions are used; `training_corpus.md` says which were left out and why. |

The three states are kept apart throughout this document:

1. **Retained and inventoried.** Done for all four sources.
2. **Minimum normalization for the immediate training corpus.** Not done. Section 6 says what it would be and recommends a way of building the corpus that does not need it first.
3. **Comprehensive normalization.** Deferred for all four sources. Section 7 lists what is deferred.

## 2. AnalogyKB

**What it is.** Lists of terms grouped by relation, drawn by its authors from ConceptNet and Wikidata. It does not contain analogies. Its authors' claim is that two items of one relation, or of two relations they have paired, form an analogy.

| | |
|---|---|
| Obtained from | GitHub `siyuyuan/analogykb`, commit `81d6db5ab9caed41e723b47993f3e6daa051104f`, on 2026-12-04 |
| Citation | Yuan et al. (2024), *ANALOGYKB: Unlocking Analogical Reasoning of Language Models with A Million-scale Knowledge Base*, ACL 2024, <https://aclanthology.org/2024.acl-long.68> |
| Retained | `analogykb/AnalogyKB.zip`, its four JSON files unpacked, `README.md`, and the paper |
| Split | None |

**Records.** 943, each one relation or one pair of relations with its lists inside it. They are imported as 943 records, not flattened.

| File | Records | What a record is |
|---|---|---|
| `Same_Relation_ConceptNet.json` | 27 | A ConceptNet relation and its list of two-term items |
| `Same_Relation_Wikidata.json` | 813 | A Wikidata property and its list of two-term items |
| `Analogous_Relation_ConceptNet.json` | 5 | A relation the authors derived ("same capability") and its list of three-term items |
| `Analogous_Relation_Wikidata.json` | 98 | 78 records each pair two Wikidata properties and give a list for each; 20 are derived relations ("alumnus") with three-term items |

The lists hold 1,224,360 items, 1,019,336 of them distinct. The README's table gives 1,032,040 term pairs.

**Fields.** `relation` (text in the ConceptNet files; a property code and a name in the Wikidata file), `relation1`, `relation2`, `tuple`, `tuple_r1`, `tuple_r2`, `len`, `len1`, `len2`. An item is its terms and one number. `vw_import_fields` lists all 17 field rows.

**The numbers are of different kinds and cannot be compared with one another.**

- *ConceptNet weight.* Between 2.0 and 22.9; the median is 2.0. Only 12,816 of 75,019 items have a weight above 2. Every item of `MannerOf` and `Entails`, and nearly every item of `Synonym`, `HasContext`, `IsA` and `PartOf`, has exactly 2.0, so the weight does not rank the items of those relations. Why those weights are constant was not checked against ConceptNet itself.
- *Wikidata page views.* From 22 to 219,898,304 in the same-relation file; the median is 173,239. Every list is sorted by it, highest first. It measures how well known the entities are. It says nothing about whether an item is correct. It is not constant for a given first term or second term.
- *The number on an item of a derived ConceptNet relation.* From 4.0 to 1,215. The authors computed it; the retained documents were not searched for how.

**Quality.** Uneven. Items include `drug dealer : prohibitionist society`, and pairs whose second terms are of different kinds under one property (`Bachelor of Arts` and `bachelor's degree`). Of the 78 pairings of relations, some are doubtful as analogies (`avionics` with `input method`; `affiliation` with `sibling`). 28 Wikidata relations stop at exactly 10,000 items; 254 have 10 or fewer. The authors report 97 % accuracy on a sample; we have not checked it.

**Groups.** The relation, or the pair of relations. One relation's list is the same wherever it appears, so a relation in a pairing shares its items with the same relation elsewhere in that file.

**Overlap with the benchmarks.** Substantial for word pairs, as expected of a knowledge base. Counting a pair in either order, AnalogyKB lists the stem pair and the correct pair of 142 of Google's 500 test questions, 72 of BATS's 1,799, 20 of U4's 432, 7 of U2's 228, 5 of SAT's 337 and 3 of SCAN's 1,616. One or the other is listed for 217, 249, 100, 46, 38 and 44 of them.

**Licence.** None stated: no licence file, and the README names none. ConceptNet is CC BY-SA 4.0 and Wikidata is CC0.

## 3. StoryAnalogy

**What it is.** 24,388 pairs of short stories. Each pair has two crowd ratings from 0 to 3: how similar the entities are (`entity`) and how similar the relations are (`relation`). One story of a pair, or both, was written by a language model.

| | |
|---|---|
| Obtained from | Hugging Face `JoeyCheng/story_analogy`, commit `d70152d3847927e15a2e741ee0c6839fcfc4cc89`; and GitHub `loginaway/StoryAnalogy`, commit `32ddf0e560d2d52af55e3c43bba6ee5aebdbefc3`; on 2026-12-04 |
| Citation | Jiayang et al. (2023), EMNLP 2023, <https://aclanthology.org/2023.emnlp-main.706> |
| Retained | `StoryAnalogy.csv` from both (the two are identical), the authors' 360 multiple-choice questions (GitHub only), README, LICENSE, the paper |
| Split | None released. The paper describes 20,388 / 2,000 / 2,000; the file does not say which pair is in which. |

**Fields.** `s1`, `s2`, `entity`, `relation`, `domain`. There is no identifier of any kind. A pair is identified by its row number.

| `domain` | Pairs | Where the first story comes from |
|---|---|---|
| `wordanalogy` | 7,503 | **Generated from SAT, U2, U4 and SCAN questions** (paper, section 2.2) |
| `propara` | 6,941 | Two-sentence windows of ProPara paragraphs |
| `conceptnet` | 5,034 | Generated from ConceptNet |
| `rocstories` | 4,910 | ROCStories |

**The `wordanalogy` domain overlaps AEH's benchmarks and must not be used.** A story of this domain names a question's stem terms while its partner names the correct answer's terms, for about 80 to 88 % of the test questions of SAT, U2, U4 and SCAN, against 2.6 % for Google and BATS, which were not used to make it. Training on these pairs would teach the answers.

**Other overlap.** No story is the same as, or close to, a story of ARN or AnaloBench. Two ARN proverbs occur as phrases in two `conceptnet` rows.

**Quality.** The ratings are the indicator. A pair with high relation similarity and low entity similarity is an analogy in the sense wanted; a pair high in both is a near-paraphrase. `rocstories` is about 91 % near-paraphrase (a name changed). After the exclusions above:

| Selection | Pairs |
|---|---|
| relation ≥ 2 and entity ≤ 1 | 1,996 |
| relation ≥ 2 and entity < 2 | 6,344 (propara 4,256; conceptnet 1,073; rocstories 1,015) |
| relation ≥ 2 | 10,536 |

**Groups.** `propara` first stories are overlapping windows of the same paragraphs, so nearly all share a sentence with another. `data/exports/training_source_audit/story_analogy/out/03_group_ids.tsv` puts every row in a group of rows that share a story or a sentence.

**Licence.** MIT on both hosts. The authors' right to license ROCStories text, ProPara text and stories made from the benchmarks is not documented.

**Not imported.** `storyanalogy_multiple_choice.json`, 360 questions, is one JSON array, which the import does not read. It is retained. It is used only to keep its stories out of the training corpus.

## 4. ProPara-Logy (ParallelPARC)

**What it is.** 713 pairs of paragraphs, each describing a process, the two processes analogous. Every pair has a list of three to five corresponding relations, a "challenging" distractor (the target with events reordered) and a random distractor.

| | |
|---|---|
| Obtained from | GitHub `orensul/ParallelPARC`, commit `5b88971a6ce1ba120e8bc6f78f2b2c8d623dc622`, on 2026-12-04 |
| Citation | Sultan et al. (2024), NAACL 2024, <https://aclanthology.org/2024.naacl-long.329> |
| Retained | 90 of the repository's files, the paper, and ProPara's licence and README. An empty key-file placeholder was not kept. |
| Split | The authors' design: silver for training, gold for testing |

| File | Records | Who judged the pair analogous |
|---|---|---|
| `gold_set_analogies_w_challenging_distractors_w_randoms.csv` | 310 | All three human annotators |
| `silver_set_analogies_w_challenging_distractors_w_random.csv` | 403 | A language model only |

**Fields.** 13 named fields and a row number: `sample_id`, `source_id`, `source_subject`, `source_domain`, `target_domain`, `target_field`, `target_subject`, `source_paragraph`, `target_paragraph`, `relations`, `distractor_target_paragraph`, `random_target_paragraph`, and in the gold file `analogy_type` (close or far). `sample_id` is not unique in the silver file: 8 values occur twice.

**Quality.**

- Both paragraphs of every pair were written by a language model. Only the title of the first is from ProPara.
- Silver labels: where humans checked the same kind of label, a majority agreed 79.6 % of the time and all three 62.6 %. A silver record has no confidence value.
- **The distractors can be told from the targets by their form.** 93 to 96 % of challenging distractors contain a sequencing word ("Then", "Finally") against 5 to 6 % of targets, and every random distractor is a list of short ProPara sentences. A model can learn to pick the target without comparing processes.
- A distractor is defined only against its own first paragraph.

**Groups.** `source_subject` is the topic of the first paragraph: 126 topics. Gold and silver are not separate: they share 77 topics, and 52 silver records have the same two titles as a gold record.

**Overlap with the benchmarks.** No paragraph or sentence in common with ARN or AnaloBench. No relation is a whole question of the word benchmarks. **Four silver records pair the same two domains as a SCAN science analogy** (respiration and combustion, once; a virus and a computer virus, three times) and should be excluded. ProPara-Logy's random distractors and StoryAnalogy's `propara` domain both use ProPara sentences.

**Licence.** MIT (the repository). Neither the READMEs nor the paper names a separate licence for the data. ProPara is Apache-2.0.

**Not imported.** The 88 other retained files: candidate pairs before filtering, annotation records, experiment inputs and outputs, and code. The two imported files hold every released analogy.

## 5. E-KAR, training split

**What it is.** 868 questions of the same form as the E-KAR validation and test questions already in the repository, with the same explanations and relation annotations. The dataset card says 870; the file holds 868.

| | |
|---|---|
| Obtained from | Hugging Face `jiangjiechen/ekar_english`, commit `a4aa3ae597a4308ef79cd34138a2ddeba611ed51` (the commit already used), on 2026-12-04 |
| Retained | `ekar_english/train.json`, 815,135 bytes |

**Checked without writing to the database.** The existing E-KAR reading procedure accepts all 868 records. Each has exactly one designated choice. They carry 3,479 relation annotations under 27 codes, all of which the validation and test questions also use.

**Overlap.** E-KAR is not one of the eight benchmarks AEH reports. 4 training questions have the same stem as an E-KAR validation or test question. No training question has both the stem and the correct answer of a question in SAT, U2, U4, Google, BATS or SCAN.

**Licence.** afl-3.0 by the dataset card's header.

**Imported and normalized on 2026-12-04**, after approval, with the existing E-KAR procedure and no schema change. All 868 records became 868 questions with 3,472 choices and 3,479 relation annotations. `verify-imports` and all 29 checks of `verify-normalization` found no exceptions. The rows that were there before are unchanged: the 9,723 evaluation items still match their questions exactly (`aeh_item_correspondence.md`). All 868 questions stay in the database; leaving some out of the training corpus is the corpus builder's business, not the repository's.

## 6. Minimum normalization for the training corpus

**What AnalogyKB needs that the tables cannot now hold.**

| Need | Present tables |
|---|---|
| Which record, which of its lists, and which position an item has | `tbl_expression_provenance` links an expression to a record once, with no list and no position |
| An expression listed twice in one record | Not possible: the key is the expression and the origin |
| The number attached to an item, and what kind of number it is | Nowhere |
| Which relation an item is listed under | `tbl_expression_relation` could hold it, but would say that the source annotates the expression, which is not quite what a list says |
| That a record presents two relations as analogous | Nowhere |
| Separate vocabularies for ConceptNet relations, Wikidata properties and the authors' derived relations | `tbl_relation_label.relation_vocabulary` already does this |

**Proposed tables.** `docs/proposed_source_items_schema.sql` gives the actual SQL: `tbl_source_item` and `tbl_relation_label_association`. It is not applied. It was run once in a scratch database inside a transaction that was rolled back, to confirm that it is valid; nothing was kept.

**Recommendation: build the immediate corpus without it.** The 943 records are intact in `tbl_import_record`, and the retained files are checked against them. A corpus builder can read the items from there and write, with each training example, where each item came from: the file's checksum, the record number, the list field and the position in the list, with the relation and the number and its kind. That is the same information `tbl_source_item` would hold, kept in the corpus's own files. Nothing is lost by normalizing later, and no schema change stands between now and the experiments.

Normalizing AnalogyKB in the proposed tables, with its procedure, verification, tests and documents, is estimated at about one working day. StoryAnalogy and ProPara-Logy need nothing for the corpus beyond their imported records.

## 7. What is deferred

Nothing below is done. None of it is needed to build the training corpus as recommended.

| Source | Deferred |
|---|---|
| AnalogyKB | All normalization: expressions, items, relations, pairings of relations, the three-term items of derived relations. The 943 records are imported and verified only. |
| StoryAnalogy | All normalization: the stories as expressions, the pairs, the two ratings, the domain. Importing the 360 multiple-choice questions. Recovering the authors' split. |
| ProPara-Logy | All normalization: the paragraphs, the pairs, the relation lists, the distractors, the gold annotators' votes. Importing the other 88 retained files. |
| E-KAR training split | Nothing. Imported and normalized on 2026-12-04. |

## 8. Use and redistribution

What each source's own documents say. This is a reading of those documents, not legal advice.

| | AnalogyKB | StoryAnalogy | ProPara-Logy | E-KAR |
|---|---|---|---|---|
| Stated licence | none | MIT | MIT | afl-3.0 (card header) |
| Internal research use | Published for research; no licence granted | Permitted | Permitted | Permitted |
| Publishing results | No restriction found | No restriction found | No restriction found | No restriction found |
| Redistributing the original files | **Not licensed** | Permitted by MIT; upstream text undocumented | Permitted by MIT | Permitted with the licence's conditions |
| Redistributing a corpus derived from it | **Not licensed.** The ConceptNet part would carry CC BY-SA 4.0. | Permitted by MIT; upstream text undocumented | Permitted by MIT | Permitted with the licence's conditions |
| Publishing our code | Unaffected | Unaffected | Unaffected | Unaffected |

No original file and no derived corpus is in Git: `data/raw/` and `data/exports/` are ignored. A corpus can be made reproducible without redistributing text, by publishing the builder, its configuration, and a manifest of source locations and checksums.

## 9. Reproducing the figures

```bash
# AnalogyKB
.venv/bin/python scripts/one_time/training_source_audit_20261204/analogykb/audit.py data/raw/analogykb
.venv/bin/python scripts/one_time/training_source_audit_20261204/analogykb/quality.py data/raw/analogykb ../results/analysis/eval_item_manifest/aeh_eval_items.jsonl

# StoryAnalogy and ProPara-Logy: the numbered scripts, in order
python3 scripts/one_time/training_source_audit_20261204/story_analogy/02_inventory.py
```

The scripts read the retained files and write only under `data/exports/training_source_audit/`. `training_source_audit/story_analogy_audit.md` and `training_source_audit/parallelparc_audit.md` say which script produced which figure.

## 10. Not known

- Which StoryAnalogy pairs were in the authors' training, validation and test sets.
- Where 4,096 of the `propara` first stories come from in ProPara exactly.
- The licence under which ROCStories text may be redistributed.
- How reliable an individual silver label of ProPara-Logy is.
- Whether AnalogyKB's authors would permit redistribution.
