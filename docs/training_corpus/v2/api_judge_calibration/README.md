# Calibration of a direct API judge for corpus v2 (2026-12-04)

Vetting with Cursor subagents was suspended on cost. This calibration asked whether an OpenAI model, called directly, can take over the remaining assessment, by setting its judgments beside those Claude Fable 5.2 had already made. It cost **$1.88** of an authorized $5.00. No request failed.

Fable's judgments are a reference, not ground truth. Nothing here was checked by a person.

## What was done

- **Examples: 400, each counted once.** The 90 of the side-check sample, which Fable judged twice under judge prompt 2, and 310 of the other 1,068 candidates with a first-pass judgment: all 40 rejected, 90 of 175 questionable, 180 of 853 accepted, spread over the eight source-and-task cells. Twelve side-check examples also have a first-pass judgment; they are in the sample once, as side-check examples.
- **Weighting.** Questionable and rejected examples were drawn far more often than accepted ones. Every figure about candidates at large is therefore weighted back to the 1,080 candidates of the first pass (`scripts/calibrate_api_judge.py` explains how). The side-check sample is reported separately and unweighted; it is not a cross-section.
- **Judges.** `gpt-6-luna`, `gpt-6.1-terra` and `gpt-6.1-sol`, through the Responses API with structured output and `store=False`. Availability, supported reasoning efforts and prices were checked on the day before any request (`judge_with_api.py check`, the model pages and the pricing page).
- **Same material as Fable had.** Judge prompt 2, unchanged (SHA-256 `ca7e7ef0…ec98`), as the instructions; the lines of the batch file as the input. Nothing else is sent, so no model saw a Fable judgment or reason.
- **Passes** (all side passes named `cal_*`; they decide nothing):

| Pass | Model | Reasoning effort | Examples to a request | Examples |
|---|---|---|---|---|
| `cal_luna_low_b10`, `cal_terra_low_b10` | Luna, Terra | low | 10 | 400 each |
| `cal_luna_low_b1`, `cal_terra_low_b1` | Luna, Terra | low | 1 | 100 each |
| `cal_luna_low_b10r`, `cal_terra_low_b10r` | Luna, Terra | low | 10, other batch companions | the same 100 |
| `cal_luna_medium_b10`, `cal_terra_medium_b10` | Luna, Terra | medium | 10 | 400 each |
| `cal_sol_low_b10` | Sol | low | 10 | 400 |
| `cal_sol_low_b10r` | Sol | low | 10, other batch companions | the same 100 |

The medium-effort and Sol passes were added after the first results: Luna at low effort was plainly inadequate and Terra differed from Fable enough that a stronger model and more reasoning were worth the comparison. In all: 2,500 judgments of 400 candidates, in 430 requests.

## Results

### Against Fable's first pass (weighted to the 1,080 candidates; Fable accepts 79.4 %)

| Judge | Accepts | Agrees with Fable on accept or not | Kappa | Accepts what Fable rejected | Accepts what Fable found questionable | Does not accept what Fable accepted | Cost per 1,000 |
|---|---|---|---|---|---|---|---|
| Luna, low | 59.7 % | 68.0 % | 0.28 | 9.5 % | 34.4 % | 32.5 % | $0.09 |
| Luna, medium | 76.5 % | 81.1 % | 0.45 | 16.7 % | 44.2 % | 13.8 % | $0.23 |
| Terra, low | 67.4 % | 81.2 % | 0.53 | 4.8 % | 19.1 % | 19.4 % | $0.70 |
| Terra, medium | 70.2 % | 82.5 % | 0.54 | 4.8 % | 23.5 % | 16.9 % | $1.30 |
| Sol, low | 71.9 % | 84.3 % | 0.58 | 2.4 % | 23.9 % | 14.7 % | $1.48 |

Approximate 95 % intervals (bootstrap within strata): agreement ±4.5 points, acceptance ±4.5 points. Sol against Terra (low): agreement +3.0 points (−1.7 to +7.9), acceptance +4.5 points (−0.2 to +9.3). Sol is ahead of Terra on every measure, but this sample does not establish the difference in agreement; the difference in yield is probable.

