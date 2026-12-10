# analogy_gold: Retained Source Files

The original files kept under `data/raw/`, as of 2026-12-04. They are the byte-for-byte reference for everything that is imported. They are never edited.

The 19 benchmark files were imported on 2026-11-25, and 7 files of prospective training material on 2026-12-04. Every imported record was compared with its file. See `importing.md`.

## How they were obtained

- The 19 benchmark files were copied on 2026-11-25 from the local AEH project (`../data/raw/`, beside this project). Nothing was downloaded again, and AEH was not changed.
- Each copy was checked against AEH's manifest, `../data/MANIFEST.json` (created 2026-11-16T18:45:45+00:00; sha256 `09559aa576d9ee9f2a7eb810bb6c5186f3aa5ea2d2ad7b70a2b6234a07fa9584`). The manifest records the size, sha256 checksum and number of rows of each file as AEH downloaded it.
- PIQA and COPA are not analogy benchmarks and were not copied.

## Benchmark files

All 19 match the manifest in both size and checksum. Paths are relative to `data/raw/`, which is the form `tbl_import_file.stored_path` will use.

| Dataset | Retained file | Bytes | Records | Manifest check |
|---|---|---|---|---|
| SAT | `relbert_analogy_questions/dataset/sat/test.jsonl` | 73,701 | 337 | matches |
| SAT | `relbert_analogy_questions/dataset/sat/valid.jsonl` | 7,994 | 37 | matches |
| U2 | `relbert_analogy_questions/dataset/u2/test.jsonl` | 40,778 | 228 | matches |
| U2 | `relbert_analogy_questions/dataset/u2/valid.jsonl` | 4,220 | 24 | matches |
| U4 | `relbert_analogy_questions/dataset/u4/test.jsonl` | 79,426 | 432 | matches |
| U4 | `relbert_analogy_questions/dataset/u4/valid.jsonl` | 8,886 | 48 | matches |
| Google | `relbert_analogy_questions/dataset/google/test.jsonl` | 90,525 | 500 | matches |
| Google | `relbert_analogy_questions/dataset/google/valid.jsonl` | 9,030 | 50 | matches |
| BATS | `relbert_analogy_questions/dataset/bats/test.jsonl` | 420,995 | 1,799 | matches |
| BATS | `relbert_analogy_questions/dataset/bats/valid.jsonl` | 46,530 | 199 | matches |
| SCAN questions | `relbert_analogy_questions/dataset/scan/test.jsonl` | 3,180,529 | 1,616 | matches |
| SCAN questions | `relbert_analogy_questions/dataset/scan/valid.jsonl` | 343,356 | 178 | matches |
| E-KAR | `ekar_english/test.json` | 251,487 | 262 | matches |
| E-KAR | `ekar_english/validation.json` | 110,793 | 118 | matches |
| AnaloBench | `analobench/AnaloBench-T1-Subset-S1.csv` | 179,818 | 340 | matches |
| AnaloBench | `analobench/AnaloBench-T1-Full-S1.csv` | 1,302,577 | 2,460 | matches |
| ARN | `arn_zenodo_11044026/arn.csv` | 1,256,913 | 1,095 | matches |
| SCAN term lists | `relbert_scientific_and_creative_analogy/data.jsonl` | 21,838 | 45 | matches |
| SCAN authors' table | `scan_analogies/data/SCAN_dataset.csv` | 19,988 | 451 | matches |
| **Total** | **19 files** | **7,449,384** | **10,219** | **19 of 19 match** |

"Records" is the row count given by the manifest. The import counted the same number in every file.

Full checksums are in `retained_source_files.sha256`.

## Where each folder came from

| Folder | Source | Pinned version |
|---|---|---|
| `relbert_analogy_questions/` | Hugging Face dataset `relbert/analogy_questions` | commit `d607d2b6dbe4cf86623fa542bc6d696e10ec3799` |
| `ekar_english/` | Hugging Face dataset `jiangjiechen/ekar_english` | commit `a4aa3ae597a4308ef79cd34138a2ddeba611ed51` |
| `analobench/` | Hugging Face dataset `jhu-clsp/AnaloBench` | commit `58c09414e35f38dd010e7cc87d3e2a5d24f151cc` |
| `arn_zenodo_11044026/` | Zenodo record 11044026 | the record number |
| `relbert_scientific_and_creative_analogy/` | Hugging Face dataset `relbert/scientific_and_creative_analogy` | commit `6c1379cb6e1554f34c878040af700aa798bf9f62` |
| `scan_analogies/` | GitHub repository `taczin/SCAN_analogies` | commit `91cb1ef118178be2710e09d16d381ea8b1d1fab4` |

The ARN file is named `Analogical Reasoning on Narratives (ARN) dataset.xlsx - Sheet1.csv` at Zenodo. AEH saved it as `arn.csv`, and that name is kept here.

## Accompanying files

Kept beside the data for reference. They hold no records and will get no database row.

| Retained file | Bytes | Check |
|---|---|---|
| `relbert_analogy_questions/README.md` | 4,493 | not listed in the manifest; identical to AEH's copy |
| `ekar_english/README.md` | 7,815 | not listed in the manifest; identical to AEH's copy |
| `analobench/README.md` | 5,175 | not listed in the manifest; identical to AEH's copy |
| `scan_analogies/README.md` | 1,447 | matches the manifest |
| `scan_analogies/LICENSE` | 1,063 | matches the manifest |

