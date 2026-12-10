# analogy_gold: Correspondence with the Items AEH Evaluates

Made on 2026-12-04. It answers one question: is every analogy item that AEH scores a question in this repository, and which one?

## 1. Result

| | Items | Matched to exactly one normalized question |
|---|---|---|
| Items of the principal evaluation (eight benchmarks, test) | 6,167 | 6,167 |
| Every analogy item AEH can load | 9,723 | 9,723 |

No item is unmatched. No item matches more than one question. No question is matched by more than one item.

Since the E-KAR training split was normalized later on 2026-12-04, the repository holds 10,591 questions. The 868 questions of `ekar_english/train.json` are matched by no item, which is right: AEH does not evaluate them. The program lists such questions by file and does not count them as a fault. The 9,723 others are each matched by one item, as before.

| Benchmark | Principal items |
|---|---|
| SAT | 337 |
| U2 | 228 |
| U4 | 432 |
| Google | 500 |
| BATS | 1,799 |
| SCAN | 1,616 |
| ARN | 975 |
| AnaloBench (subset) | 280 |
| **Total** | **6,167** |

The other 3,556 loadable items are the validation questions AEH uses to choose a prompt (538), and material it can load but does not report: E-KAR, the full AnaloBench set, and the validation split of SCAN (3,018).

## 2. How an item is matched

By the checksum of the file it was read from and its record number in that file. The same file, with the same checksum, is retained here, and each record of it became exactly one question. Names of datasets and files play no part.

The match is then checked by content: the question's base, its choices in their order, and its designated answer are compared with what AEH actually scores.

| Outcome | All items | Principal items |
|---|---|---|
| Identical | 9,488 | 5,968 |
| Identical once whitespace around a term or text is ignored | 234 | 199 |
| Identical once a choice that is blank in the source, and which AEH leaves out, is allowed for | 1 | 0 |
| Different | 0 | 0 |

## 3. What AEH changes when it loads a record

These are the only differences between a record as stored here and the item as scored:

- Whitespace at the ends of a term or a text is removed (ARN texts, and some terms of the word benchmarks).
- AnaloBench: the choices are separated out of the one `Options` cell and the letters `A.` to `D.` removed.
- E-KAR: the question and choices are split into terms at `:`. One choice that is blank in the source is dropped and the answer's position counted again.
- ARN and AnaloBench: the first rows are held out as a development slice and are not in the principal evaluation.

## 4. The two programs

Neither project runs or imports the other. They share one ordinary file.

| Step | Where | Command |
|---|---|---|
| 1. AEH writes a list of its items: benchmark, split, how each is used, the checksum and record number of its source, and the stem, options and answer as scored | AEH | `python scripts/analysis/eval_item_manifest/export_eval_item_manifest.py --out results/analysis/eval_item_manifest/aeh_eval_items.jsonl` |
| 2. analogy_gold matches the list to its questions and reports | here | `.venv/bin/python scripts/aeh_item_correspondence.py ../results/analysis/eval_item_manifest/aeh_eval_items.jsonl` |

Step 2 reads the database and changes nothing. It writes three files to `data/exports/aeh_item_correspondence/` (not in Git): one line per item with identifiers, the same with the texts of both sides, and a summary with counts and checksums. It ends with an error if any item is unmatched, ambiguous or different.

The list used on 2026-12-04 has sha256 `24c321e08360d0db8d7a05e25d53ca3d5ed01e71f30250a54eeec7e13249a76f`.

## 5. What this does and does not establish

- It establishes that the questions here are the items AEH scores, one for one, for the evaluation command used in the SLOG/FIM experiments. Overlap between training material and the benchmarks can therefore be examined against either.
- The identifiers in the output (`analogy_question_id` and the like) are those of this database. The lasting identity of an item is its file's checksum and record number.
- PIQA and COPA are not analogy benchmarks and are not here.
- If AEH's loaders or its data change, run both steps again.
