# analogy_gold: Data Dictionary for the Proposed Import Tables

> **Historical document.** This proposal was approved on 2026-11-25 and the tables were established as migration `0005_import_tables`. See `README.md` in this folder. The current schema is described in `../import_data_dictionary.md`.

Prepared 2026-11-25. Proposal for review. Companion to `proposed_import_schema.sql`.

This document replaces section 5 of `aeh_benchmark_import_analysis.md`. Nothing has been built: no change to the `analogy_gold` database, no migration, no import procedure, no change to AEH.

## Summary

- **Four tables**, as approved: `import_source`, `import_dataset`, `import_file`, `import_record`.
- **Initial scope:** 6 sources, 9 datasets, 19 files, 10,219 records (9,723 questions and 496 SCAN mapping records).
- **Changes** from the preceding proposal follow your points A to E, plus the removal of one index and three small safeguards. They are listed in [section 7](#7-changes-from-the-preceding-proposal).
- **Tested.** The SQL file was loaded into a throwaway PostgreSQL 16.9 instance in a temporary folder, separate from the `analogy_gold` server. All 19 files were trial-loaded with a scratch script. All 10,219 records read back equal to their source records, and each constraint behaved as described below. The instance and the script were then deleted.
- **The three open questions were decided on 2026-11-25.** The decisions are recorded in [section 9](#9-decisions-recorded-2026-11-25). One follow-on point remains.

## 1. How the tables relate

```
import_source ──┐
                ├──< import_file ──< import_record
import_dataset ─┘
```

- A **source** is one acquisition of files from one place.
- A **dataset** is a named collection of analogy material.
- A **file** belongs to exactly one source and exactly one dataset.
- A **record** belongs to exactly one file.

Source and dataset are separate because the data requires it. One source (the relbert download) supplies six datasets. One dataset (SCAN) draws on three sources.

Every record can therefore be traced to its file, its dataset and its source.

## 2. Tables

### 2.1 `import_source`

**Purpose:** one row per acquisition of files from one place.

| Column | Type | Required | Meaning |
|---|---|---|---|
| `id` | bigint, generated | yes | Primary key. |
| `name` | text | yes | Short name of the place, e.g. `relbert/analogy_questions`. |
| `location` | text | no | Web address, where known. |
| `revision` | text | no | Pinned version: a commit, a record number. Empty where the source has none. |
| `citation` | text | no | Citation for the source as acquired. For a repackaged collection, this is the repackager's. |
| `license` | text | no | License stated by the source as acquired. |
| `acquired_on` | date | no | Date the files were obtained from the source. |
| `notes` | text | no | Anything else, e.g. a known mismatch between the files and the source's README. |

**Constraints:** primary key only.

There is deliberately no uniqueness rule on `name` and `revision`. Each row stands for one acquisition and is identified by its `id`. Two acquisitions that share a name and have no revision are kept as two rows. The guard against importing the same thing twice is on `import_file`, where it can be tied to a physical file.

### 2.2 `import_dataset`

**Purpose:** one row per named collection, with attribution to its original creators.

| Column | Type | Required | Meaning |
|---|---|---|---|
| `id` | bigint, generated | yes | Primary key. |
| `name` | text | yes | Our name for the collection, e.g. `BATS`. |
| `description` | text | no | What the collection is. |
| `creators` | text | no | Original authors or compilers. |
| `citation` | text | no | Original publication or reference. |
| `license` | text | no | License given by the original creators, where known. |
| `notes` | text | no | Free text. |

**Constraints:** primary key; `name` is unique.

Attribution now sits at two levels, with no additional table:

| Level | Describes | Example for BATS |
|---|---|---|
| `import_dataset` | Who created the collection | Gladkova et al. 2016 |
| `import_source` | Where and how we obtained the files | `relbert/analogy_questions`, Ushio et al. 2021, CC-BY-NC-4.0 |

All attribution columns are optional and can be filled in or corrected later. SAT's would start empty, because the acquired files do not state its origin.

### 2.3 `import_file`

**Purpose:** one row per acquired file. This is where a source and a dataset meet.

| Column | Type | Required | Meaning |
|---|---|---|---|
| `id` | bigint, generated | yes | Primary key. |
| `source_id` | bigint | yes | The source the file was acquired from. |
| `dataset_id` | bigint | yes | The dataset the file belongs to. |
| `path_in_source` | text | yes | The file's path or name at the source, e.g. `dataset/sat/test.jsonl`. |
| `stored_path` | text | yes | Where our retained copy is, relative to the retained-files folder (section 3). |
| `file_role` | text | yes | What the records are. Values in use: `questions`, `mappings`. |
| `split_label` | text | no | The portion as the source names it: `test`, `valid`, `validation`. Empty where there is none. |
| `serialization` | text | yes | How the file is written. Values in use: `jsonl`, `csv`. |
| `record_layout` | text | yes | Name of the record structure. Tells later steps how to read `content`. Six values in use (section 6). |
| `record_id_field` | text | no | The original field holding the record identifier, e.g. `id`, `Index`. Empty if the source has none. |
| `byte_size` | bigint | yes | Size of the file. |
| `sha256` | text | yes | Checksum of the file's content. |
| `record_count` | integer | yes | Number of records the import found in the file. Comparing it with the rows actually stored shows whether the import was complete. |
| `imported_at` | timestamp with time zone | yes | When the file was imported. Defaults to the current time. |
| `notes` | text | no | Free text. |

**Constraints:**

| Constraint | Rule | Reason |
|---|---|---|
| Foreign keys | `source_id` and `dataset_id` must name existing rows. | A file cannot lose its source or dataset. |
| `import_file_stored_path_key` | `stored_path` is unique. | One retained file is imported once. This is the guard against repeating an import. |
| `import_file_source_path_key` | `source_id` with `path_in_source` is unique. | Within one acquisition, a path names one file. |
| `import_file_stored_path_relative` | `stored_path` does not begin with `/`. | Paths stay valid if the project folder is moved or restored elsewhere. |
| `import_file_sha256_format` | `sha256` is 64 lowercase hexadecimal characters. | Checksums written two ways would not compare equal. |
| Size and count checks | `byte_size` and `record_count` are not negative. | |

`sha256` is **not** unique. It identifies content, so that identical files can be found by comparing checksums. It does not identify an acquisition.

`file_role`, `serialization` and `record_layout` are plain labels with no fixed list in the database. Each new kind of material adds a value, and a fixed list would need a schema change every time.

### 2.4 `import_record`

**Purpose:** one row per record of a file, stored whole.

| Column | Type | Required | Meaning |
|---|---|---|---|
| `id` | bigint, generated | yes | Primary key. No meaning beyond identifying the row. |
| `file_id` | bigint | yes | The file the record came from. |
| `record_no` | integer | yes | Position in the file, counting from 1. |
| `source_record_id` | text | no | The source's own identifier, exactly as given. Empty if the source has none. |
| `content` | jsonb | yes | The record: every field under its original name, every value as the source gives it. |

**Constraints:**

| Constraint | Rule | Reason |
|---|---|---|
| Foreign key | `file_id` must name an existing file. | A record cannot exist without its file. |
| `import_record_file_record_no_key` | `file_id` with `record_no` is unique. | A position occurs once per file. |
| `import_record_record_no_check` | `record_no` is 1 or more. | |

`source_record_id` is not required to be unique. Whether a source's identifiers are unique is a fact about the source, to be observed, not enforced. In the 19 files they are unique within each file.

How the two position-dependent columns are filled:

| Format | `record_no` | `content` |
|---|---|---|
| JSON Lines | Line number. | The line's own fields and values. |
| CSV | Row number. The header is not counted. A row spanning several lines counts once. | One field per column, named by the header. Every value is text exactly as in the cell. An empty cell is empty text. |

`jsonb` keeps every value exactly, including capitals, stray spaces, blank choices and the order of choices. It does not keep the order of fields within a record or the spacing between them. The retained file is the byte-for-byte reference.

### 2.5 Deleting

No foreign key cascades. A source cannot be deleted while it has files, and a file cannot be deleted while it has records. Removing an import therefore has to be done deliberately, records first.

### 2.6 Indexes

None beyond those PostgreSQL creates for the primary keys and unique constraints. Those already cover:

- finding a record by file and position;
- finding a file by its retained path, or by source and original path.

The preceding proposal had an index on `source_record_id`. No established requirement needs it at 10,219 records, so it is removed. It, or one on `sha256`, can be added in one statement if a later collection makes lookups slow.

## 3. Retained source files

**Convention** (folder decided 2026-11-25)

- All retained files live under the existing `data/raw/` folder of `analogy_gold`.
- Each source has its own sub-folder, named for the source.
- Within it, a file keeps its original path where practical. For the relbert download that path already names the dataset.
- `stored_path` gives the file's location relative to `data/raw/`. The database never holds a full path.
- Retained files are never edited. `sha256` and `byte_size` allow any copy to be checked against what was imported.
- README and license files that accompany a source are kept in its sub-folder. They hold no records and get no database row.

Proposed layout for the initial imports:

```
data/raw/
    0001-nts_analogies.json                      already present; not touched
    relbert_analogy_questions/
        README.md
        dataset/sat/      test.jsonl  valid.jsonl
        dataset/u2/       test.jsonl  valid.jsonl
        dataset/u4/       test.jsonl  valid.jsonl
        dataset/google/   test.jsonl  valid.jsonl
        dataset/bats/     test.jsonl  valid.jsonl
        dataset/scan/     test.jsonl  valid.jsonl
    ekar_english/
        README.md  test.json  validation.json
    analobench/
        README.md  AnaloBench-T1-Subset-S1.csv  AnaloBench-T1-Full-S1.csv
    arn_zenodo_11044026/
        arn.csv
    scan_analogies/
        LICENSE  README.md  data/SCAN_dataset.csv
    relbert_scientific_and_creative_analogy/
        data.jsonl
```

**Original path versus retained location**

| | `path_in_source` | `stored_path` |
|---|---|---|
| SAT test file | `dataset/sat/test.jsonl` | `relbert_analogy_questions/dataset/sat/test.jsonl` |
| ARN | `Analogical Reasoning on Narratives (ARN) dataset.xlsx - Sheet1.csv` | `arn_zenodo_11044026/arn.csv` |

ARN is a real case of the two differing: AEH saved the Zenodo file under the shorter name `arn.csv`.

**Backup**

Git does not protect these files, as verified on 2026-11-25:

- `analogy_gold` is its own Git repository, separate from the parent project's, which ignores the whole `analogy_gold/` folder.
- Its own `.gitignore` excludes everything under `data/raw/` except a placeholder file. The NTS file already there is untracked for the same reason.
- The repository has no remote, so even tracked files exist only on this machine.

A database dump does not contain the files either. The backup routine therefore needs one added step, whatever is later decided about Git: archive `data/raw/` with each database dump, and include the archive in the offsite copy. The 19 files total 7.4 MB.

## 4. What the constraints prevent and allow

Each line was tested in the throwaway instance.

| Situation | Result |
|---|---|
| The same retained file is imported a second time | Rejected |
| An identical file is acquired from a second source and kept as its own copy | Accepted. Both rows carry the same `sha256`, which is how the duplication is found. |
| Two sources have the same name and no revision | Accepted as two rows |
| The same original path is entered twice for one source | Rejected |
| `stored_path` is a full path | Rejected |
| Two datasets are given the same name | Rejected |
| A record position is used twice in one file | Rejected |
| A file or source that still has records or files is deleted | Rejected |

## 5. Related files: SCAN

`record_layout` alone says how to read a record, not what the file is for. The new `file_role` column says what the records are. The two together distinguish every file in scope.

Related files are found through the dataset they share. Asking for the files of the SCAN dataset returns four:

| `file_role` | `record_layout` | `split_label` | Source | Records |
|---|---|---|---|---|
| `questions` | `relbert_question` | `test` | `relbert/analogy_questions` | 1,616 |
| `questions` | `relbert_question` | `valid` | `relbert/analogy_questions` | 178 |
| `mappings` | `scan_mapping` | | `relbert/scientific_and_creative_analogy` | 45 |
| `mappings` | `scan_term_pair` | | `taczin/SCAN_analogies` | 451 |

Which mapping a particular question was derived from is not stored at import. It can be worked out from the content: a question's stem terms come from one mapping's first list, and its choices are pairs from the second list. That is interpretation and belongs to normalization.

No file-relationship table is proposed. Dataset membership and `file_role` are sufficient for the present material.

When the AEH item list is eventually imported, it would take a third `file_role` value. No schema change is needed.

## 6. Anticipated record counts

| Table | Rows |
|---|---|
| `import_source` | 6 |
| `import_dataset` | 9 |
| `import_file` | 19 |
| `import_record` | 10,219 |

**Sources**

| Source | Files | Datasets supplied |
|---|---|---|
| `relbert/analogy_questions` (Hugging Face) | 12 | SAT, U2, U4, Google, BATS, SCAN questions |
| `jiangjiechen/ekar_english` (Hugging Face) | 2 | E-KAR |
| `jhu-clsp/AnaloBench` (Hugging Face) | 2 | AnaloBench |
| Zenodo record 11044026 | 1 | ARN |
| `relbert/scientific_and_creative_analogy` (Hugging Face) | 1 | SCAN term lists |
| `taczin/SCAN_analogies` (GitHub) | 1 | SCAN authors' table |

**Files and records by dataset**

| Dataset | Files | Records per file | Records | `record_layout` | Original identifier |
|---|---|---|---|---|---|
| SAT | 2 | test 337, valid 37 | 374 | `relbert_question` | none |
| U2 | 2 | test 228, valid 24 | 252 | `relbert_question` | none |
| U4 | 2 | test 432, valid 48 | 480 | `relbert_question` | none |
| Google | 2 | test 500, valid 50 | 550 | `relbert_question` | none |
| BATS | 2 | test 1,799, valid 199 | 1,998 | `relbert_question` | none |
| SCAN questions | 2 | test 1,616, valid 178 | 1,794 | `relbert_question` | none |
| E-KAR | 2 | test 262, validation 118 | 380 | `ekar_question` | `id` |
| AnaloBench | 2 | Subset 340, Full 2,460 | 2,800 | `analobench_question` | `Index` |
| ARN | 1 | 1,095 | 1,095 | `arn_question` | `id` |
| **Questions** | **17** | | **9,723** | | |
| SCAN term lists | 1 | 45 | 45 | `scan_mapping` | `id` |
| SCAN authors' table | 1 | 451 | 451 | `scan_term_pair` | none |
| **All** | **19** | | **10,219** | | |

4,320 records carry an original identifier. The other 5,899 are identified by file and position.

The preceding proposal anticipated 9 sources, 11 datasets, 22 files and 13,995 records, plus the AEH item list. The reductions are PIQA (3,676 records in 2 files), COPA (100 records in 1 file), and the deferred item list.

## 7. Changes from the preceding proposal

| | Change | Justification |
|---|---|---|
| A | `import_file` gains `stored_path`. | Records where our own copy is kept, separately from the file's path at the source. |
| B | `sha256` is no longer unique. `stored_path` is unique instead. | Identical files from different sources can each be imported and found by their matching checksums. Repeating an import of the same retained file is still rejected. |
| C | The unique rule on source `name` and `revision` is removed. | A row is one acquisition. Names can coincide and revisions are often unavailable, so neither is a safe identity. |
| D | `import_dataset` gains `creators`, `citation` and `license`. | Original creators are recorded apart from the source of acquisition, without a new table. |
| E | `import_file` gains `file_role`. | Separates what a file is for from how its records are laid out. |
| | The index on `source_record_id` is removed. | No established requirement at this size. |
| | `stored_path` must be relative; `byte_size` and `record_count` must not be negative. | Small technical safeguards. |

Scope changes, which need no change to the tables:

- PIQA and COPA are excluded. The `parquet` and `lines` serializations and the answer-in-a-separate-file case are no longer in scope.
- The AEH item list is deferred.

## 8. Note for the future AEH item list

Recorded for later. Nothing here is to be built now.

Each item will carry a list of references to source records, each naming a file by checksum and a record by position. Every reference must be checked, and an item with no references must also be reported. The query in the preceding document checked only the first reference. This version checks all of them, and was tested against mock data:

```sql
SELECT item.source_record_id AS aeh_id, ref.position,
       ref.value ->> 'sha256' AS sha256, ref.value ->> 'record_no' AS record_no
FROM import_record item
JOIN import_file item_file ON item_file.id = item.file_id
                          AND item_file.record_layout = 'aeh_item'
LEFT JOIN LATERAL jsonb_array_elements(item.content -> 'source')
          WITH ORDINALITY AS ref (value, position) ON true
WHERE ref.value IS NULL
   OR NOT EXISTS (
        SELECT 1
        FROM import_file f
        JOIN import_record r ON r.file_id = f.id
        WHERE f.sha256 = ref.value ->> 'sha256'
          AND r.record_no = (ref.value ->> 'record_no')::integer);
```

It lists every reference that cannot be found and every item that has none. An empty result means every reference is verified.

Because `sha256` is no longer unique, a reference may match the same file acquired from two sources. That is harmless: files with the same checksum have the same records.

## 9. Decisions recorded 2026-11-25

| Question | Decision |
|---|---|
| Folder for retained files | The existing `data/raw/`, organized into sub-folders by source (section 3). Retained files are to be covered by the backup arrangements whether or not Git tracks them. |
| Origin of the retained copies | Copy the 19 files from AEH's local copies and verify each against the checksum in AEH's manifest. No fresh download. PIQA and COPA are excluded. AEH and its files are not modified. |
| Existing tables | Clear the existing application tables first. Keep the PostgreSQL environment and the database name `analogy_gold`. No data is migrated. Keep the historical migration files and development records. Establish a migration baseline so the old definitions cannot be reapplied. |

**How the baseline would be established**

The existing migration runner applies every `.sql` file directly inside `migrations/` that the database has not yet recorded. It does not look in sub-folders. So:

- The four existing migration files move, unchanged, into a sub-folder such as `migrations/archive/`, with a short note that they are historical. The runner no longer sees them, and Git keeps their history.
- The four import tables become the new baseline migration, numbered `0005` so that it cannot be confused with the archived `0001` to `0004`.
- The 19 existing tables are removed by a one-time script that names each table, not by a migration. A migration that drops tables would have nothing to do with a new database.
- The runner's own bookkeeping table is cleared with the rest and starts again with the baseline as its only entry.
- The test database `analogy_gold_test` is treated the same way.

**One follow-on point**

The existing application code and tests are written against the 19 tables. Once the tables are cleared, the commands that read or write them will fail (import, triage, review, pilot, release and the inspection commands), as will the four test files that use the database. The code remains in Git history either way. Whether it is removed from the working tree, set aside, or left in place until replaced is not yet decided.
