# analogy_gold: Data Dictionary for the Import Tables

Describes the four import tables, established on 2026-11-25, and the three views over them: two added on 2026-11-26 and one, `vw_import_fields`, on 2026-12-03. The analogy repository that refers to them is described in `analogy_data_dictionary.md`.

## Status

- The four tables and three views exist in both databases, `analogy_gold` and `analogy_gold_test`.
- Names follow the conventions in `architecture.md`, section 2: tables `tbl_`, views `vw_`, each primary key named after its table, each foreign key named after the primary key it refers to. The tables and several columns were created under other names and renamed on 2026-11-26; nothing but names changed. Section 9 lists the earlier names.
- In `analogy_gold` they hold the first imports, made on 2026-11-25: 6 sources, 9 datasets, 19 files and 10,219 records (section 6). `analogy_gold_test` is kept empty between test runs.
- Every imported record has been compared with its retained source file and found identical.
- How material is imported is described in `importing.md`. The retained files are listed in `retained_source_files.md`.
- The definitions are in `migrations/`: `0005_import_tables.sql` creates the tables, `0006_table_name_prefix.sql` renames them, `0007_import_views.sql` creates the views, `0008_descriptive_key_names.sql` renames the key columns and creates the views again, `0009_original_record_id.sql` renames `original_record_id`. `database_schema.sql` is a dump of what the database actually holds.
- The proposal these tables were approved from, with the reasoning behind each change, is in `history/proposed_import_data_dictionary.md`.

## 1. How the tables relate

```
tbl_import_source ──┐
                    ├──< tbl_import_file ──< tbl_import_record
tbl_import_dataset ─┘
```

- A **source** is one acquisition of files from one place.
- A **dataset** is a named collection of analogy material.
- A **file** belongs to exactly one source and exactly one dataset.
- A **record** belongs to exactly one file.

Source and dataset are separate because the data requires it. One source (the relbert download) supplies six datasets. One dataset (SCAN) draws on three sources.

Every record can therefore be traced to its file, its dataset and its source.

## 2. Tables and views

### 2.1 `tbl_import_source`

**Purpose:** one row per acquisition of files from one place.

| Column | Type | Required | Meaning |
|---|---|---|---|
| `import_source_id` | bigint, generated | yes | Primary key. |
| `name` | text | yes | Short name of the place, e.g. `relbert/analogy_questions`. |
| `location` | text | no | Web address, where known. |
| `revision` | text | no | Pinned version: a commit, a record number. Empty where the source has none. |
| `citation` | text | no | Citation for the source as acquired. For a repackaged collection, this is the repackager's. |
| `license` | text | no | License stated by the source as acquired. |
| `acquired_on` | date | no | Date the files were obtained from the source. |
| `notes` | text | no | Anything else, e.g. a known mismatch between the files and the source's README. |

**Constraints:** primary key only.

There is deliberately no uniqueness rule on `name` and `revision`. Each row stands for one acquisition and is identified by its `import_source_id`. Two acquisitions that share a name and have no revision are kept as two rows. The guard against importing the same thing twice is on `tbl_import_file`, where it can be tied to a physical file.

### 2.2 `tbl_import_dataset`

**Purpose:** one row per named collection, with attribution to its original creators.

| Column | Type | Required | Meaning |
|---|---|---|---|
| `import_dataset_id` | bigint, generated | yes | Primary key. |
| `name` | text | yes | Our name for the collection, e.g. `BATS`. |
| `description` | text | no | What the collection is. |
| `creators` | text | no | Original authors or compilers. |
| `citation` | text | no | Original publication or reference. |
| `license` | text | no | License given by the original creators, where known. |
| `notes` | text | no | Free text. |

**Constraints:** primary key; `name` is unique.

Attribution sits at two levels, with no additional table:

| Level | Describes | Example for BATS |
|---|---|---|
| `tbl_import_dataset` | Who created the collection | Gladkova et al. 2016 |
| `tbl_import_source` | Where and how we obtained the files | `relbert/analogy_questions`, Ushio et al. 2021, CC-BY-NC-4.0 |

All attribution columns are optional and can be filled in or corrected later. SAT's creators, citation and license are empty, because the acquired files do not state its origin.

### 2.3 `tbl_import_file`

**Purpose:** one row per acquired file. This is where a source and a dataset meet.

