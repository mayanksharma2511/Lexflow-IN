# InContract corpus

Only real, public contracts, one row per contract in `sources.csv`. The file starts empty: a row is added
when a contract is actually collected.

| Column | What to enter |
|---|---|
| `contract_id` | Unique ID, also used as the text file's name |
| `contract_type` | Kind of contract, e.g. loan, employment |
| `source` | The URL of the public document |
| `doc_kind` | `signed` or `standard_format` |
| `date_collected` | The access date: the day it was downloaded, YYYY-MM-DD |
| `anonymised` | `yes` or `no` |
| `collected_by` | Name of the team member |

Rules:

- Allowed sources, the anonymisation checklist and what may be committed: `collection_guide.md`.
- Originals stay in `raw/`, which git ignores. Anonymised text is committed only for SEC EDGAR documents or where
  the site's terms allow redistribution. For the rest, commit only the URL, clause spans and labels.
- The independent annotation datasets are committed without text: `annotations/annotator_1/` and `annotator_2/`
  hold clause IDs, offsets, labels, confidence and the ambiguity flag (see Independent annotation below). The full
  records, with the quoted text, stay in `raw/`.
- Label Studio exports (adjudication) contain the contract text. Keep them in `raw/` and commit only the label files
  made by `research/scripts/strip_ls_export.py`, which have positions and labels but no text.

Labelling rules: `annotation_guide.md`.

## Near-duplicates

Some contracts share much of their text (checked 22 Dec 2026). Both contracts of such a pair always go on the same
side of any train/test split.

| contract_id | near_duplicate_of | Why |
|---|---|---|
| IN-LOAN-006 | IN-LOAN-005 | Two versions of IDFC First Bank's term loan agreement format |
| IN-JV-003 | IN-JV-002 | Two Minda IMPCO joint venture agreements of the same date between the same groups |

## Independent annotation

