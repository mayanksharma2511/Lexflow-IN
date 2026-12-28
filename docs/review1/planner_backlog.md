# MS Planner backlog: epics, user stories, Sprint 1 plan

Status: planned on 20 Dec 2026; the E1 and E2 user-story texts were updated on 26 Dec 2026 to match what was done. Paste into MS Planner (one bucket per epic, one task per user story,
acceptance criteria in the task's checklist). Nothing here is a result.

Sprint 1: 20 Dec 2026 – 5 Jan 2027. All Review 1 work is finished by 5 Jan; 6–8 Jan is buffer only. Review 1 is on 9 Jan 2027. Sprint 1 epics: E1 and E2.

## E1 — InContract: annotated corpus of real Indian lending, corporate and government agreements from public sources (owner: Pranshu; independent annotation: Annotator 1 and Annotator 2; adjudicators: Mayank and Pranshu)

| ID | User story | Acceptance criteria | Priority | Sprint |
|---|---|---|---|---|
| US1.1 | As a researcher, I want a log of every collected contract with its source, so that the corpus is traceable and contains only real documents. | Every contract has a row in `research/corpus/sources.csv`; source is the URL of a public document from an allowed source (`collection_guide.md`), with its access date; signed vs standard-format recorded. | Must | 1 |
| US1.2 | As a researcher, I want every contract, public filings included, anonymised before use, so that no personal data is published. | People's names, signatures, addresses, phone numbers, emails, ID numbers, account numbers and individual pay or amounts replaced; company and lender names kept; originals only in `research/corpus/raw/` (git-ignored); `anonymised = yes` after a check by the other member; text committed only for EDGAR or where the site's terms allow redistribution, otherwise only URL, clause spans and labels. | Must | 1 |
| US1.3 | As a researcher, I want a written annotation guide with definitions for all 20 clause types, so that Annotator 1 and Annotator 2 label the same way. | 14 CUAD definitions quoted with source; 6 India-specific definitions reviewed by both members; open questions in section 5 decided and recorded; v1.1 and v1.2 clarifications recorded in the guide's Changes table; the independent annotation used v1.1 (kept as `research/annotation/annotation_guide_v1.1.md`). | Must | 1 |
| US1.4 | As a researcher, I want a Label Studio project configured for the 20 types, so that clause spans can be reviewed in it later if needed. | Label Studio runs locally; config has the 20 labels; one test export works and is stripped of text by `strip_ls_export.py`. Kept for possible later review; the adjudication of 25–26 Dec 2026 was recorded in decision files, not in Label Studio. | Must | 1 |
| US1.5 | **Independent annotation of all cleared contracts by Annotator 1 and Annotator 2.** As a researcher, I want Annotator 1 and Annotator 2 to annotate every cleared contract independently, so that inter-annotator agreement can be measured. | Every contract at `anonymised = yes` (27 on 26 Dec 2026) annotated by both in independent annotation runs, in isolation, under fixed instructions from guide v1.1 (SHA-256 of every input in `research/annotation/inputs.json`); every clause has exactly one decision; both datasets validated, frozen read-only with a manifest (`frozen_2026-12-24`, `frozen_2026-12-26`) and committed without contract text. | Must | 1 |
| US1.6 | **Cohen's kappa computed by script on the independent annotation datasets.** As a researcher, I want Cohen's kappa computed by a script on the two independent annotation datasets, so that annotation reliability is reported with evidence. | Script reads the two committed datasets; reports kappa per clause type and overall for clause x type (main unit) and contract x type, with 95% bootstrap intervals for the pooled kappa; run recorded with `record_run.py`; disagreements listed and adjudicated by Mayank and Pranshu, with the decision files committed without contract text and the adjudicated dataset built by `adjudicate.py`. | Must | 1 |
| US1.7 | As a researcher, I want the corpus to reach 150+ contracts across Indian lending, corporate and government agreements from public sources, so that the full experiments have enough data. | 150+ rows in `sources.csv`, all anonymised and labelled. | Must | 2 |

## E2 — US → India transfer study (owner: Mayank)

| ID | User story | Acceptance criteria | Priority | Sprint |
|---|---|---|---|---|
| US2.1 | As a researcher, I want the CUAD clause classifier trained in a recorded run, so that the baseline used in this project is reproducible. | Training run via `record_run.py`; model file and CUAD test metrics saved in `research/results/`. | Must | 1 |
| US2.2 | As a researcher, I want the energy and carbon of the training run measured, so that the sustainability requirement is met. | CodeCarbon installed; the training run and the transfer runs logged with their emissions files. | Must | 1 |
| US2.3 | As a researcher, I want a mapping between CUAD types and InContract types, so that only comparable types are evaluated. | Mapping file lists which types are shared, CUAD-only and India-only, with a reason for each. | Must | 1 |
| US2.4 | As a researcher, I want the CUAD-trained classifier evaluated on labelled Indian contracts, so that the drop in recall per clause type is measured. | Script uses the same matching rule, model and thresholds as the CUAD evaluation, nothing tuned; evaluated on the adjudicated labels; reports recall per shared type and pooled, and precision and F1 at contract x type, for InContract and CUAD; India-only types counted only; recorded run. | Must | 1 |
| US2.5 | As a researcher, I want bootstrap confidence intervals over contracts, so that small-sample results are not overstated. | 95% intervals reported for each recall, precision and F1 figure and for the difference from CUAD; number of contracts and labelled clauses stated; types with fewer than 5 labelled clauses flagged. | Must | 1 |
| US2.6 | As a researcher, I want the general LLM evaluated on the same Indian contracts, so that the transfer gap of a model not trained on CUAD can be compared. | Same contracts and matching rule; every model reply saved; quote-verification failures counted. | Should | 2 |

## E3 — Grounded hybrid extraction for Indian contracts (owner: Mayank)

| ID | User story | Acceptance criteria | Priority | Sprint |
|---|---|---|---|---|
| US3.1 | As a researcher, I want the classifier retrained on InContract training contracts, so that it covers the India-specific types. | Train/test split fixed before training; test contracts never used for training. | Must | 2 |
| US3.2 | As a researcher, I want InLegalBERT compared against the classifier, so that a pretrained Indian legal model is a baseline. | Same split and metrics; recorded runs. | Should | 2 |
| US3.3 | As a researcher, I want LLM and classifier findings fused with every quote verified, so that the hybrid's recall and unverified rate are measured. | Recall and unverified-finding rate on the held-out set; targets ≥85% and ≤5% reported as met or not met. | Must | 2 |
| US3.4 | As a researcher, I want India-specific risk rules with their legal basis, so that each flagged risk has a stated reason. | Each rule cites its statute or source; rules tested. | Should | 2 |

## E4 — LexFlow application and user study (owner: Pranshu)

| ID | User story | Acceptance criteria | Priority | Sprint |
|---|---|---|---|---|
| US4.1 | As a researcher, I want the web app to show InContract clause types and verified quotes, so that participants use the method under test. | India-specific types visible; unverified quotes marked. | Must | 3 |
| US4.2 | As a researcher, I want a user-study protocol with consent, so that the study is ethical and repeatable. | Protocol, consent form, tasks and questionnaire written before recruiting. | Must | 2 |
| US4.3 | As a researcher, I want 20+ non-lawyers to answer clause questions with and without LexFlow, so that time and accuracy are compared. | Counterbalanced design; raw responses saved; analysis script recorded. | Must | 3 |

## E5 — Publication (owners: both)

| ID | User story | Acceptance criteria | Priority | Sprint |
|---|---|---|---|---|
| US5.1 | As a researcher, I want an IEEE-format draft with problem, related work, method and preliminary results, so that the Review 1 article requirement is met. | Draft in IEEE template; every number traceable to `research/results/`; missing results marked pending. | Must | 1 |
| US5.2 | As a researcher, I want the full paper submitted to a Scopus/SCI-indexed venue, so that RRL 7 is reached. | Submission confirmation saved. | Must | 3 |

## Sprint 1 tasks (dates are planned, not done)

| Task | User story | Owner | Planned dates |
|---|---|---|---|
| Set up MS Planner board and OneNote stand-up notebook | — | Both | 20–21 Dec |
| Train CUAD classifier with record_run + CodeCarbon | US2.1, US2.2 | Mayank | 20–21 Dec |
| Collect 40–60 public contracts (lender agreement formats, SEC EDGAR exhibits, government and PSU model agreements) | US1.1 | Pranshu | 20–25 Dec |
| Anonymise every collected contract | US1.2 | Pranshu (Mayank helps) | 20–25 Dec |
| Decide the 7 open questions; finalise guide v1.0 | US1.3 | Both | 20–22 Dec |
| Install and configure Label Studio | US1.4 | Pranshu | 22 Dec |
| Write CUAD ↔ InContract type mapping | US2.3 | Mayank | 22–23 Dec |
| Write transfer evaluation + bootstrap script (tested on CUAD first) | US2.4, US2.5 | Mayank | 22–24 Dec |
| Write kappa script (tested before real labels exist) | US1.6 | Mayank | 23–24 Dec |
| Independent annotation of the cleared contracts | US1.5 | Annotator 1, Annotator 2 | 24 Dec (23 contracts; done); 4 more done 26 Dec |
| Freeze and commit the two independent annotation datasets; run kappa; list disagreements | US1.5, US1.6 | Mayank | 24 Dec |
| Adjudicate disagreements | US1.6 | Mayank and Pranshu (adjudicators) | not scheduled at first; done 25 Dec (23 contracts), revised and 4 more contracts 26 Dec |
| Run transfer study on the annotations | US2.4 | Mayank | 30–31 Dec (done 26 Dec on the adjudicated labels: `research/results/transfer-incontract/2026-12-26T011552`; latest, on 27 contracts with precision and F1: `2026-12-26T031318`) |
| Architecture, functional, test-case documents | — | Mayank (arch), Pranshu (functional) | 29 Dec – 2 Jan (done 27–29 Dec: Architecture draft 0.3, Functional document and test cases updated; final check in the 3–4 Jan docs pass) |
| IEEE draft with real results | US5.1 | Both | 31 Dec – 3 Jan |
| Final check of all Review I documents against the latest runs | — | Both | 3–4 Jan |
| Retrospective, RRL declaration, deck, script | — | Both | 2–4 Jan |
| Rehearsal; validation form signed by guide | — | Both | 4–5 Jan |
