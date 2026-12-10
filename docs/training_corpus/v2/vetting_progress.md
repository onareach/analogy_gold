# Vetting of training-corpus candidates for corpus v2: progress

Updated 2026-12-05T03:32:24Z (UTC) by `scripts/vet_training_corpus.py progress`. Target: about 10000 accepted tasks. Milestones are counted in accepted tasks.

Two kinds of judge have worked. For the Cursor subagents (Claude Fable 5.2), token use and billing cannot be read from inside the session; the number of judgments and of agent requests (judges started; each judges up to 90 examples) are given in their place. For the API judge, tokens and cost are those each response reported, at the published prices. "Accepted" counts production judgments; the audit, which can only take accepted examples out, is applied when the corpus is built.

## Now

- Candidates assessed (first pass): **13876**
- Accepted **10497**, questionable 1709, rejected 1670 (acceptance rate 75.6%)
- Accepted by source: AnalogyKB 4102 of 4968 (83%), E-KAR 1090 of 1492 (73%), ProPara-Logy 613 of 1176 (52%), StoryAnalogy 4692 of 6240 (75%)
- Accepted by analogy form: multi-term 502 of 656 (77%), narrative 4692 of 6240 (75%), proportional 4690 of 5804 (81%), scientific process 613 of 1176 (52%)
- Replacement candidates assessed (not part of corpus v1): 4677
- Judgments performed in all: 17945 {"check1": 90, "check2": 90, "first": 13876, "cal_luna_low_b10": 400, "cal_terra_low_b10": 400, "cal_luna_low_b1": 100, "cal_luna_low_b10r": 100, "cal_terra_low_b1": 100, "cal_terra_low_b10r": 100, "cal_sol_low_b10": 400, "cal_terra_medium_b10": 400, "cal_luna_medium_b10": 400, "cal_sol_low_b10r": 100, "audit": 1389}; agent requests (judges started): 29; API requests prepared: 1844
- Wall-clock time since the first judge was started: 199.9 min; of which Cursor judges were at work: 15.8 min, at 79.8 judgments a minute
- Production judgments by judge: claude-fable-5.2 (Cursor subagent) 1080, gpt-6.1-sol (low effort, API) 12796
- API production and audit requests: 1414 (0 failed or retried), 14107 examples judged; actual expenditure **$18.86** ($1.337 per 1,000 examples)
- Tokens: input 6,501,443, of which cached 3,625,496; visible output 975,666; reasoning 154,953
- Measured throughput: 295.5 examples a minute while requests were in flight (47.7 min); elapsed since the first production request (2026-12-05T01:04:05Z): 58.9 min
- Still to do among the candidates registered so far: 0 first judgments and 0 audit judgments; projected at the measured rates: about $0.00 and 0 minutes of judging
- The target of 10000 accepted has been reached

### By source, analogy form and task

| Cell | Assessed | Accepted | Questionable | Rejected | Accepted % |
|---|---|---|---|---|---|
| AnalogyKB | proportional | completion | 655 | 460 | 129 | 66 | 70% |
| AnalogyKB | proportional | recognition | 4313 | 3642 | 384 | 287 | 84% |
| E-KAR | multi-term | explanation | 299 | 237 | 37 | 25 | 79% |
| E-KAR | multi-term | recognition | 357 | 265 | 71 | 21 | 74% |
| E-KAR | proportional | explanation | 375 | 278 | 60 | 37 | 74% |
| E-KAR | proportional | recognition | 461 | 310 | 110 | 41 | 67% |
| ProPara-Logy | scientific process | explanation | 582 | 290 | 79 | 213 | 50% |
| ProPara-Logy | scientific process | recognition | 594 | 323 | 85 | 186 | 54% |
| StoryAnalogy | narrative | generation | 3087 | 2240 | 399 | 448 | 73% |
| StoryAnalogy | narrative | recognition | 3153 | 2452 | 355 | 346 | 78% |

### By stage (where the candidates came from)

| Stage | Registered | Assessed | Accepted | Accepted % |
|---|---|---|---|---|
| analogykb_more | 1889 | 1889 | 1550 | 82% |
| refined | 392 | 392 | 344 | 88% |
| second_tasks | 661 | 661 | 425 | 64% |
| story_reserve | 1735 | 1735 | 1271 | 73% |
| v1 | 9199 | 9199 | 6907 | 75% |

## Milestones

### 10 % of the target (2026-12-05T01:04:55Z)

