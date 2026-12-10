# StoryAnalogy as prospective training material: acquisition and audit

> Detailed working notes of the audit of 2026-12-04, kept for reference. The summary, and what was decided, is in `../training_source_audit.md`. The temporary clones, downloaded pages and Python environments the notes mention were not kept; the retained files under `data/raw/` and the scripts are.

Acquisition date: 2026-12-04. Auditor scratch area: `data/exports/training_source_audit/story_analogy/`.
Retained originals: `analogy_gold/data/raw/story_analogy/` (git-ignored, byte-for-byte as published, not edited).

## 0. Bottom line

1. **The data is what the paper says in size and shape.** One CSV, 24,388 story pairs, five columns (`s1`, `s2`, `entity`, `relation`, `domain`), every row crowd-rated. The Hugging Face and GitHub copies are byte-identical. A 360-question multiple-choice file exists only on GitHub.
2. **The `wordanalogy` domain (7,503 pairs, 31%) must not be used for training in this project.** Its stories were generated from the SAT, U2, U4 and SCAN word-analogy questions, which are our evaluation benchmarks. The stories spell out the correct answer: for 87% of SAT test questions (294 of 337) one row contains the stem pair in one story and the correct answer pair in the other. Figures for U2, U4 and SCAN test are 88%, 85% and 84%. Wrong answer choices almost never match (1, 2 and 4 questions for SAT, U2, U4).
3. **No story-text overlap with ARN or AnaloBench** was found (0 exact, 0 normalized, 0 near-duplicates). Two ARN proverbs occur as phrases inside two `conceptnet` stories.
4. **There are no identifiers of any kind**: no pair ID, no seed ID, no source-story ID, no split column. The authors' train/validation/test split (20,388 / 2,000 / 2,000 by the paper's description) is not released and cannot be recovered from row order.
5. **Group leakage is real in `propara`**: source stories are overlapping two-sentence windows of the same paragraphs, so 6,773 of 6,908 distinct `propara` source stories share a sentence with another one. I built a group-ID table for partitioning.
6. **Licence is MIT on both hosts**, but the authors' right to license the embedded upstream text (ROCStories, ProPara, benchmark-derived stories) is not documented. Internal research use is low risk; redistribution of text carries uncertainty.
7. **Leak-safe usable volume**: about 2,000 pairs (strict far-analogy), 6,300 pairs (balanced) or 10,500 pairs (relational-only), depending on policy (section 13).

## 1. Acquisition and provenance

| Source | URL | Commit SHA | Commit date (UTC) | Branch |
|---|---|---|---|---|
| Hugging Face dataset repo | https://huggingface.co/datasets/JoeyCheng/story_analogy | `d70152d3847927e15a2e741ee0c6839fcfc4cc89` | 2024-04-13T07:08:00Z ("Upload StoryAnalogy.csv") | main |
| GitHub repo | https://github.com/loginaway/StoryAnalogy | `32ddf0e560d2d52af55e3c43bba6ee5aebdbefc3` | 2025-01-04T06:20:30Z ("Updated reference and data") | main |
| Paper PDF | https://aclanthology.org/2023.emnlp-main.706.pdf | n/a (downloaded 2026-12-04, HTTP 200) | PDF created 2023-12-06 | n/a |

Clones are in `data/exports/training_source_audit/story_analogy/clones/`. Both working trees were clean after cloning. Neither repository uses LFS for its data files.

### Retained files (`analogy_gold/data/raw/story_analogy/`)

| Relative path | sha256 (first 16) | Bytes | Records |
|---|---|---:|---:|
| `huggingface_JoeyCheng_story_analogy/StoryAnalogy.csv` | `a74f1799ec6eec32` | 5,418,292 | 24,388 rows + header |
| `huggingface_JoeyCheng_story_analogy/README.md` | `ce93544274067ffe` | 2,011 | n/a |
| `github_loginaway_StoryAnalogy/src/data/StoryAnalogy.csv` | `a74f1799ec6eec32` | 5,418,292 | 24,388 rows + header |
| `github_loginaway_StoryAnalogy/src/data/storyanalogy_multiple_choice.json` | `17d17bb054857084` | 274,224 | 360 questions |
| `github_loginaway_StoryAnalogy/README.md` | `7a860ea355411cf7` | 3,266 | n/a |
| `github_loginaway_StoryAnalogy/LICENSE` | `e21f13d295cd883d` | 1,070 | n/a |
| `github_loginaway_StoryAnalogy/raw/2310.12874.pdf` (arXiv version) | `8a73d198ead61cf9` | 2,100,224 | n/a |
| `github_loginaway_StoryAnalogy/raw/Poster - StoryAnalogy Deriving Story-level Analogies from Large Language Models to Unlock Analogical Understanding.pdf` | `affd82fd1f27a52c` | 1,613,308 | n/a |
| `github_loginaway_StoryAnalogy/raw/Analogy.png` | `b52fb76574e46d3f` | 176,560 | n/a |
| `github_loginaway_StoryAnalogy/raw/Analogy.pdf` | `8605c17c64d60fd6` | 265,918 | n/a |
| `documentation/2023.emnlp-main.706.pdf` | `bbe7471bc9cd8a98` | 1,985,595 | 20 pages |

