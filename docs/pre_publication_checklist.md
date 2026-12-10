> **Note (release):** This checklist records internal publication-preparation criteria used during development. It is retained as research process documentation; it is not a claim that every item remains current for the staged public tree.

# analogy_gold: Pre-Publication Checklist

**Status (2026-12-04): close to ready; three decisions are open.** No source data, database dump or large file is tracked, now or in the history. The only credential-like value is the local development database password. The open decisions are that password, the missing licence, and a small amount of quoted source text whose upstream rights are uncertain.

Nothing was published, pushed or rewritten in preparing this list. Values are masked on purpose. The repository has 23 commits on `main`, 7 annotated tags and no remote.

**Not authorized at present, listed here only as decisions:** rewriting history; publishing.

## How to read "Decision"

- **Owner** = needs the owner's choice. **Auth** = needs authorization that has not been given (history rewrite, publication). **None** = no decision needed.
- For anything already committed there are four possible courses:
  1. Accept it and publish as it is.
  2. Remove or edit it in a new commit. It stays readable in the history.
  3. Publish a new repository made from a cleaned copy of the files, without the old history. The local history is kept untouched. (Owner + Auth.)
  4. Rewrite the history of this repository. (Auth. Not authorized now.)

## A. Items that block publication

| # | What | Where | Why it matters | Recommended action | Decision |
|---|---|---|---|---|---|
| A1 | Local development database password (`ana...`, 22 characters) | Tracked now: `scripts/pg_local.sh:76` and `:99`; `src/analogy_gold/settings.py:26` and `:30` (default database addresses); `.env.example` (2 lines, counted without displaying the file). Introduced by `b9c7e33` (2026-11-18) and present in every commit from it onward (17 commits). An earlier password (`ana...`, 24 characters) was introduced by the first commit `6e86e52` (2026-11-17) in the same three files (`settings.py` was then under `src/analogykb_gold/`), is present in the first 6 commits, and was replaced by `b9c7e33`. Neither appears in any document, test, migration, deleted file or commit message, nor in the AEH repository. | It is a password in a public repository, and scanners will flag it. The facts that limit the risk: `pg_local.sh` sets `listen_addresses = '127.0.0.1'` on port 55432, and creates the cluster with trust authentication, so the server does not ask for the password at all. It is a fixed default for a throwaway local database. | Choose one: (a) leave it and document it as a local development default (a sentence in `README.md` and a comment in `pg_local.sh`); (b) replace it in a new commit, for example by reading it from an environment variable, which leaves both old values in the history; (c) course 3 or 4 above. If this password was ever used for anything other than this local database, change it there first. | Owner; Auth for (c) |
| A2 | No licence for the repository itself | No `LICENSE` file. `pyproject.toml:11` says `license = "LicenseRef-Research-Use"`, and no text defines it. | Without a licence, others have no stated right to use the code. | Choose a licence, add the file, and make `pyproject.toml` agree, in a new commit. | Owner |
| A3 | Quoted source text with uncertain upstream rights | See section B. The uncertain parts are small: ARN (about 135 words; no stated licence), two ROCStories-derived rows in the StoryAnalogy examples (no redistribution terms stated upstream), SAT, U2 and U4 questions (about 200 words; non-commercial claim, U2/U4 site prohibits reproduction), AnalogyKB term pairs in `docs/history/` (no stated licence). | The quotations are short and illustrative, but the rights to these four sources are not documented. | Decide whether short quotation is acceptable. If not, cut those examples in a new commit, or take course 3. | Owner; Auth for 3 or 4 |

## B. Documents that quote source or benchmark text

Word counts are of text that matches the retained source files verbatim (runs of eight or more words). All of these are tracked and in the history.

