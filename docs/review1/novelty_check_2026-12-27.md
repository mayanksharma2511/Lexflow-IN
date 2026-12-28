# Novelty, dataset and patent check (27 Dec 2026)

Searches on 27 Dec 2026 (web, Hugging Face, Kaggle listings, patent pages) for work the panel may raise.
Only items read on 27 Dec are listed; each needs a final look before the paper is submitted.

## New and directly relevant

**Indian contract clause classifier (Hugging Face, Moinaknaskar/indian-contract-clause-classifier; code on GitHub,
MoinakNaskar/indian-contract-clause-classifier). No date shown on the model page; no paper.**
- Asks how a clause classifier trained mostly on US contracts (LEDGAR, 31 labels mapped to 14 types) transfers to
  Indian contracts, and how much a small amount of Indian data helps.
- Indian data: 515 training and 195 test clauses from public government templates (concession, EPC, PPA). Labels
  assigned automatically from clause headings, with about 5% label noise estimated on manual checks of 50 clauses.
- Clause-level classification (one type per given clause); macro-F1 on Indian test clauses 0.64-0.68 trained on US
  data only, 0.78-0.81 with Indian clauses added.

**How LexFlow differs:** CUAD (not LEDGAR) and CUAD's clause types; span-level labels found in whole contracts,
not classification of pre-cut clauses; 27 contracts of several kinds (leases, loans, debentures, joint ventures,
services, employment, supply, licence, government GCCs) rather than government templates only; two independent
annotation exercises with Cohen's kappa (0.96) and adjudication by the team; 6 India-specific clause types.

**Consequence for our claims:** "first measurement of US-trained clause models on Indian contracts" can no longer be
said. Narrower wording that still holds: first span-level clause-type corpus of public Indian agreements with
inter-annotator agreement, and the first measurement found of a CUAD-trained clause extractor on such a corpus.
This work must be cited in the related work.

## Other items
- **ICAT (Indian Contracts in Adjudicated Texts), Hugging Face schematise/ICAT-version1, CC BY-SA 4.0:** contract
  clauses quoted in Indian court judgments (datasheet of 60), built with an automated pipeline. Judgment text, not
  agreements; no clause-type span labels on whole contracts.
- **aniketh703/legal-contract-analyzer (GitHub; project page aniketh.is-a.dev, 2025):** CUAD-trained clause
  typing plus 151 hand-written Indian clauses (3 types) and Indian Contract Act retrieval with InLegalBERT, FAISS and
  BM25. A software project; no transfer measurement on Indian contracts seen (checked again 28 Dec).
- **LAUKIN (arXiv 2606.13184, June 2026):** already in our list. Clause-equivalence pairs across India, UK and
  Australia, not clause-type extraction.

## Patents
- **US 12,307,211 B2 (granted 20 May 2025):** an extractive language model classifies contract clauses, then a
  generative language model suggests edits against pre-configured rules. Closest to LexFlow's hybrid design; LexFlow
  differs in checking every extracted finding against the contract text and in reporting transfer to Indian
  contracts. To add to the patent comparison slide.