- Candidates assessed (first pass): **1408**
- Accepted **1077**, questionable 227, rejected 104 (acceptance rate 76.5%)
- Accepted by source: AnalogyKB 342 of 444 (77%), E-KAR 140 of 196 (71%), ProPara-Logy 67 of 123 (54%), StoryAnalogy 528 of 645 (82%)
- Accepted by analogy form: multi-term 71 of 97 (73%), narrative 528 of 645 (82%), proportional 411 of 543 (76%), scientific process 67 of 123 (54%)
- Replacement candidates assessed (not part of corpus v1): 0
- Judgments performed in all: 4088 {"check1": 90, "check2": 90, "first": 1408, "cal_luna_low_b10": 400, "cal_terra_low_b10": 400, "cal_luna_low_b1": 100, "cal_luna_low_b10r": 100, "cal_terra_low_b1": 100, "cal_terra_low_b10r": 100, "cal_sol_low_b10": 400, "cal_terra_medium_b10": 400, "cal_luna_medium_b10": 400, "cal_sol_low_b10r": 100}; agent requests (judges started): 29; API requests prepared: 1235
- Wall-clock time since the first judge was started: 141.8 min; of which Cursor judges were at work: 15.8 min, at 79.8 judgments a minute
- Production judgments by judge: claude-fable-5.2 (Cursor subagent) 1080, gpt-6.1-sol (low effort, API) 328
- API production and audit requests: 25 (0 failed or retried), 250 examples judged; actual expenditure **$0.33** ($1.322 per 1,000 examples)
- Tokens: input 116,173, of which cached 64,100; visible output 17,157; reasoning 2,245
- Measured throughput: 306.1 examples a minute while requests were in flight (0.8 min); elapsed since the first production request (2026-12-05T01:04:05Z): 0.8 min
- Still to do among the candidates registered so far: 7791 first judgments and 920 audit judgments; projected at the measured rates: about $11.52 and 28 minutes of judging
- To reach 10000 accepted at this acceptance rate: about 11665 more first-pass judgments (the 10 % audit adds a tenth)

### 20 % of the target (2026-12-05T01:10:26Z)

- Candidates assessed (first pass): **2658**
- Accepted **2019**, questionable 373, rejected 266 (acceptance rate 76.0%)
- Accepted by source: AnalogyKB 663 of 837 (79%), E-KAR 264 of 367 (72%), ProPara-Logy 115 of 210 (55%), StoryAnalogy 977 of 1244 (79%)
- Accepted by analogy form: multi-term 119 of 161 (74%), narrative 977 of 1244 (79%), proportional 808 of 1043 (77%), scientific process 115 of 210 (55%)
- Replacement candidates assessed (not part of corpus v1): 0
- Judgments performed in all: 5338 {"check1": 90, "check2": 90, "first": 2658, "cal_luna_low_b10": 400, "cal_terra_low_b10": 400, "cal_luna_low_b1": 100, "cal_luna_low_b10r": 100, "cal_terra_low_b1": 100, "cal_terra_low_b10r": 100, "cal_sol_low_b10": 400, "cal_terra_medium_b10": 400, "cal_luna_medium_b10": 400, "cal_sol_low_b10r": 100}; agent requests (judges started): 29; API requests prepared: 1235
- Wall-clock time since the first judge was started: 147.3 min; of which Cursor judges were at work: 15.8 min, at 79.8 judgments a minute
- Production judgments by judge: claude-fable-5.2 (Cursor subagent) 1080, gpt-6.1-sol (low effort, API) 1578
- API production and audit requests: 150 (0 failed or retried), 1500 examples judged; actual expenditure **$1.98** ($1.321 per 1,000 examples)
- Tokens: input 688,229, of which cached 384,600; visible output 103,382; reasoning 15,074
- Measured throughput: 303.0 examples a minute while requests were in flight (5.0 min); elapsed since the first production request (2026-12-05T01:04:05Z): 6.3 min
- Still to do among the candidates registered so far: 6541 first judgments and 920 audit judgments; projected at the measured rates: about $9.86 and 25 minutes of judging
- To reach 10000 accepted at this acceptance rate: about 10507 more first-pass judgments (the 10 % audit adds a tenth)

### 30 % of the target (2026-12-05T01:16:09Z)

