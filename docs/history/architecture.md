# Architecture

## Isolation

```
Analogy_Evaluation_Code/
├── aeh/ ...                    # untouched
├── data/raw/analogykb/         # read-only source for import
└── analogy_gold/             # this workbench (own venv, DB, CLI, tests)
```

Operational coupling is **file-only**: curated JSONL exports may later be copied into AEH.

## Data flow

1. **Import** — four AnalogyKB JSON collections → `import_batches`, `source_relation_groups`, `relationship_assertions`.
2. **Triage** — versioned deterministic rules append `review_events`; `review_status_current` is derived.
3. **Optional API review** — scaffold + mock; `api_calls` audit table ready; live OpenAI disabled.
4. **Questions** — `analogy_questions` versioned by `(stable_key, version)`; revisions supersede.
5. **Release** — immutable `dataset_releases` + items + checksummed JSONL under `data/exports/`.

## Schema principles

- Original payloads are immutable JSONB; never silently rewritten.
- Dedup via content/assertion SHA-256 while retaining import batch provenance.
- Review history is append-only; reconsiderations add events, they do not overwrite.
- Collection schemas differ: same-relation pairs, analogous pair-lists (`r1`/`r2`), analogous triples (pivot).

## PostgreSQL placement

| Cluster | Port | Role |
|---|---|---|
| EnterpriseDB `/Library/PostgreSQL/16` | 5432 | **Untouched** (pre-existing; credentials unknown) |
| Homebrew `postgresql@16` brew service | (stopped) | **Untouched** |
| Project-local (`data/pgdata`, Homebrew binaries) | **55432** | Workbench + test DBs |

## Components

| Package path | Responsibility |
|---|---|
| `importers/analogykb.py` | Deterministic, batched, idempotent import |
| `triage/rules.py` | Conservative structural screening |
| `review/` | Append-only decisions; mock OpenAI |
| `questions/` | Versioned MCQ records |
| `exporters/aeh.py` | atp/0.3.0-compatible JSONL |
| `cli.py` | Inspection and operations |
