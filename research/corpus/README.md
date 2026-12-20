# InContract corpus

Only real contracts, one row per contract in `sources.csv`. The file starts empty: a row is added
when a contract is actually collected.

| Column | What to enter |
|---|---|
| `contract_id` | Unique ID, also used as the text file's name |
| `contract_type` | Kind of contract, e.g. rental, employment |
| `source` | The source URL, or `shared with consent` |
| `signed_or_standard` | `real-signed` or `standard-format` |
| `date_collected` | The day it was actually collected, YYYY-MM-DD |
| `anonymised` | `yes` or `no` |
| `collected_by` | Name of the team member |

Rules:

- Raw contracts stay in `raw/`, which git ignores. Only anonymised text enters the repo.
- Before a contract leaves `raw/`, remove names, addresses, phone numbers, Aadhaar/PAN, account
  numbers and amounts.
- Contracts from people need their consent. Do not put their name in `source`.
- Do not use leaked personal documents found online.

Labelling rules: `annotation_guide.md`.

## Type mapping

`type_mapping.csv` relates InContract's 20 types to CUAD's 41 categories: `shared`, `undecided`, `india_only` or
`cuad_only`, with a reason. `undecided` rows wait for the team's answers to section 5 of the annotation guide. Whether
a shared type actually occurs in Indian contracts is not known until contracts are labelled.

## Label Studio

Paste `label_studio_config.xml` into the project's labelling interface (Code view). Import tasks as JSON, with the
anonymised text only:

    [{"data": {"contract_id": "<ID from sources.csv>", "text": "<full text>"}}]

Each annotator exports their own work as **JSON** (not JSON-MIN), with one annotation per contract.
