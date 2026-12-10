# analogy_gold: Importing Source Material

How source files are imported, as they are, into the four import tables. State as of 2026-11-25.

The tables themselves are described in `import_data_dictionary.md`.

## 1. In brief

- One procedure imports every file. There is no separate importer for each dataset.
- What differs between files is written in a configuration file: which source and dataset a file belongs to, how it is written, which field holds the source's identifier, and so on.
- A record is stored whole. The import does not look at stems, choices, answers or relationships.
- An import either completes or changes nothing.
- Running the same import again adds nothing.

## 2. Running an import

```bash
cd analogy_gold
./scripts/pg_local.sh start
source .venv/bin/activate

analogy-gold import config/import_aeh_benchmarks.toml
analogy-gold verify-imports
```

`import` lists every file as `imported` or `already imported`, then the totals. If anything is wrong it says `Nothing was imported`, names each file and problem, and leaves the database as it was.

`verify-imports` reads every imported file again and compares it with the database (section 6). It changes nothing.

Both commands work on the database named in `.env`. To try an import first on the test database:

```bash
source .env
ANALOGY_GOLD_DATABASE_URL="$ANALOGY_GOLD_TEST_DATABASE_URL" analogy-gold import <configuration file>
```

The automated tests empty the test database each time they run.

## 3. The configuration file

A configuration is one TOML file. `config/import_aeh_benchmarks.toml` is the one for the AEH benchmarks and serves as the example. It has three kinds of entry, each supplying the values of one database row.

**`[[source]]`** — one acquisition of files from one place.

| Setting | Required | Meaning |
|---|---|---|
| `key` | yes | A short name used only inside this file, so that files can name their source. |
| `name` | yes | Name of the place, e.g. `relbert/analogy_questions`. |
| `location`, `revision`, `citation`, `license`, `acquired_on`, `notes` | no | As in `tbl_import_source`. `acquired_on` is a date, written `2026-11-10`. |

**`[[dataset]]`** — one named collection.

| Setting | Required | Meaning |
|---|---|---|
| `name` | yes | The collection's name. Unique in the database. Files name their dataset by it. |
| `description`, `creators`, `citation`, `license`, `notes` | no | As in `tbl_import_dataset`. |

**`[[file]]`** — one retained file.

| Setting | Required | Meaning |
|---|---|---|
| `source` | yes | The `key` of its source. |
| `dataset` | yes | The `name` of its dataset. |
| `path_in_source` | yes | The file's path or name at the source. |
| `stored_path` | yes | Where the retained copy is, relative to `data/raw/`. |
| `file_role` | yes | What the records are, e.g. `questions`, `mappings`. |
| `serialization` | yes | How the file is written: `jsonl` or `csv`. Never taken from the file name. E-KAR's `.json` files are `jsonl`. |
| `record_layout` | yes | Name of the record structure, e.g. `relbert_question`. |
| `split_label` | no | The portion as the source names it, e.g. `test`. |
| `record_id_field` | no | The field that holds the source's own identifier, e.g. `id`. Left out if there is none. |
| `notes` | no | Free text. |
| `byte_size`, `sha256`, `record_count` | yes | What the retained file is expected to be. |

A setting that is left out is stored as empty. A misspelled setting is reported as an error, not ignored.

**To import new material:**

1. Put the file under `data/raw/`, in a sub-folder named for its source. Do not edit it afterwards.
2. Find its size and checksum: `wc -c <file>` and `shasum -a 256 <file>`.
3. Describe it in a configuration file.
   - A file from a source that is already in the database: add its `[[file]]` entry to the configuration that lists that source's other files.
   - A file from a new acquisition: write a new configuration file with its `[[source]]`, `[[dataset]]` and `[[file]]` entries. A `[[dataset]]` entry for a dataset already in the database may be repeated as it is.
4. Run `analogy-gold import <configuration file>`, then `analogy-gold verify-imports`.
5. Add the file's checksum to `docs/retained_source_files.sha256`.
6. Make the source-field audit before the material's normalization is designed: account for every field the records supply, nested fields included (`source_field_audit.md`, section 9). `SELECT * FROM vw_import_fields WHERE dataset_name = '...'` lists the outermost fields; what lies inside a list or an object has to be examined by queries on `content`. Retain the documents that say what the fields mean, where their licences allow.

## 4. What the import checks and does

**Step 1. Every file is read and checked. The database is not touched.**

| Check | Refused if |
|---|---|
| Location | `stored_path` is not relative, contains `..`, leads outside `data/raw/` through a link, or names no file. |
| Size and checksum | They differ from the configuration. The checksum is taken from the same bytes that are then read. |
| Readability | The file is not valid UTF-8, or any record is malformed (section 5). |
| Number of records | It differs from the configuration. |
| Identifier | A record lacks the field named by `record_id_field`. |

All problems in all files are reported together.

**Step 2. Everything is written in one transaction.**