Team decision, 24 Dec 2026 (project guide's instruction). It replaces the double-annotated subset and the per-person
labelling plan of 22 Dec 2026.

- Every contract at `anonymised = yes` in `sources.csv` (23 on 24 Dec 2026) is annotated by both Annotator 1 and
  Annotator 2, in two independent annotation runs under the same fixed instructions, built from
  `annotation_guide.md` v1.1 (`research/annotation/`, with the SHA-256 of every fixed input in `inputs.json`).
- Each annotator annotates one contract at a time, in isolation, and never sees the other annotator's labels. Every
  clause gets a decision: one or more labelled spans, or no label. Ambiguous clauses are flagged with a reason.
- Clauses are the passages of `passage_boundaries.py`, numbered `<contract_id>-P001`, ...; both annotators get the
  same clause list.
- The two independent annotation datasets are frozen once complete (`raw/annotations/frozen_<date>/`, read-only,
  with a manifest) and committed without text in `annotations/annotator_1/` and `annotations/annotator_2/`.
- Inter-annotator agreement (Cohen's kappa) is computed by `research/scripts/kappa.py annotations` on clause x clause
  type (main unit) and contract x clause type (secondary), as a recorded run under `research/results/`.
- Disagreements and ambiguous clauses are listed by `research/annotation/disagreements.py` for adjudication by
  Mayank and Pranshu, a separate step. The original datasets are never changed.
- Contracts cleared later are annotated the same way.

## Anonymisation check log

| contract | checked by | date | Mayank's pass |
|---|---|---|---|
| IN-LEASE-013 | Pranshu (tool-assisted) | 22 Dec 2026 | Mayank, 23 Dec 2026 |
| IN-LEASE-011 | Pranshu (tool-assisted) | 22 Dec 2026 | Mayank, 23 Dec 2026 |
| IN-LEASE-016 | Pranshu (tool-assisted) | 22 Dec 2026 | Mayank, 23 Dec 2026 |
| IN-LEASE-009 | Pranshu (tool-assisted) | 22 Dec 2026 | Mayank, 23 Dec 2026 |
| IN-LEASE-001 | Pranshu (tool-assisted) | 22 Dec 2026 | Mayank, 23 Dec 2026 |
| IN-SUP-002 | Pranshu (tool-assisted) | 22 Dec 2026 | Mayank, 23 Dec 2026 |
| IN-LIC-001 | Pranshu (tool-assisted) | 22 Dec 2026 | Mayank, 23 Dec 2026 |
| IN-SERV-004 | Pranshu (tool-assisted) | 22 Dec 2026 | Mayank, 23 Dec 2026 |
| IN-EMP-001 | Pranshu (tool-assisted) | 22 Dec 2026 | Mayank, 23 Dec 2026 |
| IN-DEB-001 | Pranshu (tool-assisted) | 22 Dec 2026 | Mayank, 23 Dec 2026 |
| IN-LOAN-007 | Pranshu (tool-assisted) | 22 Dec 2026 | Mayank, 23 Dec 2026 |
| IN-GOV-001 | Pranshu (tool-assisted) | 23 Dec 2026 | Mayank, 23 Dec 2026 |
| IN-SERV-001 | Pranshu (tool-assisted) | 23 Dec 2026 | Mayank, 23 Dec 2026 |
| IN-LEASE-012 | Pranshu (tool-assisted) | 23 Dec 2026 | Mayank, 23 Dec 2026 |
| IN-SERV-005 | Pranshu (tool-assisted) | 23 Dec 2026 | Mayank, 23 Dec 2026 |
| IN-LEASE-015 | Pranshu (tool-assisted) | 23 Dec 2026 | Mayank, 23 Dec 2026. Re-run 23 Dec 2026 (ad8ae55) after Mayank's pass: only more text hidden ('Rupees one crore' x2 -> [AMOUNT]) and 'at' restored; Mayank re-checked L33, L54, L615 on 23 Dec. |
| IN-SUP-001 | Pranshu (tool-assisted) | 23 Dec 2026 | Mayank, 23 Dec 2026 |
| IN-GOV-002 | Pranshu (tool-assisted) | 23 Dec 2026 | Mayank, 23 Dec 2026 |
| IN-LEASE-014 | Pranshu (tool-assisted) | 23 Dec 2026 | Mayank, 23 Dec 2026 |
| IN-GOV-003 | Pranshu (tool-assisted) | 23 Dec 2026 | Mayank, 23 Dec 2026 |
| IN-SHA-001 | Pranshu (tool-assisted) | 23 Dec 2026 | Mayank, 23 Dec 2026 |
| IN-LEASE-002 | Pranshu (tool-assisted) | 23 Dec 2026 | Mayank, 23 Dec 2026 |
| IN-SERV-002 | Pranshu (tool-assisted) | 23 Dec 2026 | Mayank, 23 Dec 2026 |

## Type mapping

`type_mapping.csv` relates InContract's 20 types to CUAD's 41 categories: `shared`, `india_only` or `cuad_only`,
with a reason. The overlaps that were undecided were settled by the team's decisions of 22 Dec 2026 (annotation
guide section 5, questions 1-4), and the reasons cite those questions. Whether
a shared type actually occurs in Indian contracts is not known until contracts are labelled.

## Label Studio

Used for adjudication by Mayank and Pranshu: one local Label Studio on Mayank's laptop (http://localhost:8080,
reachable from that laptop only, set up 22 Dec 2026), each with their own account, with `label_studio_config.xml` in
both projects:

| Project | Used by |
|---|---|
| InContract v0.1 - Mayank | Mayank (adjudication) |
| InContract v0.1 - Pranshu | Pranshu (adjudication) |

Import only contracts with `anonymised = yes` in `sources.csv`. If a project's config is changed, change this file
first and paste the same version into both projects. Import tasks as JSON, with the anonymised text only:

    [{"data": {"contract_id": "<ID from sources.csv>", "text": "<full text>"}}]

Exports are **JSON** (not JSON-MIN), kept in `raw/` and stripped with `strip_ls_export.py` before anything is
committed.