- Candidates assessed (first pass): **4158**
- Accepted **3103**, questionable 565, rejected 490 (acceptance rate 74.6%)
- Accepted by source: AnalogyKB 1032 of 1287 (80%), E-KAR 384 of 566 (68%), ProPara-Logy 157 of 299 (53%), StoryAnalogy 1530 of 2006 (76%)
- Accepted by analogy form: multi-term 176 of 249 (71%), narrative 1530 of 2006 (76%), proportional 1240 of 1604 (77%), scientific process 157 of 299 (53%)
- Replacement candidates assessed (not part of corpus v1): 0
- Judgments performed in all: 6838 {"check1": 90, "check2": 90, "first": 4158, "cal_luna_low_b10": 400, "cal_terra_low_b10": 400, "cal_luna_low_b1": 100, "cal_luna_low_b10r": 100, "cal_terra_low_b1": 100, "cal_terra_low_b10r": 100, "cal_sol_low_b10": 400, "cal_terra_medium_b10": 400, "cal_luna_medium_b10": 400, "cal_sol_low_b10r": 100}; agent requests (judges started): 29; API requests prepared: 1409
- Wall-clock time since the first judge was started: 153.1 min; of which Cursor judges were at work: 15.8 min, at 79.8 judgments a minute
- Production judgments by judge: claude-fable-5.2 (Cursor subagent) 1080, gpt-6.1-sol (low effort, API) 3078
- API production and audit requests: 300 (0 failed or retried), 3000 examples judged; actual expenditure **$4.02** ($1.339 per 1,000 examples)
- Tokens: input 1,372,142, of which cached 769,200; visible output 210,834; reasoning 32,517
- Measured throughput: 295.1 examples a minute while requests were in flight (10.2 min); elapsed since the first production request (2026-12-05T01:04:05Z): 12.0 min
- Still to do among the candidates registered so far: 6776 first judgments and 1093 audit judgments; projected at the measured rates: about $10.54 and 27 minutes of judging
- To reach 10000 accepted at this acceptance rate: about 9242 more first-pass judgments (the 10 % audit adds a tenth)

### 40 % of the target (2026-12-05T01:20:46Z)

- Candidates assessed (first pass): **5408**
- Accepted **4065**, questionable 707, rejected 636 (acceptance rate 75.2%)
- Accepted by source: AnalogyKB 1372 of 1677 (82%), E-KAR 515 of 739 (70%), ProPara-Logy 197 of 400 (49%), StoryAnalogy 1981 of 2592 (76%)
- Accepted by analogy form: multi-term 236 of 323 (73%), narrative 1981 of 2592 (76%), proportional 1651 of 2093 (79%), scientific process 197 of 400 (49%)
- Replacement candidates assessed (not part of corpus v1): 0
- Judgments performed in all: 8088 {"check1": 90, "check2": 90, "first": 5408, "cal_luna_low_b10": 400, "cal_terra_low_b10": 400, "cal_luna_low_b1": 100, "cal_luna_low_b10r": 100, "cal_terra_low_b1": 100, "cal_terra_low_b10r": 100, "cal_sol_low_b10": 400, "cal_terra_medium_b10": 400, "cal_luna_medium_b10": 400, "cal_sol_low_b10r": 100}; agent requests (judges started): 29; API requests prepared: 1409
- Wall-clock time since the first judge was started: 157.7 min; of which Cursor judges were at work: 15.8 min, at 79.8 judgments a minute
- Production judgments by judge: claude-fable-5.2 (Cursor subagent) 1080, gpt-6.1-sol (low effort, API) 4328
- API production and audit requests: 425 (0 failed or retried), 4250 examples judged; actual expenditure **$5.70** ($1.341 per 1,000 examples)
- Tokens: input 1,946,583, of which cached 1,089,700; visible output 298,332; reasoning 46,518
- Measured throughput: 294.5 examples a minute while requests were in flight (14.4 min); elapsed since the first production request (2026-12-05T01:04:05Z): 16.6 min
- Still to do among the candidates registered so far: 5526 first judgments and 1093 audit judgments; projected at the measured rates: about $8.88 and 22 minutes of judging
- To reach 10000 accepted at this acceptance rate: about 7896 more first-pass judgments (the 10 % audit adds a tenth)

### 50 % of the target (2026-12-05T01:25:19Z)

