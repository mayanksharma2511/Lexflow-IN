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

## Type mapping

`type_mapping.csv` relates InContract's 20 types to CUAD's 41 categories: `shared`, `india_only` or `cuad_only`,
with a reason. The overlaps that were undecided were settled by the team's decisions of 22 Dec 2026 (annotation
guide section 5, questions 1-4), and the reasons cite those questions. Whether
a shared type actually occurs in Indian contracts is not known until contracts are labelled.

## Label Studio

Paste `label_studio_config.xml` into the project's labelling interface (Code view). Import tasks as JSON, with the
anonymised text only:

    [{"data": {"contract_id": "<ID from sources.csv>", "text": "<full text>"}}]

Each annotator exports their own work as **JSON** (not JSON-MIN), with one annotation per contract.
