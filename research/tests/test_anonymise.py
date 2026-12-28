"""Tests for anonymise.py.

TEST FIXTURES ONLY. Every name, address, number and sentence here is invented (nonsense words), not taken from any
contract. Files are written only to pytest's temporary folder.
"""

import json
import subprocess

import anonymise as an
import common
import pytest

PEOPLE = ["Zorvex Blimmon | Zorvex B.", "Quatly Frendle Oppish", "Frendle Oppish"]
CLAUSE = "This Agreement shall be governed by the laws of India. The Security Deposit is refundable after the Lock-in Period."


def run(text, people=(), addresses=(), salary=False):
    counts = an.Counter()
    return an.anonymise(text, list(people), list(addresses), salary, counts), counts


def test_people_get_one_tag_each_across_spellings_case_and_line_breaks():
    text = "TEST FIXTURE. Mr. Zorvex Blimmon signs. ZORVEX\nBLIMMON agrees. Zorvex B. pays. Quatly Frendle Oppish and Frendle Oppish."
    out, counts = run(text, PEOPLE)
    assert out == ("TEST FIXTURE. Mr. [PERSON_1] signs. [PERSON_1] agrees. [PERSON_1] pays. [PERSON_2] and [PERSON_3].")
    assert counts["[PERSON]"] == 5


def test_name_inside_a_longer_word_is_kept():
    out, _ = run("Blimmonford Estate, Zorvex Blimmon", ["Zorvex Blimmon"])
    assert out == "Blimmonford Estate, [PERSON_1]"


def test_contact_details_ids_and_accounts():
    text = ("TEST FIXTURE. Email: zorvex.b@wexil.example, Tel: 080-4123 4567, Mobile +91 98765 43210. PAN ABCDE1234F, "
            "TAN WXYZ12345Q, Aadhaar 1234 5678 9012. Account No.: 001234567890, IFSC QWER0123456, cheque no. 445566.")
    out, _ = run(text)
    assert out == ("TEST FIXTURE. Email: [EMAIL], Tel: [PHONE], Mobile [PHONE]. PAN [ID], TAN [ID], Aadhaar [ID]. "
                   "Account No.: [ACCOUNT], IFSC [ACCOUNT], cheque no. [ACCOUNT].")


def test_email_with_a_typo_after_the_at_sign():
    assert run("E-mail id: zorvex@.wexil-plonk.example")[0] == "E-mail id: [EMAIL]"


def test_signatures():
    out, _ = run("/s/ Zorvex Blimmon\n[signature illegible]", ["Zorvex Blimmon"])
    assert out == "[SIGNATURE] \n[SIGNATURE]"


@pytest.mark.parametrize("text, expected", [
    ("Rent of Rs. 1,25,000/- (Rupees One Lakh Twenty Five Thousand only) per month",
     "Rent of [AMOUNT] ([AMOUNT]) per month"),
    ("a fee of INR 4,50,000 per year", "a fee of [AMOUNT] per year"),
    ("US$ 23,400 per month (US Dollars Twenty Three Thousand Four Hundred per month)", "[AMOUNT] per month ([AMOUNT])"),
    ("a sum of 50,000/- per day", "a sum of [AMOUNT] per day"),
    ("Rs.65/- per sq. ft.", "[AMOUNT] per sq. ft."),
])
def test_amounts_keep_their_unit(text, expected):
    assert run(text)[0] == expected


def test_words_ending_in_rs_are_not_amounts():
    text = "Survey Numbers 80, 83 and 85 in Wexil Village. Lessors 2, 3."
    assert run(text)[0] == text


def test_salary_table_only_in_employment_contracts():
    table = "BASIC SALARY\n\n875,680\n\nAREA\n\n9,750\n"
    assert run(table, salary=True)[0] == "BASIC SALARY\n\n[AMOUNT]\n\nAREA\n\n[AMOUNT]\n"
    assert run(table)[0] == table


@pytest.mark.parametrize("text, expected", [
    ("Mr. [PERSON_1], aged 59 years, residing", "Mr. [PERSON_1], aged [AGE] years, residing"),
    ("Mr. [PERSON_1], Age 43 years. Occu Service", "Mr. [PERSON_1], Age [AGE] years. Occu Service"),
    ("Age: 61, of Wexil", "Age: [AGE], of Wexil"),
])
def test_ages(text, expected):
    assert run(text)[0] == expected


