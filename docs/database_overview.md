# Database overview

This page summarizes the **implemented** schema. Column-level detail is in [`import_data_dictionary.md`](import_data_dictionary.md) and [`analogy_data_dictionary.md`](analogy_data_dictionary.md). The SQL definitions applied by migrations are under `migrations/`; [`database_schema.sql`](database_schema.sql) is a dump of a live database shape for reference.

## Design principles (implemented)

- **Import layer:** permanent archive of source records as acquired (JSON content under original field names), with file checksums and dataset/source attribution.
- **Normalized repository:** research form shared across sources—expressions, base–target pairings, questions and choices, provenance, optional system mappings, and source-supplied classifications/relations.
- **Provenance:** normalized rows trace to imported records (and can record person or program origins). Derivations between provenances are representable.
- **Original vs normalized expression:** source wording is preserved in import content; normalized `tbl_expression` stores the text used as a side of an analogy, with optional term decomposition in `tbl_expression_term`.
- **Licensing:** recorded on import source/dataset rows from configuration; not enforced by database constraints.
- **Duplication / overlap / controlled corpora:** *not* implemented as schema stages yet. The file-based training-corpus builder is a separate workflow.

## Entity–relationship sketch

```mermaid
erDiagram
  tbl_import_source ||--o{ tbl_import_file : provides
  tbl_import_dataset ||--o{ tbl_import_file : groups
  tbl_import_file ||--o{ tbl_import_record : contains

  tbl_expression ||--o{ tbl_expression_term : has
  tbl_expression ||--o{ tbl_base_target : base
  tbl_expression ||--o{ tbl_base_target : target
  tbl_base_target ||--o{ tbl_analogy_assertion : claimed_in
  tbl_provenance ||--o{ tbl_analogy_assertion : asserts
  tbl_import_record ||--o{ tbl_provenance : may_originate
  tbl_provenance ||--o{ tbl_provenance_derivation : derived_from
  tbl_expression ||--o{ tbl_expression_provenance : acquired_as

  tbl_analogy_question ||--o{ tbl_question_choice : offers
  tbl_base_target ||--o{ tbl_question_choice : as_choice
  tbl_provenance ||--o{ tbl_analogy_question : poses
  tbl_base_target ||--o{ tbl_analogy_question : stem_base

  tbl_system_analogy ||--o{ tbl_system_correspondence : maps
  tbl_system_analogy ||--o{ tbl_system_analogy_question : yields
  tbl_analogy_question ||--o{ tbl_system_analogy_question : linked

  tbl_classification_scheme ||--o{ tbl_question_classification : labels
  tbl_analogy_question ||--o{ tbl_question_classification : classified
  tbl_relation_label ||--o{ tbl_expression_relation : uses
  tbl_expression_relation ||--o{ tbl_expression_relation_term : orders
```

## Analogy questions vs assertions

| Concept | Representation |
|---|---|
| Multiple-choice question | `tbl_analogy_question` + ordered `tbl_question_choice` rows |
| Designated correct option | `tbl_question_choice.is_designated_correct` (source designation) |
| Explicit claim that a pairing is / is not analogous | `tbl_analogy_assertion` (used when an origin asserts; benchmark imports record designations rather than inventing team assertions) |
| Base and target sides | `tbl_base_target` linking two `tbl_expression` rows |

## Dataset membership and licensing

Membership of a normalized question in a published collection is recoverable through provenance → import record → import file → import dataset/source. Licence strings are attributes of those import entities as supplied at import time.

## Planned mechanisms (not in schema yet)

| Concern | Planned direction | Present substitute |
|---|---|---|
| Exact / reverse duplicate detection | Normalized keys over expressions and pairings | Manual SQL; corpus builder string rules |
| Near-semantic equivalence | Future annotation or blocking keys | Not implemented |
| Train/eval overlap measurement | Queries and reports over membership sets | File-based manifest overlap in `build_training_corpus.py` |
| Controlled ID/OOD corpora | Export definitions over tagged partitions | TOML-driven file builder for one AEH corpus family |
| Inference-time relational disclosure | Detect lexical overlap, entity correspondences, partial mappings, and compositional reconstruction of target answers in contextual prompts | Not implemented (see README roadmap; motivated by SCAN context pilots) |
