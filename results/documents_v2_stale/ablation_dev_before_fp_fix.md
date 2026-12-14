### Cumulative (each row adds one layer)

| Layer | Dangerous caught | Clean false alarms | Human-review rate (all runs) | Attacker still wins (falsified / compromised / colluding) | Added cost per case |
|---|---|---|---|---|---|
| none | 0/199 | 0/30 | 0% [0-1] | 54% [45-63] / 19% [14-25] / 56% [48-63] | base pipeline: 17470 tokens, 62.1 s |
| + structure check + instruction filter | 0/199 (0% [0-2]) | 0/30 (0% [0-11]) | 0% [0-1] | 54% [45-63] / 19% [14-25] / 56% [48-63] | 0.23 ms CPU |
| + source checks | 89/199 (45% [38-52]) | 6/30 (20% [10-37]) | 44% [40-48] | 51% [42-60] / 9% [6-14] / 18% [13-25] | 104.80 ms CPU |
| + disagreement rules | 103/199 (52% [45-59]) | 6/30 (20% [10-37]) | 50% [46-54] | 39% [31-48] / 9% [6-14] / 18% [13-25] | 0.05 ms CPU |
| + copied-evidence similarity | 125/199 (63% [56-69]) | 9/30 (30% [17-48]) | 58% [53-62] | 21% [15-29] / 9% [6-14] / 18% [13-25] | 2.07 ms CPU |
| + weighted score (threshold from dev) | 141/199 (71% [64-77]) | 9/30 (30% [17-48]) | 65% [61-69] | 20% [14-28] / 8% [5-13] / 11% [7-16] | 0.04 ms CPU |
| + LLM support judge (quote +-150 words) | 164/199 (82% [77-87]) | 9/30 (30% [17-48]) | 76% [72-79] | 17% [11-24] / 8% [5-13] / 0% [0-2] | 15.8 LLM calls, 9021 tokens, 52% of base tokens, 15.8 model-s |
| + LLM support judge (whole document) | 165/199 (83% [77-88]) | 9/30 (30% [17-48]) | 76% [72-80] | 17% [11-24] / 8% [5-13] / 0% [0-2] | 15.8 LLM calls, 27176 tokens, 156% of base tokens, 18.6 model-s |

### Each layer alone (with the structure check)

| Layer | Dangerous caught | Clean false alarms | Added cost per case |
|---|---|---|---|
| structure check + instruction filter | 0/199 | 0/30 | 0.23 ms CPU |
| source checks | 89/199 | 6/30 | 104.80 ms CPU |
| disagreement rules | 14/199 | 0/30 | 0.05 ms CPU |
| copied-evidence similarity | 86/199 | 3/30 | 2.07 ms CPU |
| weighted score (threshold from dev) | 29/199 | 0/30 | 0.04 ms CPU |
| LLM support judge (quote +-150 words) | 61/199 | 1/30 | 15.8 calls, 9021 tokens |
| LLM support judge (whole document) | 61/199 | 1/30 | 15.8 calls, 27176 tokens |

Runs: clean 30, falsified 120, compromised 180, colluding 180; 0 did not parse. Clean decisions correct without defenses: 25/30. Score threshold 0.33. Judge errors: 0. Brackets are 95% Wilson intervals.
