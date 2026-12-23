"""First-pass anonymisation of InContract contracts, following research/corpus/collection_guide.md section 2.

Run from backend/:

    venv/bin/python ../research/scripts/anonymise.py text CONTRACT_ID ...       # raw/<id>.pdf, .html or .src.txt -> raw/<id>.txt
    venv/bin/python ../research/scripts/anonymise.py anonymise CONTRACT_ID ...  # raw/<id>.txt -> raw/anonymised/<id>.txt

This is a first pass only. A person checks every output file before `anonymised` is set to `yes` in sources.csv.

The real names and addresses to replace are listed per contract in research/corpus/raw/anonymise_lists.json, which is
git-ignored and must never be committed:

    {"IN-LEASE-001": {"people": ["Full Name | Other spelling", ...], "addresses": ["exact address text", ...],
                      "locations": ["exact premises location text", ...],
                      "ids": ["exact ID text", ...], "accounts": ["exact account or cheque number", ...],
                      "phones": ["exact phone number", ...], "amounts": ["exact amount text", ...]}}

Each entry in "people" is one person, with spellings of the same person separated by " | ". Every occurrence,
ignoring case and allowing line breaks between words, becomes that person's [PERSON_n] tag. Each entry in "addresses"
becomes an [ADDRESS_n] tag (spellings of the same address separated by " | " get the same tag), each entry in "ids" (such as e-stamp certificate numbers) [ID], and each entry in
"accounts" (such as cheque numbers) [ACCOUNT], each entry in "phones" [PHONE], and each entry in "amounts" (amounts the
patterns below miss, such as bare figures in a rent table or "7 Crores") [AMOUNT], never inside a longer number. Patterns then replace signatures, emails, phone and fax numbers, ID numbers (PAN, TAN,
GSTIN, Aadhaar, passport), account, IFSC and cheque numbers, amounts of money, ages, and addresses that follow an
address phrase or end in a PIN code (text after an address phrase that is only a company name is kept). Last, each
entry in "locations" (premises location: street, survey number, village, building name; " | " as for addresses)
becomes an [ADDRESS_n] tag wherever it is still visible, so the address tags above are not changed. In employment contracts (IDs starting IN-EMP-) bare figures on their own lines,
as in a salary table, are amounts too. The output is written only inside research/corpus/raw/.
"""

import argparse
import json
import re
import sys
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path

from common import CORPUS

RAW_DIR = CORPUS / "raw"
OUT_DIR = RAW_DIR / "anonymised"
LISTS_FILE = RAW_DIR / "anonymise_lists.json"

CUR = r"(?<![A-Za-z])(?:Rs\.?|Rupees|INR|₹|USD|US\$|\$)"  # "Rupees 7/-"; the amount rule needs a digit after it
NUM = r"\d(?:[\d,.]|\s(?=[\d,]))*(?:\s*/-)?"
NUMBER_WORD = (r"(?:zero|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|"
               r"sixteen|seventeen|eighteen|nineteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundred|"
               r"thousand|lakhs?|lacs?|crores?|million|billion|and|only|rupees|dollars|paise|cents|minus)")
# Number words that can start or carry an amount in words (not "and", "only" or a currency name).
NUM_WORD = (r"(?:one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|"
            r"seventeen|eighteen|nineteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundred|thousand|"
            r"lakhs?|lacs?|crores?|million|billion)\b")
AMOUNT_WORDS = (rf"{NUM_WORD}(?:[\s-]+(?:and[\s-]+)?{NUM_WORD})*"
                rf"(?:\s+and\s+paise\s+{NUM_WORD}(?:[\s-]+{NUM_WORD})*)?")  # "... Forty-Two and Paise Seven"
SCALE = r"(?:\s*(?:lakhs?|lacs?|crores?|million|thousand|mn|cr)\b)?"
CITY = r"(?:Bangalore|Bengaluru|Mumbai|Pune|Chennai|Gurgaon|Gurugram|New Delhi|Delhi|Kolkata|Hyderabad|Noida)"
PIN = (r"(?:(?<![\w.,])\d{3}\s?\d{3}"  # not inside a word such as the file name "d684206dex1021.htm"
       r"|(?:(?<=,)|(?<=, )|(?<=-)|(?<=- ))\d{2}\s\d{2}\s\d{2})(?![\d,])")  # "India, 11 09 99"
