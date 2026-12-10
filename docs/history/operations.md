# Operations

## Environment

```bash
cd analogy_gold
source .venv/bin/activate
# DATABASE_URL comes from .env (127.0.0.1:55432)
```

## Start / stop PostgreSQL (project-local only)

```bash
./scripts/pg_local.sh start
./scripts/pg_local.sh status
./scripts/pg_local.sh stop
```

Does not start/stop EnterpriseDB (:5432) or `brew services`.

## Migrations

```bash
analogy-gold migrate
```

## Safe re-import

```bash
analogy-gold import                 # skips succeeded batches
analogy-gold import --force         # new batch; content hashes prevent duplicate assertions
analogy-gold reconcile --out data/staging/reconcile_report.json
```

Interrupted imports leave `status=running|failed|partial`; re-running without `--force`
reuses that batch after clearing its partial rows.

## Backup / restore

```bash
pg_dump -h 127.0.0.1 -p 55432 -U analogy_gold -Fc analogy_gold \
  -f data/staging/analogy_gold.dump

pg_restore -h 127.0.0.1 -p 55432 -U analogy_gold -d analogy_gold \
  --clean --if-exists data/staging/analogy_gold.dump
```

## Audit trail

```bash
analogy-gold history --id <assertion_id>
analogy-gold inspect --id <assertion_id>
```

## Frozen training release → AEH

```bash
analogy-gold export-release \
  --release-id gold-2026-xx-xx \
  --question-ids 1,2,3 \
  --seed 0
# → data/exports/gold-2026-xx-xx/{train,valid}.jsonl + MANIFEST.json

# Manual copy (example; do not overwrite frozen AEH benchmarks):
# cp -R data/exports/gold-2026-xx-xx ../data/analogy_train/gold-2026-xx-xx
# shasum -a 256 ../data/analogy_train/gold-2026-xx-xx/train.jsonl
# compare to MANIFEST.json train_sha256
```

## Tests

```bash
pytest -q
```

Uses `analogy_gold_test` exclusively.