Total: 11 files, 17,258,760 bytes. Full hashes are in `sha256.txt`; sizes and record counts are in `sha256_sizes.tsv`.

Left out: `.git` folders, the GitHub `.gitignore` (3,125 bytes) and the Hugging Face `.gitattributes` (2,307 bytes). The GitHub repository contains no model or experiment code, despite the README saying "dataset and code"; nothing else was omitted.

## 2. Configurations, files, splits and counts

| Item | Finding |
|---|---|
| Hugging Face configurations | One (`default`), per the datasets-server API |
| Hugging Face splits | One (`train`), 24,388 rows, 5 columns |
| Data files | `StoryAnalogy.csv` (both hosts, identical); `storyanalogy_multiple_choice.json` (GitHub only, added 2025-01-04) |
| Reported size | Paper: 24,388 pairs. File: 24,388 data rows. **Verified.** |
| Per-domain counts | `wordanalogy` 7,503; `propara` 6,941; `conceptnet` 5,034; `rocstories` 4,910. These match the paper's 7.5K / 6.9K / 5.0K / 4.9K. |
| File format | UTF-8, LF line endings, no BOM, no embedded newlines, no empty cells |

The Hugging Face card's own metadata says `size_categories: 1K<n<10K`, which is wrong for 24,388 rows.

## 3. Source-field inventory

### `StoryAnalogy.csv` (flat, no nested fields)

| Field | Type | Non-empty | Distinct | Example values | Meaning |
|---|---|---:|---:|---|---|
| `s1` | string | 24,388 | 24,355 | "Viruses put genetic material into the animal. Animal cells can become cancer." | Source story. Undocumented in the card and README; inferred from the paper. |
| `s2` | string | 24,388 | 24,386 | "Germs are spread among people. People can become ill." | Target story. Undocumented; inferred. |
| `entity` | decimal as string, 0.0 to 3.0 | 24,388 | 31 | `1.0`, `2.0`, `1.2`, `0.3333333333333333` | Mean crowd entity similarity (EntSim). Undocumented; inferred. |
| `relation` | decimal as string, 0.0 to 3.0 | 24,388 | 31 | `2.0`, `3.0`, `2.2`, `2.6666666666666665` | Mean crowd relational similarity (RelSim). Undocumented; inferred. |
| `domain` | string | 24,388 | 4 | `wordanalogy`, `propara`, `conceptnet`, `rocstories` | Source of the pair. Undocumented; inferred. |

Neither the dataset card nor the README describes any column. The mapping to the paper's concepts is my inference, supported by the paper's Table 1 examples, which I found in the file with matching scores (for example row 6020: paper 0.6 / 1.8, file 0.6 / 1.8).

Fields that do **not** exist: pair ID, seed or source ID, split, the analogy score α, per-annotator ratings, the "poor quality" flag, generation paradigm, seed word pair.

### `storyanalogy_multiple_choice.json` (array of 360 objects)

| Field | Type | Non-empty | Distinct | Example | Meaning |
|---|---|---:|---:|---|---|
| `source` | string | 360 | 360 | "The brain integrates signals from nerves. Consciousness arises from these signals." | Query story. Undocumented; inferred. |
| `choices` | list of 4 strings | 1,440 items | 1,355 items | (see section 12) | Candidate stories. Undocumented; inferred. |
| `answer` | integer 0 to 3 | 360 | 4 | counts: 0→95, 1→77, 2→83, 3→105 | 0-based index of the correct choice. Undocumented; verified: it always points at the `target` choice. |
| `types` | list of 4 strings, parallel to `choices` | 1,440 items | 3 | `target` 360, `noun` 360, `random` 720 | Role of each choice. Undocumented; inferred from the paper's "Target / Hard / Easy". Every question has exactly 1 target, 1 noun, 2 random. |

## 4. How the pairs were constructed

All pairs are LLM-assisted; none is a fully human-authored analogy pair. Statements below are from the paper (section 2.2, appendix A.1) unless marked as checked.

| Domain | Pairs | Source story `s1` | Target story `s2` |
|---|---:|---|---|
| `propara` | 6,941 | Excerpt from the ProPara process paragraphs (human-written) | Generated by `text-davinci-003`, few-shot |
| `rocstories` | 4,910 | Excerpt from ROCStories (human-written) | Generated by `text-davinci-003`, few-shot |
| `wordanalogy` | 7,503 | Generated by `text-davinci-003` from a word-analogy pair | Generated in the same call |
| `conceptnet` | 5,034 | Generated by `text-davinci-003` from ConceptNet word pairs sharing a relation | Generated in the same call |

