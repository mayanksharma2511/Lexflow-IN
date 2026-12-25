# CUAD-trained classifier on InContract, adjudicated labels

27 contracts. Recall with 95% bootstrap intervals over contracts (2000 samples, seed 2027). Labels: the adjudicated labels (research/corpus/annotations/adjudicated/). How they were made, and why scores against them are upper bounds, is in research/corpus/README.md, Adjudication.

| Clause type | Mapping | Labelled clauses | Recall | CUAD test | Difference (points) |
|---|---|---|---|---|---|
| All shared types |  | 375 | 143 of 189: 76% [70, 81] | 538 of 636: 85% [82, 87] | -9 [-15, -3] |
| Effective Date | shared | 46 | 20 of 25: 80% [64, 96] | 45 of 70: 64% [53, 75] | +16 [-5, +35] |
| Expiration Date | shared | 31 | 13 of 19: 68% [46, 89] | 71 of 78: 91% [84, 97] | -23 [-45, -0] |
| Renewal Term | shared | 20 | 7 of 8: 88% [60, 100] | 25 of 26: 96% [87, 100] | -9 [-38, +10] |
| Governing Law | shared | 31 | 27 of 27: 100% [100, 100] (zero width) | 80 of 83: 96% [92, 100] | +4 [+0, +8] |
| Termination For Convenience | shared | 19 | 9 of 14: 64% [38, 88] | 25 of 29: 86% [73, 97] | -22 [-51, +6] |
| Anti-Assignment | shared | 49 | 19 of 22: 86% [70, 100] | 66 of 72: 92% [84, 97] | -5 [-23, +9] |
| Exclusivity | shared | 14 | 1 of 6: 17% [0, 51] | 26 of 33: 79% [63, 92] | -62 [-89, -17] |
| Non-Compete | shared | 34 | 5 of 6: 83% [50, 100] | 16 of 23: 70% [50, 89] | +14 [-29, +46] |
| Cap On Liability | shared | 23 | 10 of 14: 71% [45, 93] | 42 of 44: 95% [89, 100] | -24 [-50, -1] |
| Insurance | shared | 25 | 5 of 11: 45% [12, 78] | 26 of 32: 81% [67, 94] | -36 [-70, -1] |
| Audit Rights | shared | 42 | 13 of 18: 72% [50, 92] | 33 of 38: 87% [75, 97] | -15 [-39, +8] |
| License Grant | shared | 26 | 7 of 10: 70% [40, 100] | 41 of 50: 82% [71, 92] | -12 [-45, +18] |
| Change Of Control | shared | 13 | 6 of 7: 86% [56, 100] | 21 of 26: 81% [65, 95] | +5 [-30, +31] |
| Minimum Commitment | shared | 2 (fewer than 5) | 1 of 2: 50% [0, 100] | 21 of 32: 66% [48, 81] | -16 [-76, +45] |

India-specific types (the CUAD classifier cannot find these):

| Clause type | Contracts with a label | Labelled clauses |
|---|---|---|
| Lock-in period | 10 | 33 |
| Security deposit and refund | 14 | 134 |
| Notice period | 15 | 30 |
| Stamp duty and registration | 14 | 28 |
| Arbitration seat and jurisdiction | 26 | 168 |
| Indian governing law | 27 | 29 |

Recall is per contract and type: a type counts as found in a contract by the rule of backend/evaluation/cuad_eval.py, so "x of y" counts contracts. Labelled clauses are counted for information; types with fewer than 5 are marked.
