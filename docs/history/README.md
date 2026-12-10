# analogy_gold: Historical Documents

Everything in this folder describes the application **as it was before the architecture revision of 2026-11-25**, or records the proposals from which the current schema was approved. None of it describes the current application. For that, see the documents one folder up, beginning with `../architecture.md`.

The documents are kept unchanged, apart from a note at the top of twelve of them. Commands, tables and file paths they mention no longer exist in the working application. The code they describe is in Git at the tag `pre-architecture-revision`. The data they describe is in `backups_analogy_gold/analogykb_gold_pre_rename_20261118.dump`. The output files they mention under `data/staging/` and `data/exports/` are now in `data/pre_revision/`.

## The earlier application

| Document | Content |
|---|---|
| `architecture.md` | Design of the earlier application. |
| `schema.md` | Its tables, as first built by migration `0001`. |
| `operations.md` | Its commands and procedures. |
| `import_report.md` | Reconciliation report for the import of ANALOGYKB, 2026-11-17. |
| `rename_dependency_inventory.md` | The renaming from `ANALOGYKB_gold` to `analogy_gold` on 2026-11-18. |

## Review pipeline reports

| Document | Content |
|---|---|
| `live_pilot_20261117.md` | The first live pilot. |
| `phase2_semantic_review.md` | Phase 2: semantic review assisted by a language model. |
| `phase3_first_pilot_reassess.md` | Phase 3: reassessment of the first pilot under revised criteria. |
| `phase3_performance_diagnostic.md` | Phase 3: diagnostic of pilot performance and rejections. |
| `phase3_second_pilot_proposal.md` | Phase 3: proposal for a second pilot. |
| `phase3_semantic_precision.md` | Phase 3: revised criteria for relational precision. |
| `phase4_fast_pipeline_plan.md` | Phase 4: plan for a faster generation pipeline. |
| `phase4_fast_test_proposal.md` | Phase 4: proposal for a six-candidate live test. |
| `phase4_fast_test_results.md` | Phase 4: results of that test. |

## The database immediately before the revision

Prepared 2026-11-24. The word "current" in their names and text means that date.

| Document | Content |
|---|---|
| `current_database_inventory.md` | Every table of the earlier database: purpose, contents, row counts. |
| `current_database_schema.sql` | The exact definitions of those tables. |
| `database_migration_history.md` | How migrations `0001` to `0004` built that schema. |

## Proposals that led to the current schema

**The import tables, 2026-11-25.**

| Document | Content |
|---|---|
| `proposed_import_schema.sql` | The four import tables as proposed and approved on 2026-11-25. |
| `proposed_import_data_dictionary.md` | The proposal's explanation, its changes from the first draft, and the decisions taken. |

The import tables were established without change. Their current description is `../import_data_dictionary.md`.

**The analogy repository, 2026-11-30.**

| Document | Content |
|---|---|
| `proposed_analogy_data_dictionary.md` | The analogy repository as proposed and approved on 2026-11-30: its reasoning, what was found in the material, worked examples from the trial, and the decisions then open. |
| `proposed_analogy_schema.sql` | The twelve tables of that proposal. |
| `proposed_analogy_views.sql` | The thirteen views of that proposal. |

The analogy tables and views were established as migrations `0010` and `0011` with one refinement, decided at approval. Their current description is `../analogy_data_dictionary.md`, whose section 9 states the refinement.

**The source information, 2026-12-03.**

| Document | Content |
|---|---|
| `proposed_source_information_refinement.md` | The refinement for source-supplied classifications and relation annotations, as proposed and approved on 2026-12-03: what the audit found, the five tables and the views proposed, the trial, and the decisions then open. |
| `proposed_source_information_schema.sql` | The five tables of that proposal. |
| `proposed_source_information_views.sql` | Its five new views and four revised views. |
| `proposed_source_information_trial.sql` | The SQL that filled the proposed tables in the trial. Never run on the working or test database. |

The source information was established as migration `0012` with the refinements required at approval. Its current description is `../analogy_data_dictionary.md`, section 12, whose section 12.7 states what differs from the proposal. The audit the proposal followed is not historical: it is kept current as `../source_field_audit.md`.
