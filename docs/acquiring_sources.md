# Acquiring source files (without redistributing them)

This repository does **not** ship third-party analogy datasets. Retained originals belong under `data/raw/` on your machine and are ignored by Git. Import configurations already record each source's location, pinned revision, licence note, byte size, SHA-256 digest and record count.

## What to fetch

| Group | Import configuration | Upstream (pinned in the configuration) |
|---|---|---|
| Nine AEH analogy benchmarks (19 files) | `config/import_aeh_benchmarks.toml` | Hugging Face / Zenodo / GitHub entries in that file |
| E-KAR training split | `config/import_ekar_train.toml` | Hugging Face `jiangjiechen/ekar_english` |
| Prospective training sources | `config/import_training_sources.toml` | AnalogyKB, StoryAnalogy, ParallelPARC |

Paths, sizes and checksums for retained files are also listed in [`retained_source_files.md`](retained_source_files.md) and [`retained_source_files.sha256`](retained_source_files.sha256).

## Suggested procedure

1. Create `data/raw/` if needed.
2. Download each upstream archive or repository at the **revision named in the import configuration**. Prefer the publisher's GitHub or Hugging Face page; do not copy from a private local AEH tree unless you already hold those files lawfully.
3. Place files so that each `stored_path` in the configuration exists under `data/raw/`.
4. Verify:

```bash
python scripts/verify_retained_sources.py
# or, when the full set is present:
python scripts/verify_retained_sources.py --require-all
```

5. Import only after checksums match:

```bash
analogy-gold import config/import_aeh_benchmarks.toml
analogy-gold verify-imports
```

## Relationship to AEH downloads

The companion project [Analogy Evaluation Harness (AEH)](https://github.com/onareach/analogy_evaluation_harness) publishes download scripts for the same benchmarks. Using AEH's downloaders and then pointing Analogy_Gold at the resulting files is acceptable when the revisions and checksums match. Analogy_Gold does not import AEH code and does not require AEH to be installed for database import or normalization.

## Training-corpus extras

Building the file-based training corpus (`scripts/build_training_corpus.py`) additionally needs:

- the FLAN-T5 tokenizer file named in `config/training_corpus_v1.toml` (obtain from the `google/flan-t5-large` tokenizer published with that model);
- the AEH evaluation-item manifest (includes item stems and options used only for overlap checks), placed at `data/external/aeh_eval_items.jsonl` (or another path you set in the configuration), with the SHA-256 recorded there. Redistribute that file only under AEH’s terms.

Those artifacts are not redistributed here. See [`training_corpus.md`](training_corpus.md).

## Licensing reminder

Permission to download a dataset for research is not the same as permission to republish it. See [`../NOTICE.md`](../NOTICE.md) and [`training_source_audit.md`](training_source_audit.md).