- For each file not yet imported: its dataset and source rows are found or created, one `tbl_import_file` row is written, and one `tbl_import_record` row per record.
- After each file, the number of rows stored is compared with the number of records read.
- If any step fails, the transaction is undone. No file of that run is kept, including those written before the failure.

**What is stored**

| Column | Value |
|---|---|
| `tbl_import_file.byte_size`, `sha256` | Computed from the retained file. |
| `tbl_import_file.record_count` | The number of records read. |
| `tbl_import_record.record_no` | Position in the file, counting from 1. |
| `tbl_import_record.original_record_id` | The value of the identifier field, exactly as given. A whole number is stored as its digits. Empty if the file has no identifier field. |
| `tbl_import_record.content` | The whole record, under its original field names. |

**Repeated imports**

- A file is recognized by its `stored_path`. If that path is already in `tbl_import_file`, the file is skipped.
- Before skipping, three things are confirmed: the retained file still has the checksum it was imported with, all of its records are still in the database, and it is recorded under the same dataset. If not, the run is refused.
- A dataset is recognized by its `name`.
- A source is recognized by its files: a file joins the source row that the other files of the same `[[source]]` entry already belong to. A new source row is created when none of that entry's files has been imported. `tbl_import_source` deliberately has no uniqueness rule, so a source is not recognized by name. This is why a further file from the same acquisition belongs in the same configuration file.
- Source and dataset details are written when the row is created. Changing them in the configuration later does not change the database.

**Identical material in different collections.** The same content retained at two stored paths is imported twice, once for each. Both rows carry the same `sha256`, which is how the duplication can be found later.

## 5. How files are read

Nothing is trimmed, re-cased, re-ordered or corrected. A file that cannot be read completely is refused as a whole.

**JSON Lines (`jsonl`)**

- One record per line. `record_no` is the line number.
- Each line must be one JSON object. A line break after the last record is optional.
- Refused: a blank line, a line that is not valid JSON or not an object, a field name used twice in one object, `NaN` or `Infinity`.
- The line is given to PostgreSQL exactly as the source wrote it. PostgreSQL, not the import program, converts it to `jsonb`.

**CSV (`csv`)**

- The first row gives the field names. `record_no` counts the rows after it.
- A cell in double quotes may contain commas, line breaks and doubled quotes. A row whose cells contain line breaks is one record.
- Every value is the text of its cell. An empty cell is empty text. Numbers are not converted.
- Rows may end with a line feed or with a carriage return and line feed.
- Refused: a row with more or fewer cells than the header, a blank row, a field name used twice in the header, a quoted cell that is never closed.

**Both**

- Files must be UTF-8. A file that begins with a byte-order mark is refused.
- `jsonb` keeps every value exactly: capitals, spaces inside values, empty values, the order of items in a list. It does not keep the order of fields within a record or the spacing between them. The retained file is the byte-for-byte reference.

## 6. Verification

`analogy-gold verify-imports` is a check on the importer, so it shares none of its parsing code and does not use the configuration. It works from the database: for every row of `tbl_import_file` it finds the retained file, reads it with separate parsers, and checks that:

- the file is where `stored_path` says, with the recorded size and checksum;
- the number of records in the file, `record_count` and the number of rows in `tbl_import_record` agree;
- positions run 1, 2, 3 … with none missing;
- the content of every record equals the source record, compared exactly;
- every `original_record_id` equals the identifier in the source record.

It prints one line per file and ends with a non-zero status if any file disagrees. It is also the way to confirm a database or a `data/raw/` folder restored from backup.

## 7. What the import does not do

- It does not interpret, normalize, correct or vet any record.
- It does not compare records with one another or look for duplicates.
- It does not update or delete anything already imported.
- It does not import README or LICENSE files, or papers. They stay beside the data as documentation.

## 8. Present contents

Imported on 2026-11-25 from `config/import_aeh_benchmarks.toml`: 6 sources, 9 datasets, 19 files, 10,219 records. The breakdown is in `import_data_dictionary.md`, section 6.

Imported on 2026-12-04 from `config/import_training_sources.toml`, as prospective training material: 3 sources, 3 datasets, 7 files, 26,044 records (AnalogyKB 943, StoryAnalogy 24,388, ProPara-Logy 713). `training_source_audit.md` describes them. None is normalized; `normalize` lists their files as `NO PROCEDURE` and leaves them.

Imported on 2026-12-04 from `config/import_ekar_train.toml`: the training split of E-KAR, 1 file, 868 records, as a source of its own because it was obtained on a later day than the other two E-KAR files. It was normalized the same day (`normalizing.md`, section 14).

The database now holds 10 sources, 12 datasets, 27 files and 37,131 records.

Two views show the imported material with the joins already made. Their columns are listed in `import_data_dictionary.md`, section 2.7.

### 8.1 Opening and closing the database at a terminal

Commands are typed at one of two prompts. A command works only at the prompt it belongs to.

