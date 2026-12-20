# Recorded runs

Each folder is `<experiment>/<start time>/`, made by `research/scripts/record_run.py`. Runs are not edited afterwards.

- `cuad-classifier`: the clause classifier trained on CUAD. Scores are on CUAD's US contracts, not Indian contracts.
  Energy and emissions are CodeCarbon **estimates** from CPU load and a RAM power model, not measured power: direct
  measurement on this Mac needs administrator access. The model file stays on the computer that ran it;
  `metrics.json` has its SHA-256.
- `transfer-check-cuad`: a check that the transfer script works, on CUAD's test contracts. It is not a transfer result.

Pending: transfer to Indian contracts, and Cohen's kappa. Both need real labels.