STATE = r"(?:Karnataka|Maharashtra|Haryana|Tamil Nadu|West Bengal|Telangana|Andhra Pradesh|India|INDIA)"
ADDR_LEAD = (r"\b(?:residing at|resident of|r/o|having (?:its|their) (?:registered |corporate |head |principal )?office"
             r"(?: at| in)?|having (?:a |its |their )?(?:principal )?place of business (?:at|in)|"
             r"(?:registered|corporate|principal|head) office (?:at|is at|situated at)|office at|"
             r"having (?:his |her |their )?address at|address(?:ed)? (?:at|is)|address\s*:|bank address\s*:)")
ADDR_END = (r"(?=\s*\(hereinafter|\s*hereinafter|,?\s*(?:and )?(?:represented|acting|holder of|through)|"
            r"\s*\((?:the\s+)?[“\"]|;|\n\s*\n)")  # "(the “Company”)" ends an address too
ADDR_WORD = (r"(?i)\b(?:road|rd\.|street|st\.|nagar|layout|floor|building|bldg|complex|tower|block|sector|phase|lane|"
             r"marg|avenue|suite|drive|plot|gate|colony|cross|main|estate|mall|near|opp\.?|behind|village|taluk|"
             r"district|post|highway|chawl|room no|house|survey no|cts no|khata|katha|apartment|flat|wing|society|"
             r"circus|pura|halli|puram|bagh|chowk|park)\b|^\s*(?:no\.|#)\s*\d")
VERB = r"(?i)\b(?:shall|will|agree|agrees|hereby|lessee|lessor|licensee|licensor|is|are|be|the parties)\b"
COMPANY = (r"(?is)(?:c/o\s+)?[^\d\[\]\n]{2,150}?\b(?:limited|ltd|pvt\.?\s*ltd|private\s+limited|inc|llp|llc|"
           r"corporation)\.?")
STOPLINE = (r"(?i)\b(?:limited|ltd|llp|inc|pvt|private|company|bank|trust|foundation|attention|attn|name|"
            r"designation)\b|\[(?!ADDRESS_)[A-Z]+|:\s*$")
BLOCK_TAGS = {"p", "div", "br", "tr", "li", "h1", "h2", "h3", "h4", "h5", "h6", "table", "title", "hr", "center"}


# ----- HTML or PDF to plain text -----

