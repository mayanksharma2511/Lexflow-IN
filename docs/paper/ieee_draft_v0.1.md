# IEEE article draft v0.1 (outline, results tables, related work) — 28 Dec 2026

Working draft for Review I (US5.1). Every number below is copied from a recorded run named beside it; re-copy if
a run is replaced. Text in [brackets] is still to be written. Converted to the IEEE two-column template for the
full draft (31 Dec – 3 Jan).

**Working title:** How Well Do US-Trained Clause Extractors Transfer to Indian Contracts? A Span-Annotated Corpus
of Public Indian Agreements and a CUAD Transfer Study

**Authors:** Mayank Sharma, Pranshu Kaushik (SRM Institute of Science and Technology, Kattankulathur); guide
Dr. V. S. Saranya.

## Abstract (draft, 180 words)
Clause extraction models are mostly trained on US contracts, such as the lawyer-labelled CUAD dataset, and it has
not been measured how well such an extractor finds clauses in Indian agreements, which use Indian courts,
arbitration seats, stamp duty and security deposits. We build InContract v0.1, a corpus of 27 public Indian
agreements (186,093 words, 5,884 clauses) annotated at span level with 20 clause types: 14 from CUAD and 6
India-specific. Every contract was annotated in two independent annotation exercises; inter-annotator agreement is
Cohen's kappa 0.96 (95% CI 0.95–0.97), and disagreements were adjudicated. A CUAD-trained classifier, used
without tuning, finds 76% (70–81) of contract-level clause occurrences on InContract against 85% (82–87) on CUAD's
test contracts, a drop of 9 points (3–15). The drop is concentrated in Exclusivity, Insurance and Cap On
Liability; inspection of the missed clauses suggests Indian drafting that expresses exclusivity as restrictions
and limits liability through exemptions rather than caps. [Final sentence: release of corpus and code.]

## I. Introduction [to write]
- Problem: contract review in India; clause extraction tools trained on US data.
- Gap: no span-level, agreement-measured corpus of Indian agreements; transfer of CUAD-trained extraction not
  measured on whole Indian contracts.
- Contributions: (1) InContract v0.1 corpus and annotation guide (20 types, 6 India-specific); (2) independent
  annotation with kappa and adjudication; (3) transfer study with bootstrap intervals; (4) failure analysis.

## II. Related Work
- **Contract datasets.** CUAD [1]: 510 US contracts, 41 clause types, labelled by lawyers. LEDGAR [2] and LexGLUE
  [3]: clause/provision classification from SEC filings. ACORD [4]: expert-annotated clause retrieval for
  drafting.
- **Indian legal NLP.** InLegalBERT [5]: BERT pretrained on Indian court judgments. ICAT [6]: contract clauses
  quoted in Indian judgments. LAUKIN [7]: clause-equivalence pairs across Indian, UK and Australian contracts.
- **Closest work.** An Indian contract clause classifier [8] trains on LEDGAR and tests on 195 clauses from
  Indian government templates (labels from clause headings, about 5% noise), reporting macro-F1 0.64–0.68 with US
  data only and 0.78–0.81 with Indian clauses added. Ours differs in using CUAD's extraction task on whole
  contracts, span-level labels with inter-annotator agreement, several contract kinds and India-specific types.
- **Base method.** LLM analysis of rental contract clauses [9]; we adopt its method on Indian agreements.
- **LLM benchmarks on contracts.** ContractEval [10]; CLAUSE [11]; COMPACT, clause-graph reasoning for
  compliance over 633 contracts [13]. [Hamsini et al. (LNNS 1341) left out: not found on 28 Dec.]

## III. Corpus
- Sources: public documents only — SEC EDGAR exhibits of Indian companies under Indian law (23), a lender's
  published format (1), government/PSU conditions of contract (3). Kept only if a clause chooses Indian law.
  (research/corpus/sources.csv)
- Kinds (27): leave-and-licence 5, lease 4, services 4, debenture subscription 3, government conditions of
  contract 3, supply 2, joint venture 2, employment 1, loan 1, software licence 1, shareholders' agreement 1.
  Signed 20, standard format 7.
- Size: 186,093 words (anonymised texts split on white space) and 5,884 clauses; counts by kind and source in
  research/results/corpus-stats/2026-12-29T021423.
- Anonymisation: rules and per-contract check log (research/corpus/README.md); two-person check.
- Annotation guide: 14 CUAD types with CUAD's definitions; 6 India-specific types (lock-in period, security
  deposit and refund, notice period, stamp duty and registration, arbitration seat and jurisdiction, Indian
  governing law) with team definitions and clarifications (v1.0–v1.2).