AEH's manifest also lists a `README.md` for `relbert/scientific_and_creative_analogy`, but AEH's local copy does not contain it, so it is not retained.

## Source documentation

Documents in which a source's authors explain what their records hold. They hold no records and get no database row. A document is retained where normalized information rests on it, and where its licence allows a copy to be kept.

| Retained file | Bytes | What it is | Licence |
|---|---|---|---|
| `ekar_english/documentation/2022.findings-acl.311.pdf` | 1,219,513 | Chen et al. (2022), *E-KAR: A Benchmark for Rationalizing Natural Language Analogical Reasoning*, Findings of ACL 2022, pages 3941-3955. Downloaded on 2026-12-03 from <https://aclanthology.org/2022.findings-acl.311.pdf>. | © 2022 Association for Computational Linguistics. The ACL Anthology licenses material published in or after 2016 under Creative Commons Attribution 4.0 International, which permits keeping and sharing a copy with attribution. |

Table 5 of the paper (Appendix B) is where the names, groups and definitions of E-KAR's 28 relations in `config/source_information.toml` were taken from. The table also gives an example and a coverage figure for each relation; those are left in the paper and are not stored in the database.

## Prospective training material

Obtained on 2026-12-04, each from its publisher at a pinned version. `training_source_audit.md` describes what the files hold.

| Folder | Source | Pinned version | Files | Bytes |
|---|---|---|---|---|
| `analogykb/` | GitHub repository `siyuyuan/analogykb` | commit `81d6db5ab9caed41e723b47993f3e6daa051104f` | 7 | 84,607,809 |
| `ekar_english/train.json` | Hugging Face dataset `jiangjiechen/ekar_english` | commit `a4aa3ae597a4308ef79cd34138a2ddeba611ed51`, as for the files already held | 1 | 815,135 |
| `story_analogy/huggingface_JoeyCheng_story_analogy/` | Hugging Face dataset `JoeyCheng/story_analogy` | commit `d70152d3847927e15a2e741ee0c6839fcfc4cc89` | 11 in `story_analogy/` | 17,258,760 |
| `story_analogy/github_loginaway_StoryAnalogy/` | GitHub repository `loginaway/StoryAnalogy` | commit `32ddf0e560d2d52af55e3c43bba6ee5aebdbefc3` | | |
| `parallelparc/github_orensul_ParallelPARC/` | GitHub repository `orensul/ParallelPARC` | commit `5b88971a6ce1ba120e8bc6f78f2b2c8d623dc622` | 94 in `parallelparc/` | 81,002,336 |

The files with records, and whether each is imported:

| Dataset | Retained file | Bytes | Records | Imported |
|---|---|---|---|---|
| AnalogyKB | `analogykb/Same_Relation_ConceptNet.json` | 2,818,047 | 27 | yes |
| AnalogyKB | `analogykb/Same_Relation_Wikidata.json` | 31,936,990 | 813 | yes |
| AnalogyKB | `analogykb/Analogous_Relation_ConceptNet.json` | 726,197 | 5 | yes |
| AnalogyKB | `analogykb/Analogous_Relation_Wikidata.json` | 27,267,997 | 98 | yes |
| StoryAnalogy | `story_analogy/huggingface_JoeyCheng_story_analogy/StoryAnalogy.csv` | 5,418,292 | 24,388 | yes |
| StoryAnalogy | `story_analogy/github_loginaway_StoryAnalogy/src/data/StoryAnalogy.csv` | 5,418,292 | 24,388 | no; identical to the file above |
| StoryAnalogy | `story_analogy/github_loginaway_StoryAnalogy/src/data/storyanalogy_multiple_choice.json` | 274,224 | 360 | no; one JSON array, which the import does not read |
| ProPara-Logy | `parallelparc/github_orensul_ParallelPARC/datasets/gold_test_set/gold_set_analogies_w_challenging_distractors_w_randoms.csv` | 518,642 | 310 | yes |
| ProPara-Logy | `parallelparc/github_orensul_ParallelPARC/datasets/silver_training_set/silver_set_analogies_w_challenging_distractors_w_random.csv` | 676,146 | 403 | yes |
| E-KAR | `ekar_english/train.json` | 815,135 | 868 | yes, on 2026-12-04, and normalized |

- The four AnalogyKB files were unpacked from `analogykb/AnalogyKB.zip`, which is retained too.
- The other retained files are the publishers' READMEs and licences, the three papers (under each folder's `documentation/`), ProPara's licence and README, and ParallelPARC's candidate, annotation and experiment files and code.
- ParallelPARC: 90 of the repository's 104 tracked files are retained. The 14 left out are six Finder files, an empty file meant to hold a key, three empty cache files, and four programs that say nothing about how the data was made.
- The retained folders were searched for keys and passwords. None was found.

## Earlier file

| Retained file | Bytes | Note |
|---|---|---|
| `0001-nts_analogies.json` | 9,959 | NTS analogy questions. Already present before the revision and left untouched. Not imported; its importation is deferred. |

## Checking the files

`retained_source_files.sha256` lists the checksum of all 139 retained files. To check the folder, or a restored copy of it:

```bash
cd data/raw
shasum -a 256 -c ../../docs/retained_source_files.sha256
```

Every line should end in `OK`.

## Backup

These files are not in Git (`.gitignore` excludes `data/raw/`) and are not in a database dump. The folder has to be backed up in its own right. See `operations.md`.
