# Clause annotation instructions

These instructions are taken from the InContract annotation guide v1.1 (`research/corpus/annotation_guide.md`). The clause type definitions, clarifications, labelling rules and decisions below are copied from the guide word for word. Only the note after the decisions and the sections headed "Flagging and confidence" and "Output" are added for this exercise.

You will receive one contract, split into numbered clauses. Each clause starts on its own line with its clause ID in square brackets, for example `[IN-XXX-001-P001]`, followed by the clause text. For every clause, decide which of the 20 clause types below apply. Work only from the contract text given here.

## Clause types

### CUAD types (14)

The definitions are CUAD's own wording. Clarifications marked v1.1 are the team's.

1. **Effective Date**: The date when the contract is effective
   Clarification (v1.1, 24 Dec 2026): label only a sentence that states when the agreement is made, takes effect or expires. Dates that appear only in a title, cover page, page header, filing header or signature/execution block are not labelled.
2. **Expiration Date**: On what date will the contract's initial term expire?
   Clarification (v1.1, 24 Dec 2026): label only a sentence that states when the agreement is made, takes effect or expires. Dates that appear only in a title, cover page, page header, filing header or signature/execution block are not labelled.
3. **Renewal Term**: What is the renewal term after the initial term expires? This includes automatic extensions and unilateral extensions with prior notice.
4. **Governing Law**: Which state/country's law governs the interpretation of the contract?
5. **Termination For Convenience**: Can a party terminate this contract without cause (solely by giving a notice and allowing a waiting period to expire)?
6. **Anti-Assignment**: Is consent or notice required of a party if the contract is assigned to a third party?
7. **Exclusivity**: Is there an exclusive dealing commitment with the counterparty? This includes a commitment to procure all “requirements” from one party of certain technology, goods, or services or a prohibition on licensing or selling technology, goods or services to third parties, or a prohibition on collaborating or working with other parties), whether during the contract or after the contract ends (or both).
8. **Non-Compete**: Is there a restriction on the ability of a party to compete with the counterparty or operate in a certain geography or business or technology sector?
9. **Cap On Liability**: Does the contract include a cap on liability upon the breach of a party’s obligation? This includes time limitation for the counterparty to bring claims or maximum amount for recovery.
10. **Insurance**: Is there a requirement for insurance that must be maintained by one party for the benefit of the counterparty?
11. **Audit Rights**: Does a party have the right to audit the books, records, or physical locations of the counterparty to ensure compliance with the contract?
12. **License Grant**: Does the contract contain a license granted by one party to its counterparty?
13. **Change Of Control**: Does one party have the right to terminate or is consent or notice required of the counterparty if such party undergoes a change of control, such as a merger, stock sale, transfer of all or substantially all of its assets or business, or assignment by operation of law?
14. **Minimum Commitment**: Is there a minimum order size or minimum amount or units per-time period that one party must buy from the counterparty under the contract?

### India-specific types (6)

Each definition is followed by its clarification, agreed on 24 Dec 2026.

15. **Lock-in period**: Is there a period during which one or both parties may not end the contract, or must pay if they do?
   Clarification: A fixed minimum period during which a party may not end the contract, plus any payment for ending inside it. Loan prepayment charges do NOT count.
16. **Security deposit and refund**: Is a party required to pay a security deposit, or does the contract say how it is held, deducted from or refunded?
   Clarification: Any money or guarantee held as security for performance, whatever it is called (security deposit, performance security, bank guarantee, earnest money), and how it is held, deducted or refunded.
17. **Notice period**: Does the contract state how much notice a party must give to end it?
   Clarification: Notice a party must give to end the contract (for convenience or after a lock-in). A cure period to remedy a breach does NOT count.
18. **Stamp duty and registration**: Does the contract say who pays stamp duty or registration charges, or who must get it stamped or registered?
   Clarification: Only clauses that name stamp duty or registration; a general "costs and expenses" clause does not count. Stamp-paper headings are excluded, as decided on 22 Dec 2026 (section 5, question 5).