- Candidates assessed (first pass): **6658**
- Accepted **5006**, questionable 851, rejected 801 (acceptance rate 75.2%)
- Accepted by source: AnalogyKB 1690 of 2057 (82%), E-KAR 628 of 895 (70%), ProPara-Logy 240 of 493 (49%), StoryAnalogy 2448 of 3213 (76%)
- Accepted by analogy form: multi-term 284 of 389 (73%), narrative 2448 of 3213 (76%), proportional 2034 of 2563 (79%), scientific process 240 of 493 (49%)
- Replacement candidates assessed (not part of corpus v1): 0
- Judgments performed in all: 9338 {"check1": 90, "check2": 90, "first": 6658, "cal_luna_low_b10": 400, "cal_terra_low_b10": 400, "cal_luna_low_b1": 100, "cal_luna_low_b10r": 100, "cal_terra_low_b1": 100, "cal_terra_low_b10r": 100, "cal_sol_low_b10": 400, "cal_terra_medium_b10": 400, "cal_luna_medium_b10": 400, "cal_sol_low_b10r": 100}; agent requests (judges started): 29; API requests prepared: 1409
- Wall-clock time since the first judge was started: 162.2 min; of which Cursor judges were at work: 15.8 min, at 79.8 judgments a minute
- Production judgments by judge: claude-fable-5.2 (Cursor subagent) 1080, gpt-6.1-sol (low effort, API) 5578
- API production and audit requests: 550 (0 failed or retried), 5500 examples judged; actual expenditure **$7.34** ($1.335 per 1,000 examples)
- Tokens: input 2,518,152, of which cached 1,410,200; visible output 384,117; reasoning 59,312
- Measured throughput: 295.7 examples a minute while requests were in flight (18.6 min); elapsed since the first production request (2026-12-05T01:04:05Z): 21.2 min
- Still to do among the candidates registered so far: 4276 first judgments and 1093 audit judgments; projected at the measured rates: about $7.17 and 18 minutes of judging
- To reach 10000 accepted at this acceptance rate: about 6642 more first-pass judgments (the 10 % audit adds a tenth)

### 60 % of the target (2026-12-05T01:31:32Z)

- Candidates assessed (first pass): **8158**
- Accepted **6122**, questionable 1046, rejected 990 (acceptance rate 75.0%)
- Accepted by source: AnalogyKB 2073 of 2513 (82%), E-KAR 767 of 1091 (70%), ProPara-Logy 291 of 595 (49%), StoryAnalogy 2991 of 3959 (76%)
- Accepted by analogy form: multi-term 351 of 475 (74%), narrative 2991 of 3959 (76%), proportional 2489 of 3129 (80%), scientific process 291 of 595 (49%)
- Replacement candidates assessed (not part of corpus v1): 0
- Judgments performed in all: 10838 {"check1": 90, "check2": 90, "first": 8158, "cal_luna_low_b10": 400, "cal_terra_low_b10": 400, "cal_luna_low_b1": 100, "cal_luna_low_b10r": 100, "cal_terra_low_b1": 100, "cal_terra_low_b10r": 100, "cal_sol_low_b10": 400, "cal_terra_medium_b10": 400, "cal_luna_medium_b10": 400, "cal_sol_low_b10r": 100}; agent requests (judges started): 29; API requests prepared: 1409
- Wall-clock time since the first judge was started: 168.4 min; of which Cursor judges were at work: 15.8 min, at 79.8 judgments a minute
- Production judgments by judge: claude-fable-5.2 (Cursor subagent) 1080, gpt-6.1-sol (low effort, API) 7078
- API production and audit requests: 700 (0 failed or retried), 7000 examples judged; actual expenditure **$9.32** ($1.332 per 1,000 examples)
- Tokens: input 3,201,129, of which cached 1,794,800; visible output 487,255; reasoning 75,594
- Measured throughput: 287.7 examples a minute while requests were in flight (24.3 min); elapsed since the first production request (2026-12-05T01:04:05Z): 27.4 min
- Still to do among the candidates registered so far: 2776 first judgments and 1093 audit judgments; projected at the measured rates: about $5.15 and 13 minutes of judging
- To reach 10000 accepted at this acceptance rate: about 5168 more first-pass judgments (the 10 % audit adds a tenth)

### 70 % of the target (2026-12-05T01:36:01Z)

