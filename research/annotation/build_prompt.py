"""Build prompt_template.md from research/corpus/annotation_guide.md, copying the guide's text instead of retyping it.

Run from backend/:

    venv/bin/python ../research/annotation/build_prompt.py

Copies, word for word: the 14 CUAD definitions and the 6 India-specific definitions with their clarifications, the
7 labelling rules and the 7 decisions of section 5. Only line wrapping is changed. The added parts (the note after
the decisions, "Flagging and confidence" and "Output") are written here. After a change, re-record inputs.json
(record_inputs.py), because the prompt is a fixed input.
"""

import re
import sys

from annotation_common import GUIDE, PROMPT_TEMPLATE

CLARIFICATION = re.compile(r"<br>\*\*Clarification(?: \(([^)]*)\))?:\*\* ")


def guide_version(guide: str) -> str:
    m = re.match(r"# InContract annotation guide \((v\d+\.\d+)\)", guide)
    if not m:
        sys.exit("The guide's title does not give its version")
    return m.group(1)


def section(guide: str, n: int) -> str:
    m = re.search(rf"^## {n}\. .*?$(.*?)(?=^## \d+\. |\Z)", guide, re.M | re.S)
    if not m:
        sys.exit(f"The guide has no section {n}")
    return m.group(1)


def split_cell(cell: str) -> tuple[str, str | None, str | None]:
    """A definition cell: (definition, clarification label or None, clarification or None)."""
    parts = CLARIFICATION.split(cell)
    if len(parts) == 1:
        return cell, None, None
    return parts[0], parts[1], parts[2]


def build(guide: str) -> str:
    version = guide_version(guide)
    squash = " ".join
    cuad = re.findall(r"^\| (\d+) \| ([^|]+?) \| ([^|]+?) \|$", section(guide, 1), re.M)
    india = re.findall(r"^\| (\d+) \| ([^|]+?) \| (.+?) \| Agreed 24 Dec 2026 \|$", section(guide, 2), re.M)
    rules = re.findall(r"^(\d)\. (.+?)(?=\n\d\. |\n*\Z)", section(guide, 3).strip(), re.M | re.S)
    questions = re.findall(r"^(\d)\. \*\*(.+?)\*\* (.+?)\n   \*\*Decision \(22 Dec 2026\):\*\* (.+?)(?=\n\d\. |\n*\Z)",
                           section(guide, 5), re.M | re.S)
    if (len(cuad), len(india), len(rules), len(questions)) != (14, 6, 7, 7):
        sys.exit(f"Unexpected guide layout: {len(cuad)} CUAD, {len(india)} India, {len(rules)} rules, "
                 f"{len(questions)} decisions")

    def entry(n: str, name: str, cell: str) -> list[str]:
        definition, label, clarification = split_cell(cell)
        lines = [f"{n}. **{name}**: {definition}"]
        if clarification:
            lines.append(f"   Clarification{f' ({label})' if label else ''}: {clarification}")
        return lines

    out = ["# Clause annotation instructions", "",
           f"These instructions are taken from the InContract annotation guide {version} "
           "(`research/corpus/annotation_guide.md`). The clause type definitions, clarifications, labelling rules and "
           "decisions below are copied from the guide word for word. Only the note after the decisions and the sections "
           "headed \"Flagging and confidence\" and \"Output\" are added for this exercise.", "",
           "You will receive one contract, split into numbered clauses. Each clause starts on its own line with its "
           "clause ID in square brackets, for example `[IN-XXX-001-P001]`, followed by the clause text. For every "
           "clause, decide which of the 20 clause types below apply. Work only from the contract text given here.", "",
           "## Clause types", "", "### CUAD types (14)", "",
           "The definitions are CUAD's own wording. Clarifications marked v1.1 are the team's.", ""]
    for n, name, cell in cuad:
        out += entry(n, name, cell)
    out += ["", "### India-specific types (6)", "", "Each definition is followed by its clarification, agreed on 24 Dec 2026.", ""]
    for n, name, cell in india:
        out += entry(n, name, cell)
    out += ["", "## Labelling rules", ""] + [f"{n}. {squash(r.split())}" for n, r in rules]
    out += ["", "## Decisions (22 Dec 2026)", ""]
    for n, title, q, d in questions:
        out += [f"{n}. **{title}** {squash(q.split())}", f"   Decision: {squash(d.split())}"]
    out += ["", "Rule 7 and decision 7 concern how the work is organised and scored; they need no action from you beyond "
            "working only from this contract.", "",
            "## Flagging and confidence", "",
            "- If a clause is ambiguous (you cannot tell whether a type applies, or which one), set `ambiguous` to true and "
            "give the reason in `ambiguity_reason` instead of guessing. Otherwise set `ambiguous` to false and "
            "`ambiguity_reason` to \"\".",
            "- For every decision, give a brief `justification` (one or two sentences, pointing to the words in the "
            "clause that decide it) and a `confidence` between 0 and 1 that the decision is right.", "",
            "## Output", "",
            "Return one `decisions` list covering every clause, in clause order.", "",
            "- For a clause where one or more types apply, give one record per labelled span. `text` is the span: the "
            "full sentence or sentences that contain the clause (rule 2), copied **exactly, character for character** "
            "from the clause text, including line breaks, spacing and punctuation. Do not correct, shorten or "
            "paraphrase it. `labels` lists every type that applies to that span (rule 4), using the type names exactly "
            "as written above.",
            "- For a clause where no type applies, give exactly one record with `labels` set to [] and `text` set to "
            "\"\". Absence is a valid result (rule 5).",
            "- Never give a record with `labels` [] for a clause that also has labelled records.",
            "- Use only the clause IDs given below.", "",
            "## Contract", "", "Contract ID: <<CONTRACT_ID>>", "", "<<BATCH_CONTEXT>><<CLAUSES>>", ""]
    return "\n".join(out)


def main() -> None:
    PROMPT_TEMPLATE.write_text(build(GUIDE.read_text(encoding="utf-8")), encoding="utf-8")
    print(f"Wrote {PROMPT_TEMPLATE}")


if __name__ == "__main__":
    main()
