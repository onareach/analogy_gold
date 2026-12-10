# analogy_gold: Operations

State as of 2026-11-30. Run every command from the `analogy_gold` folder.

## 1. PostgreSQL

The database server is a cluster kept inside the project, at `data/pgdata`. It uses the Homebrew PostgreSQL 16 programs and listens on `127.0.0.1:55432` only.

```bash
./scripts/pg_local.sh status
./scripts/pg_local.sh start
./scripts/pg_local.sh stop
```

On a new machine, or after losing `data/pgdata`:

```bash
./scripts/pg_local.sh init        # creates the cluster
./scripts/pg_local.sh start
./scripts/pg_local.sh provision   # creates the role and both databases; safe to repeat
```

The server log is `data/pgdata.log`.

## 2. Settings

The application reads two settings, from the environment or from `.env`:

| Setting | Database |
|---|---|
| `ANALOGY_GOLD_DATABASE_URL` | `analogy_gold` |
| `ANALOGY_GOLD_TEST_DATABASE_URL` | `analogy_gold_test` |

`.env.example` shows the form. `.env` is not in Git. To see what is in use, without passwords:

```bash
analogy-gold config-show
```

## 3. Migrations

```bash
analogy-gold migrate
```

This applies to `analogy_gold` every migration not yet applied, and says which. If there are none it says so. The tests apply migrations to `analogy_gold_test` themselves.

To add a migration, create `migrations/NNNN_description.sql` with the next number. Follow the form of `0012_source_information.sql`: one transaction, ending with a row for `tbl_schema_migrations`. Follow the naming conventions in `architecture.md`, section 2: tables `tbl_...`, views `vw_...`, a primary key named after its table, a foreign key named after the primary key it refers to. Do not edit a migration that has been applied, and do not put anything from `migrations/archive/` back.

A migration establishes structure. It does not change the content of the import tables. To confirm that one has not, compare this before and after; the row counts and fingerprints of the four import tables must be the same:

```bash
source .env
psql "$ANALOGY_GOLD_DATABASE_URL" -X -A -F $'\t' -f scripts/import_fingerprint.sql
```

After a migration, bring `docs/database_schema.sql` up to date: keep its opening comment, with the date and migration corrected, and replace the rest with the output of `pg_dump --schema-only --no-owner --no-privileges "$ANALOGY_GOLD_DATABASE_URL"`.

## 4. Tests

```bash
./scripts/pg_local.sh start
pytest -q
```

The tests refuse to run against any database not named `analogy_gold_test`. They leave its tables empty.

## 5. Importing

```bash
analogy-gold import config/import_aeh_benchmarks.toml
analogy-gold import config/import_training_sources.toml
analogy-gold verify-imports
```

The first imports the files a configuration describes and skips those already imported. The second compares every imported record with its retained file and changes nothing. `importing.md` explains both, and how to import new material.

After a new dataset is imported and verified, and before its normalization is designed, make the source-field audit: `source_field_audit.md`, section 9.

## 6. Normalizing

```bash
analogy-gold normalize
analogy-gold verify-normalization
```

The first normalizes the imported records into the analogy tables and passes over those already normalized. It also adds, for every question, whatever of its source's classifications and relation annotations is not yet stored. It is one transaction: it completes or changes nothing. The second compares the analogy tables with the imported records and changes nothing. `normalizing.md` explains both.

To show that a run changed nothing, compare the output of each of these before and after it:

```bash
source .env
psql "$ANALOGY_GOLD_DATABASE_URL" -X -A -F $'\t' -f scripts/analogy_fingerprint.sql
psql "$ANALOGY_GOLD_DATABASE_URL" -X -A -F $'\t' -f scripts/import_fingerprint.sql
```

## 7. Backup

Four things need backing up. None is covered by the others.

| What | Why it is separate |
|---|---|
| The database | Lives in `data/pgdata`, which is not in Git. |
| `data/raw/` | The retained source files are not in Git and not in a database dump. |
| `data/pre_revision/` | Output files of the earlier application. Not in Git, and they cannot be regenerated. |
| The Git repository | It has no remote, so the only copy is the `.git` folder here. |

**Database.** Dumps go in `backups_analogy_gold/`.

```bash
source .env
pg_dump -Fc -f backups_analogy_gold/analogy_gold_YYYYMMDD.dump "$ANALOGY_GOLD_DATABASE_URL"
```

**Retained source files and earlier output files.**

```bash
tar -czf backups_analogy_gold/analogy_gold_raw_YYYYMMDD.tar.gz -C data raw
tar -czf backups_analogy_gold/analogy_gold_pre_revision_YYYYMMDD.tar.gz -C data pre_revision
```

**Git repository.** Copying the whole `analogy_gold` folder includes it. To make a single file instead:

```bash
git bundle create backups_analogy_gold/analogy_gold_YYYYMMDD.bundle --all
```

Copy `backups_analogy_gold/` offsite afterwards.

## 8. Restore and verify

**Database**, into a new, empty database:

```bash
createdb -h 127.0.0.1 -p 55432 -O analogy_gold analogy_gold_restore
pg_restore --no-owner --no-privileges -h 127.0.0.1 -p 55432 -U analogy_gold -d analogy_gold_restore \
    backups_analogy_gold/analogy_gold_YYYYMMDD.dump
```

A dump taken before the renamings of 2026-11-26 holds the tables or key columns under their earlier names, and one taken before 2026-11-30 has no analogy repository. `analogy-gold migrate`, run against the restored database, brings the names up to date and adds the views and the empty analogy tables; `analogy-gold normalize` then fills them. A dump taken after the normalization of 2026-11-30 holds the analogy tables filled.

To confirm that a restored database holds what the original holds, run `scripts/import_fingerprint.sql` and `scripts/analogy_fingerprint.sql` against both, as in section 6, and compare. `analogy-gold verify-normalization`, with `ANALOGY_GOLD_DATABASE_URL` set to the restored database, checks its analogy tables against its imported records.

A schema dump of a restored database differs from `database_schema.sql` in five lines of two view definitions, where PostgreSQL writes `'base'::text AS text` for `'base'::text`. The views have the same columns and return the same rows.

**Retained source files.** Unpack the archive, then check every file against the recorded checksums:

```bash
cd data/raw
shasum -a 256 -c ../../docs/retained_source_files.sha256
```

**Database and files together.** Once both are in place, this compares every imported record with its retained file:

```bash
analogy-gold verify-imports
```

**Git repository**, from a bundle:

```bash
git clone backups_analogy_gold/analogy_gold_YYYYMMDD.bundle analogy_gold_restored
```

## 9. The earlier system

| To recover | Where it is |
|---|---|
| The earlier code and documents | Git tag `pre-architecture-revision` |
| The earlier data | `backups_analogy_gold/analogykb_gold_pre_rename_20261118.dump` |
| The earlier output files | `data/pre_revision/` |

To look at the earlier data, restore that dump into a separate database, as in section 8. `--no-owner` is needed, because the dump names a role that was since renamed. Do not restore it into `analogy_gold`.