- Candidates assessed (first pass): **9399**
- Accepted **7052**, questionable 1193, rejected 1154 (acceptance rate 75.0%)
- Accepted by source: AnalogyKB 2317 of 2817 (82%), E-KAR 863 of 1214 (71%), ProPara-Logy 325 of 684 (48%), StoryAnalogy 3547 of 4684 (76%)
- Accepted by analogy form: multi-term 395 of 527 (75%), narrative 3547 of 4684 (76%), proportional 2785 of 3504 (79%), scientific process 325 of 684 (48%)
- Replacement candidates assessed (not part of corpus v1): 200
- Judgments performed in all: 12079 {"check1": 90, "check2": 90, "first": 9399, "cal_luna_low_b10": 400, "cal_terra_low_b10": 400, "cal_luna_low_b1": 100, "cal_luna_low_b10r": 100, "cal_terra_low_b1": 100, "cal_terra_low_b10r": 100, "cal_sol_low_b10": 400, "cal_terra_medium_b10": 400, "cal_luna_medium_b10": 400, "cal_sol_low_b10r": 100}; agent requests (judges started): 29; API requests prepared: 1409
- Wall-clock time since the first judge was started: 172.9 min; of which Cursor judges were at work: 15.8 min, at 79.8 judgments a minute
- Production judgments by judge: claude-fable-5.2 (Cursor subagent) 1080, gpt-6.1-sol (low effort, API) 8319
- API production and audit requests: 825 (0 failed or retried), 8241 examples judged; actual expenditure **$10.97** ($1.331 per 1,000 examples)
- Tokens: input 3,771,830, of which cached 2,115,300; visible output 572,993; reasoning 88,358
- Measured throughput: 290.0 examples a minute while requests were in flight (28.4 min); elapsed since the first production request (2026-12-05T01:04:05Z): 31.9 min
- Still to do among the candidates registered so far: 1535 first judgments and 1093 audit judgments; projected at the measured rates: about $3.50 and 9 minutes of judging
- To reach 10000 accepted at this acceptance rate: about 3929 more first-pass judgments (the 10 % audit adds a tenth)

### 80 % of the target (2026-12-05T01:41:49Z)

- Candidates assessed (first pass): **10899**
- Accepted **8155**, questionable 1370, rejected 1374 (acceptance rate 74.8%)
- Accepted by source: AnalogyKB 2317 of 2817 (82%), E-KAR 863 of 1214 (71%), ProPara-Logy 325 of 684 (48%), StoryAnalogy 4650 of 6184 (75%)
- Accepted by analogy form: multi-term 395 of 527 (75%), narrative 4650 of 6184 (75%), proportional 2785 of 3504 (79%), scientific process 325 of 684 (48%)
- Replacement candidates assessed (not part of corpus v1): 1700
- Judgments performed in all: 13579 {"check1": 90, "check2": 90, "first": 10899, "cal_luna_low_b10": 400, "cal_terra_low_b10": 400, "cal_luna_low_b1": 100, "cal_luna_low_b10r": 100, "cal_terra_low_b1": 100, "cal_terra_low_b10r": 100, "cal_sol_low_b10": 400, "cal_terra_medium_b10": 400, "cal_luna_medium_b10": 400, "cal_sol_low_b10r": 100}; agent requests (judges started): 29; API requests prepared: 1665
- Wall-clock time since the first judge was started: 178.7 min; of which Cursor judges were at work: 15.8 min, at 79.8 judgments a minute
- Production judgments by judge: claude-fable-5.2 (Cursor subagent) 1080, gpt-6.1-sol (low effort, API) 9819
- API production and audit requests: 975 (0 failed or retried), 9741 examples judged; actual expenditure **$12.88** ($1.322 per 1,000 examples)
- Tokens: input 4,430,761, of which cached 2,499,900; visible output 676,705; reasoning 103,273
- Measured throughput: 290.6 examples a minute while requests were in flight (33.5 min); elapsed since the first production request (2026-12-05T01:04:05Z): 37.7 min
- Still to do among the candidates registered so far: 2585 first judgments and 1348 audit judgments; projected at the measured rates: about $5.20 and 14 minutes of judging
- To reach 10000 accepted at this acceptance rate: about 2466 more first-pass judgments (the 10 % audit adds a tenth)

### 90 % of the target (2026-12-05T01:46:19Z)