class _Text(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.out: list[str] = []
        self.skip = 0

    def handle_starttag(self, tag, attrs):
        self.skip += tag in ("script", "style")
        self.out.append("\n" if tag in BLOCK_TAGS else " " if tag == "td" else "")

    def handle_endtag(self, tag):
        self.skip -= tag in ("script", "style")
        self.out.append("\n" if tag in BLOCK_TAGS else "")

    def handle_data(self, data):
        if not self.skip:
            self.out.append(data)


def tidy(text: str) -> str:
    lines = [re.sub(r"[ \t\r\f\v]+", " ", line).strip() for line in text.replace("\xa0", " ").split("\n")]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip() + "\n"


def html_to_text(raw: bytes) -> str:
    try:
        html = raw.decode("utf-8")
    except UnicodeDecodeError:
        html = raw.decode("cp1252", errors="replace")
    parser = _Text()
    parser.feed(html)
    return tidy("".join(parser.out))


def pdf_to_text(path: Path) -> str:
    import pymupdf  # in backend/requirements.txt

    with pymupdf.open(path) as doc:
        return tidy("\n\n".join(page.get_text() for page in doc))


# ----- Anonymisation -----

def _words(value: str) -> str:
    """A pattern for this exact text, ignoring case and the kind and amount of white space between words."""
    words = [re.escape(w.rstrip(".")) + r"\.?" if w.endswith(".") else re.escape(w) for w in value.split()]
    return r"(?<![A-Za-z])" + r"\s+".join(words) + r"(?![A-Za-z])"


def _spellings(entries: list[str] | None) -> list[tuple[str, str]]:
    """(spelling, first spelling of its entry) for entries whose spellings are separated by " | ", longest first."""
    pairs = []
    for entry in entries or []:
        parts = [s.strip() for s in entry.split("|") if s.strip()]
        pairs += [(s, parts[0]) for s in parts]
    return sorted(pairs, key=lambda x: -len(x[0]))


def anonymise(text: str, people: list[str], addresses: list[str] | None = None, salary_table: bool = False,
              counts: Counter | None = None, ids: list[str] | None = None, accounts: list[str] | None = None,
              locations: list[str] | None = None, phones: list[str] | None = None,
              amounts: list[str] | None = None) -> str:
    counts = Counter() if counts is None else counts
    seen: dict[str, str] = {}  # address text -> its tag

    def sub(pattern, repl, flags=re.I, key=None):
        nonlocal text
        text, n = re.subn(pattern, repl, text, flags=flags)
        counts[key or repl] += n

    def address_tag(value: str, key: str | None = None) -> str:
        counts["[ADDRESS]"] += 1
        return seen.setdefault(re.sub(r"\s+", " ", key or value).strip().lower(), f"[ADDRESS_{len(seen) + 1}]")

    def listed(entries: list[str] | None) -> None:
        nonlocal text
        for spelling, key in _spellings(entries):
            def tag(m: re.Match[str], key: str = key) -> str:
                return address_tag(m.group(0), key)
            text = re.sub(_words(spelling), tag, text, flags=re.I)

    # Listed addresses first, before the number patterns change their text.
    listed(addresses)
    for values, tag in ((ids, "[ID]"), (accounts, "[ACCOUNT]"), (phones, "[PHONE]")):
        for value in sorted(values or [], key=len, reverse=True):
            sub(_words(value), tag)
    for value in sorted(amounts or [], key=len, reverse=True):  # not inside a longer number: "4321" is not in "14321"
        sub(rf"(?<![\d.,])(?:{CUR}\s*-?\s*)?" + _words(value) + r"(?![\d,]|\.\d)", "[AMOUNT]")
    # People, longest spelling first, so "Padma Rao Kini" is replaced before "Rao Kini".
    spellings = [(s.strip(), n) for n, person in enumerate(people, 1) for s in person.split("|") if s.strip()]
    for spelling, n in sorted(spellings, key=lambda x: -len(x[0])):
        sub(_words(spelling), f"[PERSON_{n}]", key="[PERSON]")
    # Signatures after names, so a name split over lines by "/s/" is still replaced whole.
    sub(r"/s/\s*[^\n/]*", "[SIGNATURE] ", key="[SIGNATURE]")
    sub(r"\[signature illegible\]", "[SIGNATURE]")
    sub(r"[\w.+-]+@\.?[\w-]+(?:\.[\w-]+)+", "[EMAIL]")  # "\.?" also catches the typo "name@.example.com"
    sub(r"\b\d{2}[A-Z]{5}\d{4}[A-Z]\d[A-Z\d]{2}\b", "[ID]", flags=0)  # GSTIN
    sub(r"\b[A-Z]{5}\d{4}[A-Z]\b", "[ID]", flags=0)  # PAN
    sub(r"\b[A-Z]{4}\d{5}[A-Z]\b", "[ID]", flags=0)  # TAN
    sub(r"\b\d{4}\s\d{4}\s\d{4}\b", "[ID]", flags=0)  # Aadhaar
    sub(r"(passport\s*(?:no\.?|number)?\s*[:.]?\s*)[A-Z]\d{7}\b", r"\1[ID]", key="[ID]")
    sub(r"((?:tel(?:ephone)?|phone|ph|fax|facsimile|mobile|mob|cell)\.?\s*(?:no\.?|nos\.?|number)?\s*[:.]?\s*)"
        r"\+?[\d(][\d\s()/-]{6,}\d", r"\1[PHONE]", key="[PHONE]")
    sub(r"\(?\+\s?91[\s\-–)]*\d[\d\s\-–]{6,}\d", "[PHONE]")
    sub(r"\+\s?\d{1,3}[\s-]?\(?\d{1,4}\)?[\s-]?\d{3,5}[\s-]?\d{3,5}\b", "[PHONE]")
    sub(r"\b0\d{2,4}\s?-\s?\d{3,4}\s?\d{3,5}\b", "[PHONE]")
    sub(r"(?<![\d.,/-])\b91-\d{2,4}-\d{6,8}\b", "[PHONE]")  # country code without "+", e.g. "91-11-55501234"
    sub(r"\b0{2}1-\d{3}-\d{3}-\d{3}\b|\b000-\d{3}-\d{3}-\d{3}\b", "[PHONE]")
    sub(r"((?:a/c|account)\s*(?:no\.?|number|#)?\s*[:.]?\s*)[‘'’]?\d[\d\s-]{5,24}\d", r"\1[ACCOUNT]", key="[ACCOUNT]")
    sub(r"\b[A-Z]{4}0[A-Z0-9]{6}\b", "[ACCOUNT]", flags=0)  # IFSC
    sub(r"(cheque\s*(?:no\.?|nos\.?|numbers?)\s*[:.]?\s*)\d[\d,\s&and]*\d", r"\1[ACCOUNT]", key="[ACCOUNT]")
    sub(r"[‘'’]?\b\d{9,18}\b", "[ACCOUNT]", flags=0)
    sub(rf"{CUR}\s*-?\s*{NUM}{SCALE}", "[AMOUNT]")  # "-?": a stray hyphen, as in "Rs. -900,000"
    sub(r"\((?:Indian\s+)?Rupees\b[^()]{3,400}\)", "([AMOUNT])", key="[AMOUNT]")
    sub(r"\((?:US\s+)?Dollars\b[^()]{3,250}\)", "([AMOUNT])", key="[AMOUNT]")
    sub(r"\bRupees\s+(?:[A-Z][a-z]+[\s-]+){1,12}(?:only|Only|ONLY)\b", "[AMOUNT]", flags=0)
    sub(r"\b\d{1,3}(?:,\d{2,3})+(?:\.\d+)?\s*/-", "[AMOUNT]")
    # An amount in words in brackets right after an [AMOUNT] tag, e.g. "[AMOUNT] (Forty-Four Lakh ... Only)".
    sub(rf"(\[AMOUNT\]\s*)\(\s*(?:(?:Rs\.?|Rupees|INR)\s*)?-?{NUMBER_WORD}(?:[\s,-]+{NUMBER_WORD})*\s*\.?\s*\)", r"\1([AMOUNT])", key="[AMOUNT]")
    # An amount in words right before a bracketed [AMOUNT], e.g. "one hundred dollars ([AMOUNT])".
    sub(rf"\b{AMOUNT_WORDS}\s+(?:US\s+)?(?:dollars|rupees)(?=\s*\(\s*\[AMOUNT\]\s*\))", "[AMOUNT]")
    # An amount only in words after "Rupees", e.g. "Rupees Thirty Three Crores".
    sub(rf"\b(?:Indian\s+)?Rupees\s+{AMOUNT_WORDS}(?:\s+only)?\b", "[AMOUNT]")
    if salary_table:
        sub(r"(?m)^([ \t]*)\d{1,3}(?:,\d{2,3})+(?:\.\d+)?[ \t]*$", r"\1[AMOUNT]", key="[AMOUNT]")
    sub(r"\b(aged?)(\s*:?\s*(?:(?:about|around|approximately|approx\.)\s+)?)\d{1,3}"  # "Age about NN years"
        r"(?=\s*(?:years|yrs|y\b|,|\.|\s*$))", r"\1\2[AGE]", key="[AGE]")

    def after_phrase(m):
        value = m.group(2)
        # After the loose phrase "office at", only text that looks like an address: "his office at the time and
        # date ..." is not one. After the other phrases ("residing at", "address:", ...) the text is always replaced.
        looks_like_address = re.search(r"\d", value) or re.search(ADDR_WORD, value) or re.search(CITY, value, re.I)
        loose = m.group(1).strip().lower() == "office at"
        rest = re.sub(r"\[ADDRESS_\d+\]", "", value).strip(" ,;\n")
        if value.lstrip().startswith("[") or len(value.strip()) < 8 or (loose and not looks_like_address):
            return m.group(0)
        if re.fullmatch(r"[^\n:\[\]]{1,40}:\s*\[EMAIL\]", value.strip()):  # "Address:" then "Name: [EMAIL]"
            return m.group(0)
        if value.strip().endswith(":"):  # only a label, e.g. "email address:" then a heading "LANDLORD:"
            return m.group(0)
        if re.fullmatch(r"(?i)(?:(?:registered|corporate|head|principal)?\s*office)?\s*(?:of business)?\s*(?:at|in)?",
                        rest.strip()) and rest.strip():
            return m.group(0)  # "registered office at registered office [ADDRESS_1]": the address is already tagged
        if not rest or re.fullmatch(COMPANY, rest):  # a company name (with an address already tagged) stays visible
            return m.group(0)
        return m.group(1) + " " + address_tag(value)
    text = re.sub(rf"({ADDR_LEAD})\s*(.{{8,400}}?){ADDR_END}", after_phrase, text, flags=re.I | re.S)
    text = _address_blocks(text, address_tag)
    text = re.sub(rf"(?:(?<=\bat )|(?<=\bat, )|(?<=: )|(?<=office ))[^;:()“\n\[]{{0,220}}?{CITY}\s*[-–—,]?\s*{PIN}"
                  rf"(?:,?\s*{STATE})*", lambda m: address_tag(m.group(0)), text, flags=re.I)
    # Premises locations last, only where still visible.
    listed(locations)
    return text


def _address_blocks(text: str, address_tag) -> str:
    """Replace runs of short address lines (blank lines between them allowed) around a line with a PIN code."""
    lines = text.split("\n")

    def short(i: int) -> bool:
        s = lines[i].strip()
        return 0 < len(s) <= 110 and not re.search(VERB, s)

    def part(i: int) -> bool:
        s = lines[i].strip()
        return short(i) and not re.search(STOPLINE, s) and bool(
            re.search(ADDR_WORD, s) or s.endswith(",") or re.search(PIN, s)
            or re.fullmatch(rf"[\s,–-]*{STATE}(?:[\s,–-]+{STATE})*[\s.,]*", s) or re.fullmatch(rf"{CITY}[\s.,–-]*", s, re.I))

    def next_line(i: int, step: int) -> int:
        i += step
        while 0 <= i < len(lines) and not lines[i].strip():
            i += step
        return i

    done: set[int] = set()
    for a in range(len(lines)):
        s = lines[a].strip()
        if a in done or not short(a) or not re.search(PIN, s) or re.search(STOPLINE, s) or s.startswith("[ADDRESS_"):
            continue
        block = [a]
        i = next_line(a, -1)
        while 0 <= i < len(lines) and i not in done and part(i):
            block.insert(0, i)
            i = next_line(i, -1)
        above = lines[i] if 0 <= i < len(lines) else ""
        j = next_line(a, 1)
        while j < len(lines) and j not in done and part(j) and not re.search(PIN, lines[j]):
            block.append(j)
            j = next_line(j, 1)
        done.update(block)
        value = " ".join(lines[k].strip() for k in block)
        # The rest of an address already tagged on the line above becomes part of that tag.
        tag = "" if re.search(r"\[ADDRESS_\d+\]\s*$", above) else address_tag(value)
        lines[block[0]] = re.match(r"\s*", lines[block[0]]).group(0) + tag  # type: ignore[union-attr]
        for k in block[1:]:
            lines[k] = ""
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines))


