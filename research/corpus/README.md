# InContract corpus

Only real, public contracts, one row per contract in `sources.csv`; a row is added only when a contract is actually
collected. On 29 Dec 2026 it has 40 rows, 27 of them with `anonymised = yes` (counts by kind and source:
`research/results/corpus-stats/2026-12-29T021423`).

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
- Label Studio exports contain the contract text (Label Studio is kept for possible later review; see Label Studio
  below). Keep them in `raw/` and commit only the label files made by `research/scripts/strip_ls_export.py`, which
  have positions and labels but no text.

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

- Every contract at `anonymised = yes` in `sources.csv` (23 on 24 Dec 2026, 27 on 26 Dec 2026) is annotated by both Annotator 1 and
  Annotator 2, in two independent annotation runs under the same fixed instructions, built from
  `annotation_guide.md` v1.1 (`research/annotation/`, with the SHA-256 of every fixed input in `inputs.json`).
- Each annotator annotates one contract at a time, in isolation, and never sees the other annotator's labels. Every
  clause gets a decision: one or more labelled spans, or no label. Ambiguous clauses are flagged with a reason.
- Clauses are the passages of `passage_boundaries.py`, numbered `<contract_id>-P001`, ...; both annotators get the
  same clause list.
- The two independent annotation datasets are frozen once complete (`raw/annotations/frozen_<date>/`, read-only,
  with a manifest; `frozen_2026-12-24` has 23 contracts, `frozen_2026-12-26` all 27, and its manifest checks that the
  23 earlier files are byte-identical) and committed without text in `annotations/annotator_1/` and `annotations/annotator_2/`.
