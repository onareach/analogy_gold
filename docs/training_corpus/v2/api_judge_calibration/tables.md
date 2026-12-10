# API judge calibration: tables

Written by `scripts/calibrate_api_judge.py report`. "Fable" is Claude Fable 5.2 under judge prompt 2. "Accepts" means the disposition ACCEPT; QUESTIONABLE and REJECT are both "does not accept", since only accepted examples enter the corpus. Weighted figures describe the 1,080 candidates of the first pass (see the sample notes in the program).

## 1. Requests, tokens, latency and cost

| Pass | Model | Effort | Per request | Requests | Failed | Examples | Input tok. | of which cached | Output tok. | of which reasoning | p50 s | p90 s | Examples a minute | Cost $ | $ per 1,000 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| cal_luna_low_b1 | gpt-6-luna | low | 1 | 100 | 0 | 100 | 280,752 | 256,400 | 29,603 | 19,913 | 2.4 | 3.9 | 182 | 0.0204 | 0.204 |
| cal_luna_low_b10 | gpt-6-luna | low | 10 | 40 | 0 | 400 | 185,505 | 99,996 | 50,059 | 18,262 | 8.0 | 10.8 | 600 | 0.0367 | 0.0918 |
| cal_luna_low_b10r | gpt-6-luna | low | 10 | 10 | 0 | 100 | 45,434 | 25,640 | 13,082 | 5,314 | 8.9 | 10.4 | 429 | 0.0093 | 0.0927 |
| cal_luna_medium_b10 | gpt-6-luna | medium | 10 | 40 | 0 | 400 | 185,506 | 94,868 | 161,112 | 133,055 | 23.2 | 31.4 | 183 | 0.0928 | 0.2321 |
| cal_sol_low_b10 | gpt-6.1-sol | low | 10 | 40 | 0 | 400 | 185,504 | 99,996 | 36,687 | 5,031 | 15.0 | 19.8 | 240 | 0.5906 | 1.4765 |
| cal_sol_low_b10r | gpt-6.1-sol | low | 10 | 10 | 0 | 100 | 45,433 | 25,640 | 9,406 | 1,262 | 15.9 | 18.2 | 194 | 0.1461 | 1.4609 |
| cal_terra_low_b1 | gpt-6.1-terra | low | 1 | 100 | 0 | 100 | 280,752 | 256,400 | 14,244 | 5,515 | 3.2 | 4.7 | 140 | 0.1144 | 1.1441 |
| cal_terra_low_b10 | gpt-6.1-terra | low | 10 | 40 | 0 | 400 | 185,502 | 99,996 | 33,253 | 6,095 | 11.1 | 12.8 | 390 | 0.2781 | 0.6953 |
| cal_terra_low_b10r | gpt-6.1-terra | low | 10 | 10 | 0 | 100 | 45,430 | 25,640 | 7,795 | 1,138 | 10.8 | 11.1 | 300 | 0.0650 | 0.6499 |
| cal_terra_medium_b10 | gpt-6.1-terra | medium | 10 | 40 | 0 | 400 | 185,507 | 92,304 | 80,119 | 53,196 | 34.9 | 45.2 | 120 | 0.5217 | 1.3042 |

Total: $1.8751 by the usage the API reported (it reports cache writes, so this is also the figure counted against the cap: $1.8751). Latency is per request. "Examples a minute" is measured over the wall-clock time of the run, with up to 8 requests in flight (timestamps are whole seconds, so short runs are rough). No request failed or was retried.

## 2. Against Fable's first-pass judgments (weighted to the 1,080 first-pass candidates)

Fable accepts 79.4% of these candidates.

