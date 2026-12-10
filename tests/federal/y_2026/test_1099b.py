import library
import tax_context

YEAR = 2026

form_8949 = library.load_file_module("f8949", YEAR)


def type_answers(monkeypatch, answers):
    """Makes input() return these answers one at a time, in order."""
    remaining = iter(answers)
    asked = []

    def fake_input(prompt=""):
        asked.append(prompt)
        try:
            return next(remaining)
        except StopIteration:
            # A bare StopIteration hides where things went wrong. Show every prompt and the answer it got.
            lines = [f"  {p.strip()!r} -> {a!r}" for p, a in zip(asked, answers)]
            raise AssertionError(
                "The program asked more questions than the test answered.\n"
                + "\n".join(lines)
                + f"\n  {prompt.strip()!r} -> (no answer left)"
            ) from None

    monkeypatch.setattr("builtins.input", fake_input)


def sale(
    proceeds,
    cost_basis,
    corrected_cost_basis=None,
    basis_reported_to_irs=True,
    fees="0",
    accrued_discount="0",
    wash_sale="0",
    fed="0",
    state="0",
    payer="Fidelity",
    description="5 shares of AAPL",
    acquired="01/01/2026",
    sold="06/01/2026",
):
    """The answers for one sale, in the order the program asks for them.

    fees are selling expenses the broker didn't take out of the proceeds (adjustment code E).
    cost_basis is the basis shown in box 1e of the 1099-B.
    Leave corrected_cost_basis as None when box 1e is correct.
    When it is wrong, pass the correct basis:
      - codes A/D (basis_reported_to_irs=True): the program asks for the
        box 1e basis and then the correct one.
      - codes B/E (basis_reported_to_irs=False): the program asks only for
        the correct one, so cost_basis is not typed.
    """
    if corrected_cost_basis is None:
        basis_answers = ["yes", cost_basis]
    elif basis_reported_to_irs:
        basis_answers = ["no", cost_basis, corrected_cost_basis]
    else:
        basis_answers = ["no", corrected_cost_basis]

    return [
        payer,
        description,
        acquired,
        sold,
        proceeds,
        fees,
        *basis_answers,
        accrued_discount,
        wash_sale,
        fed,
        state,
    ]


# ---------- Short-term (codes A, B, C) ----------


def test_short_term_single_sale_with_gain(monkeypatch):
    context = tax_context.tax_context(YEAR)
    type_answers(monkeypatch, ["A"] + sale("3000", "2000") + ["no"])

    form_8949.collect_1099_b_short_term(context)

    assert context.form_8949.short_term_entries["A"] == [
        {
            "description": "5 shares of AAPL",
            "date_acquired": "01/01/2026",
            "date_sold": "06/01/2026",
            "proceeds": 3000,
            "cost_basis": 2000,
            "adjustments": 0,
            "adjustment_code": "",
            "gain": 1000,
            "federal_tax_withheld": 0,
            "state_tax_withheld": 0,
        }
    ]
    assert context.schedule_b.interest_entries == []


def test_short_term_sale_with_loss(monkeypatch):
    context = tax_context.tax_context(YEAR)
    type_answers(monkeypatch, ["A"] + sale("2000", "5000") + ["no"])

    form_8949.collect_1099_b_short_term(context)

    assert context.form_8949.short_term_entries["A"][0]["gain"] == -3000


def test_short_term_wash_sale_adds_back_the_disallowed_loss(monkeypatch):
    # Sold for 3000, bought for 4000 (loss of 1000), but 150 of the loss is a wash sale and not allowed.
    # Gain = 3000 - 4000 + 150 = -850. The 150 is the adjustment, with code W.
    context = tax_context.tax_context(YEAR)
    type_answers(monkeypatch, ["A"] + sale("3000", "4000", wash_sale="150") + ["no"])

    form_8949.collect_1099_b_short_term(context)

    entry = context.form_8949.short_term_entries["A"][0]
    assert entry["gain"] == -850
    assert entry["adjustments"] == 150
    assert entry["adjustment_code"] == "W"


def test_short_term_gain_is_rounded_to_cents(monkeypatch):
    # 3394.24 - 5003.39 is -1609.1499999999996 in floating point. It should be stored as -1609.15.
    context = tax_context.tax_context(YEAR)
    type_answers(monkeypatch, ["A"] + sale("3394.24", "5003.39") + ["no"])

    form_8949.collect_1099_b_short_term(context)

    assert context.form_8949.short_term_entries["A"][0]["gain"] == -1609


