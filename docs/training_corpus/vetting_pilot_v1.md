# AI-assisted vetting of the training corpus: pilot (2026-12-04)

A pilot to find out whether a language model can assess the training examples of corpus v1 quickly and consistently enough to refine the corpus. Corpus v1 was not changed.

## What was done

- **Sample.** 200 examples of corpus v1 (training and validation together), drawn with a fixed seed from each source, form and task: AnalogyKB 50, E-KAR 60, StoryAnalogy 50, ProPara-Logy 40.
- **Judge.** Subagents of the Cursor session that did the work, on its default model (Claude Fable 5.2, as the session reports it). No external API was called. Each judge was given the prompt `config/vetting_judge_prompt_v1.md` and a file of examples, and wrote a file of judgments. It was told to use its own knowledge only and to read nothing else.
- **What the judge saw.** The input and expected output exactly as the model would see them, how the answer and the wrong choices were obtained, and for AnalogyKB the relation under which the source lists each pairing. No benchmark question or result.
- **Four passes** over the same 200 examples, each in its own order: batches of 20, of 40, of 100, and batches of 30 taken three at a time by one judge.
- **Program.** `scripts/vetting_pilot.py sample` draws the sample and writes the batches; `report` checks and summarizes the judgments. Files are in `data/exports/training_corpus/vetting/pilot_v1/` (not in Git: they hold source text).

Every judgment file was complete and well formed: 800 judgments, none missing or malformed.

## Results

Accepted, by pass:

| | 20 per batch | 40 per batch | 100 per batch | 3 × 30 per judge | All four passes |
|---|---|---|---|---|---|
| AnalogyKB completion (20) | 12 | 11 | 12 | 12 | 11 |
| AnalogyKB recognition (30) | 21 | 24 | 23 | 22 | 20 |
| E-KAR two-term recognition (15) | 10 | 10 | 11 | 10 | 10 |
| E-KAR two-term explanation (15) | 11 | 12 | 13 | 12 | 11 |
| E-KAR three-term recognition (15) | 11 | 10 | 11 | 10 | 10 |
| E-KAR three-term explanation (15) | 13 | 12 | 13 | 13 | 12 |
| StoryAnalogy recognition (25) | 20 | 21 | 21 | 20 | 20 |
| StoryAnalogy generation (25) | 17 | 18 | 19 | 20 | 16 |
| ProPara-Logy recognition (20) | 12 | 14 | 14 | 15 | 12 |
| ProPara-Logy explanation (20) | 12 | 13 | 13 | 13 | 12 |
| **All (200)** | **139 (70 %)** | **145 (72 %)** | **150 (75 %)** | **147 (74 %)** | **134 (67 %)** |

By form, the share accepted across the four passes was: multi-term 73 to 80 %, narrative 74 to 80 %, proportional 68 to 74 %, scientific process 60 to 70 %.

**Consistency.** Any two passes gave the same disposition to 90 to 95 % of examples (kappa 0.77 to 0.86). No example was accepted in one pass and rejected in another; every disagreement was between ACCEPT and QUESTIONABLE or between QUESTIONABLE and REJECT. 134 examples were accepted in all four passes, 43 in none, and 23 in some. Of the examples a single pass accepted, 95 to 99 % were accepted by at least two of the other three passes. The pass with 20 per batch was the strictest (99 %) and the pass with 100 per batch the most lenient (95 %).

**Throughput.** One judge assesses 9 to 15 examples a minute: 20 in about 2 minutes, 40 in about 3.5, 90 (three batches of 30) in about 6, 100 in 6 to 9. Ten judges ran at once without trouble.

## What the judge found

These are the recurring reasons, by source. All 66 examples that were not accepted in every pass were read afterwards.

| Source | Main reasons |
|---|---|
| AnalogyKB | An entry of the source is false (a physicist's doctoral advisor given as Alexander the Great; a company's headquarters given as the place it is registered). A pairing is a poor instance of its relation (a cryptocurrency and one operating system its software runs on). In completion tasks, the answer is not the only right one (a former currency, one of several production companies, one of many heads of government). |
| E-KAR | Another choice is as defensible as the designated one. The translated stem no longer shows the relation the question depends on. The source's explanation states a relation backwards or gives two different relations for the two sides. |
| StoryAnalogy | The two stories share a topic and no relation. A story is a fragment with no subject. The second story is a word-for-word substitution that says something false or incoherent. |
| ProPara-Logy | The generated paragraph states false science (boiling turns gas into liquid; the heart filters the blood). Both paragraphs describe the same process, so every entity maps to itself. In our multiple-choice questions, two choices of the same field fit equally well. |

No judgment gave complexity, partial correspondence, abstraction or the existence of other readings as its reason. Scientific-process examples were accepted least often, and the reasons were the factual errors and same-process pairs above. Among the examples accepted in the first three passes, 47 were read (all 32 of AnalogyKB, 15 of the others) and no clear error was found; this is a small check, not a measurement.

Two criteria the judge applied are judgment calls that the project should confirm: it marks as QUESTIONABLE a pair of texts that describe the same process (low value as an analogy), and a completion task whose answer is right but not the only right one.

## What this means for corpus v1

About one example in four of corpus v1 is not accepted by this judge, in every source, and about one in three of AnalogyKB. The earlier estimate for AnalogyKB (about one in eight) counted only wrong or loose entries and was too low.

## Limits

- The judge is a language model. Its judgments are not human validation, and the refined corpus is AI-vetted, not gold-standard.
- 200 examples give rough rates: for a cell of 20, a share can be off by 20 points either way.
- The judge and the corpus builder's assistant are the same model. A different model was not tried.
- Token use and cost could not be measured from inside the session.
