# Import reconciliation report (2026-11-17)

Source: `../data/raw/analogykb/` (AEH tree, read-only). Importer `0.1.0`.

| Collection | Source lines | Groups imported | Assertions | Audit reference | Match |
|---|---:|---:|---:|---|---|
| same_relation_conceptnet | 27 | 27 | 75,019 | 27 rel / 75,019 pairs | yes |
| same_relation_wikidata | 813 | 813 | 650,921 | 813 rel / 650,921 pairs | yes |
| analogous_relation_conceptnet | 5 | 5 | 11,829 | 5 groups / 11,829 triples | yes |
| analogous_relation_wikidata | 98 | 98 | 486,591 | 78+20 records; 206208+175960+104423 | yes (sum) |
| **Total** | **943** | **943** | **1,224,360** | ~1.05M ordered pairs cited earlier for same-relation-focused audit | assertions include analogous expansions |

- Malformed / rejected on import: **0**
- Duplicates on first import: **0**
- Idempotent re-import: all four collections `skipped_already_imported`
- Database size after import: **630 MB**
- Public indexes: **29**
- No OpenAI API calls during import

Machine-readable copy: `data/staging/reconcile_report.json`, `data/staging/import_run.log`.