| Column | Type | Required | Meaning |
|---|---|---|---|
| `import_file_id` | bigint, generated | yes | Primary key. |
| `import_source_id` | bigint | yes | The source the file was acquired from. Refers to `tbl_import_source`. |
| `import_dataset_id` | bigint | yes | The dataset the file belongs to. Refers to `tbl_import_dataset`. |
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
| Foreign keys | `import_source_id` and `import_dataset_id` must name existing rows. | A file cannot lose its source or dataset. |
| `tbl_import_file_stored_path_key` | `stored_path` is unique. | One retained file is imported once. This is the guard against repeating an import. |
| `tbl_import_file_source_path_key` | `import_source_id` with `path_in_source` is unique. | Within one acquisition, a path names one file. |
| `tbl_import_file_stored_path_relative` | `stored_path` does not begin with `/`. | Paths stay valid if the project folder is moved or restored elsewhere. |
| `tbl_import_file_sha256_format` | `sha256` is 64 lowercase hexadecimal characters. | Checksums written two ways would not compare equal. |
| Size and count checks | `byte_size` and `record_count` are not negative. | |

`sha256` is **not** unique. It identifies content, so that identical files can be found by comparing checksums. It does not identify an acquisition.

`file_role`, `serialization` and `record_layout` are plain labels with no fixed list in the database. Each new kind of material adds a value, and a fixed list would need a schema change every time.

### 2.4 `tbl_import_record`

**Purpose:** one row per record of a file, stored whole.

| Column | Type | Required | Meaning |
|---|---|---|---|
| `import_record_id` | bigint, generated | yes | Primary key. No meaning beyond identifying the row. |
| `import_file_id` | bigint | yes | The file the record came from. Refers to `tbl_import_file`. |
| `record_no` | integer | yes | Position in the file, counting from 1. |
| `original_record_id` | text | no | The identifier the record has in the file it came from, exactly as given. Empty if the source has none. It is not a key of ours. |
| `content` | jsonb | yes | The record: every field under its original name, every value as the source gives it. |

**Constraints:**

| Constraint | Rule | Reason |
|---|---|---|
| Foreign key | `import_file_id` must name an existing file. | A record cannot exist without its file. |
| `tbl_import_record_file_record_no_key` | `import_file_id` with `record_no` is unique. | A position occurs once per file. |
| `tbl_import_record_record_no_check` | `record_no` is 1 or more. | |

`original_record_id` is not required to be unique. Whether a source's identifiers are unique is a fact about the source, to be observed, not enforced. In the 19 files they are unique within each file.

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

There is no index on `original_record_id` or `sha256`. No established requirement needs one at 10,219 records. Either can be added in one statement if a later collection makes lookups slow.

### 2.7 Views

Two ordinary SQL views show the four tables joined, for inspection, verification and reporting. They store nothing: each shows what the tables hold at the moment it is read. They do not interpret the records.

- A column that appears in both views has the same name in both.
- A key has the name it has in its table: `import_record_id`, `import_file_id`, `import_dataset_id`, `import_source_id`.
- Other columns of `tbl_import_file` keep their own names. Other columns of `tbl_import_dataset` and `tbl_import_source` are prefixed `dataset_` and `source_`.
- Neither view is sorted. Add `ORDER BY`, for example `ORDER BY import_file_id, record_no`.
- Every file has exactly one dataset and one source, and every record exactly one file. The joins therefore neither drop nor repeat a row.

**`vw_import_files`: one row per imported file.**

| Column | From | Meaning |
|---|---|---|
| `import_file_id` | `tbl_import_file` | The file. |
| `dataset_name` | `tbl_import_dataset.name` | |
| `source_name` | `tbl_import_source.name` | |
| `stored_path`, `path_in_source`, `file_role`, `split_label`, `serialization`, `record_layout`, `record_id_field`, `byte_size`, `sha256`, `imported_at` | `tbl_import_file` | As in section 2.3. |
| `record_count` | `tbl_import_file.record_count` | The number of records counted in the file when it was imported. |
| `imported_record_count` | counted | The number of rows `tbl_import_record` holds for the file now. |
| `file_notes` | `tbl_import_file.notes` | |
| `import_dataset_id`, `dataset_description`, `dataset_creators`, `dataset_citation`, `dataset_license`, `dataset_notes` | `tbl_import_dataset` | As in section 2.2. |
| `import_source_id`, `source_location`, `source_revision`, `source_citation`, `source_license`, `source_acquired_on`, `source_notes` | `tbl_import_source` | As in section 2.1. |

`record_count` and `imported_record_count` should always be equal. The view reports both so that a difference would be visible. `analogy-gold verify-imports` makes the same comparison and also reads the retained file.

**`vw_import_records`: one row per imported record.**