def test_short_term_tax_withheld_is_stored(monkeypatch):
    context = tax_context.tax_context(YEAR)
    type_answers(
        monkeypatch, ["A"] + sale("3000", "2000", fed="120.50", state="45") + ["no"]
    )

    form_8949.collect_1099_b_short_term(context)

    entry = context.form_8949.short_term_entries["A"][0]
    assert entry["federal_tax_withheld"] == 121
    assert entry["state_tax_withheld"] == 45


def test_short_term_two_sales_same_code(monkeypatch):
    context = tax_context.tax_context(YEAR)
    type_answers(
        monkeypatch,
        ["A"] + sale("3000", "2000") + ["yes"] + sale("1000", "1500") + ["no"],
    )

    form_8949.collect_1099_b_short_term(context)

    entries = context.form_8949.short_term_entries["A"]
    assert [e["gain"] for e in entries] == [1000, -500]


def test_short_term_two_codes_go_to_the_right_buckets(monkeypatch):
    context = tax_context.tax_context(YEAR)
    type_answers(
        monkeypatch,
        ["A B"] + sale("3000", "2000") + ["no"] + sale("1000", "400") + ["no"],
    )

    form_8949.collect_1099_b_short_term(context)

    assert [e["gain"] for e in context.form_8949.short_term_entries["A"]] == [1000]
    assert [e["gain"] for e in context.form_8949.short_term_entries["B"]] == [600]
    assert context.form_8949.short_term_entries["C"] == []


def test_short_term_no_transactions(monkeypatch):
    # Typing X means none. Nothing else is asked, so there are no further answers to give.
    context = tax_context.tax_context(YEAR)
    type_answers(monkeypatch, ["X"])

    form_8949.collect_1099_b_short_term(context)

    assert context.form_8949.short_term_entries == {"A": [], "B": [], "C": []}


def test_short_term_lowercase_code_is_accepted(monkeypatch):
    context = tax_context.tax_context(YEAR)
    type_answers(monkeypatch, ["a"] + sale("3000", "2000") + ["no"])

    form_8949.collect_1099_b_short_term(context)

    assert len(context.form_8949.short_term_entries["A"]) == 1


def test_short_term_bad_number_asks_the_sale_again(monkeypatch):
    # "abc" for proceeds restarts the sale. The program asks for everything again, and only one entry is stored.
    context = tax_context.tax_context(YEAR)
    bad_sale = ["Fidelity", "5 shares of AAPL", "01/01/2026", "06/01/2026", "abc"]
    type_answers(monkeypatch, ["A"] + bad_sale + sale("3000", "2000") + ["no"])

    form_8949.collect_1099_b_short_term(context)

    entries = context.form_8949.short_term_entries["A"]
    assert len(entries) == 1
    assert entries[0]["gain"] == 1000


def test_short_term_invalid_yes_no_asks_again(monkeypatch):
    context = tax_context.tax_context(YEAR)
    type_answers(monkeypatch, ["A"] + sale("3000", "2000") + ["maybe", "no"])

    form_8949.collect_1099_b_short_term(context)

    assert len(context.form_8949.short_term_entries["A"]) == 1


def test_short_term_invalid_basis_answer_asks_again(monkeypatch):
    # "maybe" to "Is the cost basis in box 1e correct?" is rejected and asked again.
    context = tax_context.tax_context(YEAR)
    answers = sale("3000", "2000")
    basis_question = answers.index("yes")
    answers.insert(basis_question, "maybe")
    type_answers(monkeypatch, ["A"] + answers + ["no"])

    form_8949.collect_1099_b_short_term(context)

    assert context.form_8949.short_term_entries["A"][0]["gain"] == 1000


def test_short_term_code_b_wrong_basis_uses_correct_basis_with_no_adjustment(
    monkeypatch,
):
    # Basis not reported to the IRS: the correct basis goes in column (e), column (g) is 0, code B.
    context = tax_context.tax_context(YEAR)
    type_answers(
        monkeypatch,
        ["B"]
        + sale("3000", "900", corrected_cost_basis="2000", basis_reported_to_irs=False)
        + ["no"],
    )

    form_8949.collect_1099_b_short_term(context)

    entry = context.form_8949.short_term_entries["B"][0]
    assert entry["cost_basis"] == 2000
    assert entry["adjustments"] == 0
    assert entry["adjustment_code"] == "B"
    assert entry["gain"] == 1000