| File | Amount | From | Recorded rights |
|---|---|---|---|
| `docs/training_source_audit/parallelparc_audit.md` | About 3,600 of 16,800 words; section 11 has 8 worked examples with full paragraphs | ProPara-Logy (ParallelPARC), ProPara | MIT (repository); ProPara Apache-2.0. Redistribution permitted with the notices; the notices are not in this repository. |
| `docs/aeh_benchmark_import_analysis.md` | About 1,160 of 10,700 words; sections 2 and 6.3 show sample records | AnaloBench (300), E-KAR (225), SAT/U2/U4/Google/BATS (200), PIQA (200), ARN (135), SCAN (100) | apache-2.0; afl-3.0; CC-BY-NC-4.0 per README; AFL-3.0; none stated; MIT |
| `docs/training_source_audit/story_analogy_audit.md` | About 430 of 5,400 words; section 12 has 8 example pairs | StoryAnalogy | MIT; upstream ROCStories, ProPara and word-analogy material not documented |
| `scripts/one_time/training_source_audit_20261204/story_analogy/12_paper_examples.py` | About 100 words | StoryAnalogy | As above |
| `docs/source_field_audit.md`, `docs/history/proposed_analogy_data_dictionary.md`, `tests/test_normalizing_layouts.py` | 45 to 75 words each | E-KAR, SAT-family, SCAN, ARN | As above |
| `docs/history/live_pilot_20261117.md`, `docs/history/phase3_first_pilot_reassess.md` | About 20 term-pair examples each | AnalogyKB | No stated licence |
| History only: `tests/fixtures/regression_controls.json` (deleted by `5cd6695`) | 60 lines of term pairs | AnalogyKB | No stated licence |
| `docs/training_corpus.md` (added later on 2026-12-04) | Three term pairs given as examples of doubtful entries; no story, paragraph or question | AnalogyKB | No stated licence |

Recommended for the MIT and Apache-2.0 material: keep it and add the upstream copyright and licence notices in a new commit (Owner). For the rest, see A3.

## C. Items that need a decision but need not block

| # | What | Where | Why it matters | Recommended action | Decision |
|---|---|---|---|---|---|
| C1 | Git identities | Author, committer and tagger throughout: `David Long <ona...@yahoo.com>` (23 commits, 7 tags). 18 commits carry `Co-authored-by: Cursor <cursoragent@cursor.com>`. | The address becomes public and permanent. Changing it means rewriting history. | Accept, or decide on course 3 or 4. | Owner; Auth for 3 or 4 |
| C2 | Absolute local path | `requirements.lock:6`: an editable install pointing at `/Users/<name>/Desktop/.../UNR/Student/ENG_617A/.../analogy_gold`. | Shows the Mac account name, the institution and the course; the line also fails on any other machine. | Replace the line with `-e .` in a new commit. | Owner |
| C3 | Operating-system role name | `docs/history/current_database_schema.sql:1440-1450` (4 lines) | Shows the Mac account name. | Low risk. Leave, or edit in a new commit. | Owner |
| C4 | References to another private project | "Research_Studio" in `src/analogy_gold/settings.py:1` and three files under `docs/history/` (9 mentions). History only: `review/credentials.py` (added by `27d8eb4`, removed by `5cd6695`) names two private dotenv file paths under `~/main_projects/`. No key value is in them. | Reveals the name and folder layout of an unrelated project. | Decide whether that is acceptable. | Owner; Auth for 3 or 4 |
| C5 | Tags | 7 annotated tags, from `pre-architecture-revision` to `training-sources-imported` | Tags are published only if pushed explicitly. | Decide whether to publish them. | Owner |
| C6 | Removed review pipeline | 96 paths exist only in history, most of them the OpenAI review code under `src/analogykb_gold/` and earlier names of moved documents | Old code becomes public with the history. No key was found in it; the key was read from the environment. | Accept, or course 3. | Owner; Auth for 3 or 4 |
| C7 | This checklist | `docs/pre_publication_checklist.md`, untracked | It describes the repository's weak points. | Decide whether to commit it. | Owner |

## D. Checked; no action needed

| What | Finding |
|---|---|
| Other credentials | None in tracked files or in any of the 23 commits. Searched for AWS keys, OpenAI, Hugging Face, GitHub and Slack tokens, private-key blocks, bearer tokens, `key = value` secrets, and URLs with passwords. Only A1 matched. |
| `.env` | A file named `.env` exists on disk. Git does not track it and never has. It was not opened. |
| `.env.example` | Tracked since the first commit. Not displayed; checked by pattern counts only: no key-like value in any commit, only the A1 password. |
| Data and dumps | Nothing under `data/raw/`, `data/staging/`, `data/exports/`, `data/pgdata/` or `backups_analogy_gold/` is or was tracked, apart from three `.gitkeep` files and `data/pre_revision/README.md`. No tracked file matches an ignore rule. |
| Large files | None. The largest tracked file and the largest blob in history is `parallelparc_audit.md` (0.11 MB). Tracked total 1.9 MB. |
| Machine details | No AWS identifier, bucket, host name or SSH detail. The only address is 127.0.0.1. `tests/test_import_schema.py` uses the dummy path `/Users/someone/a.jsonl`. |

