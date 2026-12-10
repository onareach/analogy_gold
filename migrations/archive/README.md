# Archived migrations

These four files created the database schema that `analogy_gold` used before the architecture revision of 2026-11-25. They are kept unchanged as a historical record.

| File | Applied | What it did |
|---|---|---|
| `0001_init.sql` | 2026-11-17 | Initial schema for the AnalogyKB import and review workbench |
| `0002_phase2_semantic.sql` | 2026-11-17 | Semantic pilot, judgment and spend tables |
| `0003_phase3_precision.sql` | 2026-11-17 | Relational precision, lifecycle and gate fields |
| `0004_phase4_fast.sql` | 2026-11-17 | Timing, deadline and screening-stage fields |

**Do not apply them and do not move them back into `migrations/`.**

- The migration runner reads only the `.sql` files directly inside `migrations/`. It does not look in this folder.
- The tables these files create were removed on 2026-11-25 by `scripts/one_time/2026-11-25_drop_pre_revision_tables.sql`.
- The current schema begins with `migrations/0005_import_tables.sql`.

The removed schema is described in `docs/history/current_database_inventory.md` and `docs/history/database_migration_history.md`. The code that used it is in Git at the tag `pre-architecture-revision`.
