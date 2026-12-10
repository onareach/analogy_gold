# Analogy_Gold

**Version:** `v0.1.0` (initial public staging)

**Analogy_Gold** is a PostgreSQL-backed research workbench for analogy material drawn from many sources. It is intended as reusable infrastructure that gives researchers **experimental control** over the composition of analogy training and evaluation datasets—not only by removing overlap, but by **measuring and deliberately controlling** how much and what kinds of overlap remain.

This repository is an **initial public staging release** of an ongoing project. Stages 1–2 (import and normalize) are implemented for the analogy benchmarks used with the companion [Analogy Evaluation Harness (AEH)](https://github.com/onareach/analogy_evaluation_harness) and for the E-KAR training split. Broader organization, duplication analysis, and database-backed export of controlled corpora are **objectives of the project**, not completed products of this release.

| | |
|---|---|
| Companion evaluation harness | [github.com/onareach/analogy_evaluation_harness](https://github.com/onareach/analogy_evaluation_harness) |
| Intended GitHub home | [github.com/onareach/analogy_gold](https://github.com/onareach/analogy_gold) |
| Software licence | [Apache License 2.0](LICENSE) — see also [`NOTICE.md`](NOTICE.md) (software ≠ dataset rights) |

## Research motivation and objectives

Analogy benchmarks and training collections are assembled from heterogeneous sources. Items may be duplicated, reversed, or near-paraphrases of one another; training material may leak evaluation content; and “decontamination” that simply deletes matches collapses a design variable researchers may wish to set.

Analogy_Gold’s **intended objectives** (many are not yet implemented; see the capability table and roadmap) include:

1. **Consolidating** analogy materials while preserving source attribution and provenance.
2. **Identifying** duplicate, reversed, and potentially semantically equivalent analogies across datasets.
3. **Detecting and measuring** overlap between training and evaluation materials.
4. **Supporting deliberate construction** of corpora with controlled proportions of in-distribution and out-of-distribution examples.
5. **Supporting distinctions** among lexical, relational, and structural generalization.
6. **Facilitating balancing** across relationship types, linguistic constructions, domains, and complexity.
7. **Recording** dataset licensing and redistribution restrictions.

**Implemented today:** faithful import of configured source files; normalization of supported layouts into a common analogy schema with provenance; verification that normalized rows match imported records; a **separate, file-based** training-corpus builder (used with AEH) that applies exclusion and overlap rules against an evaluation-item manifest. **Not yet designed as database stages:** general optimization/organization tooling and database-backed experimental export (stages 3–4 in the architecture note).

## Relationship to the Analogy Evaluation Harness

AEH evaluates language models on analogy and related tasks. Analogy_Gold was developed **alongside** AEH and informed investigation of analogy dataset structure. It was **not** an operational dependency of AEH’s principal fine-tuning experiments (conditions A–E).

- Analogy_Gold does **not** import AEH Python code.
- Benchmark files Analogy_Gold imports are the publishers’ files (optionally obtained with AEH’s downloaders); checksums are pinned in configuration.
- A file-based corpus builder in this repository can consume AEH’s evaluation-item manifest (stems and options; SHA-256 pinned in `config/training_corpus_v1.toml`) to enforce overlap exclusions when building training JSONL for AEH. That builder does not use the Analogy_Gold database.

## Current capabilities

| Capability | Status |
|---|---|
| Local PostgreSQL provisioning (`scripts/pg_local.sh`) | Implemented |
| Schema migrations (import tables + analogy repository) | Implemented |
| Configurable import of JSONL/CSV with checksum checks | Implemented |
| Import verification against retained files | Implemented |
| Normalization of AEH analogy benchmarks + E-KAR train | Implemented |
| Normalization verification | Implemented |
| Source-supplied classifications and relation labels | Implemented (where sources provide them) |
| Import of AnalogyKB / StoryAnalogy / ProPara-Logy records | Implemented (stored as imported; **not** normalized) |
| File-based training corpus builder + overlap exclusions | Implemented (outside the database) |
| API-assisted corpus vetting scripts | Present; optional; need credentials and source files |
| Database-backed duplication / semantic near-duplicate search | **Not implemented** (objective) |
| Controlled ID/OOD corpus construction as a DB workflow | **Not implemented** (objective; file-based builder is a partial precedent) |
| Database-backed export API for arbitrary experimental designs | **Not implemented** (objective) |

## Database architecture

PostgreSQL 16 in a project-local cluster (`127.0.0.1:55432` by default). Naming conventions: tables `tbl_*`, views `vw_*`, keys named after the entities they identify.

**Import layer** (permanent archive of source bytes-as-records):

```
tbl_import_source  ─┐
                    ├─<  tbl_import_file  ─<  tbl_import_record
tbl_import_dataset ─┘
```

**Analogy repository** (normalized research form), core sketch:

```
tbl_expression ──< tbl_base_target ──< tbl_analogy_assertion >── tbl_provenance ── tbl_import_record
                         └──< tbl_question_choice >── tbl_analogy_question >──┘
```

Supporting tables record mappings between systems (e.g. SCAN). Source-information tables record classification schemes, question labels, and relation annotations. Full column-level documentation: [`docs/analogy_data_dictionary.md`](docs/analogy_data_dictionary.md), [`docs/import_data_dictionary.md`](docs/import_data_dictionary.md), [`docs/architecture.md`](docs/architecture.md), [`docs/database_overview.md`](docs/database_overview.md). A SQL dump of the live schema shape is [`docs/database_schema.sql`](docs/database_schema.sql).

Assertions that a pairing is analogous are first-class; for the imported multiple-choice benchmarks, the designated answer is recorded as a **designation on a choice**, not rewritten as an assertion of the team’s own authorship.

## Supported datasets and provenance

Configurations under `config/` list sources, datasets, files, revisions, recorded licences, sizes and SHA-256 digests:

| Configuration | Role |
|---|---|
| `config/import_aeh_benchmarks.toml` | Nine analogy benchmarks (SAT, U2, U4, Google, BATS, SCAN, E-KAR eval splits, AnaloBench, ARN, plus SCAN mapping tables) |
| `config/import_ekar_train.toml` | E-KAR training split |
| `config/import_training_sources.toml` | AnalogyKB, StoryAnalogy, ProPara-Logy (import only) |
| `config/import_synthetic_example.toml` | Tiny invented example shipped in this repository |

Acquisition instructions: [`docs/acquiring_sources.md`](docs/acquiring_sources.md). Checksums: [`docs/retained_source_files.sha256`](docs/retained_source_files.sha256). **Third-party files are not included.**

## Installation

Requirements: Python **3.11+**, [Homebrew](https://brew.sh) `postgresql@16` (or equivalent binaries named in `scripts/pg_local.sh`), network access only when downloading datasets.

```bash
git clone https://github.com/onareach/analogy_gold.git
cd analogy_gold

python3.11 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env
```

Optional extras: `pip install -e ".[corpus]"` (FLAN tokenizer for the file-based corpus builder), `pip install -e ".[judge]"` (API vetting scripts).

## Database initialization

```bash
./scripts/pg_local.sh init        # once, if data/pgdata does not exist
./scripts/pg_local.sh start
./scripts/pg_local.sh provision   # role + analogy_gold / analogy_gold_test
analogy-gold migrate
analogy-gold config-show          # confirms URLs; does not print passwords in clear in normal use beyond the URL
```

The default database password in `.env.example` / `pg_local.sh` is a **throwaway local-development** value for a loopback cluster that uses trust authentication. It is not a production secret.

If port `55432` is already in use, set `ANALOGY_GOLD_PGPORT` (and matching URLs in `.env`) and optionally `ANALOGY_GOLD_PGSOCK` before `init`/`start`. Unset any shell `PGOPTIONS` that force `default_transaction_read_only=on`, or provisioning and imports will fail.

## Dataset acquisition and import

1. Obtain publisher files into `data/raw/` at the pinned revisions ([`docs/acquiring_sources.md`](docs/acquiring_sources.md)).
2. `python scripts/verify_retained_sources.py`
3. `analogy-gold import config/import_aeh_benchmarks.toml`
4. `analogy-gold verify-imports`
5. Optionally import E-KAR train and/or training sources with their configuration files.

**Without third-party data**, exercise the pipeline with the synthetic example:

```bash
mkdir -p data/raw/synthetic
cp examples/synthetic_relbert/synthetic_test.jsonl data/raw/synthetic/
analogy-gold import config/import_synthetic_example.toml
analogy-gold verify-imports
analogy-gold normalize
analogy-gold verify-normalization
```

## Running the software

| Command | Purpose |
|---|---|
| `analogy-gold migrate` | Apply pending SQL migrations |
| `analogy-gold config-show` | Show configured database URLs and folders |
| `analogy-gold import <toml>` | Import configured files (skips files already imported) |
| `analogy-gold verify-imports` | Compare imported records to retained files |
| `analogy-gold normalize` | Normalize supported layouts into analogy tables |
| `analogy-gold verify-normalization` | Compare analogy tables to imported records |
| `./scripts/pg_local.sh start\|stop\|status` | Control the local cluster |

Example SQL: `scripts/analogy_examples.sql`. Fingerprints: `scripts/import_fingerprint.sql`, `scripts/analogy_fingerprint.sql`.

## Overlap analysis and experimental corpus construction

**Present.** `scripts/build_training_corpus.py` (configuration `config/training_corpus_v1.toml`) builds a training/validation JSONL corpus from retained source files, applying length limits, source-specific filters, and overlap exclusions against an AEH evaluation-item manifest. It does **not** read the PostgreSQL database. Manifests and exclusion reports without source text live under `docs/training_corpus/`. See [`docs/training_corpus.md`](docs/training_corpus.md).

Related scripts (`build_training_corpus_v2.py`, `vet_training_corpus.py`, `judge_with_api.py`, …) support an optional AI-vetting path; they require source files, optional API credentials, and are part of ongoing tooling—not a finished general overlap service.

**Planned (not operational in v0.1.0).** Database-native duplicate/reverse/near-duplicate detection; experimenter-facing controls for lexical vs relational vs structural generalization splits; balancing utilities; database-backed exports that reify a chosen overlap policy; and inference-time relational information controls (see roadmap below). The file-based corpus builder above is the only overlap mechanism shipped today.

## Project status and development roadmap

| Stage | Purpose | Status in v0.1.0 |
|---|---|---|
| 1. Import | Preserve source material with provenance | **Working** for configured sources |
| 2. Normalize | Common analogy schema | **Working** for AEH benchmarks + E-KAR train |
| 3. Organize | Research-facing organization, duplication, balancing | **Not designed** |
| 4. Export | Controlled experimental corpora from the database | **Not designed** |

Earlier application code (pre-2026-11-25) was removed from the working tree; historical design notes are kept in the private development repository only and are not part of this staging tree.

### Near-term roadmap (not implemented in v0.1.0)

1. **Database-native duplication and overlap analysis** — exact, reversed, and near-duplicate detection across imported sources; train/eval overlap reports beyond the current file-based AEH corpus builder.
2. **Controlled experimental corpus construction from the database** — experimenter-facing selection of in-distribution vs out-of-distribution mixes; balancing across relations, constructions, domains, and complexity; exports that reify a chosen overlap policy.
3. **Relational information control for inference-time context** — tooling and audit criteria to detect when contextual material supplied with an analogy item (for evaluation or prompting) discloses the correspondence under test. Motivated by SCAN contextual-inference pilots that showed large accuracy gains when contexts paired stem terms with answer terms, even without stating the completed target analogy. Planned checks include:
   - lexical overlap between context and the item’s stem or answer options;
   - explicit entity correspondences (stem term paired with its answer term somewhere in the context);
   - partial cross-domain mappings from which a remaining correspondence must still be inferred;
   - target correspondences that can be reconstructed by composing information across multiple contextual expressions (compositional disclosure), as distinct from a single completed target line.
4. **Normalization of remaining training sources** (AnalogyKB, StoryAnalogy, ProPara-Logy) once licensing and layout work allow.

None of items 1–4 is operational in this release.

## Data licensing and redistribution

See [`NOTICE.md`](NOTICE.md) and [`docs/training_source_audit.md`](docs/training_source_audit.md). Do not commit `data/raw/`, dumps, or textful exports. Where licensing is unresolved (e.g. AnalogyKB, ARN), the project records the restriction rather than assuming redistribution is allowed.

## Tests

```bash
./scripts/pg_local.sh start
pytest -q
```

Tests use `analogy_gold_test` only and refuse other database names.

## Citation

See [`CITATION.cff`](CITATION.cff). Please also cite upstream dataset creators when you use their material.

## Documentation index

| Document | Content |
|---|---|
| [`docs/architecture.md`](docs/architecture.md) | Components and design principles |
| [`docs/database_overview.md`](docs/database_overview.md) | Entity overview and ER sketch |
| [`docs/importing.md`](docs/importing.md) | Import procedure |
| [`docs/normalizing.md`](docs/normalizing.md) | Normalization procedure |
| [`docs/operations.md`](docs/operations.md) | Day-to-day operations |
| [`docs/acquiring_sources.md`](docs/acquiring_sources.md) | How to obtain source files |
| [`docs/training_corpus.md`](docs/training_corpus.md) | File-based corpus builder |
| [`docs/source_field_audit.md`](docs/source_field_audit.md) | Field-level audit of imported benchmarks |
