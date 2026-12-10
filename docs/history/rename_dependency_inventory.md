# Rename dependency inventory — ANALOGYKB_gold → analogy_gold

Date: 2026-11-18  
Pre-rename commit: `fee7934734b87638df365b480157e404b31128f4`

## Structure

| Item | Current | Notes |
|---|---|---|
| Nested Git repo | `Analogy_Evaluation_Code/analogy_gold/` | Own `.git`; excluded from parent via `.gitignore` |
| Parent AEH | `Analogy_Evaluation_Code/` | Separate project; only bridge is exported JSONL |
| Python package | `src/analogy_gold/` | setuptools package; CLI `analogy-gold` |
| Postgres cluster | `data/pgdata/` (local) | Port `55432`; sockets `/tmp/analogy_gold_pg` |
| Database | `analogy_gold` | Owner role `analogy_gold` |
| Test database | `analogy_gold_test` | Guarded in `tests/conftest.py` |
| Env prefix | `ANALOGY_GOLD_` | pydantic-settings |

## Rename (generic workbench identity)

- Directory → `analogy_gold/`
- Package → `analogy_gold`
- CLI → `analogy-gold`
- Env prefix → `ANALOGY_GOLD_`
- DB / test DB → `analogy_gold` / `analogy_gold_test`
- Role → `analogy_gold` (local-dev password string updated in lockstep)
- Socket dir → `/tmp/analogy_gold_pg`

## Preserve (ANALOGYKB source identity)

- `importers/analogykb.py` module name and ANALOGYKB file formats
- `ANALOGY_GOLD_SOURCE_DIR` default still `../data/raw/analogykb`
- Table names (`relationship_assertions`, etc.) — not ANALOGYKB-branded; leave unchanged
- Historical pilot docs / logs (add migration note; do not rewrite evidence)
- Parent path `data/raw/analogykb` (AEH frozen raw source)

## Reference classes

1. **Operational (must update):** settings, CLI, pg_local.sh, pyproject, conftest, imports, .env.example, parent `.gitignore`
2. **Historical docs:** phase pilot markdown — update titles lightly + migration note; leave experiment IDs
3. **Source-specific:** importer/source_dir references to AnalogyKB dataset

## Risks

- Postgres `PGDATA` lives inside the workbench directory → **stop cluster before directory move**
- Uncommitted accidental delete of `exporters/aeh.py` restored before refactor