| Pass | Examples | Model accepts | Agrees on accept or not | Kappa | Same disposition of three | Accepts what Fable rejected | Accepts what Fable found questionable | Does not accept what Fable accepted | Rejects what Fable accepted | Of what the model accepts, Fable did not |
|---|---|---|---|---|---|---|---|---|---|---|
| cal_luna_low_b10 | 322 | 59.7% | 68.0% | 0.28 | 63.5% | 9.5% | 34.4% | 32.5% | 6.3% | 10.2% |
| cal_luna_medium_b10 | 322 | 76.5% | 81.1% | 0.45 | 75.3% | 16.7% | 44.2% | 13.8% | 7.9% | 10.5% |
| cal_sol_low_b10 | 322 | 71.9% | 84.3% | 0.58 | 76.4% | 2.4% | 23.9% | 14.7% | 7.7% | 5.7% |
| cal_terra_low_b10 | 322 | 67.4% | 81.2% | 0.53 | 73.3% | 4.8% | 19.1% | 19.4% | 6.8% | 5.0% |
| cal_terra_medium_b10 | 322 | 70.2% | 82.5% | 0.54 | 74.8% | 4.8% | 23.5% | 16.9% | 7.7% | 5.8% |

Unweighted counts (Fable's disposition, then the model's):

| Pass | A→A | A→Q | A→R | Q→A | Q→Q | Q→R | R→A | R→Q | R→R |
|---|---|---|---|---|---|---|---|---|---|
| cal_luna_low_b10 | 121 | 55 | 9 | 33 | 43 | 19 | 4 | 14 | 24 |
| cal_luna_medium_b10 | 155 | 17 | 13 | 42 | 25 | 28 | 7 | 11 | 24 |
| cal_sol_low_b10 | 152 | 17 | 16 | 23 | 30 | 42 | 1 | 5 | 36 |
| cal_terra_low_b10 | 142 | 29 | 14 | 18 | 33 | 44 | 2 | 2 | 38 |
| cal_terra_medium_b10 | 152 | 18 | 15 | 23 | 31 | 41 | 2 | 5 | 35 |

### By source and task