| Prompt | What it looks like | What is typed there |
|---|---|---|
| Shell prompt | The ordinary terminal prompt, ending in `%` or `$`. | Terminal commands: `cd`, `source`, `./scripts/pg_local.sh`, `psql`, `analogy-gold`. |
| `psql` prompt | `analogy_gold=>` | SQL statements, and `psql`'s own commands, which begin with `\`. |

**To open the database.** At the shell prompt, in the `analogy_gold` folder:

```bash
./scripts/pg_local.sh status     # "accepting connections": the database server is running
                                 # "no response": it is not
./scripts/pg_local.sh start      # only if it is not running; answers "ready on 127.0.0.1:55432"
source .env                      # once in each terminal window
PSQLRC=config/psqlrc psql "$ANALOGY_GOLD_DATABASE_URL"
```

The prompt changes to `analogy_gold=>`. Everything typed now goes to `psql`, until you leave it.

**At the `psql` prompt.** An SQL statement runs when it ends with `;` and you press Return. If the prompt shows `analogy_gold->`, with `-` in place of `=`, `psql` is waiting for the rest of a statement: type `;` and press Return to run it, or press Control-C to abandon it.

**To leave.** At the `psql` prompt:

```
\q
```

The shell prompt returns. The database server keeps running, which does no harm, and `psql` can be started again at any time. The server stops when the computer shuts down, so after a restart begin again with `./scripts/pg_local.sh start`. To stop it yourself, at the shell prompt:

```bash
./scripts/pg_local.sh stop
```

### 8.2 Display settings

`config/psqlrc`, named in the `psql` command above, holds display settings for `psql` and is optional. With it, each value stays under its column heading and a long value wraps inside its own column. A result with too many columns to fit across the screen, such as `SELECT *` from either view, is printed as a list instead, one column per line. The settings change only what `psql` prints, not the views or the data. The file is kept in the project and is not installed as `~/.psqlrc`.

Each setting can be changed during a session by typing one of these at the `psql` prompt. A change lasts until you leave `psql` or change the setting again.

| At the `psql` prompt | Effect |
|---|---|
| `\x on` | Expanded display: every row is printed as a list, one column per line. |
| `\x off` | Tabular display: always a table, even when it is wider than the screen. |
| `\x auto` | Tabular when the result fits across the screen, expanded when it does not. The setting in `config/psqlrc`. |
| `\pset pager on` | Shows a long result one screen at a time. Space shows the next screen, `q` returns to the prompt. |
| `\pset pager off` | Prints the whole result at once. The setting in `config/psqlrc`. |
| `\pset format wrapped` | A long value wraps inside its own column. The setting in `config/psqlrc`. |
| `\pset format aligned` | A long value stays on one line. |
| `\i config/psqlrc` | Puts all the settings of `config/psqlrc` back. |

### 8.3 Example queries

At the `psql` prompt:

```sql
-- Every file, with its dataset, its source and its record counts
SELECT import_file_id, dataset_name, split_label, file_role, record_layout,
       record_count, imported_record_count, source_name
FROM vw_import_files
ORDER BY import_file_id;

-- To limit the number of records returned, add "LIMIT 3," for example, to a query
SELECT * FROM vw_import_files LIMIT 3;

-- To skip some rows first, add OFFSET, for example for rows 11 to 13:
SELECT * FROM vw_import_files LIMIT 3 OFFSET 10;

-- Everything known about one file, one column per line
-- (without config/psqlrc, type \x on first)
SELECT * FROM vw_import_files WHERE stored_path = 'ekar_english/test.json';

-- Records by dataset
SELECT dataset_name, file_role, count(*) AS records
FROM vw_import_records
GROUP BY dataset_name, file_role
ORDER BY dataset_name, file_role;

-- One record, readably
SELECT dataset_name, record_no, original_record_id, jsonb_pretty(content)
FROM vw_import_records
WHERE stored_path = 'ekar_english/test.json' AND record_no = 22;
```

The views are not sorted. Add `ORDER BY import_file_id, record_no` to read records in file order. `vw_import_records` has 37,131 rows, so add a `WHERE` or a `LIMIT` when reading it at the terminal.

## 9. Code and tests

| File | Purpose |
|---|---|
| `src/analogy_gold/importing/config.py` | Reads and checks the configuration file. |
| `src/analogy_gold/importing/readers.py` | The JSON Lines and CSV readers. |
| `src/analogy_gold/importing/paths.py` | Finds a retained file from its stored path. |
| `src/analogy_gold/importing/importer.py` | The import procedure. |
| `src/analogy_gold/importing/verify.py` | The independent verification. |
| `tests/test_import_readers.py` | The readers, on small files written as exact bytes. |
| `tests/test_import_procedure.py` | Imports, repeated imports, refused imports and verification, on the test database. |
| `tests/test_import_config.py` | Configuration checks, and an import of the 19 retained files into the test database. |