def test_listed_address_is_replaced_even_across_lines():
    text = "TEST FIXTURE. The Building situated at Plonk Road, Wexil\nVillage, Pune 411 999 on a portion of land."
    out, _ = run(text, addresses=["Plonk Road, Wexil Village, Pune 411 999"])
    assert out == "TEST FIXTURE. The Building situated at [ADDRESS_1] on a portion of land."


def test_address_after_a_phrase_and_multi_line_address_blocks():
    text = ("Zorvex Blimmon, residing at 12, Frendle Cross Road, Bangalore 560 999 (hereinafter the Lessor)\n\n"
            "Notices to:\n\nNo. 4, Oppish Layout,\n\nTarvoo Main Road,\n\nBangalore - 560 998\n\nKarnataka\n\n"
            "The Lessee shall pay the Rent.\n")
    out, _ = run(text, ["Zorvex Blimmon"])
    assert out == ("[PERSON_1], residing at [ADDRESS_1] (hereinafter the Lessor)\n\nNotices to:\n\n[ADDRESS_2]\n\n"
                   "The Lessee shall pay the Rent.\n")


@pytest.mark.parametrize("text", [
    "The term Purchaser shall mean the President of India or his successors or assigns.",
    "Tenders shall be opened by an officer at his office at the time and date as specified in the notice.",
])
def test_address_phrases_need_an_address(text):
    assert run(text)[0] == text


def test_text_after_residing_at_is_always_replaced():
    assert run("Zorvex, residing at Plonk Nursing Home,\n\nWexil")[0] == "Zorvex, residing at [ADDRESS_1]\n\nWexil"


def test_listed_ids_and_accounts_are_replaced():
    text = "Certificate No.\n\nZQ-XY9876543210Q\n\nvide cheques no. 112233 and\nno. 445566 drawn on Plonk Bank"
    out = an.anonymise(text, [], ids=["ZQ-XY9876543210Q"], accounts=["112233", "445566"])
    assert out == "Certificate No.\n\n[ID]\n\nvide cheques no. [ACCOUNT] and\nno. [ACCOUNT] drawn on Plonk Bank"


def test_spellings_of_one_address_share_a_tag_and_company_names_stay_visible():
    text = ("registered office at c/o Plonk Holdings (Zorvia) Limited, Ninth Floor, Wexil House, Zorvia City "
            "(hereinafter Licensor)\n\nAddress:\nc/o Plonk Holdings (Zorvia) Limited\n\nNinth Floor\nWexil House\n\n"
            "Zorvia City\n\nAddress:\n\nQuibble Widgets Pvt. Ltd\n\nUnit 9, Snorp Lane\n")
    out = an.anonymise(text, [], ["Ninth Floor Wexil House Zorvia City | Ninth Floor, Wexil House, Zorvia City",
                                  "Unit 9, Snorp Lane"])
    # Tags are numbered longest listed spelling first.
    assert out == ("registered office at c/o Plonk Holdings (Zorvia) Limited, [ADDRESS_1] (hereinafter Licensor)\n\n"
                   "Address:\nc/o Plonk Holdings (Zorvia) Limited\n\n[ADDRESS_1]\n\nAddress:\n\n"
                   "Quibble Widgets Pvt. Ltd\n\n[ADDRESS_2]\n")


def test_locations_are_tagged_last_without_changing_address_tags():
    text = "residing at Flat 9, Snorp Lane, Plonkville\n\nThe premises in Wexil Tower on Survey No. 12/3, area 900 sq ft."
    out = an.anonymise(text, [], locations=["Wexil Tower", "Survey No. 12/3"])
    assert out == "residing at [ADDRESS_1]\n\nThe premises in [ADDRESS_3] on [ADDRESS_2], area 900 sq ft."


def test_amount_in_words_after_an_amount_tag_is_replaced():
    text = ("a deposit of Rs. 3,72,840 (Three Lakh Seventy-Two Thousand Eight Hundred and Forty Only) and a fee of "
            "Rs. -730,000 per month; the Zorvex (Plonk Holdings) clause stays.")
    assert run(text)[0] == ("a deposit of [AMOUNT] ([AMOUNT]) and a fee of [AMOUNT] per month; "
                            "the Zorvex (Plonk Holdings) clause stays.")