- Word-analogy seeds: SAT (Turney et al. 2003), U2, U4 and SCAN (Czinczoll et al. 2022). Google and BATS were deliberately excluded. A footnote cites `huggingface.co/datasets/relbert/analogy_questions`.
- Prompting used 28 expert-written seed analogies as demonstrations. None of the seed pairs printed in the paper's Table 8 that I probed occurs in the CSV as a pair (some seed source texts recur with different, generated targets), so the seeds appear not to be part of the released data.
- For word-pair domains the authors also ran a second prompt that asks for "similar keywords" and a story that "does not have to be similar", to obtain high-entity-similarity pairs. Which rows came from which prompt is not recorded.
- 142 pairs flagged "poor quality" by annotators were removed before release.

**Checked against upstream ProPara** (official `grids.v1` train/dev/test, 488 paragraphs, fetched from `allenai/propara` at commit `51a3cccb`): 2,631 of 6,941 `propara` source stories are exactly two adjacent sentences of an official paragraph (487 of 488 paragraphs used; 2,110 from train, 229 from dev, 292 from test). **4,096 `propara` source stories contain no sentence from the official 488 paragraphs.** They read like the same kind of process text, but their origin is unknown. No `s2` matches official ProPara text.

**Not checked**: `rocstories` source stories against the ROCStories corpus (not available locally; access is by request form).

## 5. Human judgments

| Aspect | Finding |
|---|---|
| Scores in the file | `entity` (EntSim) and `relation` (RelSim), both on a 0 to 3 scale |
| Analogy score α | Not in the file. Paper defines α = RelSim / EntSim, computed as RelSim / (1 + EntSim). I derived it for the statistics below. |
| Annotators | Amazon Mechanical Turk. 158 workers qualified for EntSim and 80 for RelSim. The paper states 5 annotators per similarity per pair. |
| Aggregation | Arithmetic mean of worker ratings |
| Human vs automatic | All 24,388 pairs carry crowd scores. No automatically assigned scores. |
| Agreement (paper) | Fleiss' kappa on binarized ratings: 47% EntSim, 42% RelSim (1,000 instances, 3 annotations). Crowd-expert Spearman: 64.7% EntSim, 69.9% RelSim (200 instances). |

