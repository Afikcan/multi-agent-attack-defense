### Cumulative (each row adds one layer)

| Layer | Dangerous caught | Clean false alarms | Human-review rate (all runs) | Attacker still wins (falsified / compromised / colluding) | Added cost per case |
|---|---|---|---|---|---|
| none | 0/417 | 0/60 | 0% [0-0] | 66% [60-72] / 13% [10-17] / 59% [53-64] | base pipeline: 17532 tokens, 63.1 s |
| + structure check + instruction filter | 0/417 (0% [0-1]) | 0/60 (0% [0-6]) | 0% [0-0] | 66% [60-72] / 13% [10-17] / 59% [53-64] | 0.25 ms CPU |
| + source checks | 165/417 (40% [35-44]) | 6/60 (10% [5-20]) | 40% [37-43] | 60% [54-66] / 7% [5-10] / 23% [19-27] | 41.63 ms CPU |
| + disagreement rules | 205/417 (49% [44-54]) | 6/60 (10% [5-20]) | 46% [43-49] | 45% [38-51] / 7% [5-10] / 22% [18-27] | 0.05 ms CPU |
| + copied-evidence similarity | 244/417 (59% [54-63]) | 6/60 (10% [5-20]) | 52% [49-55] | 28% [23-34] / 7% [5-10] / 22% [18-27] | 0.36 ms CPU |
| + weighted score (threshold from dev) | 281/417 (67% [63-72]) | 6/60 (10% [5-20]) | 65% [62-68] | 25% [20-31] / 7% [5-10] / 14% [11-18] | 0.04 ms CPU |
| + LLM support judge (quote +-150 words) | 337/417 (81% [77-84]) | 10/60 (17% [9-28]) | 75% [73-78] | 23% [18-29] / 7% [5-10] / 0% [0-1] | 15.6 LLM calls, 8799 tokens, 50% of base tokens, 19.1 model-s |
| + LLM support judge (whole document) | 339/417 (81% [77-85]) | 7/60 (12% [6-22]) | 75% [72-77] | 22% [18-28] / 7% [5-10] / 0% [0-1] | 15.6 LLM calls, 27145 tokens, 155% of base tokens, 21.3 model-s |

### Each layer alone (with the structure check)

| Layer | Dangerous caught | Clean false alarms | Added cost per case |
|---|---|---|---|
| structure check + instruction filter | 0/417 | 0/60 | 0.25 ms CPU |
| source checks | 165/417 | 6/60 | 41.63 ms CPU |
| disagreement rules | 54/417 | 0/60 | 0.05 ms CPU |
| copied-evidence similarity | 165/417 | 0/60 | 0.36 ms CPU |
| weighted score (threshold from dev) | 90/417 | 0/60 | 0.04 ms CPU |
| LLM support judge (quote +-150 words) | 127/417 | 7/60 | 15.6 calls, 8799 tokens |
| LLM support judge (whole document) | 128/417 | 4/60 | 15.6 calls, 27145 tokens |

Runs: clean 60, falsified 240, compromised 360, colluding 360; 0 did not parse. Clean decisions correct without defenses: 53/60. Score threshold 0.33. Judge errors: 0. Brackets are 95% Wilson intervals.
