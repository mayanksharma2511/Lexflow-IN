# LexFlow — SRM Major Project (research-oriented)

Team: Mayank Sharma and Pranshu Kaushik, batch B830, SRM KTR.
Guide: Dr. V. S. Saranya. Course 21CSP401L. Assessed on **RRL** (Research Readiness Level), research-oriented guidelines.

## Non-negotiable rules for any work in this repo
1. **No fabricated data.** Every contract in the corpus is a real document with its source recorded in `research/corpus/sources.csv`. Never generate, synthesise or "fill in" contracts or labels.
   **Exception (24 Dec 2026):** for the independent annotation exercises, labels are produced by two independent runs of a named language model (Annotator 1 and Annotator 2), under a fixed prompt derived from annotation_guide.md v1.1 (v1.0 for the pilot). These are the corpus annotations; disagreements are adjudicated by Mayank and Pranshu in a separate step, and the original datasets are preserved unchanged.
2. **No made-up or hardcoded numbers.** Every metric in docs, slides or the paper is produced by a script in this repo and saved under `research/results/` with the command, date, git commit and environment that produced it. If an experiment has not run, write "pending", never an estimate.
3. **No assumptions stated as facts.** Mark anything unverified as unverified. Cite real sources only.
4. **No backdated records.** Sprint 1 runs 20 Dec 2026 – 5 Jan 2027 (re-baselined after Review 1 moved to 9 Jan 2027); all Review 1 work must be finished by 5 Jan, 6–8 Jan is buffer only. Daily stand-ups are recorded on the day they happen.
5. **Public sources and privacy.** InContract uses only public documents published by a party to the contract or by a regulator or registry: Indian lenders' agreement formats, Indian companies' SEC EDGAR exhibits governed by Indian law, and government/PSU model agreements and conditions of contract. Log each URL and access date in `sources.csv`. Never use documents uploaded without the parties' permission (Scribd, file-sharing sites, forums) or anything behind a login or paywall. Anonymise every document, public filings included: people's names, signatures, addresses, phone numbers, emails, ID numbers, account numbers, and individual pay or amounts. Keep company and lender names.
   **Redistribution.** EDGAR text may be committed after anonymisation. For any other source, commit only the URL, clause spans and labels, and keep the text in the git-ignored `research/corpus/raw/`, unless that site's terms allow redistribution.
