# analogy_gold: AEH Benchmark Data Analysis and Import Design

Prepared 2026-11-24. This is an analysis and a proposal for review. Nothing has been built: no database change, no application code, no migration, no import procedure.

> **Status, 2026-11-25.** Sections 1 to 4 and 6 to 8 stand as the analysis of the benchmark data. Section 5, the first draft of the import tables, was superseded: the tables as established are described in `import_data_dictionary.md`. PIQA and COPA were excluded from the first imports, so the retained files number 19, not 22. Table and key names in this document are those of the time; since 2026-11-26 every table name begins with `tbl_`, every primary key is named after its table, and `source_record_id` is `original_record_id`. The present names are listed in `import_data_dictionary.md`, section 9.

## Summary

**What AEH has.** AEH can load eleven benchmark datasets from 20 data files, giving 11,661 questions. Two more files hold background material for one of them (SCAN). Nine datasets are analogy benchmarks; two (PIQA and COPA) are non-analogy comparison sets.

**What the records look like.** The eleven datasets arrive in six different record structures. Much of the visible variety is packaging: the same idea (a stem, some choices, a supplied answer) is written as nested lists in one file, as colon-separated strings in another, and as a block of lettered lines in a third. The differences that matter for our purposes are fewer and are about content: what is being compared (word pairs, word triples, sentences, narratives), how many choices there are (2 to 153), and what the questions were built from.

**What the data says about overlap.** The largest overlaps are not between whole questions. They sit one level below:

- U2 and U4 share 136 question stems, and 103 questions are identical in both.
- AnaloBench "Full" contains every analogy in AnaloBench "Subset", with different wrong answers.
- SCAN's 1,794 questions are all drawn from only 45 underlying lists of corresponding terms.
- Within Google and BATS, most word pairs in the validation file also appear in the test file.

**Recommended import path.** Import the original source files, unchanged, from a copy held by `analogy_gold`. Separately, have AEH write a plain file listing the items it loads, each with a pointer to the source record it came from, and import that file too. A file checksum shows both applications started from the same files; the pointers show which records AEH uses and how it reads them. Neither application reads the other's code or database.

**Proposed import tables.** Four tables: `import_source`, `import_dataset`, `import_file` and `import_record`. Each record is stored once, under its original field names, with its position in the file and its original identifier where the source gives one. All six record structures, the SCAN background files, and the AEH item list fit without any dataset-specific table or column.