| Column | From | Meaning |
|---|---|---|
| `import_record_id` | `tbl_import_record` | The record. |
| `dataset_name` | `tbl_import_dataset.name` | |
| `stored_path`, `split_label` | `tbl_import_file` | The file the record came from. |
| `record_no` | `tbl_import_record.record_no` | Position in the file, counting from 1. |
| `original_record_id` | `tbl_import_record.original_record_id` | The identifier the record has in the file it came from. It is not a key of ours. |
| `file_role`, `record_layout`, `serialization`, `record_id_field`, `path_in_source`, `sha256`, `imported_at` | `tbl_import_file` | As in section 2.3. |
| `source_name`, `source_location`, `source_revision`, `source_acquired_on` | `tbl_import_source` | Where and when the file was obtained. |
| `import_file_id`, `import_dataset_id`, `import_source_id` | | The keys, for joining to the tables or to `vw_import_files`. |
| `content` | `tbl_import_record.content` | The record, whole. It is the last column because it is by far the widest. |

The longer descriptive columns (attribution, licenses, notes) are in `vw_import_files` only. Join on `import_file_id` when they are wanted beside the records.

The definitions are in `migrations/0008_descriptive_key_names.sql`, which replaced those of `0007_import_views.sql`. `0009_original_record_id.sql` then renamed one column of `vw_import_records`. `database_schema.sql` shows both views as the database now holds them. `importing.md`, section 8, has example queries.

**`vw_import_fields`: one row per outermost field of each imported file.** Added by `migrations/0012_source_information.sql`, for the source-field audit (`source_field_audit.md`, section 9). It reads the records as they are and interprets nothing.

| Column | Meaning |
|---|---|
| `dataset_name`, `stored_path`, `record_layout` | The file. |
| `field_name` | The field, as the source writes it. |
| `value_types` | The kinds of value the field holds in that file: `string`, `number`, `boolean`, `null`, `array`, `object`. Several where they differ between records. |
| `records_with_field` | The number of the file's records that have the field. |
| `empty_values` | How many of them hold an empty text, an empty list, an empty object or null. |
| `distinct_values` | The number of different values. |
| `example_value` | One value, cut to 120 characters. |
| `import_file_id`, `import_dataset_id` | The keys. |

**It lists the outermost fields only.** A field that holds a list or an object is one row, with `value_types` `array` or `object`, and the view says nothing of what lies inside it: E-KAR's `relation` and `choices` are such fields. The view is a first check that no field of a newly imported file has been overlooked. It does not replace an examination of the nested structures of a source, and there is no general facility for inspecting them; they are read by queries on `tbl_import_record.content`. The view reads every record of the files selected, so select a dataset when using it on a large one.

## 3. Retained source files

**Convention**

- All retained files live under the existing `data/raw/` folder of `analogy_gold`.
- Each source has its own sub-folder, named for the source.
- Within it, a file keeps its original path where practical. For the relbert download that path already names the dataset.
- `stored_path` gives the file's location relative to `data/raw/`. The database never holds a full path.
- Retained files are never edited. `sha256` and `byte_size` allow any copy to be checked against what was imported.
- README and license files that accompany a source are kept in its sub-folder. They hold no records and get no database row.

Layout as of 2026-11-25. `retained_source_files.md` lists every file with its size and checksum.

```
data/raw/
    0001-nts_analogies.json                      NTS questions; importation deferred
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
        data.jsonl                               its README was absent from AEH's copy
```

**Original path versus retained location**

| | `path_in_source` | `stored_path` |
|---|---|---|
| SAT test file | `dataset/sat/test.jsonl` | `relbert_analogy_questions/dataset/sat/test.jsonl` |
| ARN | `Analogical Reasoning on Narratives (ARN) dataset.xlsx - Sheet1.csv` | `arn_zenodo_11044026/arn.csv` |

ARN is a real case of the two differing: AEH saved the Zenodo file under the shorter name `arn.csv`.

**Backup**

Neither Git nor a database dump protects these files:

- `analogy_gold`'s own `.gitignore` excludes everything under `data/raw/` except a placeholder file.
- The repository has no remote.
- A database dump holds the imported records, not the files.

The folder is therefore archived separately with each backup. The procedure is in `operations.md`.

## 4. What the constraints prevent and allow

Each line is covered by a test in `tests/test_import_schema.py`.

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

`record_layout` alone says how to read a record, not what the file is for. The `file_role` column says what the records are. The two together distinguish every file in scope.

Related files are found through the dataset they share. Asking for the files of the SCAN dataset returns four:

| `file_role` | `record_layout` | `split_label` | Source | Records |
|---|---|---|---|---|
| `questions` | `relbert_question` | `test` | `relbert/analogy_questions` | 1,616 |
| `questions` | `relbert_question` | `valid` | `relbert/analogy_questions` | 178 |
| `mappings` | `scan_mapping` | | `relbert/scientific_and_creative_analogy` | 45 |
| `mappings` | `scan_term_pair` | | `taczin/SCAN_analogies` | 451 |

Which mapping a particular question was derived from is not stored at import. It can be worked out from the content: a question's stem terms come from one mapping's first list, and its choices are pairs from the second list. That is interpretation and belongs to normalization. It is done there, and marked as ours: `normalizing.md`, section 4.