- Inter-annotator agreement (Cohen's kappa) is computed by `research/scripts/kappa.py annotations` on clause x clause
  type (main unit) and contract x clause type (secondary), as a recorded run under `research/results/`.
- Disagreements and ambiguous clauses are listed by `research/annotation/disagreements.py` for adjudication by
  Mayank and Pranshu, a separate step. The original datasets are never changed.
- Contracts cleared later are annotated the same way.

### Adjudication (25 Dec 2026, revised 26 Dec 2026; 4 more contracts 26 Dec 2026)

**58 decisions in all**, one per clause x clause type disagreement on the 27 cleared contracts: 46 for the 23
contracts of 24 Dec 2026 (as revised on 26 Dec) and 12 for the 4 contracts cleared on 26 Dec 2026.


- The disagreements between Annotator 1 and Annotator 2 on the 23 contracts of 24 Dec 2026 were adjudicated by
  Mayank and Pranshu on 25 Dec 2026, using `annotation_guide.md` v1.1. A disagreement is a clause x clause type that
  only one annotator gave: 46 of them, in 45 clauses (recorded run
  `research/results/annotation-disagreements/2026-12-24T140006`). Each got one decision, yes or no: 21 yes and 25
  no. The 25 Dec file is kept, git-ignored, as `raw/annotations/adjudication/decisions_2026-12-25_before_revision.csv`
  (SHA-256 `3efa9be5de894f8a250d257e5c564cb764ccf0c9d0b94633ebcb6a1aff5a2b50`).
- The committed copy is `annotations/adjudication/decisions_2026-12-25.csv` (SHA-256
  `4fb06eaf05a2e21f190fb5616aacc8a446aa81b772fb1fdd91a19a497d31590b`), with the columns n, contract_id, clause_id,
  type, annotator_1, annotator_2, decision, decided_by and note. The `recommended` and `reason` columns of the raw file
  are left out, because a reason quoted contract text; the decisions are the same, and the adjudicated dataset built
  from the copy is identical.
- **Revision, 26 Dec 2026.** Mayank and Pranshu changed three Cap On Liability decisions from no to yes (rows 28, 29
  and 44: IN-LIC-001-P043, IN-LIC-001-P048, IN-SUP-001-P249), so that clauses excluding categories of damages are
  decided as in the agreed labels (guide v1.2 clarification under Cap On Liability). The revised decisions are 24 yes
  and 22 no, in `raw/annotations/adjudication/decisions.csv` (git-ignored; SHA-256
  `33c8eee0cd2832a82cbdc8aae45a57651ee380144bdc3891e946e6dca890abb8`), committed without the `recommended` and
  `reason` columns as `annotations/adjudication/decisions_2026-12-26.csv` (SHA-256
  `daf508015e4cef2fbbd40105e511f8be288de2f2fde3200d5aca717c4cfc1d1c`). `decisions_2026-12-25.csv` is kept unchanged.
  The revision was made after the transfer study and its failure analysis of 26 Dec 2026
  (`research/results/transfer-incontract/2026-12-26T011552`, `research/results/transfer-failures/2026-12-26T013353`),
  which used the 25 Dec decisions. On the same 23 contracts, the revision changes only Cap On Liability in the
  transfer study: 6 of 11 contracts found with the 25 Dec decisions (`transfer-incontract/2026-12-26T011552`), 8 of
  12 with the revised ones (`transfer-incontract/2026-12-26T025108`); both runs are kept.
- **4 more contracts, 26 Dec 2026.** The 4 contracts cleared on 26 Dec 2026 (IN-JV-002, IN-DEB-002, IN-JV-001,
  IN-DEB-003) have 12 clause x type disagreements, in 12 clauses (recorded run
  `research/results/annotation-disagreements/2026-12-26T022015`). Mayank and Pranshu decided them on 26 Dec 2026,
  using guide v1.2 (none of the 12 is a Cap On Liability decision, so the v1.2 clarification was not involved): 4 yes
  and 8 no, in `raw/annotations/adjudication/decisions_new_2026-12-26.csv` (git-ignored;
  SHA-256 `17523656eab0543c90e459b7886b9ef4555c87e8ba1ff3e5e2ae2a0336a75711`), committed without the `recommended`
  and `reason` columns as `annotations/adjudication/decisions_new_2026-12-26.csv` (SHA-256
  `c97ca00e7ff203c041d3d9e8c392a4cd7cb50fbb59198823c853598011d8b325`).
- **Builds.**
  - `annotations/adjudicated/` (27 contracts, current): built on 26 Dec 2026 from `raw/annotations/frozen_2026-12-26`
    with `decisions.csv` (revised, 33c8eee0...) and `decisions_new_2026-12-26.csv` (17523656...). The committed copies
    `decisions_2026-12-26.csv` and `decisions_new_2026-12-26.csv` give a byte-identical build.
  - `annotations/adjudicated_2026-12-25/` (23 contracts): the 25 Dec build, from `raw/annotations/frozen_2026-12-24`
    with `decisions_2026-12-25.csv`, moved here unchanged on 26 Dec; rebuilding it with
    `adjudicate.py build --frozen .../frozen_2026-12-24 --decisions .../decisions_2026-12-25.csv --out DIR` gives
    byte-identical files. The runs of 25 Dec and of 26 Dec before 02:50 IST (`annotation-adjudicated/2026-12-25T030651`,
    `transfer-incontract/2026-12-26T011552`, `transfer-failures/2026-12-26T013353`) used this build, then at
    `annotations/adjudicated/`.
- The 339 clauses that were only marked ambiguous, with no type difference between the annotators (277 in the 23
  earlier contracts, 62 in the 4 new ones), were **not adjudicated**. In the adjudicated dataset they keep the answer both annotators gave, and they remain flagged as
  ambiguous.
- `research/annotation/adjudicate.py build` writes the adjudicated dataset, `annotations/adjudicated/<contract_id>.json`,
  in the same text-free format as `annotator_<n>`. Where the two annotators agree on a clause x type, that answer is
  kept; for each disagreement, the decision is used (from one or more decision files, which together must decide each
  disagreement exactly once). It reads only the frozen datasets and the decisions (and the
  anonymised text for its hash, the clause offsets and the leak scan), changes neither, and stops if any disagreement
  has no decision. Each record covers a whole clause, because the decisions are per clause; `confidence` is null, and
  `ambiguous` is true where either annotator marked the clause ambiguous.
- `adjudicate.py score` scores each annotator against the adjudicated labels at clause x clause type: pooled and per
  type, precision, recall, F1 and Cohen's kappa (recorded runs under `research/results/annotation-adjudicated/`).
  Because the agreed answers are kept, an annotator can differ from the adjudicated labels only where the annotators
  differed; errors that both annotators made are not measured by these scores.
- The two independent annotation datasets and their frozen copies are unchanged.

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
| IN-DEB-002 | Pranshu (tool-assisted) | 26 Dec 2026 | Mayank, 26 Dec 2026 |
| IN-JV-001 | Pranshu (tool-assisted) | 26 Dec 2026 | Mayank, 26 Dec 2026 |
| IN-JV-002 | Pranshu (tool-assisted) | 26 Dec 2026 | Mayank, 26 Dec 2026 |
| IN-DEB-003 | Pranshu (tool-assisted) | 26 Dec 2026 | Mayank, 26 Dec 2026 |

## Type mapping

`type_mapping.csv` relates InContract's 20 types to CUAD's 41 categories: `shared`, `india_only` or `cuad_only`,
with a reason. The overlaps that were undecided were settled by the team's decisions of 22 Dec 2026 (annotation
guide section 5, questions 1-4), and the reasons cite those questions. All 14 shared types occur in the 27
labelled contracts, in 2 to 27 contracts each (`research/results/transfer-incontract/2026-12-26T031318`).

## Label Studio

Kept for possible later review; it was not used for the adjudication, whose decisions (25 Dec 2026, revised and
extended 26 Dec 2026) are in `decisions.csv` and `decisions_new_2026-12-26.csv` (see Adjudication). One local Label Studio
on Mayank's laptop (http://localhost:8080, reachable from that laptop only, set up 22 Dec 2026), with one account each
for Mayank and Pranshu and `label_studio_config.xml` in both projects:

| Project | Used by |
|---|---|
| InContract v0.1 - Mayank | Mayank |
| InContract v0.1 - Pranshu | Pranshu |

Import only contracts with `anonymised = yes` in `sources.csv`. If a project's config is changed, change this file
first and paste the same version into both projects. Import tasks as JSON, with the anonymised text only:

    [{"data": {"contract_id": "<ID from sources.csv>", "text": "<full text>"}}]

Exports are **JSON** (not JSON-MIN), kept in `raw/` and stripped with `strip_ls_export.py` before anything is
committed.