## IV. Annotation and Agreement
- Two independent annotation exercises (Annotator 1, Annotator 2) over every cleared contract, one contract at a
  time, under one fixed set of instructions derived from the guide; outputs validated, frozen with a manifest.
  [Method detail and disclosure statement to be written before any submission, per publisher policy.]
- Units: clause × type (main), contract × type (secondary).

**Table I. Inter-annotator agreement** (research/results/annotation-kappa/2026-12-26T022007)

| Unit | Items | Pooled Cohen's κ | 95% bootstrap CI | Mean κ over types |
|---|---|---|---|---|
| Clause × type | 117,680 (5,884 clauses × 20) | 0.96 | 0.95–0.97 | 0.95 (20 types) |
| Contract × type | 540 | 0.98 | 0.96–0.99 | 0.97 (18 types) |

Lowest per-type κ (clause unit): Renewal Term 0.88, Cap On Liability 0.88, Change Of Control 0.89.

- Adjudication: 58 clause-type disagreements decided by the authors (28 yes, 30 no); 3 decisions revised for
  consistency with guide v1.2, after the transfer failure analysis (effect reported in Section VI). 339 clauses
  marked ambiguous by an annotator but without disagreement were not adjudicated.
- Against the adjudicated labels, Annotator 1 F1 0.98, Annotator 2 F1 0.98
  (research/results/annotation-adjudicated/2026-12-26T025057).

## V. Transfer Study
- Classifier: TF-IDF + logistic regression per clause type, trained on CUAD's 408 training contracts
  (research/results/cuad-classifier/2026-12-20T183629); thresholds as tuned on CUAD; nothing tuned on InContract.
- Unit: contract × type; a type counts as found when a predicted passage overlaps a labelled clause (CUAD
  evaluation rule). 95% percentile bootstrap over contracts, 2,000 resamples, seed 2027.

**Table II. Recall, precision and F1, 14 shared types** (research/results/transfer-incontract/2026-12-26T031318)

| | InContract (27) | CUAD test (102) | Difference |
|---|---|---|---|
| Recall | 76% [70, 81] (143/189) | 85% [82, 87] (538/636) | −9 [−15, −3] |
| Precision | 79% [74, 85] (143/181) | 75% [72, 78] | — |
| F1 | 77% [73, 82] | 80% [77, 82] | — |

**Table III. Recall per shared type** (same run; n = contracts with the type)

| Type | n | InContract | CUAD test | Difference |
|---|---|---|---|---|
| Effective Date | 25 | 80% [64, 96] | 64% [53, 75] | +16 [−5, +35] |
| Expiration Date | 19 | 68% [46, 89] | 91% [84, 97] | −23 [−45, −0] |
| Renewal Term | 8 | 88% [60, 100] | 96% [87, 100] | −9 [−38, +10] |
| Governing Law | 27 | 100% (zero width) | 96% [92, 100] | +4 [+0, +8] |
| Termination For Convenience | 14 | 64% [38, 88] | 86% [73, 97] | −22 [−51, +6] |
| Anti-Assignment | 22 | 86% [70, 100] | 92% [84, 97] | −5 [−23, +9] |
| Exclusivity | 6 | 17% [0, 51] | 79% [63, 92] | −62 [−89, −17] |
| Non-Compete | 6 | 83% [50, 100] | 70% [50, 89] | +14 [−29, +46] |
| Cap On Liability | 14 | 71% [45, 93] | 95% [89, 100] | −24 [−50, −1] |
| Insurance | 11 | 45% [12, 78] | 81% [67, 94] | −36 [−70, −1] |
| Audit Rights | 18 | 72% [50, 92] | 87% [75, 97] | −15 [−39, +8] |
| License Grant | 10 | 70% [40, 100] | 82% [71, 92] | −12 [−45, +18] |
| Change Of Control | 7 | 86% [56, 100] | 81% [65, 95] | +5 [−30, +31] |
| Minimum Commitment | 2 | 50% [0, 100] | 66% [48, 81] | −16 [−76, +45] |

India-specific types (not in CUAD; counted only): lock-in period 10 contracts, security deposit 14, notice period
15, stamp duty and registration 14, arbitration seat and jurisdiction 26, Indian governing law 27.