There is no file-relationship table. Dataset membership and `file_role` are sufficient for the present material.

When the AEH item list is eventually imported, it will take a third `file_role` value. No schema change is needed.

## 6. Record counts

| Table | Rows |
|---|---|
| `tbl_import_source` | 6 |
| `tbl_import_dataset` | 9 |
| `tbl_import_file` | 19 |
| `tbl_import_record` | 10,219 |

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

**Added on 2026-12-04: prospective training material.** The figures above are for the 19 benchmark files. With the material below, and the E-KAR training file (`ekar_english/train.json`, split `train`, 868 records, layout `ekar_question`, identifier `id`), the tables hold 10 sources, 12 datasets, 27 files and 37,131 records.

| Dataset | Source | Files | Records per file | Records | `record_layout` | Original identifier |
|---|---|---|---|---|---|---|
| AnalogyKB | `siyuyuan/analogykb` (GitHub) | 4 | 27, 813, 5, 98 | 943 | `analogykb_same_relation_conceptnet`, `analogykb_same_relation_wikidata`, `analogykb_analogous_relation_conceptnet`, `analogykb_analogous_relation_wikidata` | none |
| StoryAnalogy | `JoeyCheng/story_analogy` (Hugging Face) | 1 | 24,388 | 24,388 | `story_analogy_pair` | none |
| ProPara-Logy | `orensul/ParallelPARC` (GitHub) | 2 | gold 310, silver 403 | 713 | `proparalogy_pair` | `sample_id`; 8 values occur twice in the silver file |

A record of AnalogyKB is one relation, or one pair of relations, with its whole list of items inside it. `training_source_audit.md` describes all three.

These are the actual counts in `analogy_gold` after the import of 2026-11-25. They equal the counts anticipated when the tables were proposed.

## 7. Stored paths stay inside `data/raw/`

The database check rejects a `stored_path` that begins with `/`. It cannot tell whether a relative path climbs out of the folder, such as `../../elsewhere/file.csv`.

The import procedure makes that check. It refuses a stored path that contains `..`, and one that leads outside `data/raw/` through a link. This is ordinary file-path validation in the application code (`src/analogy_gold/importing/paths.py`). There is no further database mechanism.

## 8. Note for the future AEH item list

Recorded for later. Nothing here is built.

AEH will eventually export a list of the benchmark items it loads. Each item will carry a list of references to source records, each naming a file by checksum and a record by position. Every reference must be checked, and an item with no references must also be reported. This query does both, and was tested against mock data:

```sql
SELECT item.original_record_id AS aeh_id, ref.position,
       ref.value ->> 'sha256' AS sha256, ref.value ->> 'record_no' AS record_no
FROM tbl_import_record item
JOIN tbl_import_file item_file ON item_file.import_file_id = item.import_file_id
                          AND item_file.record_layout = 'aeh_item'
LEFT JOIN LATERAL jsonb_array_elements(item.content -> 'source')
          WITH ORDINALITY AS ref (value, position) ON true
WHERE ref.value IS NULL
   OR NOT EXISTS (
        SELECT 1
        FROM tbl_import_file f
        JOIN tbl_import_record r ON r.import_file_id = f.import_file_id
        WHERE f.sha256 = ref.value ->> 'sha256'
          AND r.record_no = (ref.value ->> 'record_no')::integer);
```

It lists every reference that cannot be found and every item that has none. An empty result means every reference is verified.

Because `sha256` is not unique, a reference may match the same file acquired from two sources. That is harmless: files with the same checksum have the same records.

## 9. Design record

The analysis, the proposal and the decisions behind this schema are kept for reference. They were written before the renamings of 2026-11-26 and use the earlier names:

| Earlier name | Present name |
|---|---|
| `import_source`, `import_dataset`, `import_file`, `import_record` | `tbl_import_source`, `tbl_import_dataset`, `tbl_import_file`, `tbl_import_record` |
| `schema_migrations` | `tbl_schema_migrations` |
| `id` (in each of the four import tables) | `import_source_id`, `import_dataset_id`, `import_file_id`, `import_record_id` |
| `source_id`, `dataset_id` (in the file table) | `import_source_id`, `import_dataset_id` |
| `file_id` (in the record table) | `import_file_id` |
| `source_record_id` | `original_record_id` |

| Document | Content |
|---|---|
| `aeh_benchmark_import_analysis.md` | The benchmark data examined: actual records from every dataset, how AEH reads them, and where they overlap. |
| `history/proposed_import_schema.sql` | The table definitions as approved. |
| `history/proposed_import_data_dictionary.md` | The approved proposal, its changes from the first draft, and the decisions of 2026-11-25. |
| `architecture_revision_guideline_revised_20261124.md` | The requirements and guidelines the revised architecture follows. |
