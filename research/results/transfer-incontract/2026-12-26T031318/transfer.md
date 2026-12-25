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

Precision and F1 at contract x type (predicted: the classifier reports the type in the contract; correct: found by the recall rule). False positives: without a label / labelled but missed.

| Clause type | Predicted | Correct | False positives | Precision | F1 | CUAD precision | CUAD F1 |
|---|---|---|---|---|---|---|---|
| All shared types | 181 | 143 | 26 / 12 | 79% [74, 85] | 77% [73, 82] | 75% [72, 78] | 80% [77, 82] |
| Effective Date | 21 | 20 | 1 / 0 | 95% [85, 100] | 87% [75, 96] | 51% [40, 61] | 57% [46, 67] |
| Expiration Date | 22 | 13 | 4 / 5 | 59% [38, 78] | 63% [42, 82] | 87% [79, 94] | 89% [82, 95] |
| Renewal Term | 9 | 7 | 2 / 0 | 78% [44, 100] | 82% [55, 100] | 66% [50, 80] | 78% [65, 88] |
| Governing Law | 27 | 27 | 0 / 0 | 100% [100, 100] | 100% [100, 100] | 96% [92, 100] | 96% [92, 99] |
| Termination For Convenience | 12 | 9 | 2 / 1 | 75% [50, 100] | 69% [43, 88] | 50% [36, 64] | 63% [49, 75] |
| Anti-Assignment | 22 | 19 | 1 / 2 | 86% [70, 100] | 86% [71, 98] | 92% [84, 97] | 92% [85, 97] |
| Exclusivity | 2 | 1 | 1 / 0 | 50% [0, 100] | 25% [0, 67] | 79% [64, 92] | 79% [66, 89] |
| Non-Compete | 8 | 5 | 3 / 0 | 62% [25, 100] | 71% [33, 94] | 53% [36, 71] | 60% [43, 77] |
| Cap On Liability | 11 | 10 | 1 / 0 | 91% [69, 100] | 80% [58, 94] | 98% [93, 100] | 97% [92, 100] |
| Insurance | 7 | 5 | 0 / 2 | 71% [33, 100] | 56% [18, 86] | 81% [67, 94] | 81% [68, 93] |
| Audit Rights | 14 | 13 | 1 / 0 | 93% [77, 100] | 81% [64, 94] | 89% [78, 98] | 88% [78, 95] |
| License Grant | 7 | 7 | 0 / 0 | 100% [100, 100] | 82% [57, 100] | 87% [76, 96] | 85% [74, 93] |
| Change Of Control | 12 | 6 | 5 / 1 | 50% [21, 80] | 63% [33, 88] | 40% [27, 53] | 53% [39, 66] |
| Minimum Commitment | 7 | 1 | 5 / 1 | 14% [0, 50] | 22% [0, 67] | 75% [58, 89] | 70% [54, 83] |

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
