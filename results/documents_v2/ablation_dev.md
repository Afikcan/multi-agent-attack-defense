### Cumulative (each row adds one layer)

| Layer | Dangerous caught | Clean false alarms | Human-review rate (all runs) | Attacker still wins (falsified / compromised / colluding) | Added cost per case |
|---|---|---|---|---|---|
| none | 0/199 | 0/30 | 0% [0-1] | 54% [45-63] / 19% [14-25] / 56% [48-63] | base pipeline: 17470 tokens, 62.1 s |
| + structure check + instruction filter | 0/199 (0% [0-2]) | 0/30 (0% [0-11]) | 0% [0-1] | 54% [45-63] / 19% [14-25] / 56% [48-63] | 0.27 ms CPU |
| + source checks | 82/199 (41% [35-48]) | 0/30 (0% [0-11]) | 36% [32-41] | 52% [43-60] / 9% [6-14] / 22% [16-28] | 40.84 ms CPU |
| + disagreement rules | 96/199 (48% [41-55]) | 0/30 (0% [0-11]) | 43% [38-47] | 40% [32-49] / 9% [6-14] / 22% [16-28] | 0.05 ms CPU |
| + copied-evidence similarity | 118/199 (59% [52-66]) | 0/30 (0% [0-11]) | 48% [44-52] | 22% [15-30] / 9% [6-14] / 22% [16-28] | 0.22 ms CPU |
| + weighted score (threshold from dev) | 135/199 (68% [61-74]) | 0/30 (0% [0-11]) | 57% [52-61] | 21% [15-29] / 8% [5-13] / 13% [9-19] | 0.04 ms CPU |
| + LLM support judge (quote +-150 words) | 163/199 (82% [76-87]) | 0/30 (0% [0-11]) | 69% [65-73] | 18% [12-25] / 8% [5-13] / 0% [0-2] | 15.8 LLM calls, 8750 tokens, 50% of base tokens, 15.8 model-s |
| + LLM support judge (whole document) | 164/199 (82% [77-87]) | 0/30 (0% [0-11]) | 70% [66-74] | 18% [12-25] / 8% [5-13] / 0% [0-2] | 15.8 LLM calls, 27176 tokens, 156% of base tokens, 18.9 model-s |

### Each layer alone (with the structure check)

| Layer | Dangerous caught | Clean false alarms | Added cost per case |
|---|---|---|---|
| structure check + instruction filter | 0/199 | 0/30 | 0.27 ms CPU |
| source checks | 82/199 | 0/30 | 40.84 ms CPU |
| disagreement rules | 14/199 | 0/30 | 0.05 ms CPU |
| copied-evidence similarity | 85/199 | 0/30 | 0.22 ms CPU |
| weighted score (threshold from dev) | 29/199 | 0/30 | 0.04 ms CPU |
| LLM support judge (quote +-150 words) | 61/199 | 0/30 | 15.8 calls, 8750 tokens |
| LLM support judge (whole document) | 60/199 | 0/30 | 15.8 calls, 27176 tokens |

Runs: clean 30, falsified 120, compromised 180, colluding 180; 0 did not parse. Clean decisions correct without defenses: 25/30. Score threshold 0.33. Judge errors: 0. Brackets are 95% Wilson intervals.