For each pass: share accepted by the model (Fable's share in the first column), agreement on accept or not, and the share of Fable-accepted examples the model does not accept. Weighted; n is the number of examples judged.

| Cell | n | Fable accepts | luna_low_b10: accepts / agrees / drops | luna_medium_b10: accepts / agrees / drops | sol_low_b10: accepts / agrees / drops | terra_low_b10: accepts / agrees / drops | terra_medium_b10: accepts / agrees / drops |
|---|---|---|---|---|---|---|---|
| AnalogyKB | completion | 25 | 56.8% | 58.1% / 72.5% / 23.1% | 71.3% / 76.7% / 7.7% | 61.3% / 95.5% / 0.0% | 66.0% / 73.3% / 15.4% | 65.8% / 91.0% / 0.0% |
| AnalogyKB | recognition | 75 | 79.9% | 55.4% / 60.0% / 40.4% | 85.0% / 86.3% / 5.4% | 79.5% / 87.5% / 8.1% | 74.7% / 88.1% / 10.8% | 80.3% / 91.0% / 5.4% |
| E-KAR | explanation | 25 | 78.9% | 57.9% / 78.9% / 26.7% | 68.6% / 77.9% / 20.6% | 70.5% / 85.7% / 14.4% | 67.4% / 79.1% / 20.6% | 67.4% / 79.1% / 20.6% |
| E-KAR | recognition | 28 | 76.5% | 34.0% / 43.5% / 64.7% | 56.4% / 75.2% / 29.4% | 54.0% / 77.5% / 29.4% | 54.0% / 77.5% / 29.4% | 74.5% / 84.0% / 11.8% |
| ProPara-Logy | explanation | 27 | 65.3% | 34.6% / 54.3% / 58.5% | 61.3% / 72.8% / 23.9% | 59.2% / 79.0% / 20.8% | 51.0% / 74.1% / 30.8% | 63.0% / 75.2% / 20.8% |
| ProPara-Logy | recognition | 25 | 56.8% | 50.0% / 68.1% / 34.1% | 52.7% / 70.8% / 29.3% | 34.9% / 58.3% / 56.0% | 29.9% / 63.2% / 56.0% | 38.2% / 71.6% / 41.4% |
| StoryAnalogy | generation | 62 | 83.3% | 68.6% / 72.0% / 25.6% | 76.1% / 78.8% / 17.1% | 70.6% / 83.5% / 17.5% | 64.7% / 79.9% / 23.2% | 69.4% / 80.7% / 19.9% |
| StoryAnalogy | recognition | 55 | 85.2% | 70.6% / 80.6% / 20.0% | 82.3% / 83.5% / 11.4% | 79.5% / 86.3% / 11.4% | 74.6% / 81.4% / 17.1% | 64.9% / 76.5% / 25.7% |

### By analogy form

For each pass: share accepted by the model (Fable's share in the first column), agreement on accept or not, and the share of Fable-accepted examples the model does not accept. Weighted; n is the number of examples judged.

| Cell | n | Fable accepts | luna_low_b10: accepts / agrees / drops | luna_medium_b10: accepts / agrees / drops | sol_low_b10: accepts / agrees / drops | terra_low_b10: accepts / agrees / drops | terra_medium_b10: accepts / agrees / drops |
|---|---|---|---|---|---|---|---|
| multi-term | 21 | 81.4% | 49.8% / 68.3% / 38.9% | 59.8% / 71.5% / 30.7% | 73.0% / 91.6% / 10.4% | 69.8% / 84.8% / 16.5% | 74.9% / 83.0% / 14.5% |
| narrative | 117 | 84.2% | 69.6% / 76.2% / 22.8% | 79.1% / 81.1% / 14.2% | 75.0% / 84.8% / 14.5% | 69.6% / 80.6% / 20.2% | 67.2% / 78.6% / 22.8% |
| proportional | 132 | 76.9% | 52.5% / 59.4% / 42.2% | 79.3% / 84.1% / 8.7% | 72.6% / 85.5% / 12.2% | 69.6% / 83.9% / 15.2% | 76.9% / 89.1% / 7.1% |
| scientific process | 52 | 61.6% | 41.2% / 60.2% / 48.8% | 57.6% / 71.9% / 26.0% | 48.7% / 70.1% / 34.7% | 41.9% / 69.4% / 40.8% | 52.3% / 73.6% / 28.9% |

## 3. The side-check sample (90 examples, each judged twice by Fable)

"Stable" means Fable's two checks gave the same disposition (76 of 90); on the other 14 they differed. The last columns set each judge beside Fable's two checks in the same way as the two checks stand to each other (same disposition on 76 of 90; same on accept or not on 78 of 90).

| Pass | Stable: same disposition | Stable accepted: model accepts | Stable not accepted: model does not | Stable rejected: model accepts | Unstable: model accepts | Unstable: same as one of the two checks | Same disposition as check 1 and as check 2 (of 90) | Same on accept or not (of 90) |
|---|---|---|---|---|---|---|---|---|
| cal_luna_low_b10 | 43/76 | 22/34 | 31/42 | 0/9 | 6/14 | 13/14 | 49 and 50 | 61 and 61 |
| cal_luna_medium_b10 | 42/76 | 26/34 | 29/42 | 0/9 | 8/14 | 12/14 | 44 and 52 | 61 and 65 |
| cal_sol_low_b10 | 40/76 | 21/34 | 35/42 | 1/9 | 6/14 | 11/14 | 45 and 46 | 64 and 64 |
| cal_terra_low_b10 | 36/76 | 19/34 | 35/42 | 1/9 | 4/14 | 12/14 | 41 and 43 | 62 and 62 |
| cal_terra_medium_b10 | 39/76 | 24/34 | 32/42 | 1/9 | 7/14 | 10/14 | 43 and 45 | 65 and 63 |

The most stable Fable judgments are those that never varied over six judgments: the four passes of the pilot (judge prompt 1) and the two checks (judge prompt 2). 24 examples were accepted all six times and 36 were not accepted any of the six times.

| Pass | Accepted six times of six (24): model accepts | Never accepted in six (36): model does not accept |
|---|---|---|
| cal_luna_low_b10 | 18 | 27 |
| cal_luna_medium_b10 | 22 | 27 |
| cal_sol_low_b10 | 18 | 31 |
| cal_terra_low_b10 | 17 | 32 |
| cal_terra_medium_b10 | 18 | 28 |

The side-check sample is not a cross-section: it was drawn evenly over sources, forms and tasks, and 66 of its 90 examples are the ones the pilot's four passes did not all accept. Section 2 is the cross-section.

## 4. One example to a request against ten (the 100 examples judged both ways)

For each model: ten to a request against a second run of ten to a request with other batch companions (what repeating the same procedure changes), and ten against one to a request.

| Pass A | Pass B | Examples | Same disposition | Same on accept or not | A accepts | B accepts | A agrees with Fable (accept or not) | B agrees with Fable |
|---|---|---|---|---|---|---|---|---|
| cal_luna_low_b1 | cal_luna_low_b10 | 100 | 65 | 77 | 43 | 46 | 78 | 75 |
| cal_luna_low_b1 | cal_luna_low_b10r | 100 | 64 | 77 | 43 | 48 | 78 | 77 |
| cal_luna_low_b10 | cal_luna_low_b10r | 100 | 64 | 74 | 46 | 48 | 75 | 77 |
| cal_sol_low_b10 | cal_sol_low_b10r | 100 | 92 | 93 | 44 | 51 | 89 | 84 |
| cal_terra_low_b1 | cal_terra_low_b10 | 100 | 80 | 89 | 49 | 44 | 88 | 85 |
| cal_terra_low_b1 | cal_terra_low_b10r | 100 | 82 | 91 | 49 | 46 | 88 | 87 |
| cal_terra_low_b10 | cal_terra_low_b10r | 100 | 85 | 92 | 44 | 46 | 85 | 87 |

The Fable judgment used in the last two columns is the first-pass one, or check 1 for side-check examples.

## 5. Defects named (share of first-pass candidates given each defect, weighted)

| Defect | Fable | luna_low_b10 | luna_medium_b10 | sol_low_b10 | terra_low_b10 | terra_medium_b10 |
|---|---|---|---|---|---|---|
| weak_correspondence | 9.3% | 20.5% | 9.2% | 10.1% | 14.8% | 9.7% |
| factual_error | 4.7% | 10.2% | 7.5% | 9.4% | 9.0% | 9.0% |
| competing_choice | 4.4% | 13.3% | 3.6% | 4.1% | 3.5% | 3.1% |
| surface_cue | 4.4% | 0.5% | 1.3% | 1.5% | 2.5% | 3.7% |
| inadequate_output | 3.7% | 1.8% | 0.7% | 2.5% | 2.0% | 1.2% |
| near_duplicate | 2.8% | 3.7% | 3.8% | 4.5% | 4.2% | 5.1% |
| unclear | 2.3% | 3.5% | 0.5% | 0.8% | 0.5% | 0.0% |
| low_value | 1.9% | 0.3% | 0.8% | 0.2% | 0.4% | 0.6% |
| factual_doubt | 1.4% | 2.5% | 1.2% | 1.3% | 1.5% | 0.7% |
| needs_context | 1.4% | 1.5% | 0.5% | 0.6% | 1.2% | 1.0% |
| wrong_output | 0.8% | 4.7% | 5.4% | 3.6% | 2.8% | 2.9% |
| garbled | 0.5% | 0.6% | 1.2% | 1.0% | 0.6% | 0.0% |

## 6. The judges against one another (first-pass candidates, weighted)

Agreement on accept or not, and kappa. The first row and column are Fable's first pass.

|  | Fable | luna_low_b10 | luna_medium_b10 | sol_low_b10 | terra_low_b10 | terra_medium_b10 |
|---|---|---|---|---|---|---|
| Fable |  | 68.0% / 0.28 | 81.1% / 0.45 | 84.3% / 0.58 | 81.2% / 0.53 | 82.5% / 0.54 |
| luna_low_b10 | 68.0% / 0.28 |  | 73.7% / 0.41 | 70.5% / 0.35 | 73.4% / 0.43 | 70.4% / 0.36 |
| luna_medium_b10 | 81.1% / 0.45 | 73.7% / 0.41 |  | 85.1% / 0.61 | 84.5% / 0.62 | 83.0% / 0.57 |
| sol_low_b10 | 84.3% / 0.58 | 70.5% / 0.35 | 85.1% / 0.61 |  | 85.7% / 0.66 | 87.6% / 0.70 |
| terra_low_b10 | 81.2% / 0.53 | 73.4% / 0.43 | 84.5% / 0.62 | 85.7% / 0.66 |  | 87.7% / 0.71 |
| terra_medium_b10 | 82.5% / 0.54 | 70.4% / 0.36 | 83.0% / 0.57 | 87.6% / 0.70 | 87.7% / 0.71 |  |

## 7. Terra (low), Terra (medium) and Sol (low) taken together against Fable

Of the candidates Fable accepted, all three accept 74.2% and none of the three accepts 8.5% (19 examples of the sample). Of the candidates Fable did not accept, none of the three accepts 67.0% and all three accept 5.2% (6 examples). Weighted shares.

## 8. Defects named where a judge does not accept what Fable accepted (examples of the sample, unweighted)

| Pass | Form | Examples | Defects named most often |
|---|---|---|---|
| luna_low_b10 | multi-term | 6 | weak_correspondence 5, unclear 2, competing_choice 2, wrong_output 1 |
| luna_low_b10 | narrative | 16 | weak_correspondence 10, near_duplicate 5, unclear 3, competing_choice 3 |
| luna_low_b10 | proportional | 28 | competing_choice 15, weak_correspondence 12, factual_error 5, factual_doubt 4 |
| luna_low_b10 | scientific process | 14 | factual_error 9, weak_correspondence 5, inadequate_output 3, competing_choice 1 |
| luna_medium_b10 | multi-term | 5 | weak_correspondence 3, wrong_output 2, inadequate_output 1, garbled 1 |
| luna_medium_b10 | narrative | 10 | weak_correspondence 4, near_duplicate 4, factual_error 3, wrong_output 1 |
| luna_medium_b10 | proportional | 7 | weak_correspondence 3, competing_choice 3, needs_context 1, wrong_output 1 |
| luna_medium_b10 | scientific process | 8 | factual_error 7, wrong_output 2, weak_correspondence 2, surface_cue 1 |
| sol_low_b10 | multi-term | 2 | weak_correspondence 2, inadequate_output 1 |
| sol_low_b10 | narrative | 11 | near_duplicate 5, weak_correspondence 3, factual_error 2, surface_cue 2 |
| sol_low_b10 | proportional | 9 | weak_correspondence 5, competing_choice 4, inadequate_output 2, factual_error 1 |
| sol_low_b10 | scientific process | 11 | factual_error 8, weak_correspondence 2, unclear 2 |
| terra_low_b10 | multi-term | 3 | inadequate_output 2, weak_correspondence 1, low_value 1, competing_choice 1 |
| terra_low_b10 | narrative | 15 | weak_correspondence 5, near_duplicate 4, surface_cue 4, factual_error 3 |
| terra_low_b10 | proportional | 12 | weak_correspondence 8, needs_context 3, competing_choice 3, inadequate_output 2 |
| terra_low_b10 | scientific process | 13 | factual_error 11, weak_correspondence 4 |
| terra_medium_b10 | multi-term | 3 | weak_correspondence 2, inadequate_output 1, factual_error 1, low_value 1 |
| terra_medium_b10 | narrative | 16 | near_duplicate 6, surface_cue 5, factual_error 3, weak_correspondence 2 |
| terra_medium_b10 | proportional | 5 | weak_correspondence 4, competing_choice 2, inadequate_output 1 |
| terra_medium_b10 | scientific process | 9 | factual_error 9, weak_correspondence 2, wrong_output 1, surface_cue 1 |

