# Notices

## Software licence

Analogy_Gold software and author-written documentation in this repository are licensed under the **Apache License 2.0**. See [`LICENSE`](LICENSE).

Copyright 2026 David Long

## Software licence vs dataset rights (read this before redistributing anything)

The Apache License 2.0 grants rights only in **this project's own code and author-written documentation**. It does **not**:

- re-licence SAT, U2, U4, Google, BATS, SCAN, E-KAR, AnaloBench, ARN, AnalogyKB, StoryAnalogy, ProPara-Logy, or any other third-party corpus;
- authorize uploading those corpora, database dumps that contain them, or derived training JSONL that embeds their text to GitHub or other public hosts;
- override non-commercial, share-alike, or “no licence stated” terms recorded in the import configurations.

Users must obtain each dataset from its publisher under that publisher's terms. Checksums and acquisition instructions in this repository are aids to verification, not a grant of redistribution rights.

## What the software licence does not cover

Apache-2.0 covers the software and documents written for this project (for example code under `src/`, `scripts/`, `migrations/`, `tests/`, `config/`, and the Markdown documentation that does not reproduce third-party dataset text).

It does **not** extend to third-party analogy datasets or to material derived from them. Each dataset keeps the terms of its own publisher. Using this repository does not grant any right to redistribute those datasets.

## Third-party material this project uses and does not include

Original files are obtained by the user and stored under `data/raw/` (Git-ignored). Import configurations and [`docs/retained_source_files.md`](docs/retained_source_files.md) record locations, revisions, checksums and the project's reading of each publisher's terms as of the acquisition dates given there. That reading is not legal advice.

| Material | Recorded terms (project documents; verify upstream) |
|---|---|
| SAT, U2, U4, Google, BATS (`relbert/analogy_questions`) | CC-BY-NC-4.0 (per upstream README). SAT origin not fully stated. |
| SCAN questions / mappings / authors' table | MIT / mixed packaging notes; see import configuration |
| E-KAR | afl-3.0 stated incompletely on the dataset card |
| AnaloBench | apache-2.0 (card header) |
| ARN (Zenodo 11044026) | No licence stated in the retained files |
| AnalogyKB | No licence stated; drawn from ConceptNet (CC BY-SA 4.0) and Wikidata (CC0) |
| StoryAnalogy | MIT on the authors' hosts; upstream ROCStories / ProPara / benchmark-derived text rights not documented |
| ProPara-Logy (ParallelPARC) | MIT on the repository; ProPara parts Apache-2.0; separate data licence not always explicit |

**Must not be published in this repository:** contents of `data/raw/`, database dumps, and exports or training corpora that embed third-party text (including AnalogyKB-derived examples).

## Companion project

[Analogy Evaluation Harness (AEH)](https://github.com/onareach/analogy_evaluation_harness) is a separate repository. Analogy_Gold informed dataset-structure investigation alongside AEH but was **not** an operational dependency of AEH's principal fine-tuning experiments.