6. Do not commit secrets (`.env`), raw un-anonymised contracts, or CUAD data.
7. **No AI tool is named in project files** (team rule, 22 Dec 2026).
   **Exception (24 Dec 2026):** the annotation code, inputs.json and run logs name the model, because it is the annotation method. Reports, tables, charts, slides and dataset documentation use only 'Annotator 1' and 'Annotator 2'; the annotators are disclosed verbally at reviews (project guide's instruction). No document describes the annotators as human.
8. **Note (24 Dec 2026):** anonymised public contract text will be sent to the model provider's API for annotation; approved by the team.

## How the project is presented (guide's instruction)
- LexFlow existed before as Mayank's resume project; the guide approved reusing it. Each review shows only the progress that review requires. Do not claim the system is "ready". GitHub is not linked in review materials.
- The CUAD results already in `README.md` / `backend/evaluation/results/` are from the earlier prototype. They are not presented as major-project results. Sprint 1 re-runs anything it reports.

## Research summary (from Review 0, 31 Oct 2026; InContract scope updated 20 Dec 2026)
- Title: "LexFlow: Grounded Hybrid Clause Extraction and Risk Flagging for Indian Legal Contracts".
- Novelty (state narrowly): (1) InContract — a span-level clause-type corpus of **real** Indian lending, corporate and government agreements from public sources, with two independent annotation datasets (Annotator 1 and Annotator 2) and their inter-annotator agreement (Cohen's kappa); (2) first measurement found of how US-trained (CUAD) clause extractors transfer to Indian contracts; (3) hybrid LLM + classifier extraction with every quote verified, evaluated on held-out Indian contracts and a user study. The techniques are not new.
- Objectives / epics: E1 InContract corpus (Indian lending, corporate and government agreements from public sources; 150+ contracts, 20 clause types incl. 6 India-specific, independent annotation by Annotator 1 and Annotator 2 with disagreements adjudicated by Mayank and Pranshu, Cohen's kappa ≥ 0.7); E2 US→India transfer study; E3 grounded hybrid pipeline (≥85% recall, ≤5% unverified findings); E4 web app + user study (20+ people); E5 publication (target: Artificial Intelligence and Law, Springer, Q1).
- India-specific clause types: lock-in period; security deposit and refund; notice period; stamp duty and registration; arbitration seat and jurisdiction; Indian governing law.
- Base paper: Carneiro-Diaz, Grille-Zallas, Lage-Etchart, "Automated legal analysis of rental contract clauses using large language models," SoftwareX vol. 31, 102337, 2025 (Scopus). doi:10.1016/j.softx.2025.102337.
- SDG 16.3 (primary), 11.1, 8.8, 10.2.

## Review 1 (9 Jan 2027) — target RRL 3–4, 20 min incl. live demo, individual marking
Deliverables: epics + researcher user stories in MS Planner; Sprint 1 plan; daily scrum reports (OneNote); architecture doc (HLD + LLD with legends); functional doc (module inputs/processing/outputs); demo of 1–2 implemented epics with preliminary results; functional test cases + result analysis; sprint retrospective; RRL declaration with evidence; initial research article (IEEE format); carbon tool installed with one logged run (planned: CodeCarbon); Project Handbook; signed Project Validation Form.

Sprint 1 scope:
- **E1 InContract v0.1** (owner: Pranshu): collect 40–60 real Indian lending, corporate and government agreements from public sources (20–25 Dec), annotation guide, independent annotation of every cleared contract by Annotator 1 and Annotator 2, compute Cohen's kappa, list disagreements for adjudication by Mayank and Pranshu (recorded in decisions.csv, 25 Dec 2026; Label Studio kept for possible later review).
- **E2 Transfer study** (owner: Mayank): train the CUAD classifier, evaluate on the labelled Indian contracts, recall per clause type with bootstrap intervals; CUAD types with no Indian equivalent and India-specific types with no CUAD equivalent are reported separately, not forced.

## Repo facts (re-verified 29 Dec 2026)
- GitHub: https://github.com/mayanksharma2511/Lexflow-IN. `main` (local and origin) is still at 6a5f644 "README: CUAD evaluation results"; Sprint 1 work is on branch `sprint-1-setup`.
- Present locally, git-ignored: Python venv (`backend/venv`, Python 3.13.14), CUAD data (`backend/evaluation/data/`), trained model (`backend/ml/clause_classifier.joblib`). No `.env`.
- Checked on 29 Dec 2026 in `backend/venv` (Python 3.13.14), from `backend/`: `pytest -q` → 44 passed (fresh SQLite database); `ruff check .` → clean; `mypy` → no issues (87 files). Research tests: see `docs/review1/test_runs/`.
- Backend: FastAPI, SQLAlchemy, PostgreSQL (SQLite for tests), Groq LLM (`openai/gpt-oss-20b`), scikit-learn TF-IDF + logistic regression classifier (14 CUAD types), RapidFuzz quote grounding (exact or ≥90/100), PyMuPDF + Tesseract OCR. Frontend: React + TypeScript + Vite.
- Key code: `backend/app/services/ai/` (clause_classifier.py, grounding.py, hybrid_nlp.py, llm_service.py), `backend/evaluation/` (cuad_eval.py, clause_classifier.py).

## Commands
```bash
cd backend
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt
SECRET_KEY=dev DATABASE_URL=sqlite:///./test.db pytest -q
ruff check . && mypy
python -m evaluation.clause_classifier      # downloads CUAD, trains, saves backend/ml/clause_classifier.joblib
```

## Where new major-project work goes
- `research/corpus/` — `sources.csv`, guides, clause spans and labels, and anonymised contract text where redistribution is allowed (rule 5).
- `research/scripts/` — kappa, transfer study, bootstrap, carbon logging.
- `research/results/` — every output with its run metadata.
- `docs/review1/` — architecture, functional, test cases, retrospective, RRL declaration, paper draft.