**Decisions needed from you** are listed in [section 8](#8-unresolved-questions).

## Contents

1. [Inventory of AEH benchmark data](#1-inventory-of-aeh-benchmark-data)
2. [Original records and AEH's representation of them](#2-original-records-and-aehs-representation-of-them)
3. [Comparative analysis](#3-comparative-analysis)
4. [Relationship between AEH and analogy_gold](#4-relationship-between-aeh-and-analogy_gold)
5. [Proposed import tables](#5-proposed-import-tables)
6. [Worked examples](#6-worked-examples)
7. [Looking ahead to normalization](#7-looking-ahead-to-normalization)
8. [Unresolved questions](#8-unresolved-questions)

## How this was produced

Everything here comes from reading AEH's files, not from its documentation:

- The loaders in `aeh/datasets.py` and `aeh/scan.py` were read in full and run against the local data.
- Every data file under AEH's `data/raw/` was read and counted directly.
- Each local file was compared with the checksum AEH recorded in `data/MANIFEST.json`. All match.
- Overlap figures compare text after lowercasing and collapsing spaces. They count exact matches only.

Terms used below:

| Term | Meaning |
|---|---|
| Record | One line or row of a source file. |
| Stem | The thing the question asks about: a word pair, a sentence, a narrative. |
| Choices | The candidate answers offered. |
| Supplied answer | The answer the source file marks as correct. |
| Item | AEH's own uniform version of a question, after loading. |

---

## 1. Inventory of AEH benchmark data

### 1.1 The datasets

| Dataset | What a question compares | Files (under AEH `data/raw/`) | Format | Records | Choices per question |
|---|---|---|---|---|---|
| SAT | Word pairs | `relbert/dataset/sat/test.jsonl`, `valid.jsonl` | JSON Lines | 337 + 37 | 5 |
| U2 | Word pairs | `relbert/dataset/u2/test.jsonl`, `valid.jsonl` | JSON Lines | 228 + 24 | 3 to 5 |
| U4 | Word pairs | `relbert/dataset/u4/test.jsonl`, `valid.jsonl` | JSON Lines | 432 + 48 | 3 to 5 |
| Google | Word pairs | `relbert/dataset/google/test.jsonl`, `valid.jsonl` | JSON Lines | 500 + 50 | 4 |
| BATS | Word pairs | `relbert/dataset/bats/test.jsonl`, `valid.jsonl` | JSON Lines | 1,799 + 199 | 4 |
| SCAN | Word pairs | `relbert/dataset/scan/test.jsonl`, `valid.jsonl` | JSON Lines | 1,616 + 178 | 3 to 153 |
| E-KAR | Word pairs and word triples | `ekar/test.json`, `validation.json` | JSON Lines | 262 + 118 | 4 |
| AnaloBench | Single sentences | `analobench/AnaloBench-T1-Subset-S1.csv`, `AnaloBench-T1-Full-S1.csv` | CSV | 340 + 2,460 | 4 |
| ARN | Short narratives | `arn/arn.csv` | CSV | 1,095 | 2 |
| PIQA (not analogy) | A goal and two ways to reach it | `piqa/dev.jsonl`, `piqa/dev-labels.lst` | JSON Lines + list of labels | 1,838 + 1,838 | 2 |
| COPA (not analogy) | A premise and two causes or effects | `copa/copa/validation-00000-of-00001.parquet` | Parquet | 100 | 2 |

That is 20 files and 11,661 question records, plus PIQA's 1,838 answer labels, which sit in a file of their own.

Two further files are not questions. AEH reads them to describe SCAN questions:

| File | Format | Records | Content |
|---|---|---|---|
| `scan_mappings/data.jsonl` | JSON Lines | 45 | One record per pair of subject areas, with the two lists of corresponding terms. |
| `scan_original/data/SCAN_dataset.csv` | CSV | 451 | The SCAN authors' own table: one row per pair of corresponding terms. |

### 1.2 Where the files came from

AEH records each download in `data/MANIFEST.json`, with a web address, a pinned revision, a citation, a license note, and the size, checksum and row count of every file.

| Acquired from | Supplies | Citation recorded by AEH | License recorded by AEH |
|---|---|---|---|
| Hugging Face `relbert/analogy_questions` | SAT, U2, U4, Google, BATS, SCAN questions | Ushio et al. 2021, ACL | CC-BY-NC-4.0 (per README) |
| Hugging Face `jiangjiechen/ekar_english` | E-KAR | Chen et al. 2022, ACL Findings | "see README.md" |
| Hugging Face `jhu-clsp/AnaloBench` | AnaloBench | Ye et al. 2024, EMNLP | "see README.md" |
| Zenodo record 11044026 | ARN | Sourati et al. 2024, TACL | "see Zenodo record page" |
| AI2 download `physicaliqa-train-dev.zip` | PIQA | Bisk et al. 2020, AAAI | AFL-3.0 (per the dataset card) |
| Hugging Face `aps/super_glue` | COPA | Roemmele et al. 2011; SuperGLUE packaging | BSD 2-Clause |
| GitHub `taczin/SCAN_analogies` | SCAN authors' table | Czinczoll et al. 2022, Findings of EMNLP | MIT |
| Hugging Face `relbert/scientific_and_creative_analogy` | SCAN term lists | relbert packaging of Czinczoll et al. 2022 | "other"; underlying data MIT |

Three points about provenance:

- **One download can supply several datasets, and one dataset can draw on several downloads.** The relbert download supplies six datasets. SCAN draws on three downloads. This is why the proposal in section 5 keeps "source" and "dataset" as separate tables.
- **Five word-pair datasets reached AEH second-hand.** SAT, U2, U4, Google and BATS were repackaged by the relbert authors into one common layout. The citation AEH records is for the repackaging, not for the original collections.
- **SAT has no stated origin in the files AEH downloaded.** The relbert README lists U2, U4, Google, BATS and SCAN, with a reference for each. It does not mention SAT, although the SAT files are in the same download. The SAT records themselves carry per-question source notes (section 2.1).

### 1.3 AEH's uniform representation

Every loader turns its records into the same structure, called an `Item`:

| Field | Content |
|---|---|
| `id` | AEH's own identifier, such as `sat/test/12`. |
| `benchmark`, `subset` | Dataset name, and a variant where there is one (AnaloBench "subset" or "full"). |
| `split` | Which portion the item belongs to: `test`, `valid`, `validation` or `dev`. |
| `kind` | `word`, `story`, `piqa`, `copa-cause` or `copa-effect`. Decides which prompt wording is used. |
| `category` | A label used to break results down. Derived differently for each dataset. |
| `stem` | A list of terms for `word` items; a text otherwise. |
| `options` | A list of term lists for `word` items; a list of texts otherwise. |
| `answer` | Position of the correct option, counting from 0. |
| `meta` | Anything else the loader chose to keep. |

AEH loads 11,661 items, the same as the number of question records. No question is discarded.

| AEH benchmark name | Splits and item counts | Role in AEH |
|---|---|---|
| `sat` | test 337, valid 37 | Main evaluation |
| `u2` | test 228, valid 24 | Main evaluation |
| `u4` | test 432, valid 48 | Main evaluation |
| `google` | test 500, valid 50 | Main evaluation |
| `bats` | test 1,799, valid 199 | Main evaluation |
| `arn` | test 975, dev 120 | Main evaluation |
| `analobench` | test 280, dev 60 | Main evaluation |
| `scan` | test 1,616, valid 178 | Secondary |
| `ekar` | test 262, validation 118 | Secondary |
| `analobench-full` | test 2,460 | Secondary |
| `piqa` | validation 1,838 | Non-analogy control |
| `copa` | validation 100 | Secondary diagnostic |

Two things in this table are AEH's own decisions and are not in any source file:

- **The `dev` portions of ARN and AnaloBench.** ARN and AnaloBench Subset each come as one file. AEH set aside 120 ARN records and 60 AnaloBench records for choosing prompt wording, and lists their identifiers in `data/dev_slices.json`.
- **The split names.** PIQA's file is called `dev.jsonl`; AEH calls that split `validation`.

**Which items have been scored.** The result files on this machine show:

- The main evaluation scored the `test` items of SAT, U2, U4, Google, BATS, ARN and AnaloBench Subset, plus all of PIQA and COPA: 6,489 items.
- A separate run scored all 1,616 SCAN test items.
- Prompt selection used the `valid` items of the five word-pair sets and the `dev` items of ARN and AnaloBench.
- E-KAR appears only in two 20-item trial runs. AnaloBench Full does not appear at all.

### 1.4 AEH data that is not a benchmark

For completeness, AEH also holds material that this document does not cover:

- **SLOG and COGS** sentences paired with logical forms. Training data for one experimental condition; not analogy questions.
- **An analogy training corpus** built from AnalogyKB and UniMorph by `aeh/analogy_corpus.py`. Training material, and AnalogyKB is deferred by your instructions.

---

## 2. Original records and AEH's representation of them

Each subsection shows an actual record as it stands in the file, then the item AEH makes from it. Long texts are cut with "…" for display.

### 2.1 Word-pair questions in the relbert layout (SAT, U2, U4, Google, BATS)

All five datasets use one record structure. There is no record identifier.

Original, `relbert/dataset/sat/test.jsonl`, first record:

```json
{"stem": ["beauty", "aesthete"], "answer": 0, "choice": [["pleasure", "hedonist"], ["emotion", "demagogue"], ["opinion", "sympathizer"], ["seance", "medium"], ["luxury", "ascetic"]], "prefix": "190 FROM REAL SATs"}
```

AEH item:

```json
{"id": "sat/test/0", "benchmark": "sat", "subset": "sat", "split": "test", "category": "real SAT", "kind": "word", "stem": ["beauty", "aesthete"], "options": [["pleasure", "hedonist"], ["emotion", "demagogue"], ["opinion", "sympathizer"], ["seance", "medium"], ["luxury", "ascetic"]], "answer": 0, "meta": {}}
```

| Original field | Content | In the AEH item |
|---|---|---|
| `stem` | Two words | `stem`, unchanged |
| `choice` | A list of two-word pairs | `options`, unchanged, same order |
| `answer` | Position of the correct pair, counting from 0 | `answer`, unchanged |
| `prefix` | A label; its meaning differs by dataset (below) | Used to derive `category`; the original text is not kept |
| (none) | | `id` is made from the record's position in the file, counting from 0 |

The stem, choices and answer are structured identically in all five datasets. The `prefix` field is where they differ:

| Dataset | What `prefix` holds | Example values | Distinct values | What AEH does |
|---|---|---|---|---|
| SAT | Where the question came from | `190 FROM REAL SATs`; `KS type: 52`; `ML: http://www.kagi.com/edicom/edu/sat_51.htm (2)` | 185 | Reduces to 3 categories: "real SAT", "KS prep book", "ML prep book" |
| U2 | School grade | `grade4` … `grade12` | 9 | Kept as the category |
| U4 | Difficulty level | `high-beginning` … `high-advanced` | 5 | Kept as the category |
| Google | Type of relationship | `capital-world`, `gram3-comparative` | 14 | Kept as the category |
| BATS | Path of the original BATS file | `./cache/BATS_3.0/3_Encyclopedic_semantics/E05 [name - occupation].txt` | 40 | Shortened to `E05 name - occupation` |

One SAT value shows what the reduction loses. It reads `190 FROM REAL SATs  (PDT: _place mat_ --> _placemat_)`, which is an editor's note that a word in that question was corrected.

Further representative records, one per dataset:

```json
{"stem": ["lie", "prevaricate"], "answer": 2, "choice": [["betray", "trust"], ["philander", "donate"], ["waver", "falter"], ["deride", "praise"], ["corroborate", "doubt"]], "prefix": "grade12"}
{"stem": ["whale", "ocean"], "answer": 1, "choice": [["car", "garage"], ["tiger", "jungle"], ["chair", "table"]], "prefix": "high-beginning"}
{"stem": ["Beirut", "Lebanon"], "answer": 3, "choice": [["Nigeria", "naira"], ["China", "Gabon"], ["Tegucigalpa", "Paramaribo"], ["Belgrade", "Serbia"]], "prefix": "capital-world"}
{"stem": ["hitler", "dictator"], "answer": 0, "choice": [["strauss", "composer"], ["kepler", "hegel"], ["wagner", "beethoven"], ["ecuador", "spanish"]], "prefix": "./cache/BATS_3.0/3_Encyclopedic_semantics/E05 [name - occupation].txt"}
```

These are from U2, U4, Google and BATS in that order. They show differences that are in the content, not the layout:

- **Number of choices.** SAT always has 5. U2 and U4 have 3, 4 or 5. Google and BATS always have 4.
- **Capitalization.** Google keeps capitals (`Beirut`); 1,959 of the 5,000 words in its test file contain one. BATS is entirely lowercase (`hitler`). SAT is lowercase. U2 and U4 are lowercase apart from a few proper nouns.
- **Kind of wrong answer.** In the SAT, U2 and U4 examples every wrong choice is a related pair of words. The Google and BATS examples include wrong choices such as `["tight", "young"]` and `["kepler", "hegel"]`, which pair two words of the same kind.

On the last point, the published Google and BATS collections are lists of related word pairs, not multiple-choice questions. The questions in these files were constructed by the relbert authors. I have not examined how they chose the wrong answers.

Oddities in these files:

- 8 BATS records list the same choice twice, for example `["imagine", "install"]` at positions 2 and 4 of one question.
- The U4 record shown above (`whale : ocean`) is also a U2 record, identical apart from its label (`grade4`).

### 2.2 SCAN

SCAN questions use the relbert layout, but what they contain is materially different.

Original, `relbert/dataset/scan/test.jsonl`, first record (28 choices; 3 shown):

```json
{"stem": ["conformance", "breeding"], "choice": [["natural selection", "species"], ["natural selection", "competition"], ["natural selection", "adaptation"], …], "answer": 7, "prefix": "science"}
```

The correct choice, at position 7, is `["adaptation", "mating"]`.

AEH item (options cut the same way):

```json
{"id": "scan/test/0", "benchmark": "scan", "subset": "scan", "split": "test", "category": "science", "kind": "word", "stem": ["conformance", "breeding"], "options": [["natural selection", "species"], ["natural selection", "competition"], ["natural selection", "adaptation"], …], "answer": 7, "meta": {"analogy_type": "science", "n_candidates": 28, "candidate_list_shared_by_mapping": true, "mapping_id": 30, "mapping": "artificial selection -> natural selection", "n_terms": 8, "stem_source_domains": [["artificial selection"], ["artificial selection"]], "cross_source": false}}
```

Everything in `meta` is added by AEH. It is worked out by matching the question against the two background files. The matching records are:

`scan_mappings/data.jsonl`, record 31:

```json
{"id": 30, "reference": ["artificial selection", "natural selection"], "source": ["artificial selection", "breeds", "selection", "conformance", "artificial", "popularity", "breeding", "domesticated"], "target": ["natural selection", "species", "competition", "adaptation", "natural", "fitness", "mating", "wild"], "target_random": ["wild", "competition", "fitness", "adaptation", "natural selection", "species", "mating", "natural"], "type": "science"}
```

`scan_original/data/SCAN_dataset.csv`, header and rows 42 and 45:

```
target,source,targ_word,src_word,alternatives,analogy_type
natural selection,artificial selection,adaptation,conformance,,science
natural selection,artificial selection,mating,breeding,,science
```

Read together, these show how a SCAN question is made. The two lists in the mapping record line up position by position: `conformance` corresponds to `adaptation`, and `breeding` to `mating`. The question takes two terms from the first list as its stem. Its choices are every possible pair of terms from the second list: 8 terms give 28 pairs.

What follows from this:

- **The number of choices depends only on the length of the term list.** It takes 13 values between 3 and 153.
- **Only 45 distinct sets of choices exist**, one per mapping, shared among 1,794 questions. Each question lists its set in a different order, so the files hold 133,302 choice pairs in all.
- **The questions are not independent of one another.** Any two questions from the same mapping test parts of the same analogy.
- **The correct answer always falls early in the list.** In a 153-choice question it is always among the first 18. The order of choices is therefore information worth keeping exactly.

Other differences from the five datasets in section 2.1:

- `prefix` holds one of two values, `science` (389 questions) or `metaphor` (1,405).
- Many terms are phrases: `natural selection`, `carbon dioxide`.
- The key order within each record differs (`stem, choice, answer, prefix`). This is packaging only.

Oddities:

- The term `public ` has a trailing space. It occurs 550 times across 55 questions. AEH removes the space.
- In 3 questions the stem pair itself appears among the choices.

### 2.3 E-KAR

Original, `ekar/test.json`, first record:

```json
{"id": "bb6b40-en", "question": "paddy:rice", "choices": {"label": ["A", "B", "C", "D"], "text": ["walnut:walnut crisp", "cotton:cotton seed", "watermelon:melon seeds", "peanut:peanut butter"]}, "answerKey": "B", "explanation": ["\"rice\" is a part of the \"paddy\", and \"rice\" is obtained by removing the husk from the \"paddy\".", "the ingredient of \"walnut crisp\" is \"walnut\".", "\"cotton seed\" is part of \"cotton\".", "\"melon seeds\" are not necessarily part of \"watermelon\".", "the ingredient of \"peanut butter\" is \"peanut\"."], "relation": [[["paddy", "rice", "R2.3"]], [["walnut", "walnut crisp", "R3.7"]], [["cotton", "cotton seed", "R2.3"]], [], [[]]]}
```

AEH item (explanations cut):

```json
{"id": "ekar/test/0", "benchmark": "ekar", "subset": "ekar", "split": "test", "category": "2-term", "kind": "word", "stem": ["paddy", "rice"], "options": [["walnut", "walnut crisp"], ["cotton", "cotton seed"], ["watermelon", "melon seeds"], ["peanut", "peanut butter"]], "answer": 1, "meta": {"source_id": "bb6b40-en", "explanation": ["\"rice\" is a part of the \"paddy\", …", …]}}
```

| Original field | Content | In the AEH item |
|---|---|---|
| `id` | Six characters and `-en` | Kept as `meta.source_id` |
| `question` | The stem as one string, terms separated by colons | Split into `stem` |
| `choices.label` | The letters A to D | Not kept |
| `choices.text` | Four strings, terms separated by colons | Split into `options` |
| `answerKey` | A letter | Converted to a position, counting from 0 |
| `explanation` | Five sentences: one for the stem, one per choice | Kept as `meta.explanation` |
| `relation` | Five entries, one for the stem and one per choice, naming a relationship type by code (`R2.3`) | Not kept |
| (none) | | `category` is `2-term` or `3-term`, from the stem |

E-KAR contains two materially different kinds of question. 229 compare word pairs, as above. 151 compare word **triples**:

```json
{"id": "27a640-en", "question": "youth:village officials:grassroots training", "choices": {"label": ["A", "B", "C", "D"], "text": ["Party‘s history:national history", "workers:farmers:wealth creation", "scholars:confucian businessmen:market struggle", "heroine:hero:competing on the same stage"]}, "answerKey": "C", …}
```

AEH item for the same record (explanations omitted):

```json
{"id": "ekar/test/2", "category": "3-term", "kind": "word", "stem": ["youth", "village officials", "grassroots training"], "options": [["Party‘s history", "national history"], ["workers", "farmers", "wealth creation"], ["scholars", "confucian businessmen", "market struggle"], ["heroine", "hero", "competing on the same stage"]], "answer": 2, …}
```

This record is itself irregular: the stem has three terms and choice A has only two.

One record has a missing choice. `ekar/test.json`, record 22:

```json
{"id": "328e33-en", "question": "candle:electric light", "choices": {"label": ["A", "B", "C", "D"], "text": ["abacus:computer", "carrier pigeon:telegraph", "\n", "television:movies"]}, "answerKey": "A", …}
```

Choice C is a bare line break. The record's explanation for choice C still discusses "firecrackers" and "muskets", so a choice was lost before the file was published. AEH drops the blank and presents three options:

```json
{"id": "ekar/test/21", "stem": ["candle", "electric light"], "options": [["abacus", "computer"], ["carrier pigeon", "telegraph"], ["television", "movies"]], "answer": 0, "meta": {"source_id": "328e33-en", "explanation": […five entries…], "dropped_blank_options": 1}}
```

Other observations:

- **The `relation` field is irregular.** Entries range from `[["paddy", "rice", "R2.3"]]` to `[]`, `[[]]`, and pairs of entries of different lengths. I could not establish from the files what the empty forms mean.
- **Terms are often phrases** (1,039 of 4,553 terms), and some are clauses: `revoke the driver's license`.
- **Stray characters.** A few terms have a leading space or trailing line breaks, which AEH removes. Two terms contain invisible zero-width characters (in `high-speed rail` and `sea water`), which AEH keeps.
- **The README disagrees with the files.** It gives 119 validation records; the file has 118. It calls the test portion "blinded"; all 262 test records carry an answer.

### 2.4 AnaloBench

Original, `analobench/AnaloBench-T1-Subset-S1.csv`, header and first row. The row occupies four lines of the file, because the `Options` cell contains line breaks:

```
Index,Sentence,Options,Label
0,All that glitters is not gold.,"A. Don't trust everything on the social media. It appears that people are having the best time of their lives, but remember, it can be fake.
B. They think they’ve won the contract but we’ve still got a couple of ideas to win it back.
C. After seeing Tim being disappointed over not making the basketball team, Barry advised him to stray away from his emotions and work hard to try again next year.
D. A fallen tree cannot provide shade.",A
```

AEH item:

```json
{"id": "analobench-subset/test/0", "benchmark": "analobench", "subset": "subset", "split": "test", "category": "subset", "kind": "story", "stem": "All that glitters is not gold.", "options": ["Don't trust everything on the social media. It appears that people are having the best time of their lives, but remember, it can be fake.", "They think they’ve won the contract but we’ve still got a couple of ideas to win it back.", "After seeing Tim being disappointed over not making the basketball team, Barry advised him to stray away from his emotions and work hard to try again next year.", "A fallen tree cannot provide shade."], "answer": 0, "meta": {}}
```

| Original column | Content | In the AEH item |
|---|---|---|
| `Index` | A running number starting at 0 | Used in `id` |
| `Sentence` | The stem | `stem` |
| `Options` | One cell holding four choices, each on a line starting `A. ` to `D. ` | Split into four `options`; the letters are removed |
| `Label` | A letter | Converted to a position, counting from 0 |

The "Full" file has the same four columns. Its first row has the same `Index` and the same `Sentence` but different choices and a different answer:

```
0,All that glitters is not gold.,"A. The wife told the husband that since she is in charge of the kitchen, the family will eat what she makes or go hungry.
B. The life of royals looks glamorous from afar but it is not as happy and fun as it looks.
C. The parents have been living happily ever since they decided not to go through the divorce.
D. The manager saw that Silvy was passing on her clients for hair appointments to other professionals but was showing up for tips; she decided to fire her the next time.",B
```

What the two files contain, taken together:

- **340 sentences in all.** Both files use the same 340 sentences as stems. Every choice in either file is also one of those 340 sentences.
- **The sentences fall into 47 groups of mutually analogous sentences**, of 6 to 18 sentences each.
- **"Full" is every ordered pair within a group.** It has one question for each sentence paired with each other sentence in its group: 2,460 questions. "All that glitters is not gold." belongs to a group of 18 and so is the stem of 17 questions.
- **"Subset" is one question per sentence**: 340 questions.
- **Every Subset analogy is also in Full.** The same (stem, correct choice) pair appears in both, but with different wrong choices. No row is identical between the files.
- **`Index` is not an identifier across files.** It restarts at 0 in each, and the same number means different questions.

The dataset's README describes other versions with longer stories and a retrieval task. AEH did not download them. The row count in the README (24.4 thousand for Full) does not match the file (2,460).

### 2.5 ARN

Original, `arn/arn.csv`, header and first row (narratives cut):

```
id,proverb,query_narrative,first_choice,second_choice,distractor_similarity,analogy_level,correct_answer
1,April showers bring forth May flowers,"Johnny was having a very hard time at work. He had too many projects and too many short deadlines, and he was stressed. …","She had been devastated when the relationship ended and spent many empty days lying in bed, …","The man had been in the job for ten years and had never had a payrise, despite his diligent hard work. …",high,far,1
```

AEH item (narratives cut the same way):

```json
{"id": "arn/test/1", "benchmark": "arn", "subset": "arn", "split": "test", "category": "far/high", "kind": "story", "stem": "Johnny was having a very hard time at work. …", "options": ["She had been devastated when the relationship ended …", "The man had been in the job for ten years …"], "answer": 0, "meta": {"proverb": "April showers bring forth May flowers", "analogy_level": "far", "distractor_similarity": "high"}}
```

| Original column | Content | In the AEH item |
|---|---|---|
| `id` | A number, 1 to 1096 | Used in `id` |
| `proverb` | The proverb the narratives illustrate | `meta.proverb` |
| `query_narrative` | The stem, 17 to 175 words | `stem` |
| `first_choice`, `second_choice` | Two narratives | `options` |
| `correct_answer` | `1` or `2` | Converted to 0 or 1 |
| `analogy_level` | `near` or `far`; describes the correct choice | `meta`, and half of `category` |
| `distractor_similarity` | `high` or `low`; describes the wrong choice | `meta`, and half of `category` |

The rows are not independent of one another. The four rows that share the query narrative above are:

| `id` | `first_choice` begins | `second_choice` begins | Level | Correct |
|---|---|---|---|---|
| 1 | She had been devastated … | The man had been in the job … | far | 1 |
| 881 | She had been devastated … | Amy was getting burned out … | far | 1 |
| 347 | The man had been in the job … | In the bustling realm of Labor … | near | 2 |
| 545 | Amy was getting burned out … | In the bustling realm of Labor … | near | 2 |

The same narrative is the correct choice in two rows, and the wrong choices of rows 1 and 881 return as wrong choices in rows 347 and 545. Across the whole file:

- 1,095 rows use 399 distinct query narratives and 175 proverbs. Each narrative belongs to one proverb.
- There are 788 distinct (query narrative, correct choice) pairs. The remaining rows repeat a pair with a different wrong choice.
- 154 choice texts are also query narratives elsewhere in the file. 42 texts are the correct choice in one row and the wrong choice in another.
- 18 pairs occur in both directions: A is the query with B correct, and B is the query with A correct.

Oddities: identifier 753 is absent (the paper reports 1,096 questions; the file has 1,095), and the file uses Windows line endings.

### 2.6 PIQA (not analogy)

The question and its answer are in separate files.

Original, `piqa/dev.jsonl`, first record:

```json
{"id": "c36c629e-12e9-43cc-8936-e1a96d869ab0", "goal": "How do I ready a guinea pig cage for it's new occupants?", "sol1": "Provide the guinea pig with a cage full of a few inches of bedding made of ripped paper strips, you will also need to supply it with a water bottle and a food dish.", "sol2": "Provide the guinea pig with a cage full of a few inches of bedding made of ripped jeans material, you will also need to supply it with a water bottle and a food dish."}
```

Original, `piqa/dev-labels.lst`, first line:

```
0
```

AEH item:

```json
{"id": "piqa/validation/0", "benchmark": "piqa", "subset": "piqa", "split": "validation", "category": "piqa", "kind": "piqa", "stem": "How do I ready a guinea pig cage for it's new occupants?", "options": ["Provide the guinea pig with a cage full of a few inches of bedding made of ripped paper strips, …", "Provide the guinea pig with a cage full of a few inches of bedding made of ripped jeans material, …"], "answer": 0, "meta": {"piqa_id": "c36c629e-12e9-43cc-8936-e1a96d869ab0"}}
```

The labels file has no identifiers. Its first line answers the first question, its second line the second, and so on for all 1,838. The only link between a question and its answer is position.

### 2.7 COPA (not analogy)

Original, `copa/copa/validation-00000-of-00001.parquet`, rows 1 and 5. Parquet is a binary table format; the rows are shown here as pairs of field and value:

```json
{"premise": "The man turned on the faucet.", "choice1": "The toilet filled with water.", "choice2": "Water flowed from the spout.", "question": "effect", "idx": 0, "label": 1}
{"premise": "The hamburger meat browned.", "choice1": "The cook froze it.", "choice2": "The cook grilled it.", "question": "cause", "idx": 4, "label": 1}
```

AEH items:

```json
{"id": "copa/validation/0", "benchmark": "copa", "subset": "copa", "split": "validation", "category": "effect", "kind": "copa-effect", "stem": "The man turned on the faucet.", "options": ["The toilet filled with water.", "Water flowed from the spout."], "answer": 1, "meta": {}}
{"id": "copa/validation/4", "benchmark": "copa", "subset": "copa", "split": "validation", "category": "cause", "kind": "copa-cause", "stem": "The hamburger meat browned.", "options": ["The cook froze it.", "The cook grilled it."], "answer": 1, "meta": {}}
```

COPA has two kinds of record. The `question` field says whether the choices are possible effects of the premise (48 records) or possible causes (52). The stem alone does not say what is being asked, so this field is part of the question.

---

## 3. Comparative analysis

### 3.1 Packaging versus content

Many differences between the files disappear once the records are read. These are differences of packaging:

| Difference | Where |
|---|---|
| File format: JSON Lines, CSV, Parquet, plain list | Throughout |
| A `.json` extension on a JSON Lines file | E-KAR |
| Order of fields within a record | SCAN versus the other relbert files |
| Windows versus Unix line endings | ARN |
| Typed values (Parquet) versus everything-as-text (CSV) | COPA versus ARN, AnaloBench |
| Terms as a list, or as one colon-separated string | relbert versus E-KAR |
| Choices as a list, as lettered lines in one cell, or as separate columns | relbert and E-KAR; AnaloBench; ARN, PIQA, COPA |
| Answer as a position from 0, a position from 1, or a letter | relbert, PIQA, COPA; ARN; E-KAR, AnaloBench |
| Answer in the record, or in a companion file | All others; PIQA |

These are differences of content:

| Difference | What the data shows |
|---|---|
| What is compared | Word pairs (six datasets); word triples (151 E-KAR questions); single sentences (AnaloBench); narratives of up to 175 words (ARN); a goal and two procedures (PIQA); a premise and two causes or effects (COPA). |
| Single words or phrases | Every SAT, U2, U4, Google and BATS term is a single word. SCAN and E-KAR terms are often phrases. |
| Number of choices | Fixed at 2, 4 or 5 in most datasets; 3 to 5 in U2 and U4; 3 to 153 in SCAN. |
| Where the wrong choices came from | Supplied with the question (SAT, U2, U4, E-KAR); constructed by the repackager (Google, BATS; see section 2.1); every pairing of one term list (SCAN); other stems from the same file (AnaloBench); a narrative labelled for its similarity to the stem (ARN). |
| Whether the question needs something beyond stem and choices | COPA needs its cause-or-effect direction. The others do not. |
| What accompanies the question | Nothing but a label (relbert sets); explanations and relationship codes (E-KAR); a proverb and two experimental labels (ARN); nothing (AnaloBench, PIQA). |
| What the label describes | The question's origin (SAT); difficulty (U2, U4); the type of relationship (Google, BATS); subject area (SCAN); properties of the choices (ARN). |
| Whether questions are independent | SCAN, AnaloBench and ARN questions are built from a smaller pool of shared material (45 mappings; 340 sentences in 47 groups; 399 narratives). The others mostly stand alone. |

The practical consequence: packaging differences can be absorbed by reading each file correctly. Content differences cannot be designed away, and the last one bears directly on duplication analysis.

### 3.2 What all the datasets have in common

Every question record, in every dataset, provides:

- one stem;
- an ordered list of two or more choices;
- exactly one supplied answer, identifying one of the choices.

Every record also has a position in its file. That is the full extent of the common ground. In particular:

- **Not every record has an identifier.** The six relbert datasets have none.
- **Not every dataset has a label**, and where labels exist they mean different things.
- **A stem is not always a pair.** It may be a pair, a triple, or a text.

### 3.3 How stems, choices and answers are written

| Record structure | Stem | Choices | Supplied answer | Identifier |
|---|---|---|---|---|
| relbert (SAT, U2, U4, Google, BATS, SCAN) | List of two strings | List of two-string lists | Position, from 0 | None |
| E-KAR | One string, colons between terms | A list of letters and a parallel list of colon-separated strings | Letter | `id`, e.g. `bb6b40-en` |
| AnaloBench | Text | One cell; four lines beginning `A. ` to `D. ` | Letter | `Index`; restarts in each file |
| ARN | Text | Two columns | `1` or `2` | `id` |
| PIQA | Text | Two fields | `0` or `1`, in a second file, matched by line position | `id`, a long random identifier |
| COPA | Text, plus a cause-or-effect field | Two fields | `0` or `1` | `idx` |

### 3.4 What AEH adds, changes and leaves out

| Dataset | Adds | Changes | Leaves out |
|---|---|---|---|
| SAT | `id` from file position | 185 origin notes reduced to 3 categories | The original origin note |
| U2, U4, Google | `id` from file position | Nothing | Nothing |
| BATS | `id` from file position | File path shortened to a category name | The original path |
| SCAN | `id` from file position; eight facts in `meta` worked out from the two background files | Trailing space removed from one term (55 questions) | Nothing |
| E-KAR | `id` from file position; `category` | Colon-separated strings split into terms; spaces trimmed; letter converted to position; blank choice dropped in one record | Choice letters; relationship codes |
| AnaloBench | The test/dev division | Choice cell split into four texts; letter converted to position | Choice letters |
| ARN | The test/dev division; `category` from two columns | `1`/`2` converted to `0`/`1`; outer spaces trimmed (about 180 cells) | Nothing |
| PIQA | `id` from file position | Two files joined by position; outer spaces trimmed (about 230 cells) | Nothing |
| COPA | Nothing | Direction field becomes `kind` and `category` | Nothing |

Four general points:

- **AEH changes very little of substance.** It never rewords a stem or choice, never reorders choices, and never discards a question. The supplied answer always points to the same choice as in the source.
- **AEH's identifiers follow two different rules.** For the relbert sets, SCAN, E-KAR and PIQA, the number is the record's position, counting from 0. For AnaloBench, ARN and COPA, it is the source's own number.
- **An AEH identifier does not reliably state the split.** ARN and AnaloBench items in the `dev` portion still have identifiers reading `…/test/…`.
- **AEH's result files do not contain the question text.** They record the item's identifier, number of options, answer and scores. The text exists only in the source files.

### 3.5 Information useful for duplication and overlap analysis

I ran simple comparisons to see where repetition actually occurs. All figures are exact matches after lowercasing and collapsing spaces.

**Between datasets**

| Pair of datasets | Shared stems | Shared (stem, correct choice) | Shared word pairs anywhere |
|---|---|---|---|
| U2 and U4 | 136 | 128 | 710 |
| Google and BATS | 105 | 1 | 112 |
| SAT and U4 | 2 | 0 | 39 |
| SAT and U2 | 3 | 0 | 25 |
| SAT and BATS | 3 | 0 | 22 |
| All other pairs of word datasets | 0 to 7 | 0 | 0 to 20 |

- **U2 and U4 overlap heavily.** 137 U4 questions have a stem that is also in U2, and 103 of those are identical in every choice and in the answer. The overlap crosses the splits: 11 stems in U2's validation file are in U4's test file, and 11 the other way.
- **Google and BATS share stems but not questions.** 105 stems are common, such as `amman : jordan`. This is only visible when capitals are ignored, because Google writes `Amman` and BATS writes `amman`.
- **AnaloBench and ARN share no text.** Both are built around proverbs, but no AnaloBench sentence matches an ARN proverb or narrative exactly. Paraphrase was not tested.

**Between the test and validation files of one dataset**

No dataset repeats a whole analogy (stem with correct choice) across its two files. Below that level, the picture differs sharply:

| Dataset | Validation word pairs also in the test file | Validation stems that are a correct choice in the test file |
|---|---|---|
| SAT | 17 of 220 | 0 |
| U2 | 3 of 125 | 1 |
| U4 | 8 of 248 | 0 |
| E-KAR | 8 of 588 | 0 |
| Google | 140 of 234 | 42 of 50 |
| BATS | 568 of 927 | 124 of 199 |
| SCAN | 1,731 of 1,902 | 0 |

For E-KAR, a three-term stem or choice is counted as one unit.

**Within one file**

- BATS's test file has 34 questions that are another question turned around: one asks `a : b` with `c : d` correct, another asks `c : d` with `a : b` correct.
- AnaloBench Full is entirely made of such reversals: all 2,460 analogies occur in both directions.
- SCAN, AnaloBench and ARN reuse their material throughout, as described in sections 2.2, 2.4 and 2.5.

**What this means for the import**

Overlap occurs at four levels, and the import must keep enough to examine each:

| Level | Example from the data | What must be preserved |
|---|---|---|
| Whole question | 103 questions identical in U2 and U4 | Stem, every choice in order, answer |
| Underlying analogy | AnaloBench Subset pairs all present in Full | Stem and the choice the answer points to |
| Component | Google and BATS word pairs shared between test and validation | Every term of every choice, including wrong ones |
| Source grouping | 45 SCAN mappings; ARN proverbs | Labels, and the background files |

Three further points follow:

- **Original spelling must be kept.** Capitals, the trailing space in `public `, and the blank E-KAR choice are all facts about the sources. Matching should use a separate comparison form, as your guideline's Decision 3 already provides.
- **Dataset and file membership must be kept for every record**, since the same content legitimately appears in more than one place.
- **Wrong choices matter.** Most of the component-level overlap above lies in wrong choices, not in stems or correct answers.

---

## 4. Relationship between AEH and analogy_gold

### 4.1 The two possible routes

**Route A: import the original source files.**

- Keeps everything the source provides, including what AEH leaves out: SAT's origin notes, E-KAR's relationship codes, the blank choice, original spelling.
- Does not depend on AEH's reading of the data.
- On its own, does not say which records AEH uses, what AEH calls them, or which portion AEH assigned them to. To work that out, `analogy_gold` would have to repeat AEH's loading rules, and the two copies of those rules could drift apart unnoticed.

**Route B: import a structured export of what AEH loads.**

- States exactly what AEH presents and under what identifier.
- Loses the source information AEH does not keep.
- Makes `analogy_gold`'s holdings only as complete as AEH's current loaders.

### 4.2 Recommendation: both, each for what it is good at

1. **`analogy_gold` imports the original source files** from its own copy of them, kept in its own folder. These are the content.
2. **AEH writes a plain item list**, and `analogy_gold` imports it as one more set of files. This is the statement of what AEH uses.

The two are tied together by facts that either side can check independently:

| Question | How it is answered |
|---|---|
| Did both applications start from the same file? | The file checksum. AEH already records one for every file in `data/MANIFEST.json`; `analogy_gold` computes its own on import. |
| Which source record is this AEH item? | Each line of the item list names the source file by checksum and the record by position. |
| Does AEH present what the source says? | The item list carries AEH's stem, options and answer. They can be compared with the source record. |

The item list would have one line per AEH item. An illustrative line:

```json
{"aeh_id": "sat/test/0", "benchmark": "sat", "subset": "sat", "split": "test", "kind": "word", "category": "real SAT", "stem": ["beauty", "aesthete"], "options": [["pleasure", "hedonist"], ["emotion", "demagogue"], ["opinion", "sympathizer"], ["seance", "medium"], ["luxury", "ascetic"]], "answer": 0, "meta": {}, "source": [{"sha256": "24a37fa9598ac47de643e6b98045987cc3b4443a82eb1832c937bfe15b438eda", "record_no": 1}]}
```

Everything before `source` is what AEH already produces for each item. Only the `source` pointer is new. It is a list because a PIQA item comes from two records, one in each file.

**Why this keeps the applications independent**

- The only things exchanged are files: the source files, AEH's manifest, and the item list.
- `analogy_gold` never opens AEH's folders, imports its Python modules, or knows its loading rules.
- AEH never reads the `analogy_gold` database.
- If AEH changes how it loads a dataset, it writes a new item list. `analogy_gold` imports it and the differences are visible as data.

### 4.3 What can be done before AEH is changed

The item list requires a small addition to AEH, which is outside this assignment. Until it exists, correspondence can still be established, less directly:

- **At file level, now.** AEH's existing `data/MANIFEST.json` lists every file with its checksum. It is tracked in AEH's Git repository.
- **At record level, by rule.** AEH's identifiers follow the two rules in section 3.4. Applying them by hand links each AEH item to a source record. AEH's result files then confirm the number of options and the answer for every item that was scored.

This works for today's data. Its weakness is that the rules live in this document, not in a file AEH produces.

### 4.4 What "used by AEH" covers

The phrase has three meanings, and the item list addresses the first:

| Meaning | Size | Where it is recorded |
|---|---|---|
| Items AEH can load | 11,661 | The proposed item list |
| Items AEH's design assigns to evaluation or to prompt selection | Determined by benchmark and split | The item list's `benchmark` and `split`, with AEH's `config.yaml` |
| Items scored in a particular run | 6,489 in the main evaluation | AEH's result files |

The third belongs to AEH's experiment records. It need not be imported for duplication analysis, though the result files could be imported the same way if that becomes useful.

---

## 5. Proposed import tables

### 5.1 The design in brief

Four tables:

```
import_source ──┐
                ├──< import_file ──< import_record
import_dataset ─┘
```

| Table | One row per | Rows for the present material |
|---|---|---|
| `import_source` | Place a set of files was acquired from, at a stated revision | 8, plus 1 for the AEH item list |
| `import_dataset` | Named collection of questions | 11 |
| `import_file` | File acquired | 22, plus the item-list files |
| `import_record` | Record in a file | 13,995, plus 11,661 item-list lines |

The central decision is how to store a record. The proposal stores it once, whole, as a set of named fields and their values, under the source's own field names, in a single column. Four reasons:

- **It is as-is.** No field is interpreted, renamed, split or dropped at import.
- **It is general.** A new dataset with new fields needs no new table and no new column.
- **It keeps the import independent of the later design.** Nothing here presumes what a normalized "question" or "analogy" will look like.
- **It handles nesting.** A choice list of 153 pairs, or E-KAR's irregular relationship codes, are stored as they stand.

PostgreSQL's `jsonb` type does this and remains searchable with ordinary SQL.

### 5.2 Table definitions

These are illustrative definitions for review, not a migration.

```sql
CREATE TABLE import_source (
    id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name        text NOT NULL,
    location    text,
    revision    text,
    citation    text,
    license     text,
    acquired_on date,
    notes       text,
    UNIQUE NULLS NOT DISTINCT (name, revision)
);

CREATE TABLE import_dataset (
    id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name        text NOT NULL UNIQUE,
    description text,
    notes       text
);

CREATE TABLE import_file (
    id              bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    source_id       bigint NOT NULL REFERENCES import_source (id),
    dataset_id      bigint NOT NULL REFERENCES import_dataset (id),
    path_in_source  text NOT NULL,
    split_label     text,
    serialization   text NOT NULL,
    record_layout   text NOT NULL,
    record_id_field text,
    byte_size       bigint NOT NULL,
    sha256          text NOT NULL UNIQUE CHECK (sha256 ~ '^[0-9a-f]{64}$'),
    record_count    integer NOT NULL,
    imported_at     timestamptz NOT NULL DEFAULT now(),
    notes           text,
    UNIQUE (source_id, path_in_source)
);

CREATE TABLE import_record (
    id               bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    file_id          bigint NOT NULL REFERENCES import_file (id),
    record_no        integer NOT NULL CHECK (record_no >= 1),
    source_record_id text,
    content          jsonb NOT NULL,
    UNIQUE (file_id, record_no)
);

CREATE INDEX ON import_record (source_record_id);
```

**`import_source`**: where files were acquired.

| Column | Purpose |
|---|---|
| `id` | Primary key. |
| `name` | Short name of the place, e.g. `relbert/analogy_questions`. |
| `location` | Web address, where known. |
| `revision` | The pinned version: a commit, a record number, a date. Empty where the source has none. |
| `citation`, `license` | As stated by the source or recorded at acquisition. Optional; may be corrected later. |
| `acquired_on` | Date of download, where known. |
| `notes` | Anything else, such as a known discrepancy with the source's README. |

Constraint: a name and revision together appear once. A later revision of the same place is a new row.

**`import_dataset`**: the named collections.

| Column | Purpose |
|---|---|
| `id` | Primary key. |
| `name` | The dataset's name: `SAT`, `U2`, `E-KAR`. Unique. |
| `description` | What it is, and its original authors or citation where these differ from the source's. |
| `notes` | Free text. |

This table is separate from `import_source` because the data requires it: one source supplies six datasets, and SCAN draws on three sources.

**`import_file`**: one row per file. This is where a source and a dataset meet.

| Column | Purpose |
|---|---|
| `id` | Primary key. |
| `source_id` | The source the file was acquired from. Foreign key. |
| `dataset_id` | The dataset the file belongs to. Foreign key. |
| `path_in_source` | The file's path within the source, e.g. `dataset/sat/test.jsonl`. |
| `split_label` | The portion as the source names it: `test`, `valid`, `validation`, `dev`. Empty where there is none. |
| `serialization` | How the file is written: `jsonl`, `csv`, `parquet`, `lines`. |
| `record_layout` | A name for the record structure, e.g. `relbert_question`. Tells later steps how to read `content`. |
| `record_id_field` | Which original field holds the record identifier, e.g. `id`, `Index`, `idx`. Empty if the source has none. |
| `byte_size`, `sha256` | Size and checksum of the file as acquired. |
| `record_count` | Number of records imported from it. |
| `imported_at` | When it was imported. |
| `notes` | Free text, e.g. "answers for `dev.jsonl`, matched by line position". |

Constraints:

- `sha256` is unique. The same unchanged file cannot be imported twice, which is the guideline's requirement that repeated imports create no extra copies.
- A path appears once per source.

**`import_record`**: one row per record.

| Column | Purpose |
|---|---|
| `id` | Primary key. Has no meaning beyond identifying the row. |
| `file_id` | The file the record came from. Foreign key. |
| `record_no` | The record's position in the file, counting from 1. For a CSV file, the header is not counted and a row spanning several lines counts once. |
| `source_record_id` | The source's own identifier, exactly as given, copied from the field named in `record_id_field`. Empty if the source has none. |
| `content` | The record itself: every field under its original name, every value as the source gives it. |

Constraints:

- A position appears once per file.
- `source_record_id` is indexed but not required to be unique. Whether a source's identifiers are unique is a fact about the source, to be observed, not enforced. In the present files they all are, within a file.

How `content` is filled for each file format:

| Format | `content` |
|---|---|
| JSON Lines | The record's own fields and values. |
| CSV | One field per column, named by the header. Every value is text, exactly as in the cell, including empty cells. |
| Parquet | One field per column, with the file's own numbers and text. |
| Plain list | The line, as a single text value. |

### 5.3 How the requirements are met

| Requirement | Where |
|---|---|
| Acquired content | `import_record.content` |
| Original identifiers | `import_record.source_record_id`; position in `record_no` for sources with none |
| Available provenance | `import_source`; `import_file.path_in_source`, `sha256`, `byte_size` |
| Supplied answers | Inside `content`, in the source's own form; PIQA's as records of its labels file |
| Source dataset membership | `import_record` → `import_file` → `import_dataset` |
| Independence from the normalized design | Nothing in these tables refers to stems, choices, terms or analogies |

### 5.4 What is deliberately absent

- **No answer column.** The six structures write the answer four ways, and PIQA's is in another file. Reading it is interpretation, and belongs to the next step.
- **No stem or choice columns**, for the same reason.
- **No correction, review or status columns.** The guideline asks that corrections not overwrite source records. These tables are never updated after import; corrections belong in a later layer.
- **No table of formats or layouts.** `serialization` and `record_layout` are plain labels. There are ten layouts in all.
- **No AEH-specific table.** AEH's item list is imported like any other file.

### 5.5 Alternatives considered

| Alternative | Why not preferred |
|---|---|
| One import table per record structure, with a column per source field | The conventional staging approach, and reasonable for flat files such as ARN. But it needs about nine tables now and a new one for each future source, and still needs a nested column for SCAN's choices and E-KAR's relationship codes. |
| One row per field value (record, field name, value) | Fully general, but nested values do not fit without further tables, and reading a record back means reassembling it. |
| Store each record as its original line of text | Exact, but a Parquet row has no text, and nothing could be searched without parsing it again. |
| Import only AEH's item list | Loses what AEH leaves out (section 4.1). |

What `jsonb` does not keep is the order of fields within a record and the spacing between them. Both are packaging. The values, including stray spaces, blank choices and the order of choices, are kept exactly. The original file, held in `analogy_gold`'s folder and matched by checksum, remains the byte-for-byte reference.

---

## 6. Worked examples

These show how actual records would be stored. Identifiers (`id` values) are invented for the illustration. Checksums are shortened to their first eight characters; the tables would hold all 64.

### 6.1 Sources and datasets

`import_source`:

| id | name | revision | citation | license |
|---|---|---|---|---|
| 1 | `relbert/analogy_questions` | `d607d2b6…` | Ushio et al. 2021, ACL | CC-BY-NC-4.0 (per README) |
| 2 | `jiangjiechen/ekar_english` | `a4aa3ae5…` | Chen et al. 2022, ACL Findings | see README |
| 3 | `jhu-clsp/AnaloBench` | `58c09414…` | Ye et al. 2024, EMNLP | see README |
| 4 | Zenodo: ARN dataset | record 11044026 | Sourati et al. 2024, TACL | see Zenodo record |
| 5 | AI2: `physicaliqa-train-dev.zip` | | Bisk et al. 2020, AAAI | AFL-3.0 (per dataset card) |
| 6 | `aps/super_glue` | `3de24cf8…` | Roemmele et al. 2011; Wang et al. 2019 | BSD 2-Clause |
| 7 | `taczin/SCAN_analogies` | `91cb1ef1…` | Czinczoll et al. 2022 | MIT |
| 8 | `relbert/scientific_and_creative_analogy` | `6c1379cb…` | relbert packaging of Czinczoll et al. 2022 | other; underlying data MIT |
| 9 | AEH item list | AEH's Git commit | | |

`import_dataset`: eleven rows, `SAT`, `U2`, `U4`, `Google`, `BATS`, `SCAN`, `E-KAR`, `AnaloBench`, `ARN`, `PIQA`, `COPA`.

### 6.2 Files

`import_file`, a selection:

| id | source | dataset | path_in_source | split_label | serialization | record_layout | record_id_field | byte_size | sha256 | record_count |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 1 | SAT | `dataset/sat/test.jsonl` | test | jsonl | `relbert_question` | | 73,701 | `24a37fa9…` | 337 |
| 11 | 1 | SCAN | `dataset/scan/test.jsonl` | test | jsonl | `relbert_question` | | 3,180,529 | `33899603…` | 1,616 |
| 13 | 8 | SCAN | `data.jsonl` | | jsonl | `scan_mapping` | `id` | 21,838 | `3b9cdb25…` | 45 |
| 14 | 7 | SCAN | `data/SCAN_dataset.csv` | | csv | `scan_term_pair` | | 19,988 | `64fad809…` | 451 |
| 15 | 2 | E-KAR | `test.json` | test | jsonl | `ekar_question` | `id` | 251,487 | `a71bd48e…` | 262 |
| 17 | 3 | AnaloBench | `AnaloBench-T1-Subset-S1.csv` | | csv | `analobench_question` | `Index` | 179,818 | `48183efe…` | 340 |
| 18 | 3 | AnaloBench | `AnaloBench-T1-Full-S1.csv` | | csv | `analobench_question` | `Index` | 1,302,577 | `fd74bf2a…` | 2,460 |
| 19 | 4 | ARN | `arn.csv` | | csv | `arn_question` | `id` | 1,256,913 | `a866fe53…` | 1,095 |
| 20 | 5 | PIQA | `dev.jsonl` | dev | jsonl | `piqa_question` | `id` | 580,477 | `a73f46cb…` | 1,838 |
| 21 | 5 | PIQA | `dev-labels.lst` | dev | lines | `piqa_label` | | 3,676 | `b4192dc3…` | 1,838 |
| 22 | 6 | COPA | `copa/validation-00000-of-00001.parquet` | validation | parquet | `copa_question` | `idx` | 11,975 | `247a7f58…` | 100 |
| 23 | 9 | SAT | `sat.jsonl` | | jsonl | `aeh_item` | `aeh_id` | | | 374 |

Points to notice:

- Files 1 and 11 share a record layout although they belong to different datasets. Files 11, 13 and 14 belong to one dataset although they come from three sources.
- AnaloBench's two files carry no split label, because the source gives none. "Subset" and "Full" are distinguished by path.
- File 23 is the proposed AEH item list for SAT. Its size and checksum would be whatever AEH produces.

### 6.3 Records

Each example gives the `import_record` row: file, position, original identifier, content.

**Word-pair question (SAT).** File 1, `record_no` 1, `source_record_id` empty:

```json
{"stem": ["beauty", "aesthete"], "answer": 0, "choice": [["pleasure", "hedonist"], ["emotion", "demagogue"], ["opinion", "sympathizer"], ["seance", "medium"], ["luxury", "ascetic"]], "prefix": "190 FROM REAL SATs"}
```

U2, U4, Google and BATS records are stored the same way. The original `prefix`, which AEH does not keep, is preserved.

**SCAN question.** File 11, `record_no` 1, `source_record_id` empty (25 of the 28 choices not shown):

```json
{"stem": ["conformance", "breeding"], "choice": [["natural selection", "species"], ["natural selection", "competition"], ["natural selection", "adaptation"], …], "answer": 7, "prefix": "science"}
```

**SCAN term lists.** File 13, `record_no` 31, `source_record_id` `30`:

```json
{"id": 30, "reference": ["artificial selection", "natural selection"], "source": ["artificial selection", "breeds", "selection", "conformance", "artificial", "popularity", "breeding", "domesticated"], "target": ["natural selection", "species", "competition", "adaptation", "natural", "fitness", "mating", "wild"], "target_random": ["wild", "competition", "fitness", "adaptation", "natural selection", "species", "mating", "natural"], "type": "science"}
```

This shows why position and identifier are kept separately: the 31st record has identifier 30.

**SCAN authors' table.** File 14, `record_no` 42, `source_record_id` empty:

```json
{"target": "natural selection", "source": "artificial selection", "targ_word": "adaptation", "src_word": "conformance", "alternatives": "", "analogy_type": "science"}
```

A CSV row becomes one field per column. The empty cell is kept as empty text.

**E-KAR question with a missing choice.** File 15, `record_no` 22, `source_record_id` `328e33-en` (explanations cut):

```json
{"id": "328e33-en", "question": "candle:electric light", "choices": {"label": ["A", "B", "C", "D"], "text": ["abacus:computer", "carrier pigeon:telegraph", "\n", "television:movies"]}, "answerKey": "A", "explanation": ["\"candle\" and \"light\" share the same function, …", …], "relation": [[["candle", "electric light", "R2.4"]], [], [], [[]], []]}
```

The blank choice, the colon-separated strings, the letter answer and the irregular relationship codes are all stored as found. A three-term E-KAR question is stored identically; nothing in the table needs to know how many terms a stem has.

**AnaloBench question.** File 17, `record_no` 1, `source_record_id` `0` (choices B and C cut):

```json
{"Index": "0", "Sentence": "All that glitters is not gold.", "Options": "A. Don't trust everything on the social media. It appears that people are having the best time of their lives, but remember, it can be fake.\nB. They think they’ve won the contract …\nC. After seeing Tim being disappointed …\nD. A fallen tree cannot provide shade.", "Label": "A"}
```

The four choices stay in one cell, with their letters and line breaks. Separating them is left to the next step. The first row of the Full file is stored as file 18, `record_no` 1, also with `source_record_id` `0`; the two are distinguished by file.

**ARN question.** File 19, `record_no` 1, `source_record_id` `1` (narratives cut):

```json
{"id": "1", "proverb": "April showers bring forth May flowers", "query_narrative": "Johnny was having a very hard time at work. …", "first_choice": "She had been devastated when the relationship ended …", "second_choice": "The man had been in the job for ten years …", "distractor_similarity": "high", "analogy_level": "far", "correct_answer": "1"}
```

Because identifier 753 is absent from the file, `record_no` and `source_record_id` part company from the 753rd record onward.

**PIQA question and its answer.** File 20, `record_no` 1, `source_record_id` `c36c629e-12e9-43cc-8936-e1a96d869ab0` (solutions cut):

```json
{"id": "c36c629e-12e9-43cc-8936-e1a96d869ab0", "goal": "How do I ready a guinea pig cage for it's new occupants?", "sol1": "Provide the guinea pig with a cage full of a few inches of bedding made of ripped paper strips, …", "sol2": "Provide the guinea pig with a cage full of a few inches of bedding made of ripped jeans material, …"}
```

File 21, `record_no` 1, `source_record_id` empty:

```json
"0"
```

The answer is a record in its own right. It belongs to the question with the same `record_no` in the companion file, which is exactly how the source expresses it.

**COPA question.** File 22, `record_no` 1, `source_record_id` `0`:

```json
{"premise": "The man turned on the faucet.", "choice1": "The toilet filled with water.", "choice2": "Water flowed from the spout.", "question": "effect", "idx": 0, "label": 1}
```

Here `idx` and `label` are numbers, because the Parquet file stores them as numbers.

**AEH item-list line.** File 23, `record_no` 1, `source_record_id` `sat/test/0`: the line shown in section 4.2.

### 6.4 Checking correspondence with AEH

With both kinds of record imported, the question "does every AEH item point to a source record we hold?" is one query. It lists any item that does not:

```sql
SELECT item.source_record_id AS aeh_id
FROM import_record item
JOIN import_file item_file ON item_file.id = item.file_id
                          AND item_file.record_layout = 'aeh_item'
LEFT JOIN import_file src_file
       ON src_file.sha256 = item.content -> 'source' -> 0 ->> 'sha256'
LEFT JOIN import_record src
       ON src.file_id = src_file.id
      AND src.record_no = (item.content -> 'source' -> 0 ->> 'record_no')::integer
WHERE src.id IS NULL;
```

A similar comparison of the item's answer and number of options against the source record would list one expected difference in the present data: `ekar/test/21`, where AEH presents three options and the source has four, one of them blank.

---

## 7. Looking ahead to normalization

This section does not propose a normalized design. It notes what the data suggests the next step will have to deal with, so that the import layer can be judged against it.

**Reading each layout.** One rule per `record_layout` would turn `content` into a stem, ordered choices and an answer:

| Layout | Stem from | Choices from | Answer from |
|---|---|---|---|
| `relbert_question` | `stem` | `choice` | `answer`, counted from 0 |
| `ekar_question` | `question`, split on colons | `choices.text`, each split on colons | `answerKey`, matched to `choices.label` |
| `analobench_question` | `Sentence` | `Options`, split at the lettered lines | `Label`, matched to the letters |
| `arn_question` | `query_narrative` | `first_choice`, `second_choice` | `correct_answer`, counted from 1 |
| `piqa_question` with `piqa_label` | `goal` | `sol1`, `sol2` | The label record at the same position |
| `copa_question` | `premise` with `question` | `choice1`, `choice2` | `label`, counted from 0 |

These are the same readings AEH's loaders perform. The import tables supply everything each one needs.

**What the data suggests the normalized structures must allow:**

- A question with any number of choices, from 2 to at least 153.
- A stem or choice that is a pair of terms, a triple of terms, or a passage of text.
- A choice whose shape differs from its stem (the two-term choice under a three-term E-KAR stem).
- Terms that are phrases, and terms whose capitalization carries meaning.
- The same stem, choice or word pair appearing in several questions, files and datasets, without being counted as several things.
- A distinction between the question (stem, choices, answer) and the analogy it tests (stem with correct choice). AnaloBench and ARN ask the same analogy several times with different wrong choices.
- Groupings above the question: a SCAN mapping, an AnaloBench group of analogous sentences, an ARN proverb.
- Labels of differing meaning, kept as supplied without being merged into one scheme.
- Source defects (a blank choice, a repeated choice, a trailing space) recorded as corrections alongside the original.

**One caution on SCAN.** Normalized naively, its 1,794 questions yield 133,302 choice pairs, twelve times the number of questions in all datasets combined. Its content is far better described by the 45 mappings in the background file.

---

## 8. Unresolved questions

### Decisions for you

1. **Should the AEH item list be built?** The recommendation in section 4.2 needs a small addition to AEH. The alternative is the rule-based check in section 4.3, which needs no change to AEH but leaves the rules in a document.

2. **Should PIQA and COPA be imported?** They are not analogies. Importing them costs nothing in the proposed tables and makes the record of AEH's material complete. I would import them and leave them out of analogy normalization, but it is your call whether they belong in `analogy_gold` at all.

3. **Should both AnaloBench files be imported?** Every Subset analogy is also in Full. AEH's main evaluation used only Subset. Importing both is simple and lets the overlap be shown; counting both in any analysis would count 340 analogies twice.

4. **Should the SCAN background files be imported?** I recommend yes. They are small, and they hold the 45 mappings from which all SCAN questions were generated.

5. **Should portions AEH has not evaluated be imported?** The validation files and AEH's `dev` portions were used to choose prompt wording, so they matter for overlap. E-KAR and AnaloBench Full have not been evaluated beyond trial runs. The proposal assumes everything AEH can load is imported.

6. **Where should the original files be kept?** The proposal assumes `analogy_gold` keeps its own copy in a folder, about 8 MB in all, and stores each file's checksum. The alternative is to store the file itself in the database as well, so that a database backup contains everything.

### Things the data leaves open

7. **SAT's origin and license.** The download's README does not mention SAT. The records carry origin notes, but nothing states who compiled the collection or on what terms. The `citation` and `license` for this dataset would have to be supplied from outside the files.

8. **Who built the Google and BATS questions.** The files AEH uses are multiple-choice versions prepared by the relbert authors from collections that were not multiple-choice. The original collections were not acquired, so the files cannot show how closely the questions follow them.

9. **The meaning of E-KAR's empty relationship entries.** `[]` and `[[]]` both occur and I could not establish the difference.

10. **Mismatches between sources and their own documentation.** E-KAR's validation count (118 against 119), AnaloBench Full's row count (2,460 against 24.4 thousand), ARN's missing record 753. The files are what AEH uses; whether anything is missing upstream cannot be determined from them.

11. **Near-duplicates in the sentence and narrative datasets.** Exact matching found nothing in common between AnaloBench and ARN. Whether they share paraphrased material is untested, and exact matching will not answer it.

12. **Parts of these sources that AEH never downloaded.** E-KAR's training portion (870 records per its README), further relbert datasets, AnaloBench's longer-story and retrieval versions, and the rest of PIQA and COPA. They are outside "currently available to AEH" and are not covered here.