## VI. Analysis
- **Failure analysis** (research/results/transfer-failures/2026-12-26T025114; per contract, best classifier score
  against the type's threshold):
  - Exclusivity: Indian clauses state exclusivity as restrictions ("shall not hold any other executive, managerial or
    directorial positions", "will not supply Product to any Third Party") without the word "exclusive"; scores on labelled clauses mostly far below the
    0.8 threshold.
  - Insurance: lease insurance clauses scored just below the 0.9 threshold; with one passage allowed per
    contract, a list item ("Insurance certificate") was picked over the insurance clause in one contract.
  - Cap On Liability: Indian leases use broad exemptions ("shall not be liable to the Lessee for any loss"), liquidated-damages
    caps and guarantor-liability caps, which score low; US-style damage exclusions are found.
- **Effect of the adjudication revision** (23 contracts; runs 2026-12-26T011552 vs 2026-12-26T025108): only Cap
  On Liability changes, 55% → 67%; pooled recall 74% → 75%.
- [Discussion: drafting-style shift vs label differences; what India-specific types add.]

## VII. Limitations
- 27 contracts; several per-type intervals are wide (types with 2–7 contracts).
- The reference keeps every answer both annotators shared without further review; an error made by both is not
  corrected, so annotator scores against it are upper bounds and the transfer figures carry that uncertainty.
- 339 ambiguous-only clauses not adjudicated.
- Public, mostly SEC-filed agreements; may not represent everyday Indian contracts.

## VIII. Conclusion [to write]

## References (all details checked 27–28 Dec 2026)
[1] D. Hendrycks, C. Burns, A. Chen and S. Ball, "CUAD: An Expert-Annotated NLP Dataset for Legal Contract
    Review," NeurIPS Datasets and Benchmarks, 2021. arXiv:2103.06268.
[2] D. Tuggener, P. von Däniken, T. Peetz and M. Cieliebak, "LEDGAR: A Large-Scale Multi-label Corpus for Text
    Classification of Legal Provisions in Contracts," in Proc. 12th Language Resources and Evaluation Conference
    (LREC), Marseille, France, 2020, pp. 1235–1241.
[3] I. Chalkidis et al., "LexGLUE: A Benchmark Dataset for Legal Language Understanding in English," ACL 2022.
[4] S. H. Wang, M. Zubkov, K. Fan, S. Harrell, Y. Sun, W. Chen, A. Plesner and R. Wattenhofer, "ACORD: An
    Expert-Annotated Retrieval Dataset for Legal Contract Drafting," in Proc. 63rd Annual Meeting of the ACL
    (Volume 1: Long Papers), Vienna, Austria, 2025, pp. 24739–24762, doi:10.18653/v1/2025.acl-long.1206.
[5] S. Paul, A. Mandal, P. Goyal and S. Ghosh, "Pre-trained Language Models for the Legal Domain: A Case Study
    on Indian Law," ICAIL 2023. arXiv:2209.06049.
[6] Schematise, "Indian Contracts in Adjudicated Texts (ICAT) version 1," Hugging Face dataset
    schematise/ICAT-version1, CC BY-SA 4.0.
[7] A. Singh, A. Joshi, J. Jiang, H.-Y. Paik and M. F. Cheong, "LAUKIN: A Multi-jurisdictional Common Law Contract
    Dataset," arXiv:2606.13184, June 2026.
[8] Moinaknaskar (Hugging Face user), "Indian contract clause classifier (InLegalBERT)," Hugging Face model
    Moinaknaskar/indian-contract-clause-classifier, MIT licence, undated; accessed 27 Dec 2026.
[9] V. Carneiro-Diaz, A. Grille-Zallas and D. Lage-Etchart, "Automated legal analysis of rental contract clauses
    using large language models," SoftwareX, vol. 31, 102337, 2025, doi:10.1016/j.softx.2025.102337.
[10] S. Liu, Z. Li, R. Ma, H. Zhao and M. Du, "ContractEval: Benchmarking LLMs for Clause-Level Legal Risk
    Identification in Commercial Contracts," arXiv:2508.03080, 2025.
[11] M. Roy Choudhury, A. Chandramouli, M. Anand and V. Gupta, "Better Call CLAUSE: A Discrepancy Benchmark for
    Auditing LLMs Legal Reasoning Capabilities," arXiv:2511.00340, 2025.
[12] J. Cohen, "A coefficient of agreement for nominal scales," Educational and Psychological Measurement,
    vol. 20, no. 1, pp. 37–46, 1960.
[13] A. Singh, D. Aggarwal, P. Bhagat, A. Khan, S. Malik and A. P. Azad, "COMPACT: Building Compliance Paralegals
    via Clause Graph Reasoning over Contracts," in Proc. 19th Conf. European Chapter of the ACL (EACL), Volume 1:
    Long Papers, Rabat, Morocco, 2026, pp. 8081–8112.