def test_listed_phones_are_replaced():
    out = an.anonymise("Plonkland: 800-555-0199\nHelpline : 1860 555 0100", [], phones=["800-555-0199", "1860 555 0100"])
    assert out == "Plonkland: [PHONE]\nHelpline : [PHONE]"


def test_pin_written_in_pairs_and_phone_numbers_with_country_code_without_plus():
    text = ("TEST FIXTURE. Notices to:\n4th Floor, Wexil Bhavan 12-13, Plonk Place,\nNew Delhi, India, 11 09 99\n"
            "Facsimile Number: 91-11-55501234\nOr call 91-22-5550123 at any time.\n")
    out, _ = run(text)
    assert out == ("TEST FIXTURE. Notices to:\n[ADDRESS_1]\n\n"
                   "Facsimile Number: [PHONE]\nOr call [PHONE] at any time.\n")


@pytest.mark.parametrize("text", [
    "TEST FIXTURE. Exhibit file x123456dex99.htm",           # digits inside a file name are not a PIN
    "TEST FIXTURE. Clause 12 05 20 of the Schedule applies.",  # pairs of digits on a clause line, no address
    "TEST FIXTURE. Clause 4.91-11 and Ref 2019-91-11-12345678 stay.",
])
def test_numbers_that_are_not_pins_or_phones_are_kept(text):
    assert run(text)[0] == text


def test_label_and_email_after_address_phrase_keep_the_label():
    text = ("TEST FIXTURE. by electronic mail to the following email address:\n\nLessors 1: zorvex@plonk.example\n\n"
            "Lessors 2 : mubble@plonk.example\n")
    out, _ = run(text)
    assert out == ("TEST FIXTURE. by electronic mail to the following email address:\n\nLessors 1: [EMAIL]\n\n"
                   "Lessors 2 : [EMAIL]\n")


def test_same_address_gets_the_same_tag():
    text = "office at 7 Grundle Road, Pune 411 997; and also office at 7 Grundle Road, Pune 411 997; done"
    assert run(text)[0] == "office at [ADDRESS_1]; and also office at [ADDRESS_1]; done"


def test_clause_wording_and_company_names_are_kept():
    text = f"TEST FIXTURE. Wexil Plonk Private Limited and Mubble Bank Ltd agree. {CLAUSE} Notice: 2 months; term 11 months."
    out, _ = run(text, PEOPLE)
    assert out == text


def test_listed_amounts_become_amount_tags_but_not_inside_longer_numbers():
    text = "TEST FIXTURE. Rent 4321 and 98765.5 per month; profit of 7 Wuzzles. Area 14321 sq ft, clause 4321.5, ref 4321,00."
    out = an.anonymise(text, [], amounts=["4321", "98765.5", "7 Wuzzles"])
    assert out == ("TEST FIXTURE. Rent [AMOUNT] and [AMOUNT] per month; profit of [AMOUNT]. Area 14321 sq ft, "
                   "clause 4321.5, ref 4321,00.")
    assert an.anonymise("TEST FIXTURE. A deposit of Rs. 4321 is paid.", [], amounts=["4321"]) == (
        "TEST FIXTURE. A deposit of [AMOUNT] is paid.")


def test_address_phrase_stops_at_a_definition_and_keeps_a_repeated_office_phrase():
    text = ("TEST FIXTURE. Wexil Plonk Limited, having its registered office at registered office 12 Glimby Road, "
            "Snorbury (the “Wexil”), Mubble Inc. (the “Mubble”) and Mr. Zorvex Blimmon (“Adviser”).")
    out, _ = run(text, PEOPLE, addresses=["12 Glimby Road, Snorbury"])
    assert out == ("TEST FIXTURE. Wexil Plonk Limited, having its registered office at registered office [ADDRESS_1] "
                   "(the “Wexil”), Mubble Inc. (the “Mubble”) and Mr. [PERSON_1] (“Adviser”).")


