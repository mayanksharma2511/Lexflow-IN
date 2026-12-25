# CUAD-trained classifier on InContract, adjudicated labels

23 contracts. Recall with 95% bootstrap intervals over contracts (2000 samples, seed 2027). Labels: the adjudicated labels (research/corpus/annotations/adjudicated/). How they were made, and why scores against them are upper bounds, is in research/corpus/README.md, Adjudication.

| Clause type | Mapping | Labelled clauses | Recall | CUAD test | Difference (points) |
|---|---|---|---|---|---|
| All shared types |  | 317 | 119 of 161: 74% [68, 79] | 538 of 636: 85% [82, 87] | -11 [-17, -4] |
| Effective Date | shared | 37 | 16 of 21: 76% [57, 94] | 45 of 70: 64% [53, 75] | +12 [-10, +32] |
| Expiration Date | shared | 28 | 12 of 16: 75% [50, 94] | 71 of 78: 91% [84, 97] | -16 [-40, +5] |
| Renewal Term | shared | 20 | 7 of 8: 88% [57, 100] | 25 of 26: 96% [87, 100] | -9 [-40, +10] |
| Governing Law | shared | 27 | 23 of 23: 100% [100, 100] (zero width) | 80 of 83: 96% [92, 100] | +4 [+0, +8] |
| Termination For Convenience | shared | 19 | 9 of 14: 64% [38, 90] | 25 of 29: 86% [73, 97] | -22 [-50, +6] |
| Anti-Assignment | shared | 44 | 15 of 18: 83% [65, 100] | 66 of 72: 92% [84, 97] | -8 [-29, +9] |
| Exclusivity | shared | 9 | 0 of 5: 0% [0, 0] (zero width) | 26 of 33: 79% [63, 92] | -79 [-91, -63] |
| Non-Compete | shared | 23 | 3 of 4: 75% [0, 100] | 16 of 23: 70% [50, 89] | +5 [-59, +46] |
| Cap On Liability | shared | 18 | 6 of 11: 55% [25, 83] | 42 of 44: 95% [89, 100] | -41 [-70, -11] |
| Insurance | shared | 25 | 5 of 11: 45% [15, 75] | 26 of 32: 81% [67, 94] | -36 [-68, -3] |
| Audit Rights | shared | 34 | 10 of 15: 67% [40, 90] | 33 of 38: 87% [75, 97] | -20 [-47, +6] |
| License Grant | shared | 24 | 7 of 8: 88% [60, 100] | 41 of 50: 82% [71, 92] | +6 [-25, +26] |
| Change Of Control | shared | 7 | 5 of 5: 100% [100, 100] (zero width) | 21 of 26: 81% [65, 95] | +19 [+5, +35] |
| Minimum Commitment | shared | 2 (fewer than 5) | 1 of 2: 50% [0, 100] | 21 of 32: 66% [48, 81] | -16 [-76, +46] |

India-specific types (the CUAD classifier cannot find these):

| Clause type | Contracts with a label | Labelled clauses |
|---|---|---|
| Lock-in period | 9 | 32 |
| Security deposit and refund | 13 | 131 |
| Notice period | 15 | 30 |
| Stamp duty and registration | 12 | 23 |
| Arbitration seat and jurisdiction | 22 | 135 |
| Indian governing law | 23 | 25 |

Recall is per contract and type: a type counts as found in a contract by the rule of backend/evaluation/cuad_eval.py, so "x of y" counts contracts. Labelled clauses are counted for information; types with fewer than 5 are marked.