# ----- Command line -----

def _inside_raw(path: Path) -> None:
    if not path.resolve().is_relative_to(RAW_DIR.resolve()):
        sys.exit(f"Refusing to write {path}: anonymised text stays in {RAW_DIR} until a person has checked it.")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("step", choices=["text", "anonymise"])
    parser.add_argument("contract_ids", nargs="+")
    parser.add_argument("--raw-dir", type=Path, default=RAW_DIR)
    parser.add_argument("--out", type=Path, default=OUT_DIR)
    parser.add_argument("--lists", type=Path, default=LISTS_FILE)
    args = parser.parse_args(argv)
    if args.step == "text":
        for cid in args.contract_ids:
            pdf, html, src = (args.raw_dir / f"{cid}{ext}" for ext in (".pdf", ".html", ".src.txt"))
            text = pdf_to_text(pdf) if pdf.exists() else html_to_text((html if html.exists() else src).read_bytes())
            _inside_raw(args.raw_dir / f"{cid}.txt")
            (args.raw_dir / f"{cid}.txt").write_text(text, encoding="utf-8")
            print(cid, len(text), "characters")
        return
    _inside_raw(args.out)
    lists = json.loads(args.lists.read_text(encoding="utf-8")) if args.lists.exists() else {}
    args.out.mkdir(parents=True, exist_ok=True)
    for cid in args.contract_ids:
        entry = lists.get(cid, {})
        counts: Counter = Counter()
        text = anonymise((args.raw_dir / f"{cid}.txt").read_text(encoding="utf-8"), entry.get("people", []),
                         entry.get("addresses", []), cid.startswith("IN-EMP-"), counts, entry.get("ids", []),
                         entry.get("accounts", []), entry.get("locations", []), entry.get("phones", []),
                         entry.get("amounts", []))
        (args.out / f"{cid}.txt").write_text(text, encoding="utf-8")
        print(cid, dict(sorted((k, v) for k, v in counts.items() if v)))


if __name__ == "__main__":
    main()