@pytest.mark.parametrize("text, expected", [
    ("TEST FIXTURE. A Wuzzle has a face value of Rupees 7/- each.", "TEST FIXTURE. A Wuzzle has a face value of [AMOUNT] each."),
    ("TEST FIXTURE. Capital is Rs. 7,00,000 (Rs. Seven lacs only).", "TEST FIXTURE. Capital is [AMOUNT] ([AMOUNT])."),
    ("TEST FIXTURE. Sales of two hundred thousand dollars (US$ 200,000).", "TEST FIXTURE. Sales of [AMOUNT] ([AMOUNT])."),
    ("TEST FIXTURE. Debt shall not exceed Rupees Thirty Three Crores.", "TEST FIXTURE. Debt shall not exceed [AMOUNT]."),
    ("TEST FIXTURE. Rent of Rupees Four Hundred Forty-Two and Paise Seven only per month.",
     "TEST FIXTURE. Rent of [AMOUNT] per month."),
    ("TEST FIXTURE. Paid in Indian Rupees equivalent; Rupees Tenders are kept.",
     "TEST FIXTURE. Paid in Indian Rupees equivalent; Rupees Tenders are kept."),
])
def test_amounts_in_words_and_rupees_before_a_figure(text, expected):
    assert run(text)[0] == expected


def test_office_of_business_phrase_is_kept_before_a_tagged_address():
    text = "TEST FIXTURE. Wexil Inc., having its principal office of business at 12 Glimby Road, Snorbury (hereinafter “Wexil”)."
    out, _ = run(text, addresses=["12 Glimby Road, Snorbury"])
    assert out == "TEST FIXTURE. Wexil Inc., having its principal office of business at [ADDRESS_1] (hereinafter “Wexil”)."


def test_place_of_business_is_an_address_phrase():
    out, _ = run("TEST FIXTURE. Wexil Plonk Limited, having a place of business at 12 Glimby Road, Snorbury (“Wexil”).")
    assert out == "TEST FIXTURE. Wexil Plonk Limited, having a place of business at [ADDRESS_1] (“Wexil”)."


def test_age_about_n_years():
    out, _ = run("TEST FIXTURE. Zorvex Blimmon, Age about 61 years, aged around 47 years.", PEOPLE)
    assert out == "TEST FIXTURE. [PERSON_1], Age about [AGE] years, aged around [AGE] years."


def test_label_after_address_phrase_is_kept():
    text = "TEST FIXTURE. Notices go by email to the following email address:\n\nTHE WEXIL PARTIES:\n\nMr. Zorvex Blimmon"
    out, _ = run(text, PEOPLE)
    assert out == "TEST FIXTURE. Notices go by email to the following email address:\n\nTHE WEXIL PARTIES:\n\nMr. [PERSON_1]"


def test_html_to_text():
    html = b"<html><style>p{}</style><p>One&nbsp;two</p><table><tr><td>A</td><td>B</td></tr></table><br>Three</html>"
    assert an.html_to_text(html) == "One two\n\nA B\n\nThree\n"


def test_command_writes_only_inside_raw(tmp_path, monkeypatch):
    raw = tmp_path / "raw"
    raw.mkdir()
    (raw / "FIXTURE-1.html").write_text("<p>TEST FIXTURE. Zorvex Blimmon, aged 40 years, email z@wexil.example.</p>")
    (raw / "lists.json").write_text(json.dumps({"FIXTURE-1": {"people": ["Zorvex Blimmon"], "addresses": []}}))
    monkeypatch.setattr(an, "RAW_DIR", raw)
    an.main(["text", "FIXTURE-1", "--raw-dir", str(raw)])
    an.main(["anonymise", "FIXTURE-1", "--raw-dir", str(raw), "--out", str(raw / "anonymised"), "--lists",
             str(raw / "lists.json")])
    assert (raw / "anonymised" / "FIXTURE-1.txt").read_text() == "TEST FIXTURE. [PERSON_1], aged [AGE] years, email [EMAIL].\n"
    with pytest.raises(SystemExit, match="Refusing to write"):
        an.main(["anonymise", "FIXTURE-1", "--raw-dir", str(raw), "--out", str(tmp_path / "elsewhere")])


def test_name_lists_and_anonymised_text_are_git_ignored():
    for path in (an.LISTS_FILE, an.OUT_DIR / "FIXTURE-1.txt"):
        assert path.is_relative_to(an.RAW_DIR)
        result = subprocess.run(["git", "check-ignore", "-q", str(path)], cwd=common.REPO, check=False)
        assert result.returncode == 0, f"{path} is not git-ignored"
