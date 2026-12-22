# InContract annotation guide (draft v0.3)

Started 20 Dec 2026. **Status: draft, not yet used for labelling.** The 7 questions in section 5 were decided by
Mayank Sharma and Pranshu Kaushik together on 22 Dec 2026. The 6 India-specific definitions are still DRAFT. Not yet
reviewed by the project guide, Dr. V. S. Saranya.
There are 20 clause types: 14 from CUAD and 6 specific to India.

## 1. CUAD types (14)

The definitions are CUAD's own wording. Only repeated spaces were removed. The names are spelled as in
LexFlow's code, which differs from this CUAD file only in capital letters.

| # | Clause type | CUAD's definition |
|---|---|---|
| 1 | Effective Date | The date when the contract is effective |
| 2 | Expiration Date | On what date will the contract's initial term expire? |
| 3 | Renewal Term | What is the renewal term after the initial term expires? This includes automatic extensions and unilateral extensions with prior notice. |
| 4 | Governing Law | Which state/country's law governs the interpretation of the contract? |
| 5 | Termination For Convenience | Can a party terminate this contract without cause (solely by giving a notice and allowing a waiting period to expire)? |
| 6 | Anti-Assignment | Is consent or notice required of a party if the contract is assigned to a third party? |
| 7 | Exclusivity | Is there an exclusive dealing commitment with the counterparty? This includes a commitment to procure all “requirements” from one party of certain technology, goods, or services or a prohibition on licensing or selling technology, goods or services to third parties, or a prohibition on collaborating or working with other parties), whether during the contract or after the contract ends (or both). |
| 8 | Non-Compete | Is there a restriction on the ability of a party to compete with the counterparty or operate in a certain geography or business or technology sector? |
| 9 | Cap On Liability | Does the contract include a cap on liability upon the breach of a party’s obligation? This includes time limitation for the counterparty to bring claims or maximum amount for recovery. |
| 10 | Insurance | Is there a requirement for insurance that must be maintained by one party for the benefit of the counterparty? |
| 11 | Audit Rights | Does a party have the right to audit the books, records, or physical locations of the counterparty to ensure compliance with the contract? |
| 12 | License Grant | Does the contract contain a license granted by one party to its counterparty? |
| 13 | Change Of Control | Does one party have the right to terminate or is consent or notice required of the counterparty if such party undergoes a change of control, such as a merger, stock sale, transfer of all or substantially all of its assets or business, or assignment by operation of law? |
| 14 | Minimum Commitment | Is there a minimum order size or minimum amount or units per-time period that one party must buy from the counterparty under the contract? |

Source: The Atticus Project, Contract Understanding Atticus Dataset (CUAD), `category_descriptions.csv`,
https://github.com/TheAtticusProject/cuad at commit `67faa0e6023b04fcaae6cc09497ab00e5d63a2a2`
(SHA-256 `7499950ee04d2ed2841c0f8ec2ef96b91be039bc2ea3c4edcc36334a465b1f36`).

Use these definitions when labelling, not the shorter descriptions in `backend/app/services/ai/prompts.py`.
Those are paraphrases and some are narrower: for example, CUAD's Cap On Liability also includes time limits
for bringing claims.

## 2. India-specific types (6): DRAFT definitions for team review

**These are not from CUAD, a statute or any published source.** They were drafted with tool assistance from the
type names in the project plan. Mayank and Pranshu must review each one before labelling starts.

| # | Clause type | Draft definition | Status |
|---|---|---|---|
| 15 | Lock-in period | Is there a period during which one or both parties may not end the contract, or must pay if they do? | DRAFT; may be rare in public-only corpus; report counts |
| 16 | Security deposit and refund | Is a party required to pay a security deposit, or does the contract say how it is held, deducted from or refunded? | DRAFT; may be rare in public-only corpus; report counts |
| 17 | Notice period | Does the contract state how much notice a party must give to end it? | DRAFT |
| 18 | Stamp duty and registration | Does the contract say who pays stamp duty or registration charges, or who must get it stamped or registered? | DRAFT; may be rare in public-only corpus; report counts |
| 19 | Arbitration seat and jurisdiction | Does the contract send disputes to arbitration, name the seat or venue, or say which courts have jurisdiction? | DRAFT |
| 20 | Indian governing law | Does the contract say that the law of India governs it? | DRAFT |

## 3. Labelling rules: DRAFT proposals for team review

1. Label only text that is in the contract. Do not label what you think a contract ought to say.
2. Select the full sentence or sentences that contain the clause.
3. If a type appears in several places, label each place.
4. The same text may carry more than one type.
5. If a type is absent, leave it unlabelled. Absence is a valid result.
6. If unsure, note the contract ID and the question. Do not guess.
7. In the double-annotated subset, label independently. Do not discuss those contracts until both have finished.

## 4. Examples

Pending. Examples will be taken from collected, anonymised contracts, with their contract IDs. None are made up.

## 5. Questions to decide before labelling

Decided by Mayank Sharma and Pranshu Kaushik together on 22 Dec 2026.

1. **Governing Law and Indian governing law.** A clause choosing Indian law fits both definitions. Does it get both
   labels, or only one? This affects the transfer study, because a CUAD-trained classifier already looks for Governing Law.
   **Decision (22 Dec 2026):** It gets BOTH labels: Governing Law and Indian governing law.
2. **Notice period and Termination For Convenience.** "Either party may terminate with a stated period of notice" fits both.
   CUAD also has a separate type, "Notice Period to Terminate Renewal", which is not one of our 14.
   **Decision (22 Dec 2026):** "Terminate with X days' notice" gets BOTH labels: Termination For Convenience
   and Notice period.
3. **Lock-in period.** Is a payment for leaving early part of the lock-in clause?
   **Decision (22 Dec 2026):** Yes. Lock-in period includes any payment for leaving early.
4. **Arbitration seat and jurisdiction.** Should arbitration and court jurisdiction stay one type? Does an arbitration
   clause that names no seat count?
   **Decision (22 Dec 2026):** It stays ONE type. An arbitration clause with no seat named still counts.
5. **Stamp duty and registration.** Does a stamp paper heading or certificate count, or only a clause in the text?
   **Decision (22 Dec 2026):** Only clauses in the agreement text. Stamp-paper headings and certificates are
   not labelled.
6. **Dates.** For Effective Date and Expiration Date, do we label only the date or the full sentence (rule 2)?
   **Decision (22 Dec 2026):** Label the full sentence, not only the date.
7. **Unit for Cohen's kappa.** Kappa needs a fixed list of items that both annotators judge. Is the item a contract and
   clause type (present or absent), or a passage and clause type? This must be fixed before double annotation.
   **Decision (22 Dec 2026):** The main unit is passage x clause type. Contract x clause type is also
   reported, as secondary.

## 6. Changes

| Version | Date | Change |
|---|---|---|
| Draft v0.1 | 20 Dec 2026 | First draft |
| Draft v0.2 | 20 Dec 2026 | Marked three India-specific types as possibly rare in a public-only corpus. No definitions changed |
| Draft v0.3 | 22 Dec 2026 | Recorded the team's decisions on the 7 questions in section 5 (Mayank Sharma and Pranshu Kaushik, 22 Dec 2026). The 6 India-specific definitions are unchanged and still DRAFT |
