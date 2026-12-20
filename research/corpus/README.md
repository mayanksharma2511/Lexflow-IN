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
