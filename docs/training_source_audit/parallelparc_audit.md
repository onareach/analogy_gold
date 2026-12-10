# ParallelPARC / ProPara-Logy — acquisition and audit as prospective training material

> Detailed working notes of the audit of 2026-12-04, kept for reference. The summary, and what was decided, is in `../training_source_audit.md`. The temporary clones, downloaded pages and Python environments the notes mention were not kept; the retained files under `data/raw/` and the scripts are.

| | |
|---|---|
| Acquisition date | 2026-12-04 |
| Source repository | https://github.com/orensul/ParallelPARC (branch `master`, not a fork, not archived) |
| Commit retained | `5b88971a6ce1ba120e8bc6f78f2b2c8d623dc622` — "Merge pull request #1 from DanielAvdar/finish-touch", commit date 2024-03-19T17:53:36+02:00 (HEAD of `master` on the acquisition date; last push 2024-03-19) |
| Paper | Sultan, Bitton, Yosef, Shahaf (2024). *ParallelPARC: A Scalable Pipeline for Generating Natural-Language Analogies.* NAACL 2024 (Long Papers), pp. 5900–5924. doi:10.18653/v1/2024.naacl-long.329. https://aclanthology.org/2024.naacl-long.329/ |
| Retained copy | `analogy_gold/data/raw/parallelparc/` — 94 files, 81,002,336 bytes (Git-ignored by `.gitignore:19 data/raw/*`) |
| Scratch / reproducibility | `data/exports/training_source_audit/parallelparc/` — `clones/`, `scripts/`, `out/`, `sha256.txt`, `file_inventory.tsv`, `field_inventory.md`, this file |
| Other data locations | None. The repo, its READMEs, code and notebook point to no Hugging Face, Google Drive or Zenodo copy (the only URLs are the arXiv paper, OpenAI docs and Colab `localhost`). A Hugging Face dataset search for "ParallelPARC", "ProPara-Logy" and "proparalogy" returned nothing. The GitHub repo is the dataset. |

Names: **ParallelPARC** is the generation pipeline; **ProPara-Logy** is the dataset it produced.

## 1. Headline findings

1. **Size.** 713 positive analogous paragraph pairs: **310 gold** (all three human annotators voted "analogy") and **403 silver** (labelled by GPT-4 only). Every positive comes with one challenging distractor and one random distractor. Counts match the paper exactly.
2. **Both paragraphs of every pair are LLM-generated.** Only the *title* of the base process comes from ProPara. The base paragraph is written by GPT-3.5 (text-davinci-003), as is the target paragraph; 0 of 4,288 base paragraphs equal a ProPara paragraph, and every record has its own base paragraph. The only human-written text in the dataset is the random distractors (original ProPara paragraphs) and the titles.
3. **There is no train/dev/test split inside either set.** The authors' design is silver = training, gold = test. The two sets are *not* topic-disjoint: 77 base topics, 112 ProPara paragraph ids and 44 target titles occur in both, and 52 silver records have exactly the same (base title, target title) as a gold record. Any train/validation partition must be made by us, by group.
4. **Silver labels are noisy and carry no per-record confidence.** On the human-checked side, GPT-4's "3" label was confirmed by a majority of annotators 79.6% of the time and by all three (the gold standard) 62.6% of the time. The silver file contains no score column.
5. **Both kinds of distractor are detectable from surface form.** 93–96% of challenging distractors contain a sequencing cue word ("Finally", "After", "Then", "Following"…) versus 5–6% of analogous targets; every random distractor is a newline-separated list of short ProPara sentences, unlike the GPT prose of the positives. A classifier can separate positives from negatives without any analogical reasoning.
6. **Licence.** The repo carries an MIT licence (© 2024 Oren Sultan). Neither the READMEs nor the paper state a separate licence for the data. ProPara is Apache-2.0 on GitHub. See §8.
7. **Benchmark overlap.** No identical paragraph or sentence with ARN or AnaloBench; no ProPara-Logy relation equals a full word-pair analogy in SAT/U2/U4/Google/BATS/SCAN/E-KAR. Four silver positives use the same pair of domains as a SCAN science mapping (respiration–combustion ×1; virus–computer virus ×3); no gold positive does. See §10.
8. **Repository documentation disagrees with the files in four places** (candidate count, number of ProPara titles, contents of the fine-tuning file, human MC accuracy). See §3.

## 2. What was acquired and retained

Layout under `analogy_gold/data/raw/parallelparc/`:

- `github_orensul_ParallelPARC/` — 90 of the repo's 104 tracked files, relative paths preserved, each verified byte-identical to the clone by sha256 (0 mismatches).
- `documentation/2024.naacl-long.329.pdf` — paper (3,863,955 bytes, 25 pages) and `documentation/2024.naacl-long.329.bib` (ACL Anthology BibTeX).
- `documentation/allenai_propara/LICENSE`, `README.md` — licence and README of the upstream ProPara repo (https://github.com/allenai/propara, `master` @ `51a3cccbedcbe5f92276f9925e0ce1e6ec4247bb`, 2019-08-30), fetched because the ParallelPARC repo redistributes two ProPara files without the licence text. The two ProPara files in the repo (`datasets/propara/grids.v1.train.json`, `.tsv`) are byte-identical to upstream `data/emnlp18/grids.v1.train.{json,tsv}`.

**Left out (14 tracked files) and why**

| Not retained | Reason |
|---|---|
| `.git/` (6.3 MB) | History not needed; commit SHA recorded. The clone was not kept. |
| `.DS_Store` ×6 (repo root, `datasets/`, `evaluation/`, `evaluation/models_evaluation/`, `…/proparalogy_fine_tune_flanT5Small/`, `pipeline/analogy_candidates_generation/`) | macOS Finder metadata, no content. |
| `evaluation/models_evaluation/proparalogy/OPEN_AI_KEY.txt` | Empty (0 bytes) placeholder for a credential. |
| `…/proparalogy/gpt_response_cache.json`, `…/proparalogy/flan_t5_prediction_cache.json`, `pipeline/distractors_generation/gpt_response_cache.json` | Empty caches (each is the 2 bytes `{}`). |
| `evaluation/models_evaluation/McNemarTest.py`, `eval_results_analysis.py` | Result statistics only; say nothing about how data or tasks were built. |
| `pipeline/distractors_generation/gpt_utils.py`, `utils.py` | OpenAI API / file I/O helpers. |

Code that *was* retained because it documents data or task construction: `generate_analogy_candidates.py`, `run_auto_labeling.py`, `generate_different_sequence_of_events_distractor.py`, `generate_distractors.py`, `create_evaluation_data.py`, `flan_t5_ft.py`, `data_analysis.py`, `annotation_process_results.py`, `auto_labeling_evaluation.py`, `eval_humans_binary_task.py`, `eval_humans_mc.py` (the only documentation of the MTurk result columns), the Colab notebook, and all prompt `.txt` files. All model-prediction CSVs (33 MB) and the Hugging Face Arrow cache were retained as published data.

The full retained-file table (sha256 prefix, bytes, record counts) is in Appendix A; `sha256.txt` has full digests and `file_inventory.tsv` the same table in TSV.

## 3. The datasets and tasks in the repository (a)

### 3.1 Pipeline, in the order the data were made

| Stage | Paper § | What happens | Model | File(s) | Records |
|---|---|---|---|---|---:|
| Seed | 3.1 | Titles of ProPara training paragraphs are used as base subjects | — | `datasets/propara/grids.v1.train.{json,tsv}` | 391 paragraphs, 147 distinct titles |
| Candidate generation | 3.1 | For each seed paragraph id, 3 candidates in each of 4 target domains: prompt 1 finds an analogous target subject, field and "similar relations"; prompt 2 writes the base paragraph and the target paragraph from the relations | GPT-3.5 text-davinci-003, T=0.7 | `pipeline/analogy_candidates_generation/analogy_candidates_dataset/GPT3_analogies_propara_topics_relations_mappings.csv` | 4,668 |
| Filter | 3.1 | Drop candidates with fewer than 3 relations | — | `…/GPT3_analogies_propara_topics_relations_filtered.csv`; same 4,288 pairs + human votes in `pipeline/human_validation_and_data_analysis/mturk_data.csv` | 4,288 |
| Initial human annotation | 3.2 | 3 MTurk workers per candidate: analogy (close / far) or "for further inspection" + reasons | humans | `pipeline/auto_labeling/auto_label_data/auto_label_train.csv` (132 labelled rows; 34 flagged `is_train`) | paper: 130 |
| Auto-labelling | 3.3 | GPT-4, 30 in-context examples, predicts 0–3 = number of annotators who would say "analogy" | GPT-4, T=0.5 | `pipeline/human_validation_and_data_analysis/auto_labeling_predictions/predictions_batch_{1..8}.csv` | 1,859 rows / 1,750 distinct pairs |
| Human validation | 3.4 | Candidates predicted 0 or 3 are shown to annotators until 310 unanimous positives are found | humans | `mturk_data.csv` (`sum_vote_analogy`) | 958 annotated in total |
| Distractors | 3.5 | Challenging: swap two dependent events of the target and rewrite. Simple: random ProPara paragraph with a different title | GPT-4 (T=1.0 then T≈0) | `pipeline/distractors_generation/{gold,silver}_set_distractors/distractors.csv` | 310 + 403 |

### 3.2 The released dataset files (`datasets/`)

The 4,288 filtered candidates are partitioned as follows (verified: no pair is in two files).

| Subset | File | Records | Who labelled | Definition |
|---|---|---:|---|---|
| **Gold positives** | `gold_test_set/gold_set_analogies.csv` | **310** | 3 humans | 3 of 3 annotators voted analogy |
| Gold "disagreements" | `gold_set_annotators_disagreements.csv` | 205 | 3 humans | 2 votes (108) or 1 vote (97) |
| Gold "further inspection" | `gold_set_candidates_for_further_inspection.csv` | 443 | 3 humans | 0 votes; rejection reasons recorded |
| **Silver positives** | `silver_training_set/silver_set_analogies.csv` | **403** | GPT-4 | predicted label 3 (label not in file) |
| Silver "disagreements" | `silver_set_annotators_disagreements.csv` | 1,512 | GPT-4 | predicted label 1 (1,000) or 2 (512) |
| Silver "further inspection" | `silver_set_candidates_for_further_inspection.csv` | 581 | GPT-4 | presumably predicted 0 (label not in file) |
| Not in any `datasets/` file | only in `mturk_data.csv` and the prediction batches | 834 | GPT-4 | no human votes; batch predictions 1 (478), 2 (338), 0 (18) |
| Total | | 4,288 | | |

Each positive set comes in three cumulative versions with identical records:

| Version | Gold file | Silver file | Adds |
|---|---|---|---|
| analogies only | `gold_set_analogies.csv` (13 cols) | `silver_set_analogies.csv` (11 cols) | — (gold also has `analogy_type`, `sum_vote_analogy`) |
| + challenging distractor | `gold_set_analogies_w_challenging_distractors.csv` | `silver_set_analogies_w_challenging_distractors.csv` | `distractor_target_paragraph` |
| + random distractor (**most complete**) | `gold_set_analogies_w_challenging_distractors_w_randoms.csv` (14 cols) | `silver_set_analogies_w_challenging_distractors_w_random.csv` (13 cols) | `random_target_paragraph` |

The three gold versions hold the same 310 pairs but differ in whitespace only (57 base and 63 target paragraphs, 99 relation strings); the three silver versions are text-identical.

**Train/dev/test division:** none is supplied beyond "silver = training, gold = test" (folder names `silver_training_set`, `gold_test_set`). There is no dev set.

### 3.3 Experimental task files (all built from the gold set)

| Task | File | Items | Composition (verified) |
|---|---|---:|---|
| **Binary classification** (is the target analogous to the base? 1/0) | `evaluation/models_evaluation/proparalogy/experiments/data_for_eval_balanced_shuffled_binary_task.csv`; identical content in `…/proparalogy_fine_tune_flanT5Small/test_sets/gold_test_-1_samples_test.jsonl` | 620 | 310 positives (186 close, 124 far) + 155 challenging distractors + 155 random. Negatives are spread unevenly: 81 gold records have no negative row, 148 have one, 81 have both. |
| **Multiple choice, Basic** (1 of 4) | `…/experiments/data_for_eval_random_candidates_multiple_choice_task.csv` | 310 | base + analogous target + 3 random ProPara paragraphs; answer position C1–C4 = 71/84/70/85 |
| **Multiple choice, Advanced** (1 of 4) | `…/experiments/data_for_eval_random_distractor_multiple_choice_task.csv` | 310 | base + analogous target + its challenging distractor + 1 random ProPara paragraph + a GPT-4 distractor *of that random paragraph*; C1–C4 = 72/79/83/76 |
| Fine-tuning set used for FlanT5-small (binary) | `…/proparalogy_fine_tune_flanT5Small/train_samples/annotated_data.jsonl` (+ Arrow copy and tokenised cache) | 806 | 403 silver positives + 403 negatives; **all 403 negatives are random ProPara paragraphs, none is a challenging distractor** |
| Human evaluation, binary | `evaluation/human_evaluation/binary_task/mturk_for_eval_{zero_shot,supervised}.csv` + `mturk_results_*.csv` | 100 / 40 | zero-shot: 25 close, 25 far, 25 distractor, 25 random (96 distinct pairs); supervised: 10/10/10/10. 3 redacted workers each. |
| Human evaluation, MC | `evaluation/human_evaluation/multiple_choice/eval_mc_{basic,advanced}.csv` + `mturk_results_*.csv` | 25 / 50 | subsets of gold; 3 redacted workers |
| Model predictions | `…/proparalogy/experiments_results/*.csv`, `…/fine_tuning_results.csv` | 620–3,100 rows | ChatGPT, GPT-4, FLAN-T5 small/XL/XXL; Gemini Pro predictions are not in the repo |

### 3.4 Record counts checked against the paper and READMEs

| Quantity | Paper / README | In the files | Verdict |
|---|---|---|---|
| ProPara seeds | "390 titles from its training set" | 391 paragraphs with 147 distinct titles; 389 paragraph ids (146 titles) were used (ids 127 and 671 have no candidates) | **Differs**: the unit is paragraphs, not titles |
| Candidates generated | 4,680 | 4,668 (= 389 × 12, exactly 12 per id) | **Differs** by 12 |
| After ≥3-relation filter | 4,288 | 4,288 | Match |
| Human-annotated candidates | 130 + 828 = 958 | 958 | Match |
| Annotator agreement | 78.6% | 753 / 958 = 78.60% | Match |
| Gold positives | 310 | 310 | Match |
| Far analogies among gold | 40% (47% if ≥1 vote) | 124 / 310 = 40.0% (46.9%) | Match |
| Table 1 sizes (votes =0, ≤1, ≤2) | 443 / 540 / 648 | 443 / 540 / 648 | Match |
| Auto-labeller vs human majority | acc 85.1%, F1 83.4%, precision 79.5% (label 3) and 90% (label 0) | acc 85.2%, F1 83.5%, 79.6%, 90.1% (n = 824) | Match within rounding |
| Silver positives | 403 | 403 | Match |
| Challenging distractors | 310 + 403 | 310 + 403 | Match |
| Distractor check | 100 checked, 10 not applicable, 89% of the rest correct | 100 labelled rows: 10 not applicable, 80 of 90 correct | Match |
| Binary benchmark | 620 = 310 / 155 / 155 | 620 = 310 / 155 / 155 | Match |
| Multiple-choice benchmark | 310 per setup | 310 + 310 | Match |
| FlanT5-small fine-tuned accuracy | 74.4% (analogy 87.1, random 96.1, distractor 27.1) | 461 / 620 = 74.4% (270/310, 149/155, 42/155) | Match |
| Fine-tuning train file | README: "620 instances from the silver-training-set (again with the same distribution)" | 806 rows = 403 positives + 403 random negatives, no challenging distractors | **Differs** |
| Zero-shot model accuracy, binary | GPT-4 79.5, ChatGPT 68.2, XXL 61.1, XL 59.7, small 49.3 | 79.5, 68.2, 61.1, 59.7, 49.4 | Match |
| Human MC advanced accuracy | 96% | 48/50 = 96% only with the authors' tie-break (alphabetically first answer on a 3-way split); 47/50 = 94% if a real majority is required | Depends on tie-break |

## 4. Source-field inventory (b)

The complete inventory — every one of the 629 fields in the 53 data files, with inferred type, non-empty count, distinct count, length range, an example value and the documented meaning — is in **`data/exports/training_source_audit/parallelparc/field_inventory.md`** (machine-readable: `out/field_inventory.tsv`). It is too long to repeat here; this section gives the two core files in full and the meaning of all 68 distinct field names. Appendix B lists the columns of every data file.

Documentation status: the READMEs describe files, not columns. Field meanings come from the paper (Figure 2, §3) where marked *documented*, and otherwise from the repo code or from checks on the data.

### 4.1 Core files, field by field

Gold = `datasets/gold_test_set/gold_set_analogies_w_challenging_distractors_w_randoms.csv` (310 records); silver = `datasets/silver_training_set/silver_set_analogies_w_challenging_distractors_w_random.csv` (403 records). All fields are flat strings; there are no nested fields. `sum_vote_analogy` exists only in `gold_set_analogies.csv` (310 non-empty, 1 distinct value, `3.0`).

| Field | Type | Gold: non-empty / distinct (of 310) | Silver: non-empty / distinct (of 403) | Example (gold) | Meaning | Documentation |
|---|---|---|---|---|---|---|
| `<unnamed:0>` | int | 310 / 310 | 403 / 403 | 0 | Row index written by pandas `to_csv` (header cell is empty). No semantic meaning; not always unique. | undocumented |
| `sample_id` | str | 310 / 310 | 403 / 395 | 7What causes an earthquake to occur? | Record label. Verified to be `source_id` + `target_subject` concatenated with no separator (4288/4288 candidates). NOT unique: 4197 distinct values over 4288 candidates; 395 over the 403 silver positives. | undocumented |
| `source_id` | int | 310 / 187 | 403 / 202 | 7 | ProPara `para_id` of the seed paragraph whose title seeded generation (`generate_analogy_candidates.py`). Several ProPara paragraphs share one title, so several `source_id` values map to one `source_subject`. | undocumented in README/paper; meaning inferred from repo code |
| `source_subject` | str | 310 / 99 | 403 / 104 | What causs a volcano to erupt? | Title ("subject") of the BASE process = the ProPara `PROMPT` string of `source_id` (paper Fig. 2 "Title"). Crowd-written, typos preserved. | documented |
| `source_domain` | str | 310 / 4 | 403 / 4 | Natural Sciences | Broad domain of the base, assigned by GPT-3.5 (text-davinci-003) from the four pipeline domains (paper §3.1; classification prompt in `generate_analogy_candidates.py`). | partly documented |
| `target_domain` | str | 310 / 4 | 403 / 4 | Natural Sciences | Broad domain REQUESTED for the target: Engineering / Natural Sciences / Social Sciences / Biomedical and Health Sciences (paper §3.1). 3 candidates were generated per base per domain. | documented |
| `target_subject` | str | 310 / 288 | 403 / 337 | What causes an earthquake to occur? | Title of the TARGET process generated by GPT-3.5 (prompt output `TARGET`). | documented |
| `target_field` | str | 310 / 68 | 403 / 81 | Earth Sciences | Specific field of the target generated by GPT-3.5 (prompt output `TARGET_FIELD`), free text. | partly documented |
| `relations` | str | 310 / 310 | 403 / 403 | (magma, builds up, pressure) like (tectonic plates, builds up, tension… | GPT-3.5 "similar relations" (prompt output `SIMILAR_RELATIONS`): 3-5 mappings `(entity1_base, verb_base, entity2_base) like (entity1_target, verb_target, entity2_target)`. Separated by newline (+ indentation) in gold/candidate files and by ". " on one line in silver files. Shown to annotators and to the GPT-4 auto-labeller; NOT human-corrected. | documented |
| `source_paragraph` | str | 310 / 310 | 403 / 403 | A volcano erupts when magma builds up pressure beneath the surface. \n… | BASE paragraph. GPT-3.5-generated from `source_subject` + the base-side relations (prompt 2). It is NOT the ProPara paragraph text (0 of 4288 equal a ProPara paragraph); every record has its own base paragraph. | documented |
| `target_paragraph` | str | 310 / 310 | 403 / 403 | An earthquake is caused by the tension that builds up between tectonic… | TARGET paragraph, GPT-3.5-generated from `target_subject` + target-side relations. In binary-task files this column holds whichever target (analogous / distractor / random) the row tests. | documented |
| `analogy_type` | str | 310 / 2 | column absent | close analogy | Human label "close analogy" / "far analogy" (paper §3.2; majority of the annotators who voted analogy - aggregation rule not stated). EXCEPTION: in `gold_set_candidates_for_further_inspection.csv` this column holds the rejection reasons; in `silver_set_annotators_disagreements.csv` it is empty. | partly documented |
| `distractor_target_paragraph` | str | 310 / 310 | 403 / 403 |  Tension builds up between tectonic plates. Seismic waves are detected… | CHALLENGING distractor (paper §3.5): GPT-4 rewrite of the analogous target with two dependent events swapped; "[n]" markers stripped by `generate_distractors.py` (always begins with a space). A negative for the paired base only. | documented |
| `random_target_paragraph` | str | 310 / 213 | 403 / 261 | Plants start growing on or near the rocks. \n The roots of the growing… | SIMPLE (random) negative: an original ProPara train paragraph (sentences joined by "\n") whose title differs from `source_subject` (`create_evaluation_data.py`). | documented |

Format notes that matter for import:

- `relations`: gold separates the 3–5 mappings with a newline plus indentation (309 of 310 records); silver puts them on one line separated by ". ". A parser must handle both. The pattern `(…) like (…)` finds 950 mappings in gold and 1,241 in silver; all but one have exactly three comma-separated parts on each side.
- Gold base and target paragraphs contain line breaks (159 and 197 records); silver has none. Every challenging distractor begins with a space. Random distractors always contain "\n". Normalise whitespace before use.
- `sample_id` is not a key. Use the pair (base paragraph, target paragraph), which is unique across all 4,288 candidates.

### 4.2 Glossary of every field name

| Field name | In # files | Meaning | Documentation status |
|---|---:|---|---|
| `<unnamed:0>` | 31 | Row index written by pandas `to_csv` (header cell is empty). No semantic meaning; not always unique. | undocumented |
| `sample_id` | 47 | Record label. Verified to be `source_id` + `target_subject` concatenated with no separator (4288/4288 candidates). NOT unique: 4197 distinct values over 4288 candidates; 395 over the 403 silver positives. | undocumented |
| `source_id` | 27 | ProPara `para_id` of the seed paragraph whose title seeded generation (`generate_analogy_candidates.py`). Several ProPara paragraphs share one title, so several `source_id` values map to one `source_subject`. | undocumented in README/paper; meaning inferred from repo code |
| `source_subject` | 27 | Title ("subject") of the BASE process = the ProPara `PROMPT` string of `source_id` (paper Fig. 2 "Title"). Crowd-written, typos preserved. | documented |
| `source_domain` | 27 | Broad domain of the base, assigned by GPT-3.5 (text-davinci-003) from the four pipeline domains (paper §3.1; classification prompt in `generate_analogy_candidates.py`). | partly documented |
| `target_domain` | 27 | Broad domain REQUESTED for the target: Engineering / Natural Sciences / Social Sciences / Biomedical and Health Sciences (paper §3.1). 3 candidates were generated per base per domain. | documented |
| `target_subject` | 27 | Title of the TARGET process generated by GPT-3.5 (prompt output `TARGET`). | documented |
| `target_field` | 27 | Specific field of the target generated by GPT-3.5 (prompt output `TARGET_FIELD`), free text. | partly documented |
| `relations` | 27 | GPT-3.5 "similar relations" (prompt output `SIMILAR_RELATIONS`): 3-5 mappings `(entity1_base, verb_base, entity2_base) like (entity1_target, verb_target, entity2_target)`. Separated by newline (+ indentation) in gold/candidate files and by ". " on one line in silver files. Shown to annotators and to the GPT-4 auto-labeller; NOT human-corrected. | documented |
| `source_paragraph` | 47 | BASE paragraph. GPT-3.5-generated from `source_subject` + the base-side relations (prompt 2). It is NOT the ProPara paragraph text (0 of 4288 equal a ProPara paragraph); every record has its own base paragraph. | documented |
| `target_paragraph` | 39 | TARGET paragraph, GPT-3.5-generated from `target_subject` + target-side relations. In binary-task files this column holds whichever target (analogous / distractor / random) the row tests. | documented |
| `analogy_type` | 25 | Human label "close analogy" / "far analogy" (paper §3.2; majority of the annotators who voted analogy - aggregation rule not stated). EXCEPTION: in `gold_set_candidates_for_further_inspection.csv` this column holds the rejection reasons; in `silver_set_annotators_disagreements.csv` it is empty. | partly documented |
| `sum_vote_analogy` | 13 | Number of the 3 MTurk annotators who judged the pair an analogy (0-3). Gold positives are exactly the records with 3. | partly documented |
| `distractor_target_paragraph` | 9 | CHALLENGING distractor (paper §3.5): GPT-4 rewrite of the analogous target with two dependent events swapped; "[n]" markers stripped by `generate_distractors.py` (always begins with a space). A negative for the paired base only. | documented |
| `random_target_paragraph` | 5 | SIMPLE (random) negative: an original ProPara train paragraph (sentences joined by "\n") whose title differs from `source_subject` (`create_evaluation_data.py`). | documented |
| `para_id` | 1 | ProPara paragraph id (string). | documented upstream (ProPara) |
| `sentence_texts` | 1 | List of the paragraph's sentences (5-10). | documented upstream (ProPara) |
| `participants` | 1 | List of tracked entities (1-8). | documented upstream (ProPara) |
| `states` | 1 | Nested list: for each participant, its location/state before step 1 and after every sentence (length = sentences + 1); "-" = does not exist, "?" = unknown. | documented upstream (ProPara) |
| `<grid lines>` | 1 | ProPara state-change grid in TSV form: per paragraph one `PROMPT:` title row, a participant header row, then alternating state rows and `event n` sentence rows; blank line between paragraphs. | documented upstream (ProPara) |
| `predicted_label` | 10 | GPT-4 auto-label 0-3 = predicted number of annotators who would vote "analogy" (paper §3.3). 3 -> candidate positive; 0 -> candidate for further inspection; 1-2 -> "predicted disagreement". | partly documented |
| `Unnamed: 0` | 20 | pandas index column carried over from an earlier save of the same table. No semantic meaning. | undocumented |
| `type` | 8 | Row type in binary-task files: close analogy / far analogy / distractor / random (collapsed to analogy / distractor / random in result files). | partly documented |
| `ground_truth` | 20 | Binary files: 1 = analogous, 0 = not. Multiple-choice files: C1-C4 = position of the analogous target. | partly documented |
| `id` | 2 | Unexplained numeric id in the human binary-task files. | undocumented |
| `Unnamed: 0.1` | 5 | A second carried-over pandas index column. No semantic meaning. | undocumented |
| `WorkerId` | 4 | MTurk worker, redacted by the authors to REDACTED1..3. | documented |
| `prediction` | 6 | Answer given by the worker / model (binary: 0/1; in MC model files: text of the chosen candidate). | undocumented in README/paper; meaning inferred from repo code |
| `random_distractor_target_paragraph` | 3 | GPT-4 event-swap distractor generated FOR THE RANDOM paragraph (multiple-choice advanced setup, paper §5.1). | partly documented |
| `analogous_target_paragraph` | 8 | The analogous target (= `target_paragraph` of the gold record). | undocumented in README/paper; meaning inferred from repo code |
| `candidates_paragraphs` | 4 | JSON list of the 4 candidate paragraphs as shown to MTurk workers (C1..C4). | undocumented in README/paper; meaning inferred from repo code |
| `first_paragraph` | 4 | Unexplained helper column in the human multiple-choice files (text of one candidate paragraph). | undocumented |
| `random1_target_paragraph` | 5 | Random ProPara paragraph #1 (title != base title). | undocumented in README/paper; meaning inferred from repo code |
| `random2_target_paragraph` | 5 | Random ProPara paragraph #2. | undocumented in README/paper; meaning inferred from repo code |
| `random3_target_paragraph` | 3 | Random ProPara paragraph #3 (multiple-choice basic setup). | undocumented in README/paper; meaning inferred from repo code |
| `answer` | 2 | Worker's multiple-choice answer C1-C4. | undocumented in README/paper; meaning inferred from repo code |
| `shuffled_candidates` | 6 | JSON list of the 4 candidate paragraphs in presented order C1..C4. | undocumented in README/paper; meaning inferred from repo code |
| `model` | 4 | Evaluated model name (ChatGPT, GPT4, FLAN-T5-small/xl/xxl). Gemini Pro predictions are not in the repo. | undocumented in README/paper; meaning inferred from repo code |
| `prediction_index` | 4 | Model answer normalised to the label space (0/1 or C1-C4). | undocumented in README/paper; meaning inferred from repo code |
| `prompt` | 4 | Full prompt sent to the model. | undocumented in README/paper; meaning inferred from repo code |
| `response` | 4 | Raw model output. | undocumented in README/paper; meaning inferred from repo code |
| `flan_t5_xxl_zero_shot_prediction` | 1 | FlanT5-XXL zero-shot prediction (0/1). | partly documented |
| `flan_t5_small_ft_prediction` | 1 | Fine-tuned FlanT5-small prediction (0/1). | partly documented |
| `input_ids` | 2 | FLAN-T5 token ids of `binary_prompt.format(source_paragraph, target_paragraph)` (HF datasets cache). | undocumented in README/paper; meaning inferred from repo code |
| `attention_mask` | 2 | Tokeniser attention mask (all 1). | undocumented in README/paper; meaning inferred from repo code |
| `labels` | 2 | Token ids of the target string "1"/"0" + </s>. | undocumented in README/paper; meaning inferred from repo code |
| `predictions` | 1 | Fine-tuned FlanT5-small prediction (0/1). | partly documented |
| `isAnalogy(0-3)` | 3 | Earlier name of `sum_vote_analogy` (first annotation round). | undocumented in README/paper; meaning inferred from repo code |
| `analogy type` | 3 | Earlier name of `analogy_type`. | undocumented in README/paper; meaning inferred from repo code |
| `not analogy reasons` | 3 | Earlier name of `not_analogy_reasons`. | undocumented in README/paper; meaning inferred from repo code |
| `is_train` | 13 | Flag (1) marking annotated rows used as in-context examples for the GPT-4 auto-labeller (`pipeline/auto_labeling/README.md`). One row in `mturk_data.csv` holds the value 3 - unexplained. | partly documented |
| `not_analogy_reasons` | 10 | Annotators' reasons for "further inspection", joined with " ; ": dissimilar relations / misinformation / cyclic vs non-cyclic / other (+ free text) (paper §3.2, A.4). | partly documented |
| `count_annotations` | 10 | Unexplained. Empty except one cell holding 958 (= number of human-annotated candidates). | undocumented |
| `idx` | 9 | Row position in the shuffled prediction file (`run_auto_labeling.py`). | undocumented in README/paper; meaning inferred from repo code |
| `target_events_order` | 3 | GPT-4 output `INPUT_PARAGRAPH_ORDER`: numbered list "[n]: event" of the events in the analogous target. | partly documented |
| `target_new_events_order` | 3 | GPT-4 output `NEW_PARAGRAPH_ORDER`: the event list after swapping two dependent events. | partly documented |
| `explanation` | 5 | GPT-4 output `EXPLANATION`: why the new order is illogical. | partly documented |
| `new paragraph` | 1 | Same as `new_paragraph` (distractor with "[n]" markers). | partly documented |
| `is_change_order_correct` | 1 | Team label (1/0): were two truly dependent events swapped? (paper §3.5 evaluation). | partly documented |
| `coherent new paragraph` | 1 | Team label (1/0): is the distractor paragraph coherent and consistent with the new order? | partly documented |
| `can't apply distractor` | 1 | Team label (1): paragraph has no dependent events, so no valid distractor exists. | partly documented |
| `sum_is_change_order_correct` | 1 | Column total (single cell). | undocumented |
| `sum_coherent_new_paragraph` | 1 | Column total (single cell). | undocumented |
| `sum_can't_apply_distractor` | 1 | Column total (single cell). | undocumented |
| `random_paragraph` | 2 | Random ProPara paragraph for which a distractor is generated. | undocumented in README/paper; meaning inferred from repo code |
| `random_events_order` | 2 | Event list of the random paragraph (GPT-4). | undocumented in README/paper; meaning inferred from repo code |
| `new_paragraph` | 4 | GPT-4 distractor paragraph before clean-up, with "[n]" event markers. | partly documented |
| `random_new_events_order` | 2 | Swapped event list of the random paragraph (GPT-4). | undocumented in README/paper; meaning inferred from repo code |

## 5. Usable analogy material (c)

| Set / split | Positive pairs | Close | Far | Same broad domain | Different broad domain | Human-validated |
|---|---:|---:|---:|---:|---:|---|
| Gold (`gold_test_set`) | 310 | 186 | 124 | 114 | 196 | yes, 3/3 votes |
| Silver (`silver_training_set`) | 403 | not supplied | not supplied | 175 | 228 | no |
| **Total released positives** | **713** | | | 289 | 424 | |
| Additional: 2 of 3 votes (in `gold_set_annotators_disagreements.csv`) | 108 | 58 | 50 | | | yes, but every one also has ≥1 recorded issue; no distractors supplied |
| Additional: 1 of 3 votes | 97 | 29 | 67 (1 blank) | | | weak |

- The close/far label exists **only for human-annotated records**. Silver has no `analogy_type`. In gold, "far" coincides almost perfectly with a cross-domain pair (123 of 124 far analogies have different base and target domains), but 73 of 186 close analogies are also cross-domain, so the domain columns are only a rough proxy for silver.
- By target domain, gold: Natural Sciences 123, Engineering 77, Social Sciences 56, Biomedical and Health Sciences 54. Silver: 150 / 112 / 67 / 74. Base domains are overwhelmingly natural science and biomedical (Social Sciences: 1 record in each set).
- Each positive also carries 3–5 relation mappings: 950 (gold) + 1,241 (silver) = 2,191 mappings, usable as explanation or structure-mapping targets.

## 6. Source processes, generated processes, and grouping (d)

**Provenance of each text**

| Text | Origin | Author |
|---|---|---|
| Base title (`source_subject`) | ProPara `PROMPT` of paragraph `source_id` | ProPara crowd workers (typos preserved, e.g. "What causs a volcano to erupt?") |
| Base paragraph (`source_paragraph`) | generated from the title + base-side relations | GPT-3.5 text-davinci-003 |
| Target title, field, relations | prompt 1 (one-shot; the example is electrical circuit → water pump) | GPT-3.5 text-davinci-003 |
| Target paragraph (`target_paragraph`) | generated from target title + target-side relations | GPT-3.5 text-davinci-003 |
| Challenging distractor | rewrite of the target paragraph | GPT-4 |
| Random distractor | original ProPara paragraph | ProPara crowd workers |

The paper's wording ("B, which is a paragraph from the ProPara dataset", App. A.5.1) could be read as saying that base paragraphs are ProPara text. They are not: `generate_analogy_candidates.py` calls GPT-3.5 for the base paragraph, and none of the 4,288 base paragraphs matches any ProPara paragraph after case/whitespace normalisation. Consequently the same ProPara title has many different base paragraphs.

**Identifiers**

- `source_id` = ProPara paragraph id (verified: every `source_subject` equals the ProPara title of its `source_id`).
- `source_subject` = topic. ProPara has 1–6 paragraphs per title (147 titles for 391 paragraphs), so the **topic-level group key is `source_subject`**, not `source_id`.
- No identifier exists for the target topic other than the free-text `target_subject`.

**How many bases, how many analogies per base**

| Scope | Distinct `source_id` | Distinct base topics (`source_subject`) | Positives per topic: median / mean / max | Positives per `source_id`: median / mean / max |
|---|---:|---:|---|---|
| Gold | 187 | 99 | 3 / 3.13 / 9 | 1 / 1.66 / 5 |
| Silver | 202 | 104 | 3 / 3.88 / 23 | 2 / 2.00 / 8 |
| Gold + silver | 277 | 126 | 4 / 5.66 / 31 | 2 / 2.57 / 9 |
| All 4,288 candidates | 389 | 146 | — | 4–12 (12 before filtering) |

Largest topics in gold + silver: "Describe the process of desalination" (31), "Describe how bacteria can cause disease." (24), "Describe how oxygen reaches cells in the body" (22), "How does oil get from the ground to a gas station?" (21), "Describe the life cycle of a frog" (20).

**Consequences for partitioning**

- Gold and silver share 77 base topics (347 of 403 silver records are on a topic that also appears in gold) and 112 `source_id` values; 44 target titles appear in both; 52 silver records have the same (base title, target title) as a gold record, with different generated text. Across gold + silver, 62 (base title, target title) pairs are used by more than one record (155 records; up to 6 each).
- Grouping by `source_subject` gives 126 groups (largest 4.3% of records). This is the minimum defensible grouping.
- Target titles also repeat across bases ("Describe the life cycle of a butterfly" is the target of 14 records) and 23 records have a target title that is also a base title. Linking records that share a base title *or* a target title gives 97–102 connected components, one of which holds 158 records (22%). A strict group split must keep that component on one side.

**Relation / mapping annotations supplied**

One free-text field, `relations`, per record: 3 mappings in 93% of records, 4 or 5 in the rest. Each mapping is `(entity1_base, verb_base, entity2_base) like (entity1_target, verb_target, entity2_target)`, i.e. two aligned subject–verb–object triples. The verb is identical on both sides in 88% of mappings (858/950 gold, 1,080/1,241 silver). The mappings are GPT-3.5 output; annotators were asked to judge them but they were never edited, and "dissimilar relations" is the most common reason for rejection (93% of unanimously rejected candidates). There is no separate entity-alignment table, no higher-order relations, and nothing for the distractors beyond the event lists described in §7.

## 7. Human validation and quality indicators (e), distractors (f)

### 7.1 Human validation

- **Annotators:** Amazon Mechanical Turk workers, native English speakers in the US; 7 of 12 passed a 10-item qualification; three workers per candidate; $0.5 per item; consent obtained and Hebrew University ethics approval (paper §3.2, App. A.4.2, Ethical Considerations). Worker ids are redacted.
- **What they saw and judged:** both paragraphs, both titles, both domains and the generated relations. They decided whether the paragraphs are analogous *and* the relations correct; if yes, close vs far analogy; if not, one or more reasons (dissimilar relations, misinformation, cyclic vs non-cyclic, other + free text). They were told to judge relational similarity as expressed in the texts and to ignore domain knowledge.
- **Agreement:** 78.6% of the 958 annotated candidates had unanimous votes (chance 25% according to the paper). No chance-corrected coefficient is reported, and per-annotator votes are not released (only the sum).
- **Which records are human-validated:** the 958 with a non-empty `sum_vote_analogy` in `mturk_data.csv` = gold positives (310) + gold disagreements (205) + gold further-inspection (443). Vote distribution: 0 → 443, 1 → 97, 2 → 108, 3 → 310. Nothing in the silver set was seen by annotators.
- **Confidence scores:** `sum_vote_analogy` (0–3) for the human side; `predicted_label` (0–3) for GPT-4, present only in the eight prediction batches and in `silver_set_annotators_disagreements.csv`. There are no probabilities. The silver positives file has no score at all.
- **Reliability of the GPT-4 label 3** (computed from the batch rows that also have human votes, n = 388): majority of annotators agreed in 79.6%; all three agreed in 62.6%. The label is also not fully repeatable: of 99 pairs that GPT-4 labelled more than once across batches, 11 received different labels. In the other direction, 20 of the 310 gold positives had been labelled 0 by GPT-4.
- **The predictions behind the silver set are not released.** The eight batch files cover mainly the human-annotated side (263 of the 310 gold positives). Only 5 of the 403 silver positives appear in them, each with label 2, so the label-3 predictions that define the silver set cannot be inspected or re-derived from the repo.
- **Sampling caveat:** annotators were shown mostly candidates predicted 0 or 3, so gold is not a random sample of candidates.
- **In-context examples:** 15 gold positives carry the `is_train` flag in `mturk_data.csv` (37 flagged rows in all; `auto_label_train.csv` flags 34, the paper says 30), i.e. they were candidates for the examples shown to the GPT-4 labeller.

### 7.2 Challenging distractors

- **Construction (paper §3.5, App. A.5):** GPT-4 lists the events of the analogous target in temporal order, picks two events where one must precede the other, swaps them, explains why the new order is illogical (prompt 1, one-shot, T=1.0), then writes a paragraph that follows the new order (prompt 2, five-shot, T≈0). First-order relations are kept; cause/effect and temporal order are broken. The same procedure was applied to random ProPara paragraphs for the Advanced multiple-choice setup.
- **Fields:** `distractor_target_paragraph` in the dataset files; the trace (`target_events_order`, `target_new_events_order`, `explanation`, `new_paragraph` with "[n]" markers) in `pipeline/distractors_generation/{gold,silver}_set_distractors/distractors.csv`; `random_distractor_target_paragraph` (310, gold only) in the Advanced multiple-choice file.
- **How many:** 310 gold + 403 silver, one per positive, all non-empty and distinct; none is identical to its analogous target.
- **What actually changed:** GPT-4 listed 3–9 events per target paragraph (most often 4). Exactly two positions changed in 160 gold / 169 silver records; three or more positions changed in 137 / 214; in 13 / 20 the events were reworded. Only 7 gold and 5 silver distractors are pure sentence permutations; the rest are rewritten (median word-type overlap with the target 0.70 gold, 0.67 silver).
- **Quality check by the authors:** 100 gold distractors were labelled by two team members and the labels are in `pipeline/distractors_generation/evaluation/100_samples_labeled_distractors.csv`: 80 good (order change correct and paragraph coherent), 10 on paragraphs with no dependent events (no valid distractor possible), 5 with a correct order change but an incoherent paragraph, 5 wrong on both counts. So about 80% of distractors (89% of the applicable ones) are valid. The 100 are all gold records and their text is identical to the released distractors. The other 210 gold and all 403 silver distractors are unchecked.
- **Surface artefact:** the rewriting prompt's examples use "Then… Afterward… Finally", and the output copies that. A sequencing cue word (Finally / After / Following / Then / Subsequently / Afterward) occurs in 93.2% of gold and 95.5% of silver distractors but in 5.2% and 6.2% of analogous targets. Every distractor also starts with a space and none contains a line break.
- **Scope of the negative label:** a challenging distractor is defined as a non-analogy **for its paired base only**. It was never judged against any other base.

### 7.3 Simple (random) distractors

- **Construction (`create_evaluation_data.py`):** a ProPara training paragraph drawn at random (seed 1) from those whose title differs from the base title; sentences joined with "\n". All 713 match a ProPara paragraph exactly.
- **Fields:** `random_target_paragraph` in the two `_w_random(s)` files; `random1/2/3_target_paragraph` in the Basic multiple-choice file (three per item, drawn separately from the dataset column).
- **How many:** 310 gold (213 distinct paragraphs) and 403 silver (261 distinct); a paragraph is reused up to 4 times; 147 paragraphs serve as randoms in both gold and silver.
- **Scope of the negative label:** non-analogy **for the paired base only**, and not guaranteed even there — the authors estimate that two ProPara paragraphs on different subjects are analogous in about 1% of cases (footnote 2). In 231 of 310 gold records and 317 of 403 silver records the random paragraph is on a topic that is the base topic of some other record in the same set, so it cannot be reused as a negative for other bases. In no record does the random paragraph have the same title as the base or the target.
- **Surface artefact:** random distractors are human-written lists of short sentences separated by line breaks; positives are GPT-3.5 prose. The fine-tuned FlanT5-small reached 96.1% on random negatives and 27.1% on challenging ones.

### 7.4 Other negatives in the repo

Human-rejected candidates (443 with 0 votes) and the 1/3- and 2/3-vote candidates are released, but the authors state they do **not** use them as negatives because the paragraphs may still be analogous when only the generated relations are faulty (paper §4).

## 8. Licensing and redistribution (g)

**Exact statements found**

| Where | Statement |
|---|---|
| Repo `LICENSE` (added 2024-03-18, commit `5d6b915` "Add MIT License to the project") | "MIT License / Copyright (c) 2024 Oren Sultan / Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software … The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software." GitHub reports the repo licence as MIT. |
| Repo READMEs | No licence statement. They say only: "We REDACTED from the code any information about the Workers of Amazon Mechanical Turk for anonymity." |
| `dataset_info.json` in the Arrow copy | `"license": ""`, `"citation": ""` (empty) |
| Paper | "We release data and code at https://github.com/orensul/ParallelPARC." No licence is named for ProPara-Logy. Ethical Considerations: "We used the ProPara dataset … taking 390 titles from its training set (allenai.org/data/propara)" with footnote 5: "https://github.com/allenai/propara (Apache-2.0 license, no explicit intended use)". |
| Paper PDF | "©2024 Association for Computational Linguistics". The ACL Anthology page states that materials published in or after 2016 are licensed under Creative Commons Attribution 4.0 International. |
| ProPara (`github.com/allenai/propara`) | `LICENSE` is the Apache License, Version 2.0 (retained copy, sha256 `c71d239df917…`). Its README names no separate data licence. |

**Reading of these, by use** (not legal advice)

| Use | Finding |
|---|---|
| Internal research use (fine-tuning, analysis) | Permitted by MIT and by Apache-2.0. No field-of-use or non-commercial restriction appears anywhere. |
| Publishing results, statistics, short quoted examples | Permitted; cite the NAACL 2024 paper, and ProPara (Dalvi et al., NAACL 2018) where random distractors or titles are involved. |
| Redistributing the original files | MIT permits it provided the copyright notice and permission notice accompany the copy. The ProPara-origin parts (`datasets/propara/*`, every `random*_target_paragraph`, every base title) fall under Apache-2.0, which requires passing on a copy of that licence and keeping notices. The ParallelPARC repo itself ships the ProPara files without the Apache licence text. |
| Redistributing a derived corpus (reformatted, filtered, merged) | Permitted by both licences on the same conditions (include the MIT notice; for ProPara-derived content include the Apache-2.0 licence and state that files were changed). |

**Uncertainties**

- The MIT text speaks of "software and associated documentation files". The data sit in the same repository and the paper says data and code are released there, so the natural reading is that MIT covers the data, but no document says so explicitly.
- The terms of the ProPara download page (`data.allenai.org/propara`) were not examined; only the GitHub licence was.
- All positive paragraphs, relations and challenging distractors are OpenAI model output (GPT-3.5, GPT-4). OpenAI's terms at generation time were not examined, and the copyright status of machine-generated text is unsettled.
- If the project intends to publish a derived training corpus, confirming the data licence with the authors would remove the first uncertainty.

## 9. Length statistics (h)

Words are whitespace-separated tokens after collapsing whitespace; characters likewise.

| Text | n | Words: min | median | p90 | p99 | max | Chars: min | median | p90 | p99 | max |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| gold source_paragraph (base) | 310 | 28 | 53 | 65.1 | 77 | 85 | 176 | 309.5 | 389.1 | 465.6 | 537 |
| gold target_paragraph (analogous) | 310 | 34 | 52 | 67 | 75.9 | 80 | 196 | 314 | 404 | 467.1 | 471 |
| gold distractor_target_paragraph | 310 | 26 | 49 | 63 | 75.6 | 79 | 175 | 306.5 | 388 | 451.8 | 482 |
| gold random_target_paragraph (ProPara) | 310 | 13 | 48 | 78 | 99.9 | 118 | 83 | 278 | 454.3 | 644 | 661 |
| gold relations | 310 | 21 | 25 | 32 | 43.9 | 48 | 146 | 205 | 257 | 317.4 | 339 |
| gold source_subject | 310 | 4 | 6 | 9 | 11 | 14 | 17 | 33 | 50 | 58.6 | 65 |
| gold target_subject | 310 | 4 | 7 | 9 | 11.9 | 14 | 19 | 38 | 56 | 68.9 | 74 |
| gold PAIR base + analogous target | 310 | 64 | 105 | 125.1 | 139 | 145 | 407 | 633 | 749.1 | 862 | 881 |
| gold PAIR base + distractor | 310 | 63 | 102 | 123 | 138.9 | 144 | 387 | 625.5 | 743.1 | 844 | 887 |
| gold PAIR base + random | 310 | 54 | 103 | 133.1 | 159.9 | 170 | 338 | 602.5 | 776.3 | 970.3 | 1017 |
| silver source_paragraph (base) | 403 | 31 | 53 | 68 | 80 | 90 | 183 | 313 | 401 | 477.9 | 504 |
| silver target_paragraph (analogous) | 403 | 32 | 54 | 69 | 86 | 97 | 201 | 322 | 415.6 | 523.9 | 606 |
| silver distractor_target_paragraph | 403 | 24 | 48 | 64.8 | 80 | 91 | 169 | 304 | 399 | 488 | 544 |
| silver random_target_paragraph (ProPara) | 403 | 15 | 48 | 81 | 116.9 | 128 | 94 | 268 | 472.6 | 662 | 756 |
| silver relations | 403 | 21 | 25 | 33 | 41 | 48 | 141 | 208 | 255.8 | 318.9 | 373 |
| silver source_subject | 403 | 4 | 6 | 9 | 11 | 13 | 17 | 35 | 50 | 59 | 76 |
| silver target_subject | 403 | 4 | 7 | 10 | 13 | 13 | 18 | 39 | 56 | 69 | 84 |
| silver PAIR base + analogous target | 403 | 70 | 107 | 130 | 154 | 173 | 413 | 644 | 780.8 | 953.5 | 1045 |
| silver PAIR base + distractor | 403 | 66 | 102 | 126 | 142 | 156 | 393 | 624 | 758.6 | 881.8 | 974 |
| silver PAIR base + random | 403 | 57 | 102 | 138.8 | 166 | 184 | 350 | 600 | 811.4 | 1005.7 | 1099 |
| gold+silver PAIR base + analogous target | 713 | 64 | 106 | 128.8 | 151 | 173 | 407 | 637 | 768.8 | 913.4 | 1045 |
| MC basic item (base + 4 candidates) | 310 | 188 | 259.5 | 312.1 | 361.8 | 419 | 1141 | 1518.5 | 1830.2 | 2153.7 | 2390 |
| MC advanced item (base + 4 candidates) | 310 | 164 | 264.5 | 325.2 | 393.9 | 405 | 1044 | 1570.5 | 1931.9 | 2408.2 | 2482 |
| instruction binary_prompt.txt | 1 | 233 | 233 | 233 | 233 | 233 | 1509 | 1509 | 1509 | 1509 | 1509 |
| instruction multiple_choice_prompt.txt | 1 | 274 | 274 | 274 | 274 | 274 | 1684 | 1684 | 1684 | 1684 | 1684 |

**Paragraphs per item:** a binary item has 2 paragraphs (base + one target). A multiple-choice item has 5 (base + 4 candidates) in both setups.

**T5 tokens.** The repo contains the authors' training set already tokenised with the FLAN-T5 tokenizer (same SentencePiece vocabulary as FLAN-T5-large), so exact counts could be recovered for the 806 silver training pairs without downloading a tokenizer (`scripts/07_tokens_from_cache.py`):

| Text (silver, exact T5 tokens) | n | min | median | p90 | p99 | max | mean |
|---|---:|---:|---:|---:|---:|---:|---:|
| Base paragraph | 403 | 38 | 70 | 89 | 107 | 121 | 71.3 |
| Analogous target paragraph | 403 | 43 | 71 | 92 | 112 | 138 | 72.6 |
| Random ProPara paragraph (negatives in the authors' train file) | 403 | 30 | 70 | 115 | 201 | 202 | 78.1 |
| Base + analogous target | 403 | 85 | 141 | 172 | 210 | 237 | 143.9 |
| Base + random target | 403 | 76 | 143 | 197 | 271 | 301 | 149.4 |
| Full input with the authors' 233-word instruction (338 tokens of overhead) | 806 | 414 | 480 | 521 | 581 | 639 | 484.6 |

- Measured ratio: 1.325 T5 tokens per word for GPT-generated paragraphs, 1.416 for ProPara paragraphs. Gold token counts were not measured; applying 1.325 to the gold word counts gives about 139 tokens (median) and about 192 (max) for a base + analogous-target pair.
- A positive pair fits in 256 tokens in every measured case. With the authors' full instruction, more than 10% of inputs exceed 512 tokens (p90 = 521), so a shorter instruction or `max_length` 640+ is needed.
- A multiple-choice item (base + 4 candidates) is 260–265 words at the median and up to 419 words; at 1.33–1.42 tokens per word that is roughly 350–375 tokens at the median and up to about 600, before any instruction (the authors' multiple-choice instruction is 274 words, roughly 390 tokens — estimate).

## 10. Overlap with our evaluation benchmarks (i)

All checks were read-only on files under `analogy_gold/data/raw/`. ProPara-Logy text compared: 9,893 distinct normalised paragraphs — every base and target paragraph of all 4,288 candidates, all challenging and random distractors, the distractors of random paragraphs, and all 391 ProPara paragraphs. Details: `out/06_overlap_details.txt`, `out/scan_mapping_hits.tsv`.

### 10.1 SCAN system mappings (`scan_analogies/data/SCAN_dataset.csv`: 451 rows, 65 mappings = 11 science + 54 metaphor)

Method: a record counts as a *title-level* coincidence when one SCAN domain term (with plural and a few synonyms) is in the base title and the other in the target title, in either direction. A *paragraph-level* hit (terms found only in the paragraph text) was treated as a lead for manual reading, because SCAN domain names such as "sound", "waves", "light" are ordinary words.

| SCAN mapping (target ← source) | Gold positives | Silver positives | Other candidates (not positives) | ProPara-Logy records |
|---|---:|---:|---:|---|
| respiration ← combustion (science) | 0 | **1** | 15 | silver `293How does a combustion engine work?` — base "What happens during respiration?" → target "How does a combustion engine work?". Its relations map glucose/oxygen → fuel/oxygen and carbon dioxide → exhaust; SCAN maps food → fuel, breathing → burning, oxygen → oxygen, carbon dioxide → carbon dioxide. |
| code ← virus (science; malware ← virus, replication ← reproduction, installation ← infection…) | 0 | **3** | 0 | silver `381How does a computer virus infect a computer?`, `834How does a computer virus infect a computer system?`, `834How does a computer virus infect a computer?` — base "How does a virus infect an animal?" |
| ideas ← seeds (metaphor) | 0 | 0 | 3 | e.g. "How do animals help plants disburse seeds?" → "How does human behavior influence the spread of ideas?" (0 votes) |
| poverty ← disease (metaphor) | 0 | 0 | 1 | "Describe how bacteria can cause disease." → "How can poverty lead to malnutrition?" |
| light ← sound (science) — same domain pairing, different content | 2 | 1 | — | gold `412…` and `413How does the human visual system work?`, silver `900How does the human visual system work?` — base "How does the human auditory system work?". These map ear → eye, cochlea → retina, auditory nerve → optic nerve; SCAN's light/sound mapping is about red/low, violet/high, bright/loud, lens/horn. Found by reading paragraph-level hits. |
| **All 65 mappings, title level** | **0** | **4** | 19 | |

- The other 60 mappings have no title-level coincidence. In particular **atom ← solar system, heat transfer ← water flow, planet ← projectile, gas molecules ← billiard balls, natural selection ← artificial selection, bacterial mutation ← slot machine and mind ← computer do not occur** as a base/target pair in any of the 4,288 candidates.
- Paragraph-level hits for "sounds ← waves" (11 gold, 16 silver) are all echolocation → sonar/radar records in which "sound waves" appears on both sides; they are not the SCAN sound ↔ water-wave mapping.
- Word level: among all candidates, 60 have one relation mapping that coincides with one SCAN word correspondence (e.g. pressure ↔ temperature, air ↔ water, food ↔ fuel); 2 are gold and 7 silver positives. None has two or more correspondences from the same SCAN mapping.
- Classic pairs named in the task that are not SCAN rows: no candidate pairs "heart" with "pump", "eye" with "camera", "brain" with "computer" or "electric(al) circuit" with "water flow/pump" in its titles. One non-positive candidate pairs cell with factory ("How are proteins synthesized in a cell?" → "How are machines manufactured in a factory?", no votes). The **electrical circuit ↔ water pump** analogy is not a dataset record (no base title mentions a circuit), but it is the one-shot example in both generation prompts and is described inside the binary and multiple-choice instructions. GPT-3.5 copied the example's target title, "How does a mechanical system of water pump works?", verbatim into 28 candidates: 1 gold positive (`588…`, base "Describe the lifecycle of a butterfly"), 2 silver positives (bases: plants obtaining water; kidneys), 6 unanimously rejected and 19 unlabelled. These pair the water pump with unrelated bases, not with circuits (`out/09d_prompt_leak.log`).

### 10.2 SCAN word-pair questions and other word-pair sets

ProPara-Logy has no word-pair items, but each relation mapping `(A, v, B) like (C, v, D)` can be read as A:B::C:D. 12,210 distinct quadruples from all candidates were compared with every question (stem + correct answer) in the files below, in both directions.

| Benchmark | Questions | Full analogy equals a ProPara-Logy quadruple | Stem word pair appears as an entity pair in some relation |
|---|---:|---:|---:|
| `relbert_analogy_questions/dataset/scan/{test,valid}.jsonl` | 1,794 | 0 | 34 |
| `…/sat/` | 374 | 0 | 9 |
| `…/u2/` | 252 | 0 | 4 |
| `…/u4/` | 480 | 0 | 5 |
| `…/google/` | 550 | 0 | 0 |
| `…/bats/` | 1,998 | 0 | 16 |
| `ekar_english/{train,validation,test}.json` | 1,248 | 0 | 20 |

The stem-pair matches are common-knowledge pairs (seed–plant, engine–car, pupa–butterfly) and mostly involve non-positive candidates. `relbert_scientific_and_creative_analogy/data.jsonl` (45 mappings: 11 science, 34 metaphor) was checked separately: all 45 are mappings of `SCAN_dataset.csv`, so §10.1 covers them.

### 10.3 ARN and AnaloBench paragraph texts

| Benchmark | Text units compared | Identical after case/whitespace normalisation | ProPara-Logy paragraph contained verbatim | Shared sentences (≥6 words) |
|---|---:|---:|---:|---:|
| ARN `arn_zenodo_11044026/arn.csv` (query narrative, both choices, proverb) | 4,380 | 0 | 0 | 0 |
| AnaloBench `analobench/AnaloBench-T1-{Full,Subset}-S1.csv` (sentence, whole options field, each option) | 16,800 | 0 | 0 | 0 |

### 10.4 Other notable points

- **StoryAnalogy** (also retained under `data/raw/story_analogy/`, checked as an extra): 6,941 of its 24,388 rows come from ProPara. 2,528 of the 2,590 distinct ProPara training sentences appear in StoryAnalogy, and all 713 random distractors contain at least one such sentence. If StoryAnalogy is also used for training, the random distractors duplicate its source sentences. Only 7 sentence coincidences involve GPT-generated ProPara-Logy text.
- ProPara-Logy's gold set is itself a published benchmark; training on gold rules out using it for evaluation later.

### 10.5 What could not be checked

- Paraphrase-level or semantic overlap (no embedding comparison was run); the checks are exact after case/whitespace normalisation, plus the term-matching described above. The SCAN title matching depends on a small hand-made synonym list (`scripts/06_overlap.py`), so a coincidence phrased with unlisted words could be missed. Paragraph-level hits for the 54 metaphor mappings (1 gold, 1 silver, 42 non-positive candidates) were counted but not each read.
- Retained sources not named in the task (`analogykb/`, `0001-nts_analogies.json`) were not compared.
- Whether GPT-3.5 reproduced text from any benchmark's underlying sources cannot be determined from the files.

## 11. Representative examples (j)

Values are shown exactly as stored (JSON-escaped, so `\n` is a line break in the file). Selection was by rule (`scripts/08_examples_policies.py`: first record in file order meeting the stated condition with a pair length of 85–100 words), not by quality.

#### Example 1 - GOLD, close analogy, with challenging distractor, random distractor and distractor-generation trace

Source file: `datasets/gold_test_set/gold_set_analogies_w_challenging_distractors_w_randoms.csv`. All 14 columns of the full gold file, then `sum_vote_analogy` from `gold_set_analogies.csv` and the GPT-4 trace columns from `pipeline/distractors_generation/gold_set_distractors/distractors.csv`.

```json
{
 "record": {
  "(unnamed index column)": "0",
  "sample_id": "7What causes an earthquake to occur?",
  "source_id": "7",
  "source_subject": "What causs a volcano to erupt?",
  "source_domain": "Natural Sciences",
  "target_domain": "Natural Sciences",
  "target_subject": "What causes an earthquake to occur?",
  "target_field": "Earth Sciences",
  "relations": "(magma, builds up, pressure) like (tectonic plates, builds up, tension)\n  (magma, forces, its way up) like (plates, forces, their way past each other)\n  (volcano, releases, heat) like (earthquake, releases, seismic waves)",
  "source_paragraph": "A volcano erupts when magma builds up pressure beneath the surface.\n  The pressure causes the magma to force its way up through the volcano, releasing heat in the process.\n  The combination of pressure and heat leads to the eruption of the volcano.",
  "target_paragraph": "An earthquake is caused by the tension that builds up between tectonic plates.\n  When the tension reaches a certain level, the plates are forced past one another, releasing seismic waves and causing an earthquake.\n  The seismic waves travel through the Earth and can be detected by seismographs.",
  "analogy_type": "close analogy",
  "distractor_target_paragraph": " Tension builds up between tectonic plates. Seismic waves are detected by seismographs before they are even released. As tension reaches a certain level, plates are forced past one another, releasing seismic waves. Then, an earthquake occurs. Finally, the seismic waves travel through the Earth.",
  "random_target_paragraph": "Plants start growing on or near the rocks.\nThe roots of the growing plants start to break up the rock.\nThe plant acids dissolve the rock.\nThe rock is broken down into smaller pieces.\nErosion begins."
 },
 "sum_vote_analogy (gold_set_analogies.csv)": "3.0",
 "distractor_trace": {
  "target_events_order": "[1]: Tension builds up between tectonic plates.\n [2]: Tension reaches a certain level and plates are forced past one another, releasing seismic waves.\n [3]: An earthquake occurs.\n [4]: The seismic waves travel through the Earth.\n [5]: Seismic waves are detected by seismographs.",
  "target_new_events_order": "[1]: Tension builds up between tectonic plates.\n [2]: Seismic waves are detected by seismographs.\n [3]: Tension reaches a certain level and plates are forced past one another, releasing seismic waves.\n [4]: An earthquake occurs.\n [5]: The seismic waves travel through the Earth.",
  "explanation": "By looking at INPUT_PARAGRAPH_ORDER, I found that \"[2]: Tension reaches a certain level and plates are forced past one another, releasing seismic waves.\" must happen before \"[5]: Seismic waves are detected by seismographs.\" because seismic waves can only be detected after they have been released due to the tension between tectonic plates. In the NEW_PARAGRAPH_ORDER, seismic waves are detected before they are even released, which is illogical.",
  "new_paragraph": " Tension builds up between tectonic plates. Seismic waves are detected by seismographs before they are even released. As tension reaches a certain level, plates are forced past one another, releasing seismic waves. Then, an earthquake occurs. Finally, the seismic waves travel through the Earth."
 }
}
```

#### Example 2 - GOLD, far analogy (natural-science base, social-science target)

Source file: `datasets/gold_test_set/gold_set_analogies_w_challenging_distractors_w_randoms.csv`. All 14 columns.

```json
{
 "(unnamed index column)": "75",
 "sample_id": "656Describe the lifecycle of a human",
 "source_id": "656",
 "source_subject": "Describe the lifecycle of a butterfly",
 "source_domain": "Natural Sciences",
 "target_domain": "Social Sciences",
 "target_subject": "Describe the lifecycle of a human",
 "target_field": "Social Sciences",
 "relations": "(caterpillar, develops, cocoon) like (infant, develops, childhood)\n  (adult, emerges, cocoon) like (teenager, emerges, adulthood)\n  (butterfly, reproduce, eggs) like (human, reproduce, offspring)",
 "source_paragraph": "The lifecycle of a butterfly begins when the caterpillar develops a cocoon.\n  Once the cocoon is complete, an adult butterfly emerges from it.\n  As an adult, the butterfly is able to reproduce and lay eggs.\n  The eggs, in turn, give rise to caterpillars, which will eventually develop a cocoon and the lifecycle begins anew.",
 "target_paragraph": "The lifecycle of a human begins as an infant, developing through childhood and emerging into adolescence. As a teenager, the individual begins to transition into adulthood. During this time, the human is capable of reproducing and creating offspring of their own.",
 "analogy_type": "far analogy",
 "distractor_target_paragraph": " The human lifecycle begins as an infant. During adulthood, the human is capable of reproducing and creating offspring of their own. After reaching adulthood, the individual then develops through childhood and emerges into adolescence. Finally, as a teenager, the individual begins to transition into adulthood.",
 "random_target_paragraph": "Get some seeds.\nPick a spot to plant them.\nDig a hole in the dirt.\nPut the seed in the hole.\nPour some water on the seed and hole.\nCover up the hole.\nPress down on it.\nSpray some plant food on it."
}
```

#### Example 3 - Multiple-choice ADVANCED item built from Example 2

Source file: `evaluation/models_evaluation/proparalogy/experiments/data_for_eval_random_distractor_multiple_choice_task.csv`. Four candidates: the analogous target, its challenging distractor, a random ProPara paragraph, and a GPT-4 distractor of that random paragraph. `ground_truth` is the position (C1-C4) of the analogous target in `shuffled_candidates`.

```json
{
 "(unnamed index column)": "75",
 "sample_id": "656Describe the lifecycle of a human",
 "source_paragraph": "The lifecycle of a butterfly begins when the caterpillar develops a cocoon.\n  Once the cocoon is complete, an adult butterfly emerges from it.\n  As an adult, the butterfly is able to reproduce and lay eggs.\n  The eggs, in turn, give rise to caterpillars, which will eventually develop a cocoon and the lifecycle begins anew.",
 "random_target_paragraph": "Get some seeds.\nPick a spot to plant them.\nDig a hole in the dirt.\nPut the seed in the hole.\nPour some water on the seed and hole.\nCover up the hole.\nPress down on it.\nSpray some plant food on it.",
 "random_distractor_target_paragraph": " First, get some seeds. Then, pick a spot to plant them. Pour some water on the seed and hole. After that, put the seed in the hole. Dig a hole in the dirt. Cover up the hole. Press down on it. Finally, spray some plant food on it.",
 "distractor_target_paragraph": " The human lifecycle begins as an infant. During adulthood, the human is capable of reproducing and creating offspring of their own. After reaching adulthood, the individual then develops through childhood and emerges into adolescence. Finally, as a teenager, the individual begins to transition into adulthood.",
 "analogous_target_paragraph": "The lifecycle of a human begins as an infant, developing through childhood and emerging into adolescence. As a teenager, the individual begins to transition into adulthood. During this time, the human is capable of reproducing and creating offspring of their own.",
 "shuffled_candidates": "[\" First, get some seeds. Then, pick a spot to plant them. Pour some water on the seed and hole. After that, put the seed in the hole. Dig a hole in the dirt. Cover up the hole. Press down on it. Finally, spray some plant food on it.\", \"Get some seeds.\\nPick a spot to plant them.\\nDig a hole in the dirt.\\nPut the seed in the hole.\\nPour some water on the seed and hole.\\nCover up the hole.\\nPress down on it.\\nSpray some plant food on it.\", \"The lifecycle of a human begins as an infant, developing through childhood and emerging into adolescence. As a teenager, the individual begins to transition into adulthood. During this time, the human is capable of reproducing and creating offspring of their own.\", \" The human lifecycle begins as an infant. During adulthood, the human is capable of reproducing and creating offspring of their own. After reaching adulthood, the individual then develops through childhood and emerges into adolescence. Finally, as a teenager, the individual begins to transition into adulthood.\"]",
 "analogy_type": "far analogy",
 "ground_truth": "C3"
}
```

#### Example 4 - SILVER positive, same broad domain (close/far label NOT supplied for silver), with both distractors and trace

Source file: `datasets/silver_training_set/silver_set_analogies_w_challenging_distractors_w_random.csv`. All 13 columns of the full silver file plus the GPT-4 trace columns from `pipeline/distractors_generation/silver_set_distractors/distractors.csv`. Note the single-line `relations` format used in silver files.

```json
{
 "record": {
  "(unnamed index column)": "7",
  "sample_id": "520Describe the metamorphosis of a butterfly",
  "source_id": "520",
  "source_subject": "Describe the life cycle of a fish",
  "source_domain": "Natural Sciences",
  "target_domain": "Natural Sciences",
  "target_subject": "Describe the metamorphosis of a butterfly",
  "target_field": "Entomology",
  "relations": "(fishes, lay, eggs) like (butterflies, lay, eggs). (fishes, hatch, larvae) like (butterflies, hatch, caterpillars). (fishes, develop, fins) like (butterflies, develop, wings). (fishes, molt, scales) like (butterflies, molt, cocoons)",
  "source_paragraph": "The life cycle of a fish begins with the laying of eggs. The eggs hatch and larvae emerge. As they develop, the larvae develop fins and scales. The larvae grow and eventually molt their scales. After molting, the fishes are mature and ready to reproduce.",
  "target_paragraph": "Butterflies lay eggs, which hatch into caterpillars. The caterpillars feed and grow until they are ready to transform. To complete their metamorphosis, they molt into a cocoon and develop wings. After a short time, the butterflies emerge from their cocoons with fully developed wings, ready to take flight.",
  "distractor_target_paragraph": " Butterflies lay eggs. After laying eggs, they molt into a cocoon and develop wings. While still in the cocoon, the caterpillars feed and grow until they are ready to transform. After the transformation, the eggs hatch into caterpillars. Finally, the butterflies emerge from their cocoons with fully developed wings, ready to take flight.",
  "random_target_paragraph": "Carbon dioxide enters the leaves through the stomates by diffusion.\nWater is transported to the leaves in the xylem.\nEnergy harvested through light reaction is stored by forming ATP.\nCarbon dioxide and energy from ATP are used to create sugar.\nOxygen exits the leaves through the stomata by diffusion.\nThe plant reuses the water or the water exits through the stomata as water vapor."
 },
 "distractor_trace": {
  "target_events_order": "[1]: Butterflies lay eggs.\n[2]: The eggs hatch into caterpillars.\n[3]: The caterpillars feed and grow until they are ready to transform.\n[4]: They molt into a cocoon and develop wings.\n[5]: The butterflies emerge from their cocoons with fully developed wings, ready to take flight.",
  "target_new_events_order": "[1]: Butterflies lay eggs.\n[2]: They molt into a cocoon and develop wings.\n[3]: The caterpillars feed and grow until they are ready to transform.\n[4]: The eggs hatch into caterpillars.\n[5]: The butterflies emerge from their cocoons with fully developed wings, ready to take flight.",
  "explanation": "In the INPUT_PARAGRAPH_ORDER, I noticed that \"[2]: The eggs hatch into caterpillars.\" must occur before \"[3]: The caterpillars feed and grow until they are ready to transform.\" since caterpillars must exist first before they can feed and grow. The same goes with \"[3]: The caterpillars feed and grow until they are ready to transform.\" and \"[4]: They molt into a cocoon and develop wings.\", caterpillars should reach a certain growth stage before they can undergo metamorphosis. Hence, swapping \"[2]: The eggs hatch into caterpillars.\" with \"[4]: They molt into a cocoon and develop wings.\" makes the new paragraph order illogical as in the new order, the caterpillars are supposedly undergoing metamorphosis (molt into a cocoon) before they even hatch from the eggs.",
  "new_paragraph": " Butterflies lay eggs. After laying eggs, they molt into a cocoon and develop wings. While still in the cocoon, the caterpillars feed and grow until they are ready to transform. After the transformation, the eggs hatch into caterpillars. Finally, the butterflies emerge from their cocoons with fully developed wings, ready to take flight."
 }
}
```

#### Example 5 - SILVER positive, cross-domain (natural-science/biomedical base, engineering target)

Source file: `datasets/silver_training_set/silver_set_analogies_w_challenging_distractors_w_random.csv`. All 13 columns.

```json
{
 "(unnamed index column)": "2",
 "sample_id": "316What happens during corrosion?",
 "source_id": "316",
 "source_subject": "What happens during weathering?",
 "source_domain": "Natural Sciences",
 "target_domain": "Engineering",
 "target_subject": "What happens during corrosion?",
 "target_field": "Chemical Engineering",
 "relations": "(temperature, accelerates, weathering) like (electrolyte, accelerates, corrosion). (rain, erodes, rock surface) like (acid, erodes, metal surface). (sunlight, weakens, rock composition) like (oxygen, weakens, metal composition)",
 "source_paragraph": "Weathering is the process of breaking down of rocks due to external forces. Temperature accelerates this process, as warmer temperatures cause the rock to expand and contract, causing it to crack. Additionally, rain erodes the rock surface and sunlight weakens the rock composition. All of these factors contribute to the process of weathering.",
 "target_paragraph": "Corrosion is a process that occurs when a metal is exposed to an electrolyte. The electrolyte accelerates corrosion by introducing electrons to the metal surface. This creates an acid that erodes the metal surface. In addition, oxygen weakens the metal composition, further contributing to the corrosion process.",
 "distractor_target_paragraph": " When a metal is exposed to an electrolyte, it creates an acid that erodes the metal surface. After the acid is created, the electrolyte accelerates corrosion by introducing electrons to the metal surface. Finally, oxygen weakens the metal composition, further contributing to the corrosion process.",
 "random_target_paragraph": "Put water in an ice cube tray.\nPut the ice cube tray in the freezer.\nWait 5 to 6 hours.\nTake the ice cube tray out of the freezer.\nBend the tray slightly to get the ice cubes out and into a drink."
}
```

#### Example 6 - Binary-task rows (one simple/random negative, one challenging negative)

Source file: `evaluation/models_evaluation/proparalogy/experiments/data_for_eval_balanced_shuffled_binary_task.csv`. Each binary row is (base, one target paragraph, label). All 310 gold positives are present; the 310 negatives are 155 random paragraphs and 155 challenging distractors, spread unevenly over the records: 81 gold records have no negative row, 148 have one and 81 have both.

```json
[
 {
  "(unnamed index column)": "717",
  "Unnamed: 0": "717",
  "sample_id": "925How does a water filtration system work?",
  "source_paragraph": "Lungs are vital organs that are responsible for respiration. They absorb oxygen from the air and then pass it through the alveoli and into the blood. The oxygen then diffuses into the blood, providing the body with oxygen to power its vital functions.",
  "target_paragraph": "Sound enters the ears of a person.\nThe sound hits a drum that is inside the ear.\nThe drum inside the ear converts the sound to electrical impulses.\nThe electrical impulses are sent to the brain.\nThe brain can decode the impulses into sound.",
  "ground_truth": "0",
  "type": "random"
 },
 {
  "(unnamed index column)": "703",
  "Unnamed: 0": "703",
  "sample_id": "41What causes a bridge to collapse?",
  "source_paragraph": "An earthquake is caused by the shifting of tectonic plates that make up the Earth's crust.\n  When these plates move, they can create a fault line that releases energy in the form of seismic waves that radiate through the Earth.\n  These seismic waves can be felt across a large area, causing the ground to shake and tremble.",
  "target_paragraph": " A bridge's structural supports shift. The weak points then cause the bridge to collapse if the strain is too great. After the collapse, stress radiates through the structure, creating weak points where the strain is released.",
  "ground_truth": "0",
  "type": "distractor"
 }
]
```

#### Example 7 - Human-REJECTED candidate (0 of 3 votes; "for further inspection")

Source file: `datasets/gold_set_candidates_for_further_inspection.csv`. In this file the column named `analogy_type` actually holds the annotators' rejection reasons (concatenated with " ; ").

```json
{
 "(unnamed index column)": "85",
 "sample_id": "31How does the formation of a tumor occur?",
 "source_id": "31",
 "source_subject": "How do caverns form?",
 "source_domain": "Natural Sciences",
 "target_domain": "Biomedical and Health Sciences",
 "target_subject": "How does the formation of a tumor occur?",
 "target_field": "Biomedical and Health Sciences",
 "relations": "(Rainfall, erodes, rock) like (Cancer cells, erodes, healthy tissue)\n (Gravity, carries, sediment) like (Blood vessels, carries, nutrients)\n (Pressure, builds, underground chambers) like (Metastasis, builds, malignant mass)",
 "source_paragraph": "Caverns form when rainfall erodes the rock of the Earth's surface.\n The erosion process is accelerated by gravity, which carries sediment away from the rock.\n Over time, this process creates underground chambers as the pressure builds.",
 "target_paragraph": "The formation of a tumor begins with the growth of cancer cells.\n These cells erode the healthy tissue around them and invade other areas of the body.\n Additionally, the blood vessels around the tumor carry nutrients to the cancer cells, which encourages their growth.\n If the cancer cells spread beyond the original site, this process is known as metastasis and builds a malignant mass.",
 "analogy_type": "not analogy - misinformation",
 "sum_vote_analogy": "0.0"
}
```

#### Example 8 - Annotator DISAGREEMENT (2 of 3 votes for analogy)

Source file: `datasets/gold_set_annotators_disagreements.csv`. `not_analogy_reasons` for this record is taken from `pipeline/human_validation_and_data_analysis/mturk_data.csv`.

```json
{
 "record": {
  "(unnamed index column)": "14",
  "sample_id": "11How does a mechanical system of sand dunes work?",
  "source_id": "11",
  "source_subject": "What happens during erosion by the ocean?",
  "source_domain": "Natural Sciences",
  "target_domain": "Engineering",
  "target_subject": "How does a mechanical system of sand dunes work?",
  "target_field": "Mechanical Engineering",
  "relations": "(ocean waves, erode, rocks) like (wind, erode, sand)\n (ocean currents, transport, sediment) like (air currents, transport, particles)\n (sediment, accumulate, shoreline) like (particles, accumulate, dunes)",
  "source_paragraph": "Ocean waves erode rocks, and ocean currents transport the sediment away from the eroded rocks. This sediment accumulates along the shoreline, creating beaches and other coastal features. The ocean's erosive power is responsible for reshaping the shoreline, slowly but steadily.",
  "target_paragraph": "A mechanical system of sand dunes is created when wind erodes sand particles from desert surfaces.\n This erosion creates air currents that transport the sand particles, causing them to accumulate in certain areas.\n The accumulation of sand particles in these areas leads to the formation of dunes.",
  "analogy_type": "far analogy",
  "sum_vote_analogy": "2.0"
 },
 "not_analogy_reasons (mturk_data.csv)": "not analogy - misinformation"
}
```

## 12. Usable training volume under defensible selection policies (k)

Token figures are content tokens for one pass (base + target), estimated at 1.325 T5 tokens per word (1.416 for ProPara text); instructions are extra.

| Policy | Positives | Base topics | Label quality | Pair examples: positives only / + challenging / + challenging + random | Est. content tokens per epoch (same three variants) |
|---|---:|---:|---|---|---|
| **A. Gold only** | 310 (186 close, 124 far) | 99 | all 3/3 human votes | 310 / 620 / 930 | 43k / 85k / 130k |
| **B. Gold + silver** (everything released as positive) | 713 | 126 | gold as above; silver: expect about 80% to pass a human majority and about 63% to be unanimous, i.e. roughly 320 (or 250) of the 403 | 713 / 1,426 / 2,139 | 101k / 199k / 302k |
| **C. Human-majority positives** (gold + the 108 two-vote records) | 418 (244 close, 174 far) | 116 | human majority; the 108 each carry at least one recorded issue | 418 positives only; distractors exist only for the 310 | 59k positives only |
| Silver only (the authors' training condition) | 403 | 104 | GPT-4 label only | 403 / 806 / 1,209 | 58k / 113k / 172k |

Points that apply to every policy:

- **"Silver above a confidence" is not available.** Silver positives are exactly the label-3 records and the file has no finer score. The only lower tier is label 2 (512 records in `silver_set_annotators_disagreements.csv`), for which the repo gives almost no human evidence (9 labelled cases).
- **Near-duplicate topics.** The 713 positives cover 620 distinct (base title, target title) pairs. Keeping one record per pair would leave 620.
- **Challenging distractors:** about 80% are valid by the authors' own check; nearly all carry the cue-word artefact (§7.2). Used as negatives without mitigation they mainly teach "contains *Finally/After*" → not analogous. Stripping or balancing the cue words, or generating a matched re-ordering for positives, would be needed before relying on them.
- **Random distractors** are separable by format alone (§7.3) and duplicate ProPara/StoryAnalogy text; they add little beyond what any in-batch negative gives. If in-batch negatives are drawn from other records instead, they must come from a different topic component (§6), because other targets of the same or a linked base topic are likely to be analogous too.
- **Partitioning:** split by `source_subject` at minimum (126 groups); a strict split by linked base/target titles has about 100 components with one of 158 records. Gold and silver must be pooled before splitting, since they share 77 topics.
- **Multiple-choice format:** 310 ready-made items per setup exist for gold only; silver has the ingredients for 403 Advanced-style items except the distractor of the random paragraph.
- **Scale in context:** even policy B is about 100k tokens of positive material per epoch — small enough that cost is not a constraint, and small enough that topic imbalance (the five largest topics hold 118 of 713 positives) will matter.

## 13. Problems encountered

- `git clone`, `curl` and `pip` needed the `full_network` permission. Creating the throwaway venv (`pandas`, `pyarrow`) took over three minutes.
- Installing `sentencepiece` into the throwaway venv hung twice and was abandoned (the hung `pip` was killed). Exact T5 token counts were instead recovered from the authors' tokenised Arrow cache (silver training pairs only); gold and multiple-choice token figures are estimates from word counts.
- Nothing was installed into the project's `.venv`; no file outside the two permitted locations was created or modified; no `git add`/`commit` was run. `git status` in `analogy_gold` shows nothing from `data/raw/parallelparc/`. It does show four untracked files that this work did not create or touch: `config/import_ekar_train.toml`, `config/import_training_sources.toml`, `scripts/aeh_item_correspondence.py`, and `scripts/training_corpus_candidates.py` (the last appeared while this audit was running).
- Two extra items beyond the listed procedure were added to `data/raw/parallelparc/documentation/`: the ACL Anthology `.bib` and the upstream ProPara `LICENSE`/`README.md`.
- `sample_id` is not unique and the three gold files differ in whitespace, so all joins in the scripts use the normalised (base paragraph, target paragraph) pair.

## 14. Reproducing the numbers

Run from `scripts/one_time/training_source_audit_20261204/parallelparc/` with `../venv/bin/python` (throwaway Python 3.11 venv with pandas 3.1.2 and pyarrow 26.0.1, needed by scripts 01, 02, 05 and 07 to read the Arrow files; everything else is standard library). Logs of the runs reported here are in `../out/*.log`.

| Script | Produces |
|---|---|
| `01_manifest.py` | `sha256.txt`, `file_inventory.tsv`; verifies retained files against the clone |
| `02_field_inventory.py`, `10_field_inventory_md.py` | `out/field_inventory.tsv`, `field_inventory.md`, table fragments |
| `03_structure.py` | §3, §5, §6: partitions, votes, grouping keys |
| `04_distractors_tasks.py` | §3.3, §7: distractors, task files, human-evaluation files |
| `05_verify_lengths_groups.py` | §3.4 re-computations, §9 word/character statistics (`out/length_stats.tsv`), connected components |
| `06_overlap.py`, `06b_overlap_followup.py`, `06c_relbert_scan_policyC.py` | §10; policy C counts |
| `07_tokens_from_cache.py` | §9 exact T5 token counts |
| `08_examples_policies.py` | §11 examples (`out/examples.md`), §12 volumes |
| `09_misc_checks.py`, `09b_silver_pred_check.py`, `09c_small_counts.py`, `09d_prompt_leak.py` | assorted counts quoted above |
| `11_build_findings.py` | assembles this file from `findings_template.md` and the fragments |

## Appendix A. Retained files

Paths are relative to `analogy_gold/data/raw/parallelparc/`. "Records" is CSV data rows (header excluded), JSON lines, Arrow rows, or ProPara paragraphs; blank for documentation, code and prompts. Full digests: `data/exports/training_source_audit/parallelparc/sha256.txt`.

| # | Relative path | Bytes | Records | sha256 (first 12) |
|---:|---|---:|---:|---|
| 1 | `documentation/2024.naacl-long.329.bib` | 785 |  | `0f791656924a` |
| 2 | `documentation/2024.naacl-long.329.pdf` | 3,863,955 |  | `d55365a510cb` |
| 3 | `documentation/allenai_propara/LICENSE` | 11,357 |  | `c71d239df917` |
| 4 | `documentation/allenai_propara/README.md` | 3,480 |  | `9116c16ba2fd` |
| 5 | `github_orensul_ParallelPARC/LICENSE` | 1,068 |  | `056f7eaa2bcf` |
| 6 | `github_orensul_ParallelPARC/README.md` | 679 |  | `c85f5583fcf1` |
| 7 | `github_orensul_ParallelPARC/datasets/README.md` | 1,259 |  | `ad330401932e` |
| 8 | `github_orensul_ParallelPARC/datasets/gold_set_annotators_disagreements.csv` | 224,073 | 205 | `562310d95ff0` |
| 9 | `github_orensul_ParallelPARC/datasets/gold_set_candidates_for_further_inspection.csv` | 521,624 | 443 | `7bc69115c639` |
| 10 | `github_orensul_ParallelPARC/datasets/gold_test_set/gold_set_analogies.csv` | 328,324 | 310 | `ecfee95115b8` |
| 11 | `github_orensul_ParallelPARC/datasets/gold_test_set/gold_set_analogies_w_challenging_distractors.csv` | 425,046 | 310 | `f80b448d77d7` |
| 12 | `github_orensul_ParallelPARC/datasets/gold_test_set/gold_set_analogies_w_challenging_distractors_w_randoms.csv` | 518,642 | 310 | `1982b96577d5` |
| 13 | `github_orensul_ParallelPARC/datasets/propara/grids.v1.train.json` | 268,339 | 391 | `6dc048d09c53` |
| 14 | `github_orensul_ParallelPARC/datasets/propara/grids.v1.train.tsv` | 295,751 | 391 | `7ed2c5e1fbb1` |
| 15 | `github_orensul_ParallelPARC/datasets/silver_set_annotators_disagreements.csv` | 1,659,857 | 1512 | `f6d7b6a3afaf` |
| 16 | `github_orensul_ParallelPARC/datasets/silver_set_candidates_for_further_inspection.csv` | 629,923 | 581 | `08a76d31152a` |
| 17 | `github_orensul_ParallelPARC/datasets/silver_training_set/silver_set_analogies.csv` | 426,339 | 403 | `d7d10367ff5e` |
| 18 | `github_orensul_ParallelPARC/datasets/silver_training_set/silver_set_analogies_w_challenging_distractors.csv` | 553,045 | 403 | `fb656ce57c3e` |
| 19 | `github_orensul_ParallelPARC/datasets/silver_training_set/silver_set_analogies_w_challenging_distractors_w_random.csv` | 676,146 | 403 | `7afe13a7ec1a` |
| 20 | `github_orensul_ParallelPARC/evaluation/README.md` | 568 |  | `9198ca408a27` |
| 21 | `github_orensul_ParallelPARC/evaluation/human_evaluation/README.md` | 617 |  | `4b95d96996b0` |
| 22 | `github_orensul_ParallelPARC/evaluation/human_evaluation/binary_task/README.md` | 928 |  | `1a25320265db` |
| 23 | `github_orensul_ParallelPARC/evaluation/human_evaluation/binary_task/eval_humans_binary_task.py` | 4,874 |  | `89e7f188fc0b` |
| 24 | `github_orensul_ParallelPARC/evaluation/human_evaluation/binary_task/mturk_for_eval_supervised.csv` | 28,233 | 40 | `8b36c1e33854` |
| 25 | `github_orensul_ParallelPARC/evaluation/human_evaluation/binary_task/mturk_for_eval_zero_shot.csv` | 72,190 | 100 | `9cfbacbf2431` |
| 26 | `github_orensul_ParallelPARC/evaluation/human_evaluation/binary_task/mturk_results_supervised.csv` | 78,155 | 120 | `becbe28fc07d` |
| 27 | `github_orensul_ParallelPARC/evaluation/human_evaluation/binary_task/mturk_results_zero_shot.csv` | 198,251 | 300 | `062eeddaff6f` |
| 28 | `github_orensul_ParallelPARC/evaluation/human_evaluation/multiple_choice/README.md` | 917 |  | `641c12ba7613` |
| 29 | `github_orensul_ParallelPARC/evaluation/human_evaluation/multiple_choice/eval_humans_mc.py` | 4,766 |  | `a6d573520af1` |
| 30 | `github_orensul_ParallelPARC/evaluation/human_evaluation/multiple_choice/eval_mc_advanced.csv` | 162,598 | 50 | `70f4c426d3b1` |
| 31 | `github_orensul_ParallelPARC/evaluation/human_evaluation/multiple_choice/eval_mc_basic.csv` | 83,870 | 25 | `a163f4a9511a` |
| 32 | `github_orensul_ParallelPARC/evaluation/human_evaluation/multiple_choice/mturk_results_mc_advanced.csv` | 249,624 | 150 | `dba895fd900c` |
| 33 | `github_orensul_ParallelPARC/evaluation/human_evaluation/multiple_choice/mturk_results_mc_basic.csv` | 130,441 | 75 | `de2c23c05ccd` |
| 34 | `github_orensul_ParallelPARC/evaluation/models_evaluation/ProParaLogy_models_zero_shot_exp.ipynb` | 31,924 |  | `5c7a85fadf73` |
| 35 | `github_orensul_ParallelPARC/evaluation/models_evaluation/README.md` | 1,226 |  | `bce39fe16b7b` |
| 36 | `github_orensul_ParallelPARC/evaluation/models_evaluation/create_evaluation_data.py` | 24,119 |  | `2cc1bc350477` |
| 37 | `github_orensul_ParallelPARC/evaluation/models_evaluation/proparalogy/README.md` | 1,455 |  | `f924bb404cf6` |
| 38 | `github_orensul_ParallelPARC/evaluation/models_evaluation/proparalogy/experiments/data_for_eval_balanced_shuffled_binary_task.csv` | 430,948 | 620 | `eaf64e2f098b` |
| 39 | `github_orensul_ParallelPARC/evaluation/models_evaluation/proparalogy/experiments/data_for_eval_random_candidates_multiple_choice_task.csv` | 892,610 | 310 | `c345906915ce` |
| 40 | `github_orensul_ParallelPARC/evaluation/models_evaluation/proparalogy/experiments/data_for_eval_random_distractor_multiple_choice_task.csv` | 931,206 | 310 | `7502ac366234` |
| 41 | `github_orensul_ParallelPARC/evaluation/models_evaluation/proparalogy/experiments_results/data_for_eval_balanced_shuffled_binary_task_few_shot_predictions_metadata.csv` | 3,936,466 | 620 | `60f06047857e` |
| 42 | `github_orensul_ParallelPARC/evaluation/models_evaluation/proparalogy/experiments_results/data_for_eval_balanced_shuffled_binary_task_predictions_metadata.csv` | 8,877,722 | 3100 | `a7d9a74e3a4b` |
| 43 | `github_orensul_ParallelPARC/evaluation/models_evaluation/proparalogy/experiments_results/data_for_eval_random_candidates_multiple_choice_task_predictions_metadata.csv` | 9,992,001 | 1550 | `579f232af3a9` |
| 44 | `github_orensul_ParallelPARC/evaluation/models_evaluation/proparalogy/experiments_results/data_for_eval_random_distractor_multiple_choice_task_predictions_metadata.csv` | 10,294,510 | 1550 | `a88629a30f57` |
| 45 | `github_orensul_ParallelPARC/evaluation/models_evaluation/proparalogy/experiments_results/flan_t5_xxl_zero_shot_vs_flan_t5_small_ft.csv` | 36,382 | 620 | `92a646d0aae7` |
| 46 | `github_orensul_ParallelPARC/evaluation/models_evaluation/proparalogy/prompts/GPT4_binary_prompt_mistakes_only.txt` | 4,967 |  | `8606c54128b9` |
| 47 | `github_orensul_ParallelPARC/evaluation/models_evaluation/proparalogy/prompts/binary_prompt.txt` | 1,511 |  | `d5d11622ca6e` |
| 48 | `github_orensul_ParallelPARC/evaluation/models_evaluation/proparalogy/prompts/multiple_choice_prompt.txt` | 1,688 |  | `f3495707f439` |
| 49 | `github_orensul_ParallelPARC/evaluation/models_evaluation/proparalogy_fine_tune_flanT5Small/README.md` | 776 |  | `b5d5619af70b` |
| 50 | `github_orensul_ParallelPARC/evaluation/models_evaluation/proparalogy_fine_tune_flanT5Small/binary_prompt.txt` | 1,511 |  | `d5d11622ca6e` |
| 51 | `github_orensul_ParallelPARC/evaluation/models_evaluation/proparalogy_fine_tune_flanT5Small/datasets/annotated_dataset.hf/cache-531c342c3d2463b9.arrow` | 2,549,808 | 806 | `4a06e6fb59a7` |
| 52 | `github_orensul_ParallelPARC/evaluation/models_evaluation/proparalogy_fine_tune_flanT5Small/datasets/annotated_dataset.hf/cache-c52dcb7db75701fe.arrow` | 2,549,808 | 806 | `178d6e4ce0b8` |
| 53 | `github_orensul_ParallelPARC/evaluation/models_evaluation/proparalogy_fine_tune_flanT5Small/datasets/annotated_dataset.hf/data-00000-of-00001.arrow` | 570,104 | 806 | `816a8c2c48cb` |
| 54 | `github_orensul_ParallelPARC/evaluation/models_evaluation/proparalogy_fine_tune_flanT5Small/datasets/annotated_dataset.hf/dataset_info.json` | 409 |  | `1a1b0910a120` |
| 55 | `github_orensul_ParallelPARC/evaluation/models_evaluation/proparalogy_fine_tune_flanT5Small/datasets/annotated_dataset.hf/state.json` | 248 |  | `59dad1d8ae0e` |
| 56 | `github_orensul_ParallelPARC/evaluation/models_evaluation/proparalogy_fine_tune_flanT5Small/fine_tuning_results.csv` | 35,093 | 620 | `156d040cb615` |
| 57 | `github_orensul_ParallelPARC/evaluation/models_evaluation/proparalogy_fine_tune_flanT5Small/flan_t5_ft.py` | 9,637 |  | `92caf25362de` |
| 58 | `github_orensul_ParallelPARC/evaluation/models_evaluation/proparalogy_fine_tune_flanT5Small/test_sets/gold_test_-1_samples_test.jsonl` | 482,234 | 620 | `c4afd4a0b1f8` |
| 59 | `github_orensul_ParallelPARC/evaluation/models_evaluation/proparalogy_fine_tune_flanT5Small/train_samples/annotated_data.jsonl` | 625,543 | 806 | `a24a7bf53d96` |
| 60 | `github_orensul_ParallelPARC/pipeline/README.md` | 770 |  | `b7e459c6f17f` |
| 61 | `github_orensul_ParallelPARC/pipeline/analogy_candidates_generation/README.md` | 677 |  | `f50c427ab21d` |
| 62 | `github_orensul_ParallelPARC/pipeline/analogy_candidates_generation/analogy_candidates_dataset/GPT3_analogies_propara_topics_relations_filtered.csv` | 4,422,166 | 4288 | `8e305e5c4941` |
| 63 | `github_orensul_ParallelPARC/pipeline/analogy_candidates_generation/analogy_candidates_dataset/GPT3_analogies_propara_topics_relations_mappings.csv` | 4,786,601 | 4668 | `ced7e074e2d3` |
| 64 | `github_orensul_ParallelPARC/pipeline/analogy_candidates_generation/generate_analogy_candidates.py` | 9,353 |  | `30783c8deac7` |
| 65 | `github_orensul_ParallelPARC/pipeline/analogy_candidates_generation/prompts/GPT3_find_analogy_relations.txt` | 1,017 |  | `ce1ece55cfcb` |
| 66 | `github_orensul_ParallelPARC/pipeline/analogy_candidates_generation/prompts/GPT3_generate_paragraphs.txt` | 739 |  | `20198d9b43f4` |
| 67 | `github_orensul_ParallelPARC/pipeline/auto_labeling/README.md` | 315 |  | `61c7d89e5a6c` |
| 68 | `github_orensul_ParallelPARC/pipeline/auto_labeling/auto_label_data/auto_label_train.csv` | 4,654,678 | 4286 | `9ff56d62ba6e` |
| 69 | `github_orensul_ParallelPARC/pipeline/auto_labeling/auto_label_data/cache/predictions_A_merged_random_chatgpt_rules_multi_label_test_indices_0_3_less_2_2905_gpt4.csv` | 3,788 | 3 | `a9cd263b8b25` |
| 70 | `github_orensul_ParallelPARC/pipeline/auto_labeling/auto_label_data/shuffled_data_for_prediction_2905.csv` | 4,364,183 | 3996 | `57a78aca84d2` |
| 71 | `github_orensul_ParallelPARC/pipeline/auto_labeling/run_auto_labeling.py` | 8,564 |  | `e5935a5739ae` |
| 72 | `github_orensul_ParallelPARC/pipeline/distractors_generation/README.md` | 1,372 |  | `e591ea28eb5c` |
| 73 | `github_orensul_ParallelPARC/pipeline/distractors_generation/evaluation/100_samples_labeled_distractors.csv` | 280,572 | 125 | `e4bce1c3a4c5` |
| 74 | `github_orensul_ParallelPARC/pipeline/distractors_generation/example_20_distractor_for_random_in_validation_set - results.csv` | 106,189 | 310 | `e122165b7517` |
| 75 | `github_orensul_ParallelPARC/pipeline/distractors_generation/example_20_distractor_for_random_in_validation_set.csv` | 71,369 | 310 | `a85fee19ba76` |
| 76 | `github_orensul_ParallelPARC/pipeline/distractors_generation/generate_different_sequence_of_events_distractor.py` | 3,444 |  | `800d6e435349` |
| 77 | `github_orensul_ParallelPARC/pipeline/distractors_generation/generate_distractors.py` | 1,682 |  | `e17dc21e0bd7` |
| 78 | `github_orensul_ParallelPARC/pipeline/distractors_generation/gold_set_distractors/distractors.csv` | 780,059 | 310 | `e8575691635f` |
| 79 | `github_orensul_ParallelPARC/pipeline/distractors_generation/prompts/few_shot_generate_new_paragraph.txt` | 3,330 |  | `c6a65fbe15d0` |
| 80 | `github_orensul_ParallelPARC/pipeline/distractors_generation/prompts/one_shot_events_new_order.txt` | 1,950 |  | `6da82d5ab141` |
| 81 | `github_orensul_ParallelPARC/pipeline/distractors_generation/silver_set_distractors/distractors.csv` | 1,014,223 | 403 | `e7881ca2338f` |
| 82 | `github_orensul_ParallelPARC/pipeline/human_validation_and_data_analysis/README.md` | 1,140 |  | `4b9fe522a29d` |
| 83 | `github_orensul_ParallelPARC/pipeline/human_validation_and_data_analysis/annotation_process_results.py` | 1,263 |  | `9794116da572` |
| 84 | `github_orensul_ParallelPARC/pipeline/human_validation_and_data_analysis/auto_labeling_evaluation.py` | 5,088 |  | `3e1dda55c2e4` |
| 85 | `github_orensul_ParallelPARC/pipeline/human_validation_and_data_analysis/auto_labeling_predictions/predictions_batch_1.csv` | 109,706 | 100 | `f366eafed860` |
| 86 | `github_orensul_ParallelPARC/pipeline/human_validation_and_data_analysis/auto_labeling_predictions/predictions_batch_2.csv` | 280,853 | 259 | `e3cf6e2271be` |
| 87 | `github_orensul_ParallelPARC/pipeline/human_validation_and_data_analysis/auto_labeling_predictions/predictions_batch_3.csv` | 217,168 | 200 | `b6335c4e0def` |
| 88 | `github_orensul_ParallelPARC/pipeline/human_validation_and_data_analysis/auto_labeling_predictions/predictions_batch_4.csv` | 329,937 | 300 | `02fc57086316` |
| 89 | `github_orensul_ParallelPARC/pipeline/human_validation_and_data_analysis/auto_labeling_predictions/predictions_batch_5.csv` | 328,475 | 300 | `a18aeefc9f7e` |
| 90 | `github_orensul_ParallelPARC/pipeline/human_validation_and_data_analysis/auto_labeling_predictions/predictions_batch_6.csv` | 329,261 | 300 | `7870fbf2e54a` |
| 91 | `github_orensul_ParallelPARC/pipeline/human_validation_and_data_analysis/auto_labeling_predictions/predictions_batch_7.csv` | 325,963 | 300 | `db9fc874fe22` |
| 92 | `github_orensul_ParallelPARC/pipeline/human_validation_and_data_analysis/auto_labeling_predictions/predictions_batch_8.csv` | 107,731 | 100 | `2343d62e9ecf` |
| 93 | `github_orensul_ParallelPARC/pipeline/human_validation_and_data_analysis/data_analysis.py` | 3,988 |  | `3f5abe00e69c` |
| 94 | `github_orensul_ParallelPARC/pipeline/human_validation_and_data_analysis/mturk_data.csv` | 4,735,092 | 4288 | `2638ccb322b6` |
| | **94 files** | **81,002,336** | | |

## Appendix B. Columns of every data file

`∅` marks a column that is entirely empty in that file. Per-field types, counts and examples are in `field_inventory.md`.

| Data file | Records | Columns / fields (in file order) |
|---|---:|---|
| `datasets/gold_set_annotators_disagreements.csv` | 205 | `<unnamed:0>`, `sample_id`, `source_id`, `source_subject`, `source_domain`, `target_domain`, `target_subject`, `target_field`, `relations`, `source_paragraph`, `target_paragraph`, `analogy_type`, `sum_vote_analogy` |
| `datasets/gold_set_candidates_for_further_inspection.csv` | 443 | `<unnamed:0>`, `sample_id`, `source_id`, `source_subject`, `source_domain`, `target_domain`, `target_subject`, `target_field`, `relations`, `source_paragraph`, `target_paragraph`, `analogy_type`, `sum_vote_analogy` |
| `datasets/gold_test_set/gold_set_analogies.csv` | 310 | `<unnamed:0>`, `sample_id`, `source_id`, `source_subject`, `source_domain`, `target_domain`, `target_subject`, `target_field`, `relations`, `source_paragraph`, `target_paragraph`, `analogy_type`, `sum_vote_analogy` |
| `datasets/gold_test_set/gold_set_analogies_w_challenging_distractors.csv` | 310 | `<unnamed:0>`, `sample_id`, `source_id`, `source_subject`, `source_domain`, `target_domain`, `target_subject`, `target_field`, `relations`, `source_paragraph`, `target_paragraph`, `analogy_type`, `distractor_target_paragraph` |
| `datasets/gold_test_set/gold_set_analogies_w_challenging_distractors_w_randoms.csv` | 310 | `<unnamed:0>`, `sample_id`, `source_id`, `source_subject`, `source_domain`, `target_domain`, `target_subject`, `target_field`, `relations`, `source_paragraph`, `target_paragraph`, `analogy_type`, `distractor_target_paragraph`, `random_target_paragraph` |
| `datasets/propara/grids.v1.train.json` | 391 | `para_id`, `sentence_texts`, `participants`, `states` |
| `datasets/propara/grids.v1.train.tsv` | 7233 | `<grid lines>` |
| `datasets/silver_set_annotators_disagreements.csv` | 1512 | `<unnamed:0>`, `sample_id`, `source_id`, `source_subject`, `source_domain`, `target_domain`, `target_subject`, `target_field`, `relations`, `source_paragraph`, `target_paragraph`, `analogy_type`∅, `predicted_label` |
| `datasets/silver_set_candidates_for_further_inspection.csv` | 581 | `<unnamed:0>`, `sample_id`, `source_id`, `source_subject`, `source_domain`, `target_domain`, `target_subject`, `target_field`, `relations`, `source_paragraph`, `target_paragraph` |
| `datasets/silver_training_set/silver_set_analogies.csv` | 403 | `<unnamed:0>`, `sample_id`, `source_id`, `source_subject`, `source_domain`, `target_domain`, `target_subject`, `target_field`, `relations`, `source_paragraph`, `target_paragraph` |
| `datasets/silver_training_set/silver_set_analogies_w_challenging_distractors.csv` | 403 | `<unnamed:0>`, `sample_id`, `source_id`, `source_subject`, `source_domain`, `target_domain`, `target_subject`, `target_field`, `relations`, `source_paragraph`, `target_paragraph`, `distractor_target_paragraph` |
| `datasets/silver_training_set/silver_set_analogies_w_challenging_distractors_w_random.csv` | 403 | `<unnamed:0>`, `sample_id`, `source_id`, `source_subject`, `source_domain`, `target_domain`, `target_subject`, `target_field`, `relations`, `source_paragraph`, `target_paragraph`, `distractor_target_paragraph`, `random_target_paragraph` |
| `evaluation/human_evaluation/binary_task/mturk_for_eval_supervised.csv` | 40 | `<unnamed:0>`, `Unnamed: 0`, `sample_id`, `source_paragraph`, `target_paragraph`, `type`, `ground_truth`, `id` |
| `evaluation/human_evaluation/binary_task/mturk_for_eval_zero_shot.csv` | 100 | `<unnamed:0>`, `sample_id`, `source_paragraph`, `target_paragraph`, `type`, `ground_truth`, `Unnamed: 0`, `Unnamed: 0.1`, `id` |
| `evaluation/human_evaluation/binary_task/mturk_results_supervised.csv` | 120 | `<unnamed:0>`, `Unnamed: 0`, `WorkerId`, `source_paragraph`, `target_paragraph`, `prediction` |
| `evaluation/human_evaluation/binary_task/mturk_results_zero_shot.csv` | 300 | `<unnamed:0>`, `Unnamed: 0`, `WorkerId`, `source_paragraph`, `target_paragraph`, `prediction` |
| `evaluation/human_evaluation/multiple_choice/eval_mc_advanced.csv` | 50 | `<unnamed:0>`, `Unnamed: 0`, `sample_id`, `source_paragraph`, `random_target_paragraph`, `random_distractor_target_paragraph`, `distractor_target_paragraph`, `analogous_target_paragraph`, `candidates_paragraphs`, `analogy_type`, `ground_truth`, `first_paragraph` |
| `evaluation/human_evaluation/multiple_choice/eval_mc_basic.csv` | 25 | `<unnamed:0>`, `sample_id`, `source_paragraph`, `random1_target_paragraph`, `random2_target_paragraph`, `random3_target_paragraph`, `analogous_target_paragraph`, `candidates_paragraphs`, `analogy_type`, `ground_truth`, `first_paragraph` |
| `evaluation/human_evaluation/multiple_choice/mturk_results_mc_advanced.csv` | 150 | `<unnamed:0>`, `WorkerId`, `sample_id`, `candidates_paragraphs`, `first_paragraph`, `answer` |
| `evaluation/human_evaluation/multiple_choice/mturk_results_mc_basic.csv` | 75 | `<unnamed:0>`, `WorkerId`, `sample_id`, `candidates_paragraphs`, `first_paragraph`, `answer` |
| `evaluation/models_evaluation/proparalogy/experiments/data_for_eval_balanced_shuffled_binary_task.csv` | 620 | `<unnamed:0>`, `Unnamed: 0`, `sample_id`, `source_paragraph`, `target_paragraph`, `ground_truth`, `type` |
| `evaluation/models_evaluation/proparalogy/experiments/data_for_eval_random_candidates_multiple_choice_task.csv` | 310 | `<unnamed:0>`, `sample_id`, `source_paragraph`, `random1_target_paragraph`, `random2_target_paragraph`, `random3_target_paragraph`, `analogous_target_paragraph`, `shuffled_candidates`, `analogy_type`, `ground_truth` |
| `evaluation/models_evaluation/proparalogy/experiments/data_for_eval_random_distractor_multiple_choice_task.csv` | 310 | `<unnamed:0>`, `sample_id`, `source_paragraph`, `random_target_paragraph`, `random_distractor_target_paragraph`, `distractor_target_paragraph`, `analogous_target_paragraph`, `shuffled_candidates`, `analogy_type`, `ground_truth` |
| `evaluation/models_evaluation/proparalogy/experiments_results/data_for_eval_balanced_shuffled_binary_task_few_shot_predictions_metadata.csv` | 620 | `<unnamed:0>`, `Unnamed: 0.1`, `Unnamed: 0`, `sample_id`, `source_paragraph`, `target_paragraph`, `ground_truth`, `type`, `model`, `prediction`, `prediction_index`, `prompt`, `response` |
| `evaluation/models_evaluation/proparalogy/experiments_results/data_for_eval_balanced_shuffled_binary_task_predictions_metadata.csv` | 3100 | `<unnamed:0>`, `Unnamed: 0.1`, `Unnamed: 0`, `sample_id`, `source_paragraph`, `target_paragraph`, `ground_truth`, `type`, `model`, `prediction`, `prediction_index`, `prompt`, `response` |
| `evaluation/models_evaluation/proparalogy/experiments_results/data_for_eval_random_candidates_multiple_choice_task_predictions_metadata.csv` | 1550 | `<unnamed:0>`, `Unnamed: 0`, `sample_id`, `source_paragraph`, `random1_target_paragraph`, `random2_target_paragraph`, `random3_target_paragraph`, `analogous_target_paragraph`, `shuffled_candidates`, `analogy_type`, `ground_truth`, `model`, `prediction`, `prediction_index`, `prompt`, `response` |
| `evaluation/models_evaluation/proparalogy/experiments_results/data_for_eval_random_distractor_multiple_choice_task_predictions_metadata.csv` | 1550 | `<unnamed:0>`, `Unnamed: 0`, `sample_id`, `source_paragraph`, `random_target_paragraph`, `random_distractor_target_paragraph`, `distractor_target_paragraph`, `analogous_target_paragraph`, `shuffled_candidates`, `analogy_type`, `ground_truth`, `model`, `prediction`, `prediction_index`, `prompt`, `response` |
| `evaluation/models_evaluation/proparalogy/experiments_results/flan_t5_xxl_zero_shot_vs_flan_t5_small_ft.csv` | 620 | `sample_id`, `type`, `flan_t5_xxl_zero_shot_prediction`, `flan_t5_small_ft_prediction`, `ground_truth` |
| `evaluation/models_evaluation/proparalogy_fine_tune_flanT5Small/datasets/annotated_dataset.hf/cache-531c342c3d2463b9.arrow` | 806 | `sample_id`, `source_paragraph`, `target_paragraph`, `ground_truth`, `input_ids`, `attention_mask`, `labels` |
| `evaluation/models_evaluation/proparalogy_fine_tune_flanT5Small/datasets/annotated_dataset.hf/cache-c52dcb7db75701fe.arrow` | 806 | `sample_id`, `source_paragraph`, `target_paragraph`, `ground_truth`, `input_ids`, `attention_mask`, `labels` |
| `evaluation/models_evaluation/proparalogy_fine_tune_flanT5Small/datasets/annotated_dataset.hf/data-00000-of-00001.arrow` | 806 | `sample_id`, `source_paragraph`, `target_paragraph`, `ground_truth` |
| `evaluation/models_evaluation/proparalogy_fine_tune_flanT5Small/fine_tuning_results.csv` | 620 | `sample_id`, `type`, `predictions`, `ground_truth` |
| `evaluation/models_evaluation/proparalogy_fine_tune_flanT5Small/test_sets/gold_test_-1_samples_test.jsonl` | 620 | `sample_id`, `source_paragraph`, `target_paragraph`, `ground_truth`, `type` |
| `evaluation/models_evaluation/proparalogy_fine_tune_flanT5Small/train_samples/annotated_data.jsonl` | 806 | `sample_id`, `source_paragraph`, `target_paragraph`, `ground_truth` |
| `pipeline/analogy_candidates_generation/analogy_candidates_dataset/GPT3_analogies_propara_topics_relations_filtered.csv` | 4288 | `source_id`, `source_subject`, `source_domain`, `target_domain`, `target_subject`, `target_field`, `relations`, `source_paragraph`, `target_paragraph` |
| `pipeline/analogy_candidates_generation/analogy_candidates_dataset/GPT3_analogies_propara_topics_relations_mappings.csv` | 4668 | `source_id`, `source_subject`, `source_domain`, `target_domain`, `target_subject`, `target_field`, `relations`, `source_paragraph`, `target_paragraph` |
| `pipeline/auto_labeling/auto_label_data/auto_label_train.csv` | 4286 | `sample_id`, `source_id`, `source_subject`, `source_domain`, `target_domain`, `target_subject`, `target_field`, `relations`, `source_paragraph`, `target_paragraph`, `isAnalogy(0-3)`, `analogy type`, `not analogy reasons`, `is_train` |
| `pipeline/auto_labeling/auto_label_data/cache/predictions_A_merged_random_chatgpt_rules_multi_label_test_indices_0_3_less_2_2905_gpt4.csv` | 3 | `Unnamed: 0`, `sample_id`, `source_id`, `source_subject`, `source_domain`, `target_domain`, `target_subject`, `target_field`, `relations`, `source_paragraph`, `target_paragraph`, `sum_vote_analogy`∅, `analogy_type`∅, `not_analogy_reasons`∅, `is_train`∅, `count_annotations`∅, `idx`, `predicted_label` |
| `pipeline/auto_labeling/auto_label_data/shuffled_data_for_prediction_2905.csv` | 3996 | `<unnamed:0>`, `sample_id`, `source_id`, `source_subject`, `source_domain`, `target_domain`, `target_subject`, `target_field`, `relations`, `source_paragraph`, `target_paragraph`, `sum_vote_analogy`∅, `analogy_type`∅, `not_analogy_reasons`∅, `is_train`∅, `count_annotations`∅ |
| `pipeline/distractors_generation/evaluation/100_samples_labeled_distractors.csv` | 125 | `<unnamed:0>`, `sample_id`, `source_id`, `source_subject`, `source_domain`, `target_domain`, `target_subject`, `target_field`, `relations`, `source_paragraph`, `target_paragraph`, `target_events_order`, `sum_vote_analogy`, `analogy_type`, `not_analogy_reasons`∅, `is_train`, `count_annotations`∅, `target_new_events_order`, `explanation`, `new paragraph`, `is_change_order_correct`, `coherent new paragraph`, `can't apply distractor`, `sum_is_change_order_correct`, `sum_coherent_new_paragraph`, `sum_can't_apply_distractor` |
| `pipeline/distractors_generation/example_20_distractor_for_random_in_validation_set - results.csv` | 310 | `<unnamed:0>`, `Unnamed: 0.1`, `Unnamed: 0`, `sample_id`, `source_paragraph`, `random1_target_paragraph`, `random2_target_paragraph`, `distractor_target_paragraph`, `analogous_target_paragraph`, `shuffled_candidates`, `analogy_type`, `ground_truth`, `random_paragraph`, `random_events_order`, `explanation`, `new_paragraph`, `random_new_events_order` |
| `pipeline/distractors_generation/example_20_distractor_for_random_in_validation_set.csv` | 310 | `<unnamed:0>`, `Unnamed: 0`, `sample_id`, `source_paragraph`, `random1_target_paragraph`, `random2_target_paragraph`, `distractor_target_paragraph`, `analogous_target_paragraph`, `shuffled_candidates`, `analogy_type`, `ground_truth`, `random_paragraph`, `random_events_order`∅, `explanation`∅, `new_paragraph`∅, `random_new_events_order`∅ |
| `pipeline/distractors_generation/gold_set_distractors/distractors.csv` | 310 | `<unnamed:0>`, `sample_id`, `source_id`, `source_subject`, `source_domain`, `target_domain`, `target_subject`, `target_field`, `relations`, `source_paragraph`, `target_paragraph`, `analogy_type`, `target_events_order`, `target_new_events_order`, `explanation`, `new_paragraph` |
| `pipeline/distractors_generation/silver_set_distractors/distractors.csv` | 403 | `<unnamed:0>`, `Unnamed: 0.1`, `Unnamed: 0`, `sample_id`, `source_id`, `source_subject`, `source_domain`, `target_domain`, `target_subject`, `target_field`, `relations`, `source_paragraph`, `target_paragraph`, `target_events_order`, `target_new_events_order`, `new_paragraph`, `explanation` |
| `pipeline/human_validation_and_data_analysis/auto_labeling_predictions/predictions_batch_1.csv` | 100 | `sample_id`, `source_id`, `source_subject`, `source_domain`, `target_domain`, `target_subject`, `target_field`, `relations`, `source_paragraph`, `target_paragraph`, `isAnalogy(0-3)`∅, `analogy type`∅, `not analogy reasons`∅, `is_train`∅, `idx`, `predicted_label` |
| `pipeline/human_validation_and_data_analysis/auto_labeling_predictions/predictions_batch_2.csv` | 259 | `sample_id`, `source_id`, `source_subject`, `source_domain`, `target_domain`, `target_subject`, `target_field`, `relations`, `source_paragraph`, `target_paragraph`, `isAnalogy(0-3)`∅, `analogy type`∅, `not analogy reasons`∅, `is_train`∅, `idx`, `predicted_label` |
| `pipeline/human_validation_and_data_analysis/auto_labeling_predictions/predictions_batch_3.csv` | 200 | `Unnamed: 0`, `sample_id`, `source_id`, `source_subject`, `source_domain`, `target_domain`, `target_subject`, `target_field`, `relations`, `source_paragraph`, `target_paragraph`, `sum_vote_analogy`∅, `analogy_type`∅, `not_analogy_reasons`∅, `is_train`∅, `count_annotations`∅, `idx`, `predicted_label` |
| `pipeline/human_validation_and_data_analysis/auto_labeling_predictions/predictions_batch_4.csv` | 300 | `Unnamed: 0`, `sample_id`, `source_id`, `source_subject`, `source_domain`, `target_domain`, `target_subject`, `target_field`, `relations`, `source_paragraph`, `target_paragraph`, `sum_vote_analogy`∅, `analogy_type`∅, `not_analogy_reasons`∅, `is_train`∅, `count_annotations`∅, `idx`, `predicted_label` |
| `pipeline/human_validation_and_data_analysis/auto_labeling_predictions/predictions_batch_5.csv` | 300 | `Unnamed: 0`, `sample_id`, `source_id`, `source_subject`, `source_domain`, `target_domain`, `target_subject`, `target_field`, `relations`, `source_paragraph`, `target_paragraph`, `sum_vote_analogy`∅, `analogy_type`∅, `not_analogy_reasons`∅, `is_train`∅, `count_annotations`∅, `idx`, `predicted_label` |
| `pipeline/human_validation_and_data_analysis/auto_labeling_predictions/predictions_batch_6.csv` | 300 | `Unnamed: 0`, `sample_id`, `source_id`, `source_subject`, `source_domain`, `target_domain`, `target_subject`, `target_field`, `relations`, `source_paragraph`, `target_paragraph`, `sum_vote_analogy`∅, `analogy_type`∅, `not_analogy_reasons`∅, `is_train`∅, `count_annotations`∅, `idx`, `predicted_label` |
| `pipeline/human_validation_and_data_analysis/auto_labeling_predictions/predictions_batch_7.csv` | 300 | `Unnamed: 0`, `sample_id`, `source_id`, `source_subject`, `source_domain`, `target_domain`, `target_subject`, `target_field`, `relations`, `source_paragraph`, `target_paragraph`, `sum_vote_analogy`∅, `analogy_type`∅, `not_analogy_reasons`∅, `is_train`∅, `count_annotations`∅, `idx`, `predicted_label` |
| `pipeline/human_validation_and_data_analysis/auto_labeling_predictions/predictions_batch_8.csv` | 100 | `Unnamed: 0`, `sample_id`, `source_id`, `source_subject`, `source_domain`, `target_domain`, `target_subject`, `target_field`, `relations`, `source_paragraph`, `target_paragraph`, `sum_vote_analogy`∅, `analogy_type`∅, `not_analogy_reasons`∅, `is_train`∅, `count_annotations`∅, `idx`, `predicted_label` |
| `pipeline/human_validation_and_data_analysis/mturk_data.csv` | 4288 | `sample_id`, `source_id`, `source_subject`, `source_domain`, `target_domain`, `target_subject`, `target_field`, `relations`, `source_paragraph`, `target_paragraph`, `sum_vote_analogy`, `analogy_type`, `not_analogy_reasons`, `is_train`, `count_annotations` |