- Candidates assessed (first pass): **12144**
- Accepted **9167**, questionable 1502, rejected 1475 (acceptance rate 75.5%)
- Accepted by source: AnalogyKB 3306 of 4027 (82%), E-KAR 863 of 1214 (71%), ProPara-Logy 325 of 684 (48%), StoryAnalogy 4673 of 6219 (75%)
- Accepted by analogy form: multi-term 395 of 527 (75%), narrative 4673 of 6219 (75%), proportional 3774 of 4714 (80%), scientific process 325 of 684 (48%)
- Replacement candidates assessed (not part of corpus v1): 2945
- Judgments performed in all: 14824 {"check1": 90, "check2": 90, "first": 12144, "cal_luna_low_b10": 400, "cal_terra_low_b10": 400, "cal_luna_low_b1": 100, "cal_luna_low_b10r": 100, "cal_terra_low_b1": 100, "cal_terra_low_b10r": 100, "cal_sol_low_b10": 400, "cal_terra_medium_b10": 400, "cal_luna_medium_b10": 400, "cal_sol_low_b10r": 100}; agent requests (judges started): 29; API requests prepared: 1665
- Wall-clock time since the first judge was started: 183.2 min; of which Cursor judges were at work: 15.8 min, at 79.8 judgments a minute
- Production judgments by judge: claude-fable-5.2 (Cursor subagent) 1080, gpt-6.1-sol (low effort, API) 11064
- API production and audit requests: 1100 (0 failed or retried), 10986 examples judged; actual expenditure **$14.50** ($1.32 per 1,000 examples)
- Tokens: input 5,002,998, of which cached 2,820,400; visible output 757,315; reasoning 118,927
- Measured throughput: 291.8 examples a minute while requests were in flight (37.6 min); elapsed since the first production request (2026-12-05T01:04:05Z): 42.2 min
- Still to do among the candidates registered so far: 1340 first judgments and 1348 audit judgments; projected at the measured rates: about $3.55 and 9 minutes of judging
- To reach 10000 accepted at this acceptance rate: about 1104 more first-pass judgments (the 10 % audit adds a tenth)

### 100 % of the target (2026-12-05T01:51:04Z)

- Candidates assessed (first pass): **13393**
- Accepted **10100**, questionable 1651, rejected 1642 (acceptance rate 75.4%)
- Accepted by source: AnalogyKB 3867 of 4706 (82%), E-KAR 990 of 1370 (72%), ProPara-Logy 570 of 1098 (52%), StoryAnalogy 4673 of 6219 (75%)
- Accepted by analogy form: multi-term 462 of 610 (76%), narrative 4673 of 6219 (75%), proportional 4395 of 5466 (80%), scientific process 570 of 1098 (52%)
- Replacement candidates assessed (not part of corpus v1): 4194
- Judgments performed in all: 16073 {"check1": 90, "check2": 90, "first": 13393, "cal_luna_low_b10": 400, "cal_terra_low_b10": 400, "cal_luna_low_b1": 100, "cal_luna_low_b10r": 100, "cal_terra_low_b1": 100, "cal_terra_low_b10r": 100, "cal_sol_low_b10": 400, "cal_terra_medium_b10": 400, "cal_luna_medium_b10": 400, "cal_sol_low_b10r": 100}; agent requests (judges started): 29; API requests prepared: 1665
- Wall-clock time since the first judge was started: 187.9 min; of which Cursor judges were at work: 15.8 min, at 79.8 judgments a minute
- Production judgments by judge: claude-fable-5.2 (Cursor subagent) 1080, gpt-6.1-sol (low effort, API) 12313
- API production and audit requests: 1225 (0 failed or retried), 12235 examples judged; actual expenditure **$16.31** ($1.333 per 1,000 examples)
- Tokens: input 5,625,499, of which cached 3,140,900; visible output 845,035; reasoning 133,104
- Measured throughput: 292.0 examples a minute while requests were in flight (41.9 min); elapsed since the first production request (2026-12-05T01:04:05Z): 46.9 min
- Still to do among the candidates registered so far: 91 first judgments and 1348 audit judgments; projected at the measured rates: about $1.92 and 5 minutes of judging
- The target of 10000 accepted has been reached

## Notes on unexpected developments

- 2026-12-05T03:32:21Z: Production by API (gpt-6.1-sol, low effort, ten examples a request, eight requests at once). The chunked run was started in the background and ended with the command that started it after 500 examples; it was started again and went on from the records. No judgment was lost and no request was sent twice. No request failed or was retried in 1,414 requests.
- 2026-12-05T03:32:23Z: Assessment and audit finished. 13,876 candidates have a production judgment: 10,497 accepted. The audit (1,389 second judgments) took out 41 accepted examples; corpus v2 has 10,456 examples. The last request of each stage held fewer than ten examples (ten production judgments in all).