def test_short_term_code_a_wrong_basis_irs_example_4(monkeypatch):
    # Example 4 from the Form 8949 instructions: sold for 1000, 1099-B shows basis 900,
    # correct basis is 100. Column (e) keeps 900, column (g) is +800, gain is 900.
    context = tax_context.tax_context(YEAR)
    type_answers(
        monkeypatch,
        ["A"] + sale("1000", "900", corrected_cost_basis="100") + ["no"],
    )

    form_8949.collect_1099_b_short_term(context)

    entry = context.form_8949.short_term_entries["A"][0]
    assert entry["cost_basis"] == 900
    assert entry["adjustments"] == 800
    assert entry["adjustment_code"] == "B"
    assert entry["gain"] == 900


def test_short_term_accrued_market_discount_goes_to_schedule_b(monkeypatch):
    # Current behavior: accrued market discount is added to Schedule B as interest.
    context = tax_context.tax_context(YEAR)
    type_answers(
        monkeypatch,
        ["A"]
        + sale("3000", "2000", accrued_discount="125.50", payer="Fidelity")
        + ["no"],
    )

    form_8949.collect_1099_b_short_term(context)

    assert context.schedule_b.interest_entries == [
        {
            "payer": "Fidelity",
            "amount": 125.50,
            "bond_interest": 0,
            "early_withdrawal_penalty": 0,
            "federal_tax_withheld": 0,
            "tax_exempt_interest": 0,
        }
    ]
    assert len(context.form_8949.short_term_entries["A"]) == 1


# ---------- Long-term (codes D, E, F) ----------


def test_long_term_single_sale_with_gain(monkeypatch):
    context = tax_context.tax_context(YEAR)
    type_answers(
        monkeypatch, ["D"] + sale("5050", "2033", acquired="03/15/2023") + ["no"]
    )

    form_8949.collect_1099_b_long_term(context)

    assert context.form_8949.long_term_entries["D"] == [
        {
            "description": "5 shares of AAPL",
            "date_acquired": "03/15/2023",
            "date_sold": "06/01/2026",
            "proceeds": 5050,
            "cost_basis": 2033,
            "adjustments": 0,
            "adjustment_code": "",
            "gain": 3017,
            "federal_tax_withheld": 0,
            "state_tax_withheld": 0,
        }
    ]
    assert context.form_8949.short_term_entries == {"A": [], "B": [], "C": []}


def test_long_term_wash_sale(monkeypatch):
    context = tax_context.tax_context(YEAR)
    type_answers(monkeypatch, ["E"] + sale("3000", "4000", wash_sale="150") + ["no"])

    form_8949.collect_1099_b_long_term(context)

    entry = context.form_8949.long_term_entries["E"][0]
    assert entry["gain"] == -850
    assert entry["adjustments"] == 150
    assert entry["adjustment_code"] == "W"


def test_long_term_three_codes_go_to_the_right_buckets(monkeypatch):
    context = tax_context.tax_context(YEAR)
    type_answers(
        monkeypatch,
        ["D E F"]
        + sale("3000", "2000")
        + ["no"]
        + sale("1000", "400")
        + ["no"]
        + sale("500", "800")
        + ["no"],
    )

    form_8949.collect_1099_b_long_term(context)

    assert [e["gain"] for e in context.form_8949.long_term_entries["D"]] == [1000]
    assert [e["gain"] for e in context.form_8949.long_term_entries["E"]] == [600]
    assert [e["gain"] for e in context.form_8949.long_term_entries["F"]] == [-300]


def test_long_term_code_e_wrong_basis_uses_correct_basis_with_no_adjustment(
    monkeypatch,
):
    context = tax_context.tax_context(YEAR)
    type_answers(
        monkeypatch,
        ["E"]
        + sale("3000", "900", corrected_cost_basis="2000", basis_reported_to_irs=False)
        + ["no"],
    )

    form_8949.collect_1099_b_long_term(context)

    entry = context.form_8949.long_term_entries["E"][0]
    assert entry["cost_basis"] == 2000
    assert entry["adjustments"] == 0
    assert entry["adjustment_code"] == "B"
    assert entry["gain"] == 1000


def test_long_term_no_transactions(monkeypatch):
    context = tax_context.tax_context(YEAR)
    type_answers(monkeypatch, ["X"])

    form_8949.collect_1099_b_long_term(context)

    assert context.form_8949.long_term_entries == {"D": [], "E": [], "F": []}


def test_long_term_accrued_market_discount_goes_to_schedule_b(monkeypatch):
    context = tax_context.tax_context(YEAR)
    type_answers(
        monkeypatch, ["D"] + sale("3000", "2000", accrued_discount="80") + ["no"]
    )

    form_8949.collect_1099_b_long_term(context)

    assert [e["amount"] for e in context.schedule_b.interest_entries] == [80]


