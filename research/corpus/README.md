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
- Label Studio exports contain the contract text. Keep them in `raw/` and commit the label files made by
  `research/scripts/strip_ls_export.py`, which have positions and labels but no text. Commit the passage boundaries from `passage_boundaries.py` with them.

Labelling rules: `annotation_guide.md`.

## Near-duplicates

Some contracts share much of their text (checked 22 Dec 2026). Such a pair is never both in the double-annotated kappa
subset, and both contracts always go on the same side of any train/test split.

| contract_id | near_duplicate_of | Why |
|---|---|---|
| IN-LOAN-006 | IN-LOAN-005 | Two versions of IDFC First Bank's term loan agreement format |
| IN-JV-003 | IN-JV-002 | Two Minda IMPCO joint venture agreements of the same date between the same groups |

## Double-annotated subset

Team decision, 22 Dec 2026. These 11 contracts are the kappa subset:

IN-LEASE-013, IN-LEASE-011, IN-LEASE-016, IN-LEASE-009, IN-LEASE-001, IN-SUP-002, IN-LIC-001, IN-SERV-004,
IN-EMP-001, IN-DEB-001, IN-LOAN-007

- Chosen before any labelling.
- No near-duplicate pairs (see the table above).
- Both annotators label all 11 independently, each in their own Label Studio project (see Label Studio below).
- As for every import, a contract is imported only once it is `anonymised = yes` in `sources.csv`.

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

## Sprint 1 labelling plan

Team decision, 22 Dec 2026:

| Dates | Work |
|---|---|
| 24-27 Dec 2026 | Both annotators label the 11 contracts of the double-annotated subset, independently. |
| 26-30 Dec 2026 | Each annotator labels 6 more contracts each (committed), plus 2 stretch each if time allows, alone (single-annotated), shortest first. The two lists do not overlap. |
| Sprint 2 | The remaining contracts are labelled. |

Reason: the 11-contract subset is about 57k words per annotator, so the committed load is about 100k words each over
24-30 Dec.

Split (team decision, 22 Dec 2026):

| Annotator | Committed | Stretch |
|---|---|---|
| Mayank | IN-GOV-001, IN-SERV-001, IN-LEASE-012, IN-SERV-005, IN-LEASE-015, IN-SUP-001 | IN-DEB-002, IN-JV-001 |
| Pranshu | IN-GOV-002, IN-LEASE-014, IN-GOV-003, IN-SHA-001, IN-LEASE-002, IN-SERV-002 | IN-JV-002, IN-DEB-003 |

All other contracts, including IN-JV-003, are labelled in Sprint 2.

- A contract is imported only once it is `anonymised = yes` in `sources.csv`, so each contract must be checked before
  its labelling date.
- Single-annotated contracts are imported only into the project of the annotator who labels them.

## Type mapping

`type_mapping.csv` relates InContract's 20 types to CUAD's 41 categories: `shared`, `india_only` or `cuad_only`,
with a reason. The overlaps that were undecided were settled by the team's decisions of 22 Dec 2026 (annotation
guide section 5, questions 1-4), and the reasons cite those questions. Whether
a shared type actually occurs in Indian contracts is not known until contracts are labelled.

## Label Studio

Setup (decided 22 Dec 2026): one local Label Studio on Mayank's laptop (http://localhost:8080, reachable from that
laptop only), used by Mayank and Pranshu in turns, each with their own account. For independent double annotation
there are two projects with the same `label_studio_config.xml`:

| Project | Used only by |
|---|---|
| InContract v0.1 - Mayank | Mayank |
| InContract v0.1 - Pranshu | Pranshu |

Each annotator opens only their own project, does not look at the other project, and exports from their own project
separately. Label Studio itself does not stop either account from opening the other project, so this is a rule the
team keeps. The two exports are stripped separately (`strip_ls_export.py --out` with a different folder for each) and
compared with `kappa.py`. Import the same anonymised contracts into both projects for the double-annotated subset.

Import only contracts with `anonymised = yes` in `sources.csv`. If a project's config is changed, change this file
first and paste the same version into both projects. Import tasks as JSON, with the anonymised text only:

    [{"data": {"contract_id": "<ID from sources.csv>", "text": "<full text>"}}]

Each annotator exports their own work as **JSON** (not JSON-MIN), with one annotation per contract.