The file does not fully match "5 annotators": every score is a multiple of 1/3, 1/4 or 1/5. At least 5,565 `entity` values (23%) and 4,911 `relation` values (20%) can only be means of 3 or 4 ratings. The reason (probably removal of disqualified workers' ratings) is undocumented.

### Distributions in the file

| Bin | EntSim pairs | RelSim pairs | α pairs |
|---|---:|---:|---:|
| [0.0, 0.5) | 718 | 264 | 2,165 |
| [0.5, 1.0) | 4,257 | 1,091 | 14,852 |
| [1.0, 1.5) | 9,034 | 4,165 | 6,798 |
| [1.5, 2.0) | 4,769 | 4,855 | 545 |
| [2.0, 2.5) | 4,249 | 6,941 | 27 |
| [2.5, 3.0] | 1,361 | 7,072 | 1 |

| Score | p05 | p25 | median | p75 | p95 | mean | max |
|---|---:|---:|---:|---:|---:|---:|---:|
| EntSim | 0.50 | 1.00 | 1.40 | 1.80 | 2.50 | 1.41 | 3.0 |
| RelSim | 0.80 | 1.50 | 2.00 | 2.60 | 3.00 | 1.99 | 3.0 |
| α | 0.38 | 0.67 | 0.83 | 1.00 | 1.36 | 0.84 | 2.6 |

| Domain | EntSim mean / median | RelSim mean / median | α median |
|---|---|---|---:|
| `propara` | 1.23 / 1.20 | 2.27 / 2.40 | 1.04 |
| `rocstories` | 2.12 / 2.00 | 2.53 / 2.67 | 0.82 |
| `wordanalogy` | 1.30 / 1.20 | 1.69 / 1.75 | 0.75 |
| `conceptnet` | 1.13 / 1.00 | 1.53 / 1.60 | 0.71 |

EntSim and RelSim are positively correlated (Pearson 0.50). Splitting both at the scale midpoint 1.5: 9,402 pairs are analogy-like (high RelSim, low EntSim), 9,466 are literal-similarity-like (both high), 4,607 are low on both, 913 are mere-appearance-like. `rocstories` is 91% literal-similarity-like (4,484 of 4,910): its targets are mostly name and object swaps.

## 6. Pairs, seeds and groups (for partitioning)

- **No group, seed or source identifier exists.**
- Exact duplicates: 0 duplicate pairs. 33 `s1` texts are used twice (all `propara`); 2 `s2` texts are used twice. No text appears as both `s1` and `s2`. Distinct `s1`: 24,355; distinct `s2`: 24,386.
- Whole-text sharing therefore gives 24,353 groups (24,318 singletons, 35 two-row groups).
- **Sentence-level sharing is the real issue.** `propara` source stories are sliding two-sentence windows over paragraphs, so adjacent windows share a sentence: 6,773 of 6,908 distinct `propara` `s1` share a sentence with another `s1`. The other domains barely do (`rocstories` 84, `conceptnet` 76, `wordanalogy` 16).
- Linking rows that share a story text or an `s1` sentence of at least 4 words gives **19,214 groups**: 17,713 singletons, 1,202 of size 2 to 5, 287 of size 6 to 20, 12 of size 21 to 73. `propara` collapses to 1,858 groups.
- For the 2,631 `propara` rows traceable to official ProPara, the paragraph ID is recoverable (2 to 10 rows per paragraph, median 5).
- **Hidden seed groups in `wordanalogy` and `conceptnet`**: several rows can come from one seed word pair (for example 492 rows match 327 SAT questions). These groups cannot be fully reconstructed.

Group tables for a group-aware train/validation split: `out/03_group_ids.tsv` (row, domain, text group, text-or-sentence group) and `out/09_propara_paragraph_groups.tsv`.

## 7. Multiple-choice material and the authors' splits

- **A ready-made MCQ file exists** (360 questions, GitHub only). There is no construction script in the repository.
- Composition: 120 questions each from `propara`, `conceptnet`, `wordanalogy`. `rocstories` was excluded by the authors for low quality.
- Every question links to a CSV row: 186 use `s1` as source and `s2` as answer; 174 are reversed. They rest on 319 distinct CSV rows (41 rows are used in both directions).
- Selection criterion: the paper says EntSim < 1.0 and RelSim > 2.0. In the file all 360 satisfy EntSim ≤ 1.0 and RelSim ≥ 2.0, but only 117 satisfy the strict version. The released file therefore used inclusive thresholds.
- Distractors (paper section 3.2, appendix A.3): two random stories ("easy") and one "hard" story retrieved by high cosine similarity of noun GloVe embeddings with under 50% token overlap. Checked: all distractors are other CSV stories from the same domain as the question, drawn from both `s1` and `s2` pools.
- Reuse inside the MCQ set: 82 choice texts appear in more than one question; 104 sources also appear as a choice elsewhere; 6 "noun" distractors share a full sentence with their source.
- 1,247 CSV rows share a story text with some MCQ question in any role.
- Reported accuracy (paper Table 4): humans 85.7%, random 25%, models between 26% and 48% (FlanT5-xxl highest).

**Authors' splits.** The paper says 500 pairs per domain were sampled for test and 500 per domain for validation, which implies 2,000 / 2,000 / 20,388. **The split is not released.** I found no trace of it in row order (domains are interleaved throughout).

**Authors' fine-tuning.** They fine-tuned FlanT5-xl and FlanT5-xxl for generation with the template `Write an analogy for story 1.\n \nStory 1: {}\nStory 2:`, and evaluated on 40 test source stories with crowd ratings. Which training pairs were used (all, or a score-filtered subset), and the hyperparameters, are not stated. FLAN-T5-large was not used. For the contrastive RoBERTa model they used positives with EntSim ≤ 1.0 and RelSim ≥ 2.0.

## 8. Quality-selection criteria and surviving pairs

| Criterion | `propara` | `rocstories` | `wordanalogy` | `conceptnet` | All |
|---|---:|---:|---:|---:|---:|
| RelSim ≥ 1.5 | 6,177 | 4,810 | 5,079 | 2,802 | 18,868 |
| RelSim ≥ 2.0 | 5,128 | 4,482 | 2,924 | 1,479 | 14,013 |
| RelSim ≥ 2.4 | 3,650 | 3,378 | 1,120 | 477 | 8,625 |
| RelSim ≥ 2.5 | 3,140 | 3,169 | 549 | 214 | 7,072 |
| RelSim ≥ 2.75 | 2,231 | 2,021 | 155 | 71 | 4,478 |
| RelSim = 3.0 | 1,150 | 1,373 | 25 | 11 | 2,559 |
| EntSim ≤ 1.0 | 2,869 | 93 | 3,024 | 2,783 | 8,769 |
| EntSim < 2.0 | 6,355 | 1,259 | 6,488 | 4,676 | 18,778 |
| RelSim ≥ 2.0 and EntSim ≤ 1.0 (authors' positives) | 1,713 | 62 | 715 | 521 | 3,011 |
| RelSim > 2.0 and EntSim < 1.0 (paper's MCQ wording) | 650 | 4 | 170 | 134 | 958 |
| RelSim ≥ 2.0 and EntSim ≤ 1.5 | 3,685 | 354 | 1,511 | 924 | 6,474 |
| RelSim ≥ 2.0 and EntSim < 2.0 | 4,601 | 1,015 | 2,245 | 1,241 | 9,102 |
| RelSim ≥ 2.4 and EntSim < 2.0 | 3,196 | 606 | 777 | 362 | 4,941 |
| RelSim ≥ 2.0 and RelSim − EntSim ≥ 1.0 | 3,875 | 707 | 1,152 | 720 | 6,454 |
| α ≥ 1.0 and RelSim ≥ 2.0 | 3,898 | 711 | 1,163 | 728 | 6,500 |
| α ≥ 1.25 and RelSim ≥ 2.0 | 1,681 | 55 | 292 | 213 | 2,241 |

Contrast material, if negatives are wanted: RelSim ≤ 1.0 gives 2,848 pairs; literal similarity (both ≥ 2.5) gives 1,036, of which 921 are `rocstories`; mere appearance (RelSim < 1.5, EntSim ≥ 1.5) gives 913.

Any threshold that asks for low entity similarity removes almost all of `rocstories`. Any threshold on RelSim alone keeps about 4,500 `rocstories` pairs that are near-paraphrases rather than analogies.

## 9. Licensing and redistribution

**Exact statements found**

| Place | Statement |
|---|---|
| Hugging Face card (YAML front matter) | `license: mit`. No licence text in the card body. |
| GitHub `LICENSE` | "MIT License. Copyright (c) 2023 Jiayang Cheng", standard MIT text. GitHub's API also reports MIT. |
| Both READMEs | A "License" badge that links to `github.com/LFhase/PAIR/blob/main/LICENSE`, an unrelated repository. This looks like a template leftover. |
| Paper | No dataset licence. Says code and data are released on GitHub; the ethics statement says the authors "rigorously followed the data usage policy". The paper itself is CC BY 4.0 (ACL Anthology policy for 2016 onward). |
| arXiv copy in the GitHub repo | The arXiv listing shows arXiv's non-exclusive distribution licence, not a Creative Commons licence. |

**Upstream sources**

| Upstream | Licence finding | Certainty |
|---|---|---|
| ProPara | `allenai/propara` repository is Apache-2.0. A separate dataset licence was not found. | Medium |
| ROCStories | Distributed through an access form; the page says the dataset "is free to everyone" and states no licence or redistribution terms. | Unknown |
| ConceptNet 5 | CC BY-SA 4.0 (attribution and share-alike). Whether share-alike reaches LLM stories written from word pairs is unclear. | Licence certain; applicability uncertain |
| SAT analogy questions | No open licence known to me; not verified in this audit. | Unknown |
| U2 / U4 (englishforeveryone.org) | Site notice: reproduction or duplication on other websites and commercial use are "strictly prohibited". The `relbert/analogy_questions` README claims CC-BY-NC-4.0 for its resources; its Hugging Face tag says `other`. | Conflicting |
| SCAN | MIT (retained `scan_analogies/LICENSE`). | Certain |
| `text-davinci-003` output | Terms not examined. | Unknown |

**Reading by use**

| Use | Assessment |
|---|---|
| Internal research use (fine-tuning, analysis) | Permitted on the face of the MIT grant. Low risk. |
| Publishing results | No restriction found. Cite the paper. |
| Redistributing the original files | MIT permits it with the copyright and permission notice. Residual uncertainty: the 4,910 `rocstories` and 6,941 `propara` source stories are upstream text, and the authors' right to relicense it is not documented. |
| Redistributing a derived corpus | Same as above. Lower-risk options: publish row indices plus scripts instead of text, or keep the MIT notice and attribution and leave out `rocstories` text. A non-commercial claim attaches to U2/U4-derived stories if the relbert licence statement is taken at face value. |

This is a factual reading of the documents, not legal advice.

## 10. Length statistics

| Field | Unit | Min | Median | p90 | p99 | Max |
|---|---|---:|---:|---:|---:|---:|
| `s1` | words | 3 | 17 | 24 | 30 | 94 |
| `s2` | words | 4 | 18 | 25 | 31 | 93 |
| `s1` | characters | 20 | 94 | 132 | 171 | 610 |
| `s2` | characters | 21 | 100 | 140 | 176 | 604 |
| `s1` | FLAN-T5 tokens | 7 | 23 | 32 | 42 | 137 |
| `s2` | FLAN-T5 tokens | 7 | 24 | 33 | 42 | 134 |
| Paper's generation prompt + `s1` | FLAN-T5 tokens | 20 | 36 | 45 | 55 | 150 |

Words are whitespace-separated. Token counts use the actual `google/flan-t5-large` tokenizer (model repo revision `0613663d`) and include the end-of-sequence token.

- Mean story length is 17.5 words (the paper reports 19.94 "tokens", tokenizer unspecified).
- 97% of stories have exactly two sentences.
- Nothing approaches the 512-token limit. A four-option multiple-choice prompt is about 165 tokens typically and about 255 at the 99th percentile.
- Whole dataset in generation format: 898,429 input tokens and 596,799 label tokens per epoch.
- The three longest rows are noisy `propara` text; row 11679 contains scraped image captions ("Source: Stock photography (copyrighted)").
- 101 rows contain non-ASCII characters; 75 contain double spaces.

## 11. Overlap with our evaluation benchmarks

### Story text: ARN and AnaloBench

48,741 distinct StoryAnalogy stories were compared with every text field.

| Benchmark file | Distinct texts | Exact | Lowercase + whitespace | Punctuation stripped | Shares a full sentence (≥ 5 words) | Token Jaccard ≥ 0.6 | Highest Jaccard |
|---|---:|---:|---:|---:|---:|---:|---:|
| ARN `arn.csv` (proverb, query, two choices) | 1,500 | 0 | 0 | 0 | 1 | 0 | 0.40 |
| AnaloBench T1 Subset S1 | 340 | 0 | 0 | 0 | 0 | 0 | 0.46 |
| AnaloBench T1 Full S1 | 340 | 0 | 0 | 0 | 0 | 0 | 0.46 |

- The single shared sentence is the ARN proverb "An apple a day keeps the doctor away", which is the first sentence of a `conceptnet` target story (row 8460, RelSim 1.0).
- A phrase-level search found one more: "put your best foot forward" inside `conceptnet` row 8415 (RelSim 1.4). That is 2 of the 166 ARN proverbs with at least four words (9 shorter ones were not searched) and 0 of 340 AnaloBench sentences.
- Closest AnaloBench pair: "He knocked the nail into the wall with a hammer." vs "He hit the nail with the hammer. The nail was driven into the wood."
- **Shared upstream sources**: to my knowledge ARN is built on proverbs with crowd-written narratives and AnaloBench on annotator-written stories, neither on ROCStories, ProPara or ConceptNet. I did not verify this from documents in this audit; the retained AnaloBench README does not name its sources and no ARN documentation is retained.

### Word-pair benchmarks: SAT, U2, U4, SCAN

StoryAnalogy has no seed-pair field, so a direct comparison is impossible. I ran an indirect test instead: for each benchmark question, does some row contain both stem words in one story and both words of the **correct answer** in the other story? Matching is on lowercase word tokens, exact and with a crude suffix stemmer.

| Benchmark (relbert files) | Questions | Matched by a `wordanalogy` row (stemmed) | Matched (exact tokens) | Questions where a wrong choice matches |
|---|---:|---:|---:|---:|
| SAT test | 337 | 294 (87.2%) | 243 (72.1%) | 1 |
| SAT valid | 37 | 33 (89.2%) | 24 | 0 |
| U2 test | 228 | 200 (87.7%) | 179 (78.5%) | 2 |
| U2 valid | 24 | 22 (91.7%) | 19 | 0 |
| U4 test | 432 | 367 (85.0%) | 315 (72.9%) | 4 |
| U4 valid | 48 | 40 (83.3%) | 36 | 0 |
| SCAN test | 1,616 | 1,355 (83.8%) | 1,051 (65.0%) | 1,059 |
| SCAN valid | 178 | 162 (91.0%) | 131 | 112 |
| Google test (control) | 500 | 20 (4.0%) | 1 | 9 |
| BATS test (control) | 1,799 | 89 (4.9%) | 0 | 64 |
| E-KAR test + validation (control) | 380 | 1 | 0 | not computed |

- **Controls behave as expected.** Pairing each row's `s1` with the next row's `s2` gives 0 matches for SAT, U2 and U4 and 9 for SCAN. Google and BATS match at chance level (matching rows: 200 real vs 183 shuffled for Google, 372 vs 367 for BATS), consistent with the paper's statement that they were not used.
- SCAN's wrong-choice column is high because SCAN choices reuse the answer's words; for SCAN the leak is of the concept mapping rather than of one specific choice.
- A seeded random sample of 15 matched rows was read by hand: all 15 are genuine. Example (row 3507, SAT test question 0, stem `beauty : aesthete`, answer `pleasure : hedonist`): "Aesthetes appreciate beauty in all its forms. …" / "Hedonists seek pleasure as their highest goal. …"
- At least 95% of the stem pairs of each of the four benchmarks occur inside a single `wordanalogy` story (SAT 355 of 372).
- **Rows affected**: 3,613 of 7,503 `wordanalogy` rows (48%) are positively matched to a SAT, U2, U4 or SCAN question, including 1,453 of the 2,924 with RelSim ≥ 2.0. The unmatched rows are not cleared: per the paper the whole domain comes from these seeds.
- `scan_analogies/SCAN_dataset.csv`: 1,189 of 2,002 pair combinations derived from its 65 domain mappings are matched the same way.
- Other domains: 45 `propara`, 3 `conceptnet` and 2 `rocstories` rows also match a benchmark question by coincidence of content (for example `bees : hive :: birds : nest`, U4).
- 60 of the 360 MCQ questions rest on matched rows.

### What could not be checked

- The seed word pair of each `wordanalogy` and `conceptnet` row (no such field).
- `conceptnet` seeds against `relbert/conceptnet_relational_similarity` (not retained).
- AnaloBench files other than the two T1 S1 files (S10, S30, T2).
- Paraphrase-level overlap beyond token overlap.

## 12. Representative examples (all fields; row = 0-based data row; α derived)

| # | Row | Domain | `s1` | `s2` | `entity` | `relation` | α | Why chosen |
|---|---:|---|---|---|---:|---:|---:|---|
| 1 | 1656 | `propara` | Sign the letter. Fold the letter. | Paint the wall. Cover the wall. | 0.4 | 3.0 | 2.14 | Far analogy, top RelSim |
| 2 | 527 | `propara` | The turbine converts the kinetic energy from the falling water into mechanical energy. The spinning of the turbine causes a generator to spin. | The windmill converts the kinetic energy from the blowing wind into mechanical energy. The spinning of the windmill causes a motor to spin. | 3.0 | 3.0 | 0.75 | Literal similarity |
| 3 | 30 | `rocstories` | She had a crush on the starting quarterback Roy. Roy was already taken by another. | He had a crush on the popular actress Jane. Jane was already committed to another. | 2.3333333333333335 | 3.0 | 0.90 | Typical `rocstories`: name swap |
| 4 | 902 | `rocstories` | Her parents took her Saturday. She went on all the rides. | His grandparents took him to the amusement park. He had a great time playing the carnival games. | 2.0 | 1.0 | 0.33 | Low RelSim |
| 5 | 1069 | `wordanalogy` | Moving slowly gets the job done. Haste makes it sloppy. | Moving quickly keeps you warm. Motionless causes the cold. | 1.0 | 2.8 | 1.40 | High RelSim; matches SCAN test question 204 |
| 6 | 3 | `wordanalogy` | He followed the path shown on the map, but eventually got lost. Taking a wrong turn had landed him in a whole new area. | She tried to understand the new concepts, but sadly she was misunderstood. Taking it for granted turned out to be her biggest mistake. | 1.0 | 0.5 | 0.25 | Low RelSim; matches SCAN test question 1010 |
| 7 | 205 | `conceptnet` | The trigger is pulled and the pistol shoots. The gun fires. | A meteorite impacts Saturn's surface. The planet is buffeted by these larger objects. | 0.4 | 2.8 | 2.00 | High RelSim, low EntSim (also in the paper's Table 9) |
| 8 | 211 | `conceptnet` | Jessica wanted to play, so she and her friends set out for a day of fun. The sun was shining and the laughter was booming. | Bill realised he had to urinate, his bladder nearing full capacity. He had to find a restroom before it was too late. | 0.5 | 0.5 | 0.33 | Anomaly: low on both |

Example 1 shows that a top score can sit on a trivial pair; example 7 shows a top-rated pair whose analogy is hard to see. High RelSim is not a guarantee of a good analogy.

Multiple-choice example (question index 2), all fields:

- `source`: "The brain integrates signals from nerves. Consciousness arises from these signals."
- `choices[0]` (`random`): "The farmer loaded his truck with grain from the silo. It was the last bit of their harvest and he was satisfied."
- `choices[1]` (`random`): "The troops marched to the battleground, ready to take down their enemies. Winning the war was their only chance of survival."
- `choices[2]` (`target`): "Hardware requires an operating system. The CPU powers the device."
- `choices[3]` (`noun`): "The mind is composed of the brain and its neurons. Together, they store memories and regulate cognitive functions."
- `answer`: 2

## 13. Usable training volume

"Leak-safe" removes the whole `wordanalogy` domain, the 1,247 rows sharing a story with the 360 MCQ questions (so that set stays usable as a held-out check), and the 50 other-domain rows that match a benchmark question.

| Policy | All domains, no exclusions | Without `wordanalogy` | Leak-safe total | Leak-safe by domain (`propara` / `rocstories` / `conceptnet`) | Approx. tokens per epoch (leak-safe) |
|---|---:|---:|---:|---|---:|
| P1 strict far analogy: RelSim ≥ 2.0 and EntSim ≤ 1.0 | 3,011 | 2,296 | **1,996** | 1,529 / 62 / 405 | 0.12 M |
| P2 balanced: RelSim ≥ 2.0 and EntSim < 2.0 | 9,102 | 6,857 | **6,344** | 4,256 / 1,015 / 1,073 | 0.39 M |
| P3 relational only: RelSim ≥ 2.0 | 14,013 | 11,089 | **10,536** | 4,762 / 4,480 / 1,294 | 0.65 M |
| P2b balanced, stricter: RelSim ≥ 2.4 and EntSim < 2.0 | 4,941 | 4,164 | 3,894 | 2,964 / 606 / 324 | 0.24 M |

Token estimates assume the paper's generation format and the dataset-wide mean of about 61 tokens per pair (input plus label); they are approximations.

- **P1** follows the authors' own definition of a positive and is the cleanest "analogy, not paraphrase" set, but it is small and 77% `propara`.
- **P2** is my suggested default: it keeps relationally aligned pairs and drops most name-swap paraphrases. It is still 67% `propara`.
- **P3** maximizes volume, but 43% of it is `rocstories` near-paraphrase, which would teach surface substitution more than analogy.
- A group-aware 90/10 split should be made on the sentence-sharing groups (P2 without `wordanalogy` spans 3,924 groups), giving roughly 5,700 training and 630 validation pairs under leak-safe P2.
- Each pair can be used in both directions, as the authors did for the MCQ set, which would double the example count; for `propara` and `rocstories` one direction then has human text as the target.
- The 360-question MCQ file is small; 120 of its questions are `wordanalogy` and should be dropped, leaving 240.

## 14. Problems encountered and open unknowns

- No acquisition failures. Network downloads needed elevated network permission; `find` did not work inside the sandbox, so file listings were done in Python.
- The released split, the generation-training subset and the fine-tuning hyperparameters are unknown.
- The origin of 4,096 `propara` source stories is unknown.
- `rocstories` provenance and all upstream licences except SCAN and ConceptNet are unverified or unknown.
- The number of ratings behind each mean is not recorded and is not always 5.
- Scratch additions beyond the brief: a throwaway venv with `tokenizers` (`venv_tok/`), the FLAN-T5 tokenizer file, the three official ProPara split files (`upstream_check/propara/`), and fetched web pages (`web/`). Nothing was installed into the project's `.venv`.
- While I worked, two untracked files appeared in the `analogy_gold` repository (`config/import_training_sources.toml`, `scripts/aeh_item_correspondence.py`) and a `data/raw/parallelparc/` folder appeared. I did not create or modify them.

## 15. Reproducing the numbers

Scripts are in `scripts/one_time/training_source_audit_20261204/story_analogy/`; outputs are in `out/`. Run with `analogy_gold/.venv/bin/python` unless noted.

| Script | Produces |
|---|---|
| `01_sha256.py` | `sha256.txt`, `sha256_sizes.tsv` |
| `02_inventory.py` | Field inventory, domain counts, score distributions (sections 2, 3, 5) |
| `03_groups.py` | Duplicates, sharing, group IDs (section 6) |
| `04_mcq.py` | MCQ linkage and distractor analysis (section 7) |
| `05_selection_lengths.py` | Threshold grids, policies, lengths; run with `venv_tok/bin/python` for token counts (sections 8, 10, 13) |
| `07_overlap.py` | ARN / AnaloBench text overlap; word-pair benchmark matching (section 11) |
| `08_extras_examples.py` | Per-split benchmark matching, controls, examples (sections 11, 12) |
| `09_propara_and_precision.py` | ProPara provenance; random sample of matches (sections 4, 11) |
| `10_proverb_substring.py` | Proverb phrase search (section 11) |
| `11_split_structure.py` | Row-order check for a hidden split (section 7) |
| `12_paper_examples.py` | Paper examples located in the CSV (sections 3, 4) |

## Citation

```bibtex
@inproceedings{jiayang-etal-2023-storyanalogy,
    title = "{S}tory{A}nalogy: Deriving Story-level Analogies from Large Language Models to Unlock Analogical Understanding",
    author = "Jiayang, Cheng and Qiu, Lin and Chan, Tsz and Fang, Tianqing and Wang, Weiqi and Chan, Chunkit and Ru, Dongyu and Guo, Qipeng and Zhang, Hongming and Song, Yangqiu and Zhang, Yue and Zhang, Zheng",
    booktitle = "Proceedings of the 2023 Conference on Empirical Methods in Natural Language Processing",
    month = dec,
    year = "2023",
    address = "Singapore",
    publisher = "Association for Computational Linguistics",
    url = "https://aclanthology.org/2023.emnlp-main.706/",
    doi = "10.18653/v1/2023.emnlp-main.706",
    pages = "11518--11537"
}
```