# ---------- Fees the broker didn't take out of the proceeds (adjustment code E) ----------
# Column (g) gets the fees as a negative number, which lowers the gain.


def test_short_term_fees_get_code_e(monkeypatch):
    # 3000 - 2000 - 50 fees = 950
    context = tax_context.tax_context(YEAR)
    type_answers(monkeypatch, ["A"] + sale("3000", "2000", fees="50") + ["no"])

    form_8949.collect_1099_b_short_term(context)

    entry = context.form_8949.short_term_entries["A"][0]
    assert entry["proceeds"] == 3000  # the fees don't change column (d)
    assert entry["cost_basis"] == 2000  # or column (e)
    assert entry["adjustment_code"] == "E"
    assert entry["adjustments"] == -50
    assert entry["gain"] == 950


def test_short_term_fees_are_rounded(monkeypatch):
    context = tax_context.tax_context(YEAR)
    type_answers(monkeypatch, ["A"] + sale("3000", "2000", fees="49.50") + ["no"])

    form_8949.collect_1099_b_short_term(context)

    entry = context.form_8949.short_term_entries["A"][0]
    assert entry["adjustments"] == -50
    assert entry["gain"] == 950


def test_short_term_no_fees_means_no_code_e(monkeypatch):
    context = tax_context.tax_context(YEAR)
    type_answers(monkeypatch, ["A"] + sale("3000", "2000", fees="0") + ["no"])

    form_8949.collect_1099_b_short_term(context)

    entry = context.form_8949.short_term_entries["A"][0]
    assert entry["adjustment_code"] == ""
    assert entry["adjustments"] == 0


def test_short_term_fees_and_wash_sale_get_code_ew(monkeypatch):
    # 3000 - 4000 - 40 fees + 150 wash sale = -890. Codes go in alphabetical order: E then W.
    context = tax_context.tax_context(YEAR)
    type_answers(
        monkeypatch,
        ["A"] + sale("3000", "4000", fees="40", wash_sale="150") + ["no"],
    )

    form_8949.collect_1099_b_short_term(context)

    entry = context.form_8949.short_term_entries["A"][0]
    assert entry["adjustment_code"] == "EW"
    assert entry["adjustments"] == 110
    assert entry["gain"] == -890


def test_short_term_code_b_wrong_basis_and_fees_get_code_be(monkeypatch):
    # Box B, correct basis 1200 goes in column (e). 2000 - 1200 - 30 fees = 770.
    context = tax_context.tax_context(YEAR)
    type_answers(
        monkeypatch,
        ["B"]
        + sale(
            "2000",
            "500",
            corrected_cost_basis="1200",
            basis_reported_to_irs=False,
            fees="30",
        )
        + ["no"],
    )

    form_8949.collect_1099_b_short_term(context)

    entry = context.form_8949.short_term_entries["B"][0]
    assert entry["cost_basis"] == 1200
    assert entry["adjustment_code"] == "BE"
    assert entry["adjustments"] == -30
    assert entry["gain"] == 770


def test_long_term_fees_get_code_e(monkeypatch):
    # 8000 - 5000 - 25 fees = 2975
    context = tax_context.tax_context(YEAR)
    type_answers(
        monkeypatch,
        ["D"] + sale("8000", "5000", fees="25", acquired="01/01/2023") + ["no"],
    )

    form_8949.collect_1099_b_long_term(context)

    entry = context.form_8949.long_term_entries["D"][0]
    assert entry["adjustment_code"] == "E"
    assert entry["adjustments"] == -25
    assert entry["gain"] == 2975


def test_long_term_wrong_basis_fees_and_wash_sale_get_code_bew(monkeypatch):
    # Box D: box 1e 8000, correct 9000 -> worksheet line 3 = 1000 -> -1000.
    # Fees 60 -> -60. Wash sale 500 -> +500. Column (g) = -560.
    # 7000 - 8000 - 560 = -1560, the same as 7000 - 9000 - 60 + 500.
    context = tax_context.tax_context(YEAR)
    type_answers(
        monkeypatch,
        ["D"]
        + sale(
            "7000",
            "8000",
            corrected_cost_basis="9000",
            fees="60",
            wash_sale="500",
            acquired="01/01/2023",
        )
        + ["no"],
    )

    form_8949.collect_1099_b_long_term(context)

    entry = context.form_8949.long_term_entries["D"][0]
    assert entry["cost_basis"] == 8000
    assert entry["adjustment_code"] == "BEW"
    assert entry["adjustments"] == -560
    assert entry["gain"] == -1560
