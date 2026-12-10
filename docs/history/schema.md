# Schema reference (migration `0001_init`)

| Table | Purpose |
|---|---|
| `schema_migrations` | Applied migration versions |
| `import_batches` | Source file provenance, checksums, counts, status |
| `import_errors` | Malformed lines / parse failures |
| `source_relation_groups` | One row per source JSONL line; raw payload + content hash |
| `relationship_assertions` | Extracted subject/object(/pivot/side) assertions |
| `review_targets` | Polymorphic target (assertion / question / group) |
| `review_events` | Append-only decisions |
| `review_status_current` | Derived latest decision per target |
| `api_calls` | Provider audit + request_hash cache |
| `api_call_targets` | Links API calls to review targets |
| `analogy_questions` | Versioned MCQs (`stable_key`, `version`, `is_current`) |
| `dataset_releases` | Immutable export metadata + checksum |
| `dataset_release_items` | Question membership + train/valid split |

See `migrations/0001_init.sql` for constraints and indexes.