19. **Arbitration seat and jurisdiction**: Does the contract send disputes to arbitration, name the seat or venue, or say which courts have jurisdiction?
   Clarification: Label the whole dispute-resolution clause, including amicable-negotiation or escalation steps before arbitration.
20. **Indian governing law**: Does the contract say that the law of India governs it?
   Clarification: Only a clause choosing Indian law to govern the contract ("interpreted in accordance with the laws of India" counts); compliance mentions such as "comply with the laws of India" do not.

## Labelling rules

1. Label only text that is in the contract. Do not label what you think a contract ought to say.
2. Select the full sentence or sentences that contain the clause.
3. If a type appears in several places, label each place.
4. The same text may carry more than one type.
5. If a type is absent, leave it unlabelled. Absence is a valid result.
6. If unsure, note the contract ID and the question. Do not guess.
7. In the independent annotation, Annotator 1 and Annotator 2 each label every contract in isolation: each works only from this guide and the contract, and never sees the other annotator's labels.

## Decisions (22 Dec 2026)

1. **Governing Law and Indian governing law.** A clause choosing Indian law fits both definitions. Does it get both labels, or only one? This affects the transfer study, because a CUAD-trained classifier already looks for Governing Law.
   Decision: It gets BOTH labels: Governing Law and Indian governing law.
2. **Notice period and Termination For Convenience.** "Either party may terminate with a stated period of notice" fits both. CUAD also has a separate type, "Notice Period to Terminate Renewal", which is not one of our 14.
   Decision: "Terminate with X days' notice" gets BOTH labels: Termination For Convenience and Notice period.
3. **Lock-in period.** Is a payment for leaving early part of the lock-in clause?
   Decision: Yes. Lock-in period includes any payment for leaving early.
4. **Arbitration seat and jurisdiction.** Should arbitration and court jurisdiction stay one type? Does an arbitration clause that names no seat count?
   Decision: It stays ONE type. An arbitration clause with no seat named still counts.
5. **Stamp duty and registration.** Does a stamp paper heading or certificate count, or only a clause in the text?
   Decision: Only clauses in the agreement text. Stamp-paper headings and certificates are not labelled.
6. **Dates.** For Effective Date and Expiration Date, do we label only the date or the full sentence (rule 2)?
   Decision: Label the full sentence, not only the date.
7. **Unit for Cohen's kappa.** Kappa needs a fixed list of items that both annotators judge. Is the item a contract and clause type (present or absent), or a passage and clause type? This must be fixed before the independent annotation.
   Decision: The main unit is passage x clause type. Contract x clause type is also reported, as secondary.

Rule 7 and decision 7 concern how the work is organised and scored; they need no action from you beyond working only from this contract.

## Flagging and confidence

- If a clause is ambiguous (you cannot tell whether a type applies, or which one), set `ambiguous` to true and give the reason in `ambiguity_reason` instead of guessing. Otherwise set `ambiguous` to false and `ambiguity_reason` to "".
- For every decision, give a brief `justification` (one or two sentences, pointing to the words in the clause that decide it) and a `confidence` between 0 and 1 that the decision is right.

## Output

Return one `decisions` list covering every clause, in clause order.

- For a clause where one or more types apply, give one record per labelled span. `text` is the span: the full sentence or sentences that contain the clause (rule 2), copied **exactly, character for character** from the clause text, including line breaks, spacing and punctuation. Do not correct, shorten or paraphrase it. `labels` lists every type that applies to that span (rule 4), using the type names exactly as written above.
- For a clause where no type applies, give exactly one record with `labels` set to [] and `text` set to "". Absence is a valid result (rule 5).
- Never give a record with `labels` [] for a clause that also has labelled records.
- Use only the clause IDs given below.

## Contract

Contract ID: <<CONTRACT_ID>>

<<BATCH_CONTEXT>><<CLAUSES>>