- **All three models are stricter than Fable.** None accepts as much. Of everything Terra or Sol accepts, 5 to 6 % is something Fable did not accept; most of the disagreement is the other way, in what they decline.
- **Rejected by Fable, accepted by the model:** Sol 1 of 42 sampled, Terra 2 of 42, Luna 4 (low) and 7 (medium) of 42. Of Fable's 42 rejections, 32 are rejected by Terra (low), Terra (medium) and Sol alike.
- **Luna is not adequate.** At low effort it disagrees with itself (below); at medium effort it accepts one in six of what Fable rejected and nearly half of what Fable found questionable.
- **The API judges agree with one another more than with Fable** (Terra low with Terra medium 87.7 %, kappa 0.71; Sol with Terra medium 87.6 %, 0.70; any of them with Fable 81 to 84 %, 0.53 to 0.58). The difference from Fable is partly a difference of standard, not only noise.

By source, task and form: `tables.md`, section 2. Cells hold 21 to 132 examples, so cell figures are rough.

### Stable and unstable Fable judgments (the 90 side-check examples)

Fable's two checks gave the same disposition to 76 of the 90 and agreed on accept-or-not for 78.

**The two figures count different things (clarification added 2026-12-04).** The 14 examples on which the checks "differ" are those given two different dispositions of the three: 90 − 76 = 14. Of the 14, twelve are ACCEPT in one check and QUESTIONABLE in the other (ten questionable then accepted, two accepted then questionable), and two are QUESTIONABLE in one and REJECT in the other. Those two are "not accepted" both times, so they do not count against accept-or-not agreement: 90 − 12 = 78. No example was accepted in one check and rejected in the other. The last column of the table below uses the 14.

| Judge | Same accept-or-not as check 1 / check 2 (of 90) | Accepted six times of six by Fable (24): model accepts | Never accepted in six (36): model does not accept | Fable's checks differ (14): model accepts |
|---|---|---|---|---|
| Fable's other check | 78 | | | |
| Luna, medium | 61 / 65 | 22 | 27 | 8 |
| Terra, low | 62 / 62 | 17 | 32 | 4 |
| Terra, medium | 65 / 63 | 18 | 28 | 7 |
| Sol, low | 64 / 64 | 18 | 31 | 6 |

"Six times" counts the four passes of the pilot (judge prompt 1) and the two checks (judge prompt 2). On the examples Fable never accepted, Terra (low) and Sol side with Fable on 31 or 32 of 36. On the examples Fable always accepted, they decline a quarter or a little more. Where Fable disagreed with itself the models split about evenly. So the disagreement is concentrated in what Fable accepts, including what it accepts stably; it is not confined to Fable's doubtful cases.

### Repeating a judgment, and one example to a request against ten (100 examples)

| Judge | Ten to a request, twice: same accept-or-not | Ten against one: same accept-or-not | Accepts: ten / ten again / one |
|---|---|---|---|
| Luna, low | 74 | 77 and 77 | 46 / 48 / 43 |
| Terra, low | 92 | 89 and 91 | 44 / 46 / 49 |
| Sol, low | 93 | not run | 44 / 51 / |

For comparison, Fable's two checks agree on accept-or-not for 78 of 90 (87 %) on a sample of similar difficulty. Terra and Sol repeat themselves at least as well as Fable does. Putting ten examples in a request changes Terra's judgments no more than running the same request again does; one to a request costs 1.6 times as much and agrees with Fable about as well (88 of 100 against 85 and 87). Batching ten is sound for Terra. It was not tested for Sol.

### Complex, narrative, scientific-process and context-dependent analogies

| Form | Fable accepts | Terra (low): accepts / drops of Fable's accepted | Sol (low): accepts / drops |
|---|---|---|---|
| proportional | 76.9 % | 69.6 % / 15.2 % | 72.6 % / 12.2 % |
| multi-term | 81.4 % | 69.8 % / 16.5 % | 73.0 % / 10.4 % |
| narrative | 84.2 % | 69.6 % / 20.2 % | 75.0 % / 14.5 % |
| scientific process | 61.6 % | 41.9 % / 40.8 % | 48.7 % / 34.7 % |

