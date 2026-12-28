# Recorded runs

Each folder is `<experiment>/<start time>/`, made by `research/scripts/record_run.py`. Runs are not edited afterwards.

- `corpus-stats`: the cleared contracts of `sources.csv` with their words (anonymised text split on white space),
  clauses (distinct clause IDs in the adjudicated files), kinds and sources; counts and IDs only. Latest run:
  `2026-12-29T021423`, on all 27 cleared contracts.
- `cuad-classifier`: the clause classifier trained on CUAD. Scores are on CUAD's US contracts, not Indian contracts.
  Energy and emissions are CodeCarbon **estimates** from CPU load and a RAM power model, not measured power: direct
  measurement on this Mac needs administrator access. The model file stays on the computer that ran it;
  `metrics.json` has its SHA-256.
- `transfer-check-cuad`: a check that the transfer script works, on CUAD's test contracts. It is not a transfer result.
- `annotation-kappa`: inter-annotator agreement (Cohen's kappa) between Annotator 1 and Annotator 2, by clause x
  clause type (main unit) and contract x clause type, with 95% bootstrap intervals for the pooled kappa (2,000
  contract resamples, seed 2027). Latest run: `2026-12-26T022007`, on all 27 cleared contracts. `2026-12-24T140006`
  is the same analysis on the 23 contracts of 24 Dec 2026; `2026-12-24T113749` has those kappas without intervals.
- `annotation-disagreements`: the clauses where the two annotators differ on a type, then those only marked
  ambiguous, for adjudication (IDs, offsets and labels only). Latest run: `2026-12-26T022015`, on all 27 contracts.
  `2026-12-24T140006` is the list for the 23 contracts that the 25 Dec adjudication decided; `2026-12-24T113758` has
  the same rows in contract order.
- `annotation-adjudicated`: Annotator 1 and Annotator 2 scored against the adjudicated labels (clause x clause type:
  precision, recall, F1, Cohen's kappa). Latest run: `2026-12-26T025057`, on all 27 contracts (the 26 Dec build).
  `2026-12-25T030651` is on the 23 contracts of the 25 Dec build. Because the adjudicated labels keep every answer the
  annotators shared, these scores are upper bounds (see `research/corpus/README.md`, Adjudication).
- `transfer-incontract`: recall of the CUAD-trained classifier on InContract, adjudicated labels, with 95% bootstrap
  intervals over contracts and the difference from CUAD's test contracts. Latest run: `2026-12-26T031318`, on all 27
  contracts (26 Dec build), which adds precision and F1 at contract x type for InContract and CUAD, with intervals;
  its recall figures are identical to `2026-12-26T025058`. On the 23 contracts of 24 Dec: `2026-12-26T011552` with the 25 Dec decisions and
  `2026-12-26T025108` with the 26 Dec revised decisions, to show the effect of the revision (only Cap On Liability
  changes). Energy and emissions are CodeCarbon estimates, as for `cuad-classifier`.
- `transfer-failures`: for Exclusivity, Cap On Liability and Insurance, per contract with the type: the labelled
  clauses, whether the classifier found the type, and its best scores against the threshold (IDs, offsets and scores
  only). Latest run: `2026-12-26T025114`, on all 27 contracts (26 Dec build). `2026-12-26T013353` is on the 23
  contracts of the 25 Dec build.