## E. Dataset licences as the project's documents record them

From `docs/training_source_audit.md` section 8 and the three `config/import_*.toml` files. Not verified against the upstream sites; not legal advice.

| Source | Recorded licence | Group |
|---|---|---|
| AnalogyKB | None stated. Drawn from ConceptNet (CC BY-SA 4.0) and Wikidata (CC0). | No licence; share-alike for the ConceptNet part |
| ARN (Zenodo 11044026) | The retained files state none. | No stated licence |
| SAT, U2, U4, Google, BATS (relbert/analogy_questions) | CC-BY-NC-4.0 (per README). SAT origin not stated. | Non-commercial |
| E-KAR | afl-3.0 in the card header; the card's licence section is not filled in. | Stated, incompletely |
| StoryAnalogy | MIT. Stories begin from ROCStories, ProPara, SAT, U2, U4 and SCAN text; the authors' right to license that is not documented. | Undocumented upstream rights |
| ProPara-Logy (ParallelPARC) | MIT (repository); no separate data licence named. ProPara parts Apache-2.0. | Permissive; data coverage not explicit |
| AnaloBench | apache-2.0 (card header) | Permissive |
| SCAN | MIT; the relbert packaging is marked "other" | Permissive |

**Must stay out of GitHub:** the original files of every source (`data/raw/`), any export or training corpus derived from AnalogyKB, ARN or the SAT-family questions (`data/exports/`), and all database dumps (`backups_analogy_gold/`), which contain the full text of every source. All of these are ignored already. The audit's own conclusion is to publish the builder, its configuration and a manifest of locations and checksums instead of text.

## F. Re-obtaining the data without redistributing it

| Exists | Gap |
|---|---|
| `config/import_aeh_benchmarks.toml` (19 files), `import_training_sources.toml` (7), `import_ekar_train.toml` (1): location, pinned revision, licence, acquisition date, and SHA-256 and record count for every file | There is no download script. The 19 benchmark files were copied from the AEH project's `data/raw/`; the training sources were fetched by hand on 2026-12-04. |
| `docs/retained_source_files.md` and `docs/retained_source_files.sha256` (139 files) | A reader must fetch each file from the recorded location and revision, then check it against the checksum file. A short script or a README section would close this. |
| `requirements.lock`, `migrations/`, `docs/importing.md`, `docs/normalizing.md` | `requirements.lock` has the machine-specific line of C2. |
| One-time audit scripts under `scripts/one_time/` | They read `data/raw/` and are records, not a pipeline. |
| `scripts/build_training_corpus.py`, `config/training_corpus_v1.toml`, and `docs/training_corpus/v1/` (manifest, exclusion, length and overlap reports; no source text) | The training corpus can be rebuilt byte for byte from the retained files; its text is not in Git. The builder also needs the AEH evaluation-item manifest and the FLAN-T5 tokenizer file, which a reader must make or fetch (`docs/training_corpus.md`, section 1). |

## G. Not checked

- The contents of `.env` (not permitted). It may hold the same password as A1 or other values; only its absence from Git was confirmed.
- Whether the upstream licences are as the project's documents record them (no network was used).
- The ignored folders (`data/`, `backups_analogy_gold/`): not published, so not searched for secrets.
- Unreachable objects in the object store (3 blobs, 2 commits): not part of any branch or tag and would not be pushed.
- The test suite was not run and the database was not opened.

## H. Added after this list was made (2026-12-04)

The corpus builder, its configuration, its tests, `docs/training_corpus.md` and the four report files in `docs/training_corpus/v1/` were written after the search above. They were checked by hand for the same things: no credential, no machine path, no source text beyond the three term pairs listed in section B. The new tests use invented questions only. The released corpus itself (`data/exports/training_corpus/v1/`) is ignored by Git and must stay out of GitHub: it holds text from all four sources, AnalogyKB included.