Scientific-process examples are declined disproportionately by every model. The reason given is almost never complexity: of the scientific-process examples Fable accepted and Terra (low) did not, 11 of 13 are marked `factual_error` (Sol: 8 of 11). The models object to inaccurate science in the process descriptions (ProPara-Logy's paragraphs are simplified and sometimes wrong), where Fable noted the slip and accepted because the correspondence was unaffected. For narrative examples the leading reasons are `near_duplicate` (a generated story that paraphrases its input), `weak_correspondence` and `surface_cue`. No reason read cites complexity, partial correspondence or abstraction as a defect.

## Reading the disagreements

Twenty-four disagreements and six agreements were read in full by the coordinating session (which is itself Fable 5.2, so it may favor Fable's way of judging). Full text with all judges' reasons is in `data/exports/training_corpus/vetting/v2/calibration/disagreement_digest.txt`, which is not in Git because it holds source text.

**Quality of reasons.** Terra's and Sol's reasons are specific, correct in what they assert, and address the example in front of them. Sol's are the most exact. Luna's at low effort are often loose or assert a competing choice that does not hold up.

**Where the models differ from Fable, as a pattern:**

1. *Factual precision in process text.* The models treat a misstated mechanism as a factual error even when the analogy survives it (`proparalogy-gold-305-recognition`, `proparalogy-gold-035-recognition`, `story-11942-generation`). Fable accepts and notes rough wording. Either is defensible under the prompt, which says both that facts matter and that incidental flaws do not undermine a correspondence.
2. *Near-paraphrase in story generation.* The models reject expected stories that restate the input with a few substitutions (`story-23057-generation`); Fable accepted some of these. The prompt names this a defect. Here the models' judgment looks preferable.
3. *Translation artifacts in E-KAR.* Fable supplies the sense the translator evidently meant and accepts with `implied_context` (`ekar-59feab-en-explanation`, `ekar-0d024f-en-recognition`); the models judge the English as written. For English training text the models' reading is at least as defensible.
4. *Loose relation labels in AnalogyKB.* The models accept pairings joined only by a shared relation word, which Fable declined as too loose or as having a competing choice (`analogykb-02448`, `analogykb-01289`). Here Fable's judgment looks preferable.
5. *Self-mapping.* All three models accepted a process pair whose relations are identical on both sides (`proparalogy-silver-028-explanation`), which the prompt names as a defect and Fable caught.

**Cases where a model's judgment may be preferable to Fable's:** `proparalogy-gold-140-explanation` and `proparalogy-silver-308-explanation` (the expected output itself states an incorrect relation, which the model would learn); `story-23057-generation` (paraphrase); `story-07379-recognition` (Terra noticed that the answer repeats a phrase of the stem, a surface cue Fable missed); `story-03974-recognition` (Sol noticed that the answer reverses the stem's premise); `analogykb-02124` (two contrasts of different kinds).

**Cases where Fable's looks preferable:** `ekar-296e07-en-recognition` (Fable distinguished a material and its physical property from a season and its attribute; four model passes called the choices equal); `story-08510-recognition` (only the answer is written as instructions); `proparalogy-silver-028-explanation`; `analogykb-02448`; `analogykb-01289`.

Of the twelve read where Fable accepted and Terra (low), Terra (medium) and Sol all declined, about five favor the models, three favor Fable and four are arguable. Of the six where Fable declined and all three accepted, four favor Fable and two are arguable. Twenty-four cases are too few for rates; they show that neither judge is simply right, and that the models' strictness is mostly principled.

**Agreements** are unremarkable in the right way: wrong completions in AnalogyKB (an entity of the wrong kind as the answer), a completion that needs an unstated date, a story pair with no corresponding relation, an E-KAR item with two equally good choices. The judges name the same defect in nearly the same words.

## Usage, latency and throughput

| Pass | Requests | Input tokens (cached) | Output tokens (reasoning) | Latency p50 / p90 | Examples a minute, 8 in flight | Cost |
|---|---|---|---|---|---|---|
| Luna low, 10 | 40 | 185,505 (99,996) | 50,059 (18,262) | 8.0 / 10.8 s | 600 | $0.0367 |
| Luna low, 1 | 100 | 280,752 (256,400) | 29,603 (19,913) | 2.4 / 3.9 s | 182 | $0.0204 |
| Luna low, 10 again | 10 | 45,434 (25,640) | 13,082 (5,314) | 8.9 / 10.4 s | 429 | $0.0093 |
| Luna medium, 10 | 40 | 185,506 (94,868) | 161,112 (133,055) | 23.2 / 31.4 s | 183 | $0.0928 |
| Terra low, 10 | 40 | 185,502 (99,996) | 33,253 (6,095) | 11.1 / 12.8 s | 390 | $0.2781 |
| Terra low, 1 | 100 | 280,752 (256,400) | 14,244 (5,515) | 3.2 / 4.7 s | 140 | $0.1144 |
| Terra low, 10 again | 10 | 45,430 (25,640) | 7,795 (1,138) | 10.8 / 11.1 s | 300 | $0.0650 |
| Terra medium, 10 | 40 | 185,507 (92,304) | 80,119 (53,196) | 34.9 / 45.2 s | 120 | $0.5217 |
| Sol low, 10 | 40 | 185,504 (99,996) | 36,687 (5,031) | 15.0 / 19.8 s | 240 | $0.5906 |
| Sol low, 10 again | 10 | 45,433 (25,640) | 9,406 (1,262) | 15.9 / 18.2 s | 194 | $0.1461 |
| **Total** | **430** | 1,625,325 (1,076,880) | 435,360 (248,781) | | | **$1.8751** |

- Cost is computed from the usage each response reported, at the published prices, including cache writes at 1.25 times the input price and cached input at the reduced price. It has not been compared with the account's invoice.
- A request of ten examples is about 4,640 input tokens, of which the judge prompt and schema are about 2,560 and are read from the cache after the first request. A judgment is about 70 to 80 output tokens. Reasoning, billed as output, adds 13 to 15 tokens per example for Terra and Sol at low effort, 46 for Luna at low, 133 for Terra at medium and 333 for Luna at medium; reasoning is 57 % of all output tokens billed in this calibration.
- Throughput is wall-clock, with up to eight requests in flight. It is far below the published rate limits of even the lowest usage tier (5,000 requests and 1,000,000 tokens a minute for Terra and Sol); the account's own limits were not read.

## Recommendation

**Sol (`gpt-6.1-sol`), reasoning effort low, ten examples to a request, judge prompt 2 unchanged.** It agrees with Fable best, accepts least of what Fable rejected, repeats itself best, gives the most exact reasons, and declines least of what Fable accepted. The last point matters for the target: the models' stricter standard means nearly every remaining candidate must be judged.

| | Sol, low | Terra, low | Terra, medium | Luna, medium |
|---|---|---|---|---|
| Judgments needed (12,654 candidates not yet judged, and a 10 % audit) | about 13,900 | about 13,900 | about 13,900 | about 13,900 |
| Cost at the measured rate | about $21 | about $10 | about $18 | about $3 |
| Time at the measured throughput | about 1 hour | about 40 minutes | about 2 hours | about 1.3 hours |
| Accepted tasks in the end, with the 858 Fable accepted | about 9,900 | about 9,300 | about 9,700 | about 10,500 |

The accepted totals assume that candidates not in corpus v1 (the reserve stories, further AnalogyKB units and second tasks: 4,535 candidates) are accepted at the rate of their source and task in this calibration; nobody has judged any of them. From the sampling error alone the totals are uncertain by about ±550.

Terra at low effort is the economical alternative: half the cost, similar quality of accepted examples, about 600 fewer accepted tasks. Luna is not recommended at either effort.

**Recommended maximum for the production run: $30** (the estimate of $21 with room for retries, a second attempt at failed batches and a higher share of long examples among the candidates not in v1).

## Limits

- The reference is one model's judgment under one prompt. Agreement with it is not accuracy.
- 400 examples: overall figures are good to about ±4.5 points, cell figures much less.
- The repeat and one-to-a-request comparisons use 100 examples chosen to be hard; their percentages are not rates for candidates at large.
- The reading of disagreements was done by a session running Fable 5.2.
- Models named by alias (`gpt-6.1-sol`) can change; each judgment records the model the API reported and the date.

## Files

| File | Holds |
|---|---|
| `tables.md`, `statistics.json` | Every table and number, written by `scripts/calibrate_api_judge.py report` |
| `sample.jsonl` | The 400 example ids with stratum, cell and weight |
| `judgments.jsonl` | The 2,500 calibration judgments without their reasons (a reason may quote its example) |
| `api_usage.jsonl` | One line for each request: model, effort, tokens, latency, cost |

The full record, with reasons and source text, is under `data/exports/training_corpus/vetting/v2/` (not in Git) and in `backups_analogy_gold/vetting_records_20261204_calibration.tar.gz`. The 1,260 judgments made before the calibration are unchanged in `judgments.jsonl` (the first 1,260 lines have the same SHA-256 as before); the calibration judgments follow them, each naming its judge.
