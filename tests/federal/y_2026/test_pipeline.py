import glob
import json
import os
import warnings

import library
import main
import tax_context

YEAR = 2026
TAX_YEAR = library.load_file_module("constants", YEAR)

form_8949 = library.load_file_module("f8949", YEAR)
schedule_b = library.load_file_module("schedule_b", YEAR)
schedule_d = library.load_file_module("schedule_d", YEAR)


def read_worksheet(name):
    with open(os.path.join(library.get_data_dir(), f"{name}_{YEAR}.json")) as f:
        return json.load(f)


def form_8949_pages():
    """Names of the Form 8949 pages that were written to the (temp) data directory."""
    pattern = f"{library.get_data_dir()}/{YEAR}/federal/form_8949_*.pdf"
    return sorted(os.path.basename(p) for p in glob.glob(pattern))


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


ZERO_PRIOR = {
    "form_1040_line_15": 0,
    "schedule_d_line_7": 0,
    "schedule_d_line_15": 0,
    "schedule_d_line_16": 0,
    "schedule_d_line_21": 0,
}


def test_typed_interest_and_dividends_reach_the_schedule_b_totals(monkeypatch):
    context = tax_context.tax_context(YEAR)
    type_answers(
        monkeypatch,
        [
            "",
            "Chase",
            "1000.60",
            "0",
            "300",
            "0",
            "0",
            "no",  # 1099-INT
            "",
            "Fidelity",
            "400",
            "250",
            "100",
            "50",
            "0",
            "0",
            "no",  # 1099-DIV
        ],
    )

    schedule_b.collect_1099_int(context)
    schedule_b.collect_1099_div(context)
    schedule_b.aggregate_schedule_b(context)

    assert context.schedule_b.taxable_interest == 1301  # 1000.60 + 300 = 1300.60
    assert context.schedule_b.interest_on_savings_bonds == 300
    assert context.schedule_b.ordinary_dividends == 400
    assert context.schedule_b.qualified_dividends == 250
    assert context.schedule_b.cap_gain_distributions == 100
    assert context.schedule_b.unrecaptured_sec_1250_gain == 50


def test_typed_sales_reach_schedule_d(monkeypatch):
    # Short-term sale with a 1000 gain, long-term sale with a 3000 gain, 200 of capital gain distributions.
    context = tax_context.tax_context(YEAR)
    type_answers(
        monkeypatch,
        [
            "A",
            "Fidelity",
            "AAPL",
            "01/01/2026",
            "06/01/2026",
            "3000",
            "0",
            "yes",
            "2000",
            "0",
            "0",
            "0",
            "0",
            "no",
            "D",
            "Fidelity",
            "MSFT",
            "01/01/2024",
            "06/01/2026",
            "8000",
            "0",
            "yes",
            "5000",
            "0",
            "0",
            "0",
            "0",
            "no",
            "",
            "Fidelity",
            "0",
            "0",
            "200",
            "0",
            "0",
            "0",
            "no",
        ],
    )

    form_8949.collect_1099_b_short_term(context)
    form_8949.collect_1099_b_long_term(context)
    schedule_b.collect_1099_div(context)
    schedule_b.aggregate_schedule_b(context)
    schedule_d.aggregate_schedule_d(context, ZERO_PRIOR)

    assert context.schedule_d.net_short_term_gain_loss == 1000
    assert context.schedule_d.capital_gain_distributions == 200
    assert context.schedule_d.net_long_term_gain_loss == 3200  # 3000 + 200
    assert context.schedule_d.line_16 == 4200
    assert context.form_1040.line_7a == 4200
    assert context.schedule_d.line_20 is True


def test_typed_box_2b_reaches_the_1250_worksheet(monkeypatch):
    # A 5000 long-term gain, and a 1099-DIV with 500 in box 2b (unrecaptured section 1250 gain).
    context = tax_context.tax_context(YEAR)
    type_answers(
        monkeypatch,
        [
            "D",
            "Fidelity",
            "VNQ",
            "01/01/2024",
            "06/01/2026",
            "8000",
            "0",
            "yes",
            "3000",
            "0",
            "0",
            "0",
            "0",
            "no",
            "",
            "Fidelity",
            "0",
            "0",
            "0",
            "500",
            "0",
            "0",
            "no",
        ],
    )

    form_8949.collect_1099_b_long_term(context)
    schedule_b.collect_1099_div(context)
    schedule_b.aggregate_schedule_b(context)

    schedule_d.aggregate_schedule_d(context, ZERO_PRIOR)

    assert context.schedule_d.line_17 is True
    assert context.schedule_d.unrecaptured_section_1250_gain == 500
    assert context.schedule_d.line_20 is False


def test_typed_accrued_market_discount_reaches_schedule_b_interest(monkeypatch):
    context = tax_context.tax_context(YEAR)
    type_answers(
        monkeypatch,
        [
            "A",
            "Fidelity",
            "BOND",
            "01/01/2026",
            "06/01/2026",
            "3000",
            "0",
            "yes",
            "2000",
            "125.50",
            "0",
            "0",
            "0",
            "no",
        ],
    )

    form_8949.collect_1099_b_short_term(context)
    schedule_b.aggregate_schedule_b(context)

    assert context.schedule_b.taxable_interest == 126  # 125.50 rounds to 126


# ======================= Whole program: main.main() from typed answers =======================
def run_main(monkeypatch, answers, prior=ZERO_PRIOR):
    library.save_tax_return(YEAR - 1, prior)
    type_answers(monkeypatch, answers)
    main.main()


def saved_return():
    return library.load_prior_year_return(YEAR + 1)  # reads tax_return_<YEAR>.json


def test_main_wages_only_refund_all_sent_to_taxpayer(monkeypatch):
    # 60000 wages, 6000 withheld. Tax 5023, refund 977. All of it sent to the taxpayer.
    run_main(
        monkeypatch,
        [
            str(YEAR),
            "single",
            "60000",
            "6000",
            "no",  # W-2
            "n",
            "n",  # no 1099-INT, no 1099-DIV
            "X",
            "X",  # no short-term, no long-term sales
            "977",
            "0",  # refund sent to taxpayer, applied to next year's estimated tax
        ],
    )

    saved = saved_return()
    assert saved["form_1040_line_15"] == 43900
    assert saved["schedule_d_line_7"] == 0
    assert saved["schedule_d_line_15"] == 0
    assert saved["schedule_d_line_16"] == 0
    assert saved["schedule_d_line_21"] == 0


def test_main_refund_split_after_a_wrong_first_attempt(monkeypatch, capsys):
    # First pair adds to 1077, not 977, so the program asks again. Second pair is 677 + 300 = 977.
    run_main(
        monkeypatch,
        [
            str(YEAR),
            "single",
            "60000",
            "6000",
            "no",
            "n",
            "n",
            "X",
            "X",
            "977",
            "100",
            "677",
            "300",
        ],
    )

    assert "must add up to $977" in capsys.readouterr().out


def test_main_amount_owed_asks_no_refund_questions(monkeypatch):
    # 60000 wages, 3000 withheld. Tax 5023, owes 2023. There are no refund prompts, so no extra answers are given.
    # If the program asked anything more, type_answers would run out and raise StopIteration.
    run_main(
        monkeypatch,
        [
            str(YEAR),
            "single",
            "60000",
            "3000",
            "no",
            "n",
            "n",
            "X",
            "X",
        ],
    )

    assert saved_return()["form_1040_line_15"] == 43900


def test_main_with_interest_dividends_and_a_sale_reaches_the_form(monkeypatch):
    # Wages 60000 (5000 withheld), interest 1000 (20 withheld), dividends 500 of which 300 qualified (10 withheld),
    # one long-term sale with a 5000 gain.
    # Income 66500, taxable 50400. Qualified Dividends worksheet gives tax 5310 (the tax table would be 5806).
    # Paid in: 5000 + 20 + 10 = 5030. Owes 280 -> no refund questions.
    run_main(
        monkeypatch,
        [
            str(YEAR),
            "single",
            "60000",
            "5000",
            "no",
            "",
            "Chase",
            "1000",
            "0",
            "0",
            "20",
            "0",
            "no",  # 1099-INT
            "",
            "Fidelity",
            "500",
            "300",
            "0",
            "0",
            "10",
            "0",
            "no",  # 1099-DIV
            "X",  # no short-term
            "D",
            "Fidelity",
            "MSFT",
            "01/01/2024",
            "06/01/2026",
            "8000",
            "0",
            "yes",
            "3000",
            "0",
            "0",
            "0",
            "0",
            "no",
        ],
    )

    saved = saved_return()
    assert saved["form_1040_line_15"] == 50400
    assert saved["schedule_d_line_7"] == 0
    assert saved["schedule_d_line_15"] == 5000
    assert saved["schedule_d_line_16"] == 5000
    assert saved["schedule_d_line_21"] == 0
    assert form_8949_pages() == ["form_8949_0_0.pdf"]


def test_main_unsupported_year_asks_again(monkeypatch):
    run_main(
        monkeypatch,
        [
            "1999",
            str(YEAR),
            "single",
            "60000",
            "3000",
            "no",
            "n",
            "n",
            "X",
            "X",
        ],
    )

    assert saved_return()["form_1040_line_15"] == 43900


def test_main_saves_negative_taxable_income_for_next_years_carryover_worksheet(
    monkeypatch,
):
    # 10000 wages is 6100 less than the standard deduction. The form shows 0 on line 15, but next year's carryover
    # worksheet needs the real figure (-6100). schedule_d.py checks form_1040_line_15 < 0, which can never happen
    # if the floored line 15 is what gets saved. Withheld 500 -> refund 500, all sent to the taxpayer.
    run_main(
        monkeypatch,
        [
            str(YEAR),
            "single",
            "10000",
            "500",
            "no",
            "n",
            "n",
            "X",
            "X",
            "500",
            "0",
        ],
    )

    assert saved_return()["form_1040_line_15"] == -6100


def test_main_with_interest_and_dividends_over_1500_each(monkeypatch):
    # Interest (2000 + 4452.32 = 6452) and ordinary dividends (1800 + 15000 = 16800) are both over 1500, so
    # Schedule B is filed along with the 1040.
    # Income: 60000 + 6452 + 16800 = 83252. Taxable income: 83252 - 16100 = 67152. Nothing withheld, so tax is owed
    # and there are no refund questions.
    run_main(
        monkeypatch,
        [
            str(YEAR),
            "single",
            "60000",
            "0",
            "no",  # W-2
            "",
            "Chase",
            "2000",
            "0",
            "0",
            "0",
            "0",
            "yes",  # 1099-INT: box 1 = 2000
            "Capital One",
            "4452.32",
            "0",
            "0",
            "0",
            "0",
            "no",  # 1099-INT: box 1 = 4452.32
            "",
            "Fidelity",
            "1800",
            "0",
            "0",
            "0",
            "0",
            "0",
            "yes",  # 1099-DIV: box 1a = 1800
            "Vanguard",
            "15000",
            "0",
            "0",
            "0",
            "0",
            "0",
            "no",  # 1099-DIV: box 1a = 15000
            "X",
            "X",  # no sales
        ],
    )

    saved = saved_return()
    assert saved["form_1040_line_15"] == 67152
    assert saved["schedule_d_line_16"] == 0


def test_main_with_short_term_sales_long_term_sales(monkeypatch):
    run_main(
        monkeypatch,
        [
            str(YEAR),
            "single",
            "60000",
            "5000",
            "no",
            "n",
            "n",
            "A",
            "Fidelity",
            "5000 shares of AAPL",
            "06/10/2026",
            "12/31/2026",
            "5235.52",
            "0",
            "yes",
            "2234.13",
            "0",
            "301.23",
            "0",
            "0",
            "yes",  # short-term
            "Fidelity",
            "300 shares of GOOGL",
            "11/01/2026",
            "11/30/2026",
            "15000",
            "0",
            "yes",
            "14523.54",
            "0",
            "0",
            "0",
            "0",
            "no",
            "D",
            "Fidelity",
            "5000 shares of MSFT",
            "01/01/2024",
            "06/01/2026",
            "8000",
            "0",
            "yes",
            "3000",
            "0",
            "0",
            "0",
            "0",
            "yes",  # Long-term
            "Vanguard",
            "20000 shares of VOO",
            "04/05/2023",
            "10/23/2026",
            "53233.52",
            "0",
            "yes",
            "23000.33",
            "0",
            "2000",
            "0",
            "0",
            "no",
        ],
    )

    saved = saved_return()
    assert saved["form_1040_line_15"] == 84913
    assert saved["schedule_d_line_7"] == 3779
    assert saved["schedule_d_line_15"] == 37234
    assert saved["schedule_d_line_16"] == 41013
    assert saved["schedule_d_line_21"] == 0


def test_main_with_multiple_form_8949_forms(monkeypatch):
    run_main(
        monkeypatch,
        [
            str(YEAR),
            "single",
            "60000",
            "5000",
            "no",
            "n",
            "n",
            "A",
            "Fidelity",
            "5000 shares of AAPL",
            "06/10/2026",
            "12/31/2026",
            "5235.52",
            "0",
            "yes",
            "2234.13",
            "0",
            "0",
            "0",
            "0",
            "yes",  # short-term
            "Fidelity",
            "300 shares of GOOGL",
            "11/01/2026",
            "11/30/2026",
            "15000",
            "0",
            "yes",
            "14523.54",
            "0",
            "0",
            "0",
            "0",
            "yes",
            "Fidelity",
            "300 shares of GOOGL",
            "11/01/2026",
            "11/30/2026",
            "15000",
            "0",
            "yes",
            "14523.54",
            "0",
            "0",
            "0",
            "0",
            "yes",
            "Fidelity",
            "300 shares of GOOGL",
            "11/01/2026",
            "11/30/2026",
            "15000",
            "0",
            "yes",
            "14523.54",
            "0",
            "0",
            "0",
            "0",
            "yes",
            "Fidelity",
            "300 shares of GOOGL",
            "11/01/2026",
            "11/30/2026",
            "15000",
            "0",
            "yes",
            "14523.54",
            "0",
            "0",
            "0",
            "0",
            "yes",
            "Fidelity",
            "300 shares of GOOGL",
            "11/01/2026",
            "11/30/2026",
            "15000",
            "0",
            "yes",
            "14523.54",
            "0",
            "0",
            "0",
            "0",
            "yes",
            "Fidelity",
            "300 shares of GOOGL",
            "11/01/2026",
            "11/30/2026",
            "15000",
            "0",
            "yes",
            "14523.54",
            "0",
            "0",
            "0",
            "0",
            "yes",
            "Fidelity",
            "300 shares of GOOGL",
            "11/01/2026",
            "11/30/2026",
            "15000",
            "0",
            "yes",
            "14523.54",
            "0",
            "0",
            "0",
            "0",
            "yes",
            "Fidelity",
            "300 shares of GOOGL",
            "11/01/2026",
            "11/30/2026",
            "15000",
            "0",
            "yes",
            "14523.54",
            "0",
            "0",
            "0",
            "0",
            "yes",
            "Fidelity",
            "300 shares of GOOGL",
            "11/01/2026",
            "11/30/2026",
            "15000",
            "0",
            "yes",
            "14523.54",
            "0",
            "0",
            "0",
            "0",
            "yes",
            "Fidelity",
            "300 shares of GOOGL",
            "11/01/2026",
            "11/30/2026",
            "15000",
            "0",
            "yes",
            "14523.54",
            "0",
            "0",
            "0",
            "0",
            "yes",
            "Fidelity",
            "300 shares of GOOGL",
            "11/01/2026",
            "11/30/2026",
            "15000",
            "0",
            "yes",
            "14523.54",
            "0",
            "0",
            "0",
            "0",
            "yes",
            "Fidelity",
            "300 shares of GOOGL",
            "11/01/2026",
            "11/30/2026",
            "15000",
            "0",
            "yes",
            "14523.54",
            "0",
            "0",
            "0",
            "0",
            "no",
            "D",
            "Fidelity",
            "5000 shares of MSFT",
            "01/01/2024",
            "06/01/2026",
            "8000",
            "0",
            "yes",
            "3000",
            "0",
            "0",
            "0",
            "0",
            "yes",  # Long-term
            "Vanguard",
            "20000 shares of VOO",
            "04/05/2023",
            "10/23/2026",
            "53233.52",
            "0",
            "yes",
            "23000.33",
            "0",
            "0",
            "0",
            "0",
            "yes",
            "Vanguard",
            "20000 shares of VOO",
            "04/05/2023",
            "10/23/2026",
            "53233.52",
            "0",
            "yes",
            "23000.33",
            "0",
            "0",
            "0",
            "0",
            "yes",
            "Vanguard",
            "20000 shares of VOO",
            "04/05/2023",
            "10/23/2026",
            "53233.52",
            "0",
            "yes",
            "23000.33",
            "0",
            "0",
            "0",
            "0",
            "yes",
            "Vanguard",
            "20000 shares of VOO",
            "04/05/2023",
            "10/23/2026",
            "53233.52",
            "0",
            "yes",
            "23000.33",
            "0",
            "0",
            "0",
            "0",
            "yes",
            "Vanguard",
            "20000 shares of VOO",
            "04/05/2023",
            "10/23/2026",
            "53233.52",
            "0",
            "yes",
            "23000.33",
            "0",
            "0",
            "0",
            "0",
            "yes",
            "Vanguard",
            "20000 shares of VOO",
            "04/05/2023",
            "10/23/2026",
            "53233.52",
            "0",
            "yes",
            "23000.33",
            "0",
            "0",
            "0",
            "0",
            "yes",
            "Vanguard",
            "20000 shares of VOO",
            "04/05/2023",
            "10/23/2026",
            "53233.52",
            "0",
            "yes",
            "23000.33",
            "0",
            "0",
            "0",
            "0",
            "yes",
            "Vanguard",
            "20000 shares of VOO",
            "04/05/2023",
            "10/23/2026",
            "53233.52",
            "0",
            "yes",
            "23000.33",
            "0",
            "0",
            "0",
            "0",
            "yes",
            "Vanguard",
            "20000 shares of VOO",
            "04/05/2023",
            "10/23/2026",
            "53233.52",
            "0",
            "yes",
            "23000.33",
            "0",
            "0",
            "0",
            "0",
            "yes",
            "Vanguard",
            "20000 shares of VOO",
            "04/05/2023",
            "10/23/2026",
            "53233.52",
            "0",
            "yes",
            "23000.33",
            "0",
            "0",
            "0",
            "0",
            "yes",
            "Vanguard",
            "20000 shares of VOO",
            "04/05/2023",
            "10/23/2026",
            "53233.52",
            "0",
            "yes",
            "23000.33",
            "0",
            "0",
            "0",
            "0",
            "yes",
            "Vanguard",
            "20000 shares of VOO",
            "04/05/2023",
            "10/23/2026",
            "53233.52",
            "0",
            "yes",
            "23000.33",
            "0",
            "0",
            "0",
            "0",
            "yes",
            "Vanguard",
            "20000 shares of VOO",
            "04/05/2023",
            "10/23/2026",
            "53233.52",
            "0",
            "yes",
            "23000.33",
            "0",
            "0",
            "0",
            "0",
            "no",
        ],
    )

    saved = saved_return()
    assert saved["form_1040_line_15"] == 450656
    assert saved["schedule_d_line_7"] == 8714
    assert saved["schedule_d_line_15"] == 398042
    assert saved["schedule_d_line_16"] == 406756
    assert saved["schedule_d_line_21"] == 0
    assert form_8949_pages() == ["form_8949_0_0.pdf", "form_8949_0_1.pdf"]


# Test form 8949 multiple short and long term codes where some codes have more than 11 entries so it requires continuation page
def test_main_with_multiple_codes_forms(monkeypatch):
    run_main(
        monkeypatch,
        [
            str(YEAR),
            "single",
            "60000",
            "5000",
            "no",
            "n",
            "n",
            "A B",
            "Fidelity",
            "5000 shares of AAPL",
            "06/10/2026",
            "12/31/2026",
            "0",
            "0",
            "yes",
            "2234.13",
            "0",
            "0",
            "0",
            "0",
            "yes",  # short-term
            "Fidelity",
            "300 shares of GOOGL",
            "11/01/2026",
            "11/30/2026",
            "15000",
            "0",
            "yes",
            "14523.54",
            "0",
            "0",
            "0",
            "0",
            "yes",
            "Fidelity",
            "300 shares of GOOGL",
            "11/01/2026",
            "11/30/2026",
            "15000",
            "0",
            "yes",
            "14523.54",
            "0",
            "0",
            "0",
            "0",
            "yes",
            "Fidelity",
            "300 shares of GOOGL",
            "11/01/2026",
            "11/30/2026",
            "15000",
            "0",
            "yes",
            "14523.54",
            "0",
            "0",
            "0",
            "0",
            "yes",
            "Fidelity",
            "300 shares of GOOGL",
            "11/01/2026",
            "11/30/2026",
            "15000",
            "0",
            "yes",
            "14523.54",
            "0",
            "0",
            "0",
            "0",
            "yes",
            "Fidelity",
            "300 shares of GOOGL",
            "11/01/2026",
            "11/30/2026",
            "15000",
            "0",
            "yes",
            "14523.54",
            "0",
            "0",
            "0",
            "0",
            "yes",
            "Fidelity",
            "300 shares of GOOGL",
            "11/01/2026",
            "11/30/2026",
            "15000",
            "0",
            "yes",
            "14523.54",
            "0",
            "0",
            "0",
            "0",
            "yes",
            "Fidelity",
            "300 shares of GOOGL",
            "11/01/2026",
            "11/30/2026",
            "15000",
            "0",
            "yes",
            "14523.54",
            "0",
            "0",
            "0",
            "0",
            "yes",
            "Fidelity",
            "300 shares of GOOGL",
            "11/01/2026",
            "11/30/2026",
            "15000",
            "0",
            "yes",
            "14523.54",
            "0",
            "0",
            "0",
            "0",
            "yes",
            "Fidelity",
            "300 shares of GOOGL",
            "11/01/2026",
            "11/30/2026",
            "15000",
            "0",
            "yes",
            "14523.54",
            "0",
            "0",
            "0",
            "0",
            "yes",
            "Fidelity",
            "300 shares of GOOGL",
            "11/01/2026",
            "11/30/2026",
            "15000",
            "0",
            "yes",
            "14523.54",
            "0",
            "0",
            "0",
            "0",
            "yes",
            "Fidelity",
            "300 shares of GOOGL",
            "11/01/2026",
            "11/30/2026",
            "15000",
            "0",
            "yes",
            "14523.54",
            "0",
            "0",
            "0",
            "0",
            "yes",
            "Fidelity",
            "300 shares of GOOGL",
            "11/01/2026",
            "11/30/2026",
            "15000",
            "0",
            "yes",
            "14523.54",
            "0",
            "0",
            "0",
            "0",
            "no",
            "Fidelity",
            "300 shares of GOOGL",
            "11/01/2026",
            "11/30/2026",
            "15000",
            "0",
            "yes",
            "14523.54",
            "0",
            "0",
            "0",
            "0",
            "yes",
            "Fidelity",
            "300 shares of GOOGL",
            "11/01/2026",
            "11/30/2026",
            "15000",
            "0",
            "yes",
            "14523.54",
            "0",
            "0",
            "0",
            "0",
            "yes",
            "Fidelity",
            "300 shares of GOOGL",
            "11/01/2026",
            "11/30/2026",
            "15000",
            "0",
            "yes",
            "14523.54",
            "0",
            "0",
            "0",
            "0",
            "yes",
            "Fidelity",
            "300 shares of GOOGL",
            "11/01/2026",
            "11/30/2026",
            "15000",
            "0",
            "yes",
            "14523.54",
            "0",
            "0",
            "0",
            "0",
            "no",
            "D E F",
            "Fidelity",
            "5000 shares of MSFT",
            "01/01/2024",
            "06/01/2026",
            "8000",
            "0",
            "yes",
            "3000",
            "0",
            "0",
            "0",
            "0",
            "yes",  # Long-term
            "Vanguard",
            "20000 shares of VOO",
            "04/05/2023",
            "10/23/2026",
            "53233.52",
            "0",
            "yes",
            "23000.33",
            "0",
            "0",
            "0",
            "0",
            "yes",
            "Vanguard",
            "20000 shares of VOO",
            "04/05/2023",
            "10/23/2026",
            "53233.52",
            "0",
            "yes",
            "23000.33",
            "0",
            "0",
            "0",
            "0",
            "no",
            "Vanguard",
            "20000 shares of VOO",
            "04/05/2023",
            "10/23/2026",
            "53233.52",
            "0",
            "yes",
            "23000.33",
            "0",
            "0",
            "0",
            "0",
            "yes",
            "Vanguard",
            "20000 shares of VOO",
            "04/05/2023",
            "10/23/2026",
            "53233.52",
            "0",
            "yes",
            "23000.33",
            "0",
            "0",
            "0",
            "0",
            "yes",
            "Vanguard",
            "20000 shares of VOO",
            "04/05/2023",
            "10/23/2026",
            "53233.52",
            "0",
            "yes",
            "23000.33",
            "0",
            "0",
            "0",
            "0",
            "yes",
            "Vanguard",
            "20000 shares of VOO",
            "04/05/2023",
            "10/23/2026",
            "53233.52",
            "0",
            "yes",
            "23000.33",
            "0",
            "0",
            "0",
            "0",
            "yes",
            "Vanguard",
            "20000 shares of VOO",
            "04/05/2023",
            "10/23/2026",
            "53233.52",
            "0",
            "yes",
            "23000.33",
            "0",
            "0",
            "0",
            "0",
            "yes",
            "Vanguard",
            "20000 shares of VOO",
            "04/05/2023",
            "10/23/2026",
            "53233.52",
            "0",
            "yes",
            "23000.33",
            "0",
            "0",
            "0",
            "0",
            "yes",
            "Vanguard",
            "20000 shares of VOO",
            "04/05/2023",
            "10/23/2026",
            "53233.52",
            "0",
            "yes",
            "23000.33",
            "0",
            "0",
            "0",
            "0",
            "yes",
            "Vanguard",
            "20000 shares of VOO",
            "04/05/2023",
            "10/23/2026",
            "53233.52",
            "0",
            "yes",
            "23000.33",
            "0",
            "0",
            "0",
            "0",
            "yes",
            "Vanguard",
            "20000 shares of VOO",
            "04/05/2023",
            "10/23/2026",
            "53233.52",
            "0",
            "yes",
            "23000.33",
            "0",
            "0",
            "0",
            "0",
            "yes",
            "Vanguard",
            "20000 shares of VOO",
            "04/05/2023",
            "10/23/2026",
            "53233.52",
            "0",
            "yes",
            "23000.33",
            "0",
            "0",
            "0",
            "0",
            "yes",
            "Vanguard",
            "20000 shares of VOO",
            "04/05/2023",
            "10/23/2026",
            "53233.52",
            "0",
            "yes",
            "23000.33",
            "0",
            "0",
            "0",
            "0",
            "yes",
            "Vanguard",
            "20000 shares of VOO",
            "04/05/2023",
            "10/23/2026",
            "53233.52",
            "0",
            "yes",
            "23000.33",
            "0",
            "0",
            "0",
            "0",
            "yes",
            "Vanguard",
            "20000 shares of VOO",
            "04/05/2023",
            "10/23/2026",
            "53233.52",
            "0",
            "yes",
            "23000.33",
            "0",
            "0",
            "0",
            "0",
            "no",
            "Vanguard",
            "20000 shares of VOO",
            "04/05/2023",
            "10/23/2026",
            "53233.52",
            "0",
            "yes",
            "23000.33",
            "0",
            "0",
            "0",
            "0",
            "yes",
            "Vanguard",
            "20000 shares of VOO",
            "04/05/2023",
            "10/23/2026",
            "53233.52",
            "0",
            "yes",
            "23000.33",
            "0",
            "0",
            "0",
            "0",
            "yes",
            "Vanguard",
            "20000 shares of VOO",
            "04/05/2023",
            "10/23/2026",
            "53233.52",
            "0",
            "yes",
            "23000.33",
            "0",
            "0",
            "0",
            "0",
            "yes",
            "Vanguard",
            "20000 shares of VOO",
            "04/05/2023",
            "10/23/2026",
            "53233.52",
            "0",
            "yes",
            "23000.33",
            "0",
            "0",
            "0",
            "0",
            "yes",
            "Vanguard",
            "20000 shares of VOO",
            "04/05/2023",
            "10/23/2026",
            "53233.52",
            "0",
            "yes",
            "23000.33",
            "0",
            "0",
            "0",
            "0",
            "no",
        ],
    )

    saved = saved_return()
    assert saved["form_1040_line_15"] == 658962
    assert saved["schedule_d_line_7"] == 5382
    assert saved["schedule_d_line_15"] == 609680
    assert saved["schedule_d_line_16"] == 615062
    assert saved["schedule_d_line_21"] == 0
    assert form_8949_pages() == [
        "form_8949_0_0.pdf",
        "form_8949_0_1.pdf",
        "form_8949_1_0.pdf",
        "form_8949_1_1.pdf",
        "form_8949_2_0.pdf",
    ]


def test_main_with_scattered_losses_and_carryover_making_a_net_capital_loss(
    monkeypatch,
):
    # Last year: taxable income 50000, ST loss 5000, LT loss 6000, total 11000, only 3000 deducted.
    # Same prior year as test_carryover_worksheet_short_and_long_term_losses in test_schedule_d.py.
    # Carryover worksheet by hand: l4=3000, l5=5000, l7=3000, l8=2000 (short-term carryover);
    #                              l9=6000, l11=0, l13=6000 (long-term carryover).
    prior = {
        "form_1040_line_15": 50000,
        "schedule_d_line_7": -5000,
        "schedule_d_line_15": -6000,
        "schedule_d_line_16": -11000,
        "schedule_d_line_21": -3000,
    }

    # This year's sales: short-term AAPL -4000, NVDA +500, TSLA -500 = -4000; line 7 = -4000 - 2000 = -6000.
    #                    long-term  MSFT -6000, VOO +1000 = -5000;     line 15 = -5000 - 6000 = -11000.
    # Line 16 = -17000. The deduction is limited to 3000, so line 21 = -3000 and Form 1040 line 7a = -3000.
    # Income: 60000 - 3000 = 57000. Taxable income: 57000 - 16100 = 40900.
    # Tax is 4663 against 3000 withheld, so tax is owed and there are no refund questions.
    run_main(
        monkeypatch,
        [
            str(YEAR),
            "single",
            "60000",
            "3000",
            "no",
            "n",
            "n",
            "A",
            "Fidelity",
            "100 shares of AAPL",
            "01/15/2026",
            "08/01/2026",
            "5000",
            "0",
            "yes",
            "9000",
            "0",
            "0",
            "0",
            "0",
            "yes",  # short-term loss
            "Fidelity",
            "50 shares of NVDA",
            "02/01/2026",
            "09/01/2026",
            "3200",
            "0",
            "yes",
            "2700",
            "0",
            "0",
            "0",
            "0",
            "yes",  # short-term gain
            "Schwab",
            "20 shares of TSLA",
            "03/01/2026",
            "10/01/2026",
            "1800",
            "0",
            "yes",
            "2300",
            "0",
            "0",
            "0",
            "0",
            "no",  # short-term loss
            "D",
            "Fidelity",
            "5000 shares of MSFT",
            "01/01/2024",
            "06/01/2026",
            "4000",
            "0",
            "yes",
            "10000",
            "0",
            "0",
            "0",
            "0",
            "yes",  # long-term loss
            "Vanguard",
            "20 shares of VOO",
            "04/05/2023",
            "10/23/2026",
            "12000",
            "0",
            "yes",
            "11000",
            "0",
            "0",
            "0",
            "0",
            "no",  # long-term gain
        ],
        prior,
    )

    saved = saved_return()
    assert saved["form_1040_line_15"] == 40900
    assert (
        saved["schedule_d_line_7"] == -6000
    )  # -4000 sales, -2000 short-term carryover
    assert (
        saved["schedule_d_line_15"] == -11000
    )  # -5000 sales, -6000 long-term carryover
    assert saved["schedule_d_line_16"] == -17000
    assert saved["schedule_d_line_21"] == -3000
    assert form_8949_pages() == ["form_8949_0_0.pdf"]

    worksheet_path = os.path.join(
        library.get_data_dir(), f"capital_loss_carryover_worksheet_{YEAR}.json"
    )
    with open(worksheet_path) as f:
        worksheet = json.load(f)
    assert worksheet["line_8"] == 2000  # short-term carryover (Schedule D line 6)
    assert worksheet["line_13"] == 6000  # long-term carryover (Schedule D line 14)


def test_main_with_unrecaptured_1250_gain_reduced_by_carryover_and_short_term_loss(
    monkeypatch,
):
    # Last year: ST 0, LT loss 4000, total 4000, only 3000 deducted -> 1000 long-term carryover, no short-term.
    # Carryover worksheet by hand: l4=3000, l5=0, l9=4000, l10=0, l11=3000, l12=3000, l13=1000.
    prior = {
        "form_1040_line_15": 50000,
        "schedule_d_line_7": 0,
        "schedule_d_line_15": -4000,
        "schedule_d_line_16": -4000,
        "schedule_d_line_21": -3000,
    }

    # Short-term: AAPL -1000, NVDA +500 = -500.                               line 7  = -500
    # Long-term:  VNQ +6000, MSFT -1000 = 5000, plus 3000 distributions, minus 1000 carryover.
    #                                                                         line 15 = 7000
    # Line 16 = 6500, a gain, so it goes to Form 1040 line 7a. Net long-term is a gain, so line 17 is Yes.
    # 1099-DIV: ordinary 300, qualified 200, capital gain distributions 3000, box 2b (unrecaptured 1250) 2500.
    # Income: 60000 + 300 + 6500 = 66800. Taxable income: 66800 - 16100 = 50700.
    #
    # Unrecaptured Section 1250 Gain Worksheet by hand:
    #   l11 = 2500 (box 2b), l13 = 2500
    #   l15 = -500 (short-term loss), l16 = -1000 (long-term carryover), l17 = 1500
    #   l18 = 2500 - 1500 = 1000   -> Schedule D line 19, so line 20 is No (Schedule D Tax Worksheet).
    # Nothing withheld, so tax is owed and there are no refund questions.
    run_main(
        monkeypatch,
        [
            str(YEAR),
            "single",
            "60000",
            "0",
            "no",
            "n",  # no 1099-INT
            "",
            "Fidelity",
            "300",
            "200",
            "3000",
            "2500",
            "0",
            "0",
            "no",  # 1099-DIV
            "A",
            "Fidelity",
            "100 shares of AAPL",
            "01/15/2026",
            "08/01/2026",
            "3000",
            "0",
            "yes",
            "4000",
            "0",
            "0",
            "0",
            "0",
            "yes",  # short-term loss
            "Fidelity",
            "50 shares of NVDA",
            "02/01/2026",
            "09/01/2026",
            "2500",
            "0",
            "yes",
            "2000",
            "0",
            "0",
            "0",
            "0",
            "no",  # short-term gain
            "D",
            "Fidelity",
            "100 shares of VNQ",
            "01/01/2024",
            "06/01/2026",
            "9000",
            "0",
            "yes",
            "3000",
            "0",
            "0",
            "0",
            "0",
            "yes",  # long-term gain
            "Fidelity",
            "5000 shares of MSFT",
            "01/01/2024",
            "06/01/2026",
            "2000",
            "0",
            "yes",
            "3000",
            "0",
            "0",
            "0",
            "0",
            "no",  # long-term loss
        ],
        prior,
    )

    saved = saved_return()
    assert saved["form_1040_line_15"] == 50700
    assert saved["schedule_d_line_7"] == -500
    assert saved["schedule_d_line_15"] == 7000
    assert saved["schedule_d_line_16"] == 6500
    assert (
        saved["schedule_d_line_21"] == 0
    )  # line 16 is a gain, so the loss limit line is never filled
    assert form_8949_pages() == ["form_8949_0_0.pdf"]

    assert read_worksheet("unrecaptured_section_1250_gain_worksheet") == {
        "tax_year": YEAR,
        "line_10": 0,
        "line_11": 2500,  # box 2b
        "line_12": 0,
        "line_13": 2500,
        "line_14": 0,
        "line_15": -500,  # short-term loss
        "line_16": -1000,  # long-term carryover
        "line_17": 1500,  # 500 + 1000
        "line_18": 1000,  # 2500 - 1500 = Schedule D line 19
    }

    # Schedule D Tax Worksheet (used because line 20 is No).
    tax_ws = read_worksheet("schedule_d_tax_worksheet")
    assert tax_ws["line_1"] == 50700
    assert (
        tax_ws["line_9"] == 6500
    )  # smaller of Schedule D lines 15 and 16 (7000, 6500)
    assert tax_ws["line_11"] == 1000  # Schedule D line 19
    assert tax_ws["line_12"] == 1000
    assert tax_ws["line_13"] == 5700  # 200 qualified dividends + 6500 - 1000
    assert tax_ws["line_35"] == 1000
    assert (
        tax_ws["line_39"] == 0
    )  # the 1250 gain falls in the ordinary brackets, so no 25% tax


def test_typed_accrued_market_discount_lowers_the_schedule_d_gain(monkeypatch):
    # Gain of 500, of which 300 is accrued market discount: 300 is interest and only 200 is capital gain.
    context = tax_context.tax_context(YEAR)
    context.constants = TAX_YEAR
    context.filing_status = "single"
    type_answers(
        monkeypatch, ["A"] + sale("10500", "10000", accrued_discount="300") + ["no"]
    )

    form_8949.collect_1099_b_short_term(context)
    schedule_b.aggregate_schedule_b(context)
    schedule_d.aggregate_schedule_d(context, ZERO_PRIOR)

    assert context.schedule_b.taxable_interest == 300
    assert context.schedule_d.code_a_adjustments_total == -300
    assert context.schedule_d.code_a_gain_loss_total == 200
    assert context.schedule_d.line_16 == 200
    assert context.form_1040.line_7a == 200


def test_wash_sale_brings_a_loss_under_the_3000_limit(monkeypatch):
    # Loss of 7000, but 5000 of it is a disallowed wash sale loss: only 2000 is allowed.
    # Without the wash sale it would be capped at 3000. With it, the whole 2000 is deducted.
    context = tax_context.tax_context(YEAR)
    context.constants = TAX_YEAR
    context.filing_status = "single"
    type_answers(monkeypatch, ["A"] + sale("5000", "12000", wash_sale="5000") + ["no"])

    form_8949.collect_1099_b_short_term(context)
    schedule_d.aggregate_schedule_d(context, ZERO_PRIOR)

    assert context.schedule_d.code_a_adjustments_total == 5000
    assert context.schedule_d.net_short_term_gain_loss == -2000
    assert context.schedule_d.line_16 == -2000
    assert context.schedule_d.line_21 == -2000  # under the limit, so not capped
    assert context.form_1040.line_7a == -2000


def test_main_accrued_market_discount_reaches_form_1040(monkeypatch, capsys):
    # Wages 60000 (3000 withheld). One bond sold for 10500, basis 10000, with 300 of accrued market discount.
    # 300 is interest (Form 1040 line 2b) and 200 is short-term capital gain (line 7a).
    # Net long-term is 0, so Schedule D line 17 is No; no qualified dividends, so the tax comes from the brackets.
    # Total income: 60000 + 300 + 200 = 60500. Taxable income: 60500 - 16100 = 44400.
    # Tax on 44400 is 5083 against 3000 withheld, so tax is owed and there are no refund questions.
    run_main(
        monkeypatch,
        [str(YEAR), "single", "60000", "3000", "no"]  # W-2
        + ["n", "n"]  # no 1099-INT, no 1099-DIV
        + ["A"]
        + sale("10500", "10000", accrued_discount="300")
        + ["no"]
        + ["X"],  # no long-term sales
    )

    saved = saved_return()
    assert saved["form_1040_line_15"] == 44400
    assert saved["schedule_d_line_7"] == 200
    assert saved["schedule_d_line_15"] == 0
    assert saved["schedule_d_line_16"] == 200
    assert saved["schedule_d_line_21"] == 0

    worksheet = read_worksheet("accrual_market_discount_adjustment_worksheet_1")
    assert worksheet["line_5"] == 300

    out = capsys.readouterr().out
    assert "$60,500" in out  # total income (line 9) printed in the summary


def test_main_wash_sale_loss_is_limited_and_carried_over(monkeypatch):
    # Wages 60000 (3000 withheld). One short-term sale: proceeds 2000, basis 10000, a loss of 8000.
    # 1000 of the loss is a disallowed wash sale loss, so the allowed loss is 7000.
    # Schedule D line 16 = -7000. Only 3000 can be deducted: line 21 = -3000, Form 1040 line 7a = -3000.
    # Total income: 60000 - 3000 = 57000. Taxable income: 57000 - 16100 = 40900.
    # Tax on 40900 is 4663 against 3000 withheld, so tax is owed and there are no refund questions.
    run_main(
        monkeypatch,
        [str(YEAR), "single", "60000", "3000", "no"]
        + ["n", "n"]
        + ["A"]
        + sale(
            "2000",
            "10000",
            wash_sale="1000",
            description="100 shares of XYZ",
            acquired="01/15/2026",
            sold="08/01/2026",
        )
        + ["no"]
        + ["X"],
    )

    saved = saved_return()
    assert saved["form_1040_line_15"] == 40900
    assert (
        saved["schedule_d_line_7"] == -7000
    )  # the wash sale amount is not part of the loss
    assert saved["schedule_d_line_15"] == 0
    assert saved["schedule_d_line_16"] == -7000
    assert saved["schedule_d_line_21"] == -3000

    # Next year's carryover is built from what was saved. 7000 allowed - 3000 deducted = 4000 short-term carryover.
    # (Had the wash sale amount been counted as a loss, it would wrongly be 5000.)
    # Worksheet: l1=40900, l2=3000, l3=43900, l4=3000, l5=7000, l6=0, l7=3000, l8=4000.
    # The worksheet belongs to next year's return. Until next year's forms exist, fall back to this year's context
    # with a warning. The year only decides where the worksheet is saved, not the math.
    try:
        next_year_context = tax_context.tax_context(YEAR + 1)
    except ValueError:
        warnings.warn(
            f"Tax year {YEAR + 1} is not supported yet, so the carryover worksheet ran with a {YEAR} context. "
            f"This check will use {YEAR + 1} on its own once those files are added.",
            stacklevel=1,
        )
        next_year_context = tax_context.tax_context(YEAR)

    short_carryover, long_carryover = (
        schedule_d.compute_capital_loss_carryover_worksheet(next_year_context, saved)
    )
    assert short_carryover == 4000
    assert long_carryover == 0


# ======================= Adjustment code B (box 1e basis is wrong), alone and with a wash sale (BW) =======================
# Two sales per transaction code: one with only a wrong basis (adjustment code B), one that is also a wash sale (BW).
#
# A and D (basis reported to the IRS): column (e) keeps the wrong box 1e basis, and the Worksheet for Basis Adjustments
# puts the difference in column (g).
#   A  sold 1000, box 1e 900,  correct 100            -> line 4 = 800   -> B   +800        gain 1000 - 900 + 800   =   900
#   A  sold 3000, box 1e 5000, correct 4500, wash 200 -> line 4 = 500   -> BW  +500 + 200  gain 3000 - 5000 + 700  = -1300
#   D  sold 10000, box 1e 4000, correct 6000          -> line 3 = 2000  -> B   -2000       gain 10000 - 4000 - 2000 = 4000
#   D  sold 7000, box 1e 8000, correct 9000, wash 500 -> line 3 = 1000  -> BW  -1000 + 500 gain 7000 - 8000 - 500  = -1500
#
# B and E (basis not reported to the IRS): column (e) gets the correct basis and column (g) is 0, unless there is a wash sale.
#   B  sold 2000, correct 1200                        -> B   0          gain 2000 - 1200        =  800
#   B  sold 1500, correct 2500, wash 300              -> BW  +300       gain 1500 - 2500 + 300  = -700
#   E  sold 5000, correct 2000                        -> B   0          gain 5000 - 2000        = 3000
#   E  sold 4000, correct 4600, wash 100              -> BW  +100       gain 4000 - 4600 + 100  = -500
#
# Every gain equals proceeds - correct basis + wash sale, which is what the adjustments are for.
# Short-term: 900 - 1300 + 800 - 700 = -300.  Long-term: 4000 - 1500 + 3000 - 500 = 5000.  Total: 4700.

WRONG_BASIS_SALES = (
    ["A B"]
    + sale("1000", "900", corrected_cost_basis="100", description="10 shares of AAPL")
    + ["yes"]
    + sale(
        "3000",
        "5000",
        corrected_cost_basis="4500",
        wash_sale="200",
        description="20 shares of AAPL",
    )
    + ["no"]
    + sale(
        "2000",
        "500",
        corrected_cost_basis="1200",
        basis_reported_to_irs=False,
        description="10 shares of NVDA",
    )
    + ["yes"]
    + sale(
        "1500",
        "1000",
        corrected_cost_basis="2500",
        basis_reported_to_irs=False,
        wash_sale="300",
        description="20 shares of NVDA",
    )
    + ["no"]
    + ["D E"]
    + sale(
        "10000",
        "4000",
        corrected_cost_basis="6000",
        description="50 shares of MSFT",
        acquired="01/01/2024",
    )
    + ["yes"]
    + sale(
        "7000",
        "8000",
        corrected_cost_basis="9000",
        wash_sale="500",
        description="40 shares of MSFT",
        acquired="01/01/2024",
    )
    + ["no"]
    + sale(
        "5000",
        "1000",
        corrected_cost_basis="2000",
        basis_reported_to_irs=False,
        description="30 shares of VOO",
        acquired="04/05/2023",
    )
    + ["yes"]
    + sale(
        "4000",
        "3000",
        corrected_cost_basis="4600",
        basis_reported_to_irs=False,
        wash_sale="100",
        description="20 shares of VOO",
        acquired="04/05/2023",
    )
    + ["no"]
)


def test_typed_wrong_basis_and_wash_sales_reach_schedule_d(monkeypatch):
    context = tax_context.tax_context(YEAR)
    context.constants = TAX_YEAR
    context.filing_status = "single"
    type_answers(monkeypatch, WRONG_BASIS_SALES)

    form_8949.collect_1099_b_short_term(context)
    form_8949.collect_1099_b_long_term(context)
    schedule_d.aggregate_schedule_d(context, ZERO_PRIOR)

    def rows(entries):
        return [
            (e["cost_basis"], e["adjustment_code"], e["adjustments"], e["gain"])
            for e in entries
        ]

    # (column e, column f, column g, column h) for each sale
    short = context.form_8949.short_term_entries
    long = context.form_8949.long_term_entries
    assert rows(short["A"]) == [(900, "B", 800, 900), (5000, "BW", 700, -1300)]
    assert rows(short["B"]) == [(1200, "B", 0, 800), (2500, "BW", 300, -700)]
    assert rows(long["D"]) == [(4000, "B", -2000, 4000), (8000, "BW", -500, -1500)]
    assert rows(long["E"]) == [(2000, "B", 0, 3000), (4600, "BW", 100, -500)]

    # Schedule D lines 1b, 2, 8b and 9
    d = context.schedule_d
    assert (
        d.code_a_proceeds_total,
        d.code_a_cost_basis_total,
        d.code_a_adjustments_total,
        d.code_a_gain_loss_total,
    ) == (4000, 5900, 1500, -400)
    assert (
        d.code_b_proceeds_total,
        d.code_b_cost_basis_total,
        d.code_b_adjustments_total,
        d.code_b_gain_loss_total,
    ) == (3500, 3700, 300, 100)
    assert (
        d.code_d_proceeds_total,
        d.code_d_cost_basis_total,
        d.code_d_adjustments_total,
        d.code_d_gain_loss_total,
    ) == (17000, 12000, -2500, 2500)
    assert (
        d.code_e_proceeds_total,
        d.code_e_cost_basis_total,
        d.code_e_adjustments_total,
        d.code_e_gain_loss_total,
    ) == (9000, 6600, 100, 2500)

    assert d.net_short_term_gain_loss == -300
    assert d.net_long_term_gain_loss == 5000
    assert d.line_16 == 4700
    assert context.form_1040.line_7a == 4700


def test_main_wrong_basis_and_wash_sales_reach_the_saved_return(monkeypatch):
    # Same sales as above. Wages 60000, nothing withheld, so tax is owed and there are no refund questions.
    # Income: 60000 + 4700 = 64700. Taxable income: 64700 - 16100 = 48600.
    run_main(
        monkeypatch,
        [str(YEAR), "single", "60000", "0", "no"]  # W-2
        + ["n", "n"]  # no 1099-INT, no 1099-DIV
        + WRONG_BASIS_SALES,
    )

    saved = saved_return()
    assert saved["form_1040_line_15"] == 48600
    assert saved["schedule_d_line_7"] == -300
    assert saved["schedule_d_line_15"] == 5000
    assert saved["schedule_d_line_16"] == 4700
    assert saved["schedule_d_line_21"] == 0
    # A pairs with D on the first sheet, B with E on the second.
    assert form_8949_pages() == ["form_8949_0_0.pdf", "form_8949_1_0.pdf"]


# ======================= Adjustment code E (fees the broker didn't take out of the proceeds) =======================
# Fees go in column (g) as a negative number. Codes are combined in alphabetical order.
#   A  sold 5000, basis 3000, fees 50                              -> E    -50          gain 1950
#   B  sold 2000, box 1e wrong, correct 1200, fees 30              -> BE   -30          gain  770
#   D  sold 8000, basis 10000, fees 25, wash sale 500              -> EW   -25 + 500    gain 8000 - 10000 + 475 = -1525
# Short-term: 1950 + 770 = 2720.  Long-term: -1525.  Total: 1195.

FEE_SALES = (
    ["A B"]
    + sale("5000", "3000", fees="50", description="40 shares of AAPL")
    + ["no"]
    + sale(
        "2000",
        "500",
        corrected_cost_basis="1200",
        basis_reported_to_irs=False,
        fees="30",
        description="10 shares of NVDA",
    )
    + ["no"]
    + ["D"]
    + sale(
        "8000",
        "10000",
        fees="25",
        wash_sale="500",
        description="60 shares of MSFT",
        acquired="01/01/2024",
    )
    + ["no"]
)


def test_typed_fees_reach_schedule_d(monkeypatch):
    context = tax_context.tax_context(YEAR)
    context.constants = TAX_YEAR
    context.filing_status = "single"
    type_answers(monkeypatch, FEE_SALES)

    form_8949.collect_1099_b_short_term(context)
    form_8949.collect_1099_b_long_term(context)
    schedule_d.aggregate_schedule_d(context, ZERO_PRIOR)

    def rows(entries):
        return [
            (e["cost_basis"], e["adjustment_code"], e["adjustments"], e["gain"])
            for e in entries
        ]

    # (column e, column f, column g, column h) for each sale
    assert rows(context.form_8949.short_term_entries["A"]) == [(3000, "E", -50, 1950)]
    assert rows(context.form_8949.short_term_entries["B"]) == [(1200, "BE", -30, 770)]
    assert rows(context.form_8949.long_term_entries["D"]) == [(10000, "EW", 475, -1525)]

    d = context.schedule_d
    assert d.code_a_adjustments_total == -50
    assert d.code_b_adjustments_total == -30
    assert d.code_d_adjustments_total == 475
    assert d.net_short_term_gain_loss == 2720
    assert d.net_long_term_gain_loss == -1525
    assert d.line_16 == 1195
    assert context.form_1040.line_7a == 1195


def test_main_fees_reach_the_saved_return(monkeypatch):
    # Same sales as above. Wages 60000, nothing withheld, so tax is owed and there are no refund questions.
    # Income: 60000 + 1195 = 61195. Taxable income: 61195 - 16100 = 45095.
    run_main(
        monkeypatch,
        [str(YEAR), "single", "60000", "0", "no"]  # W-2
        + ["n", "n"]  # no 1099-INT, no 1099-DIV
        + FEE_SALES,
    )

    saved = saved_return()
    assert saved["form_1040_line_15"] == 45095
    assert saved["schedule_d_line_7"] == 2720
    assert saved["schedule_d_line_15"] == -1525
    assert saved["schedule_d_line_16"] == 1195
    assert saved["schedule_d_line_21"] == 0
    # A pairs with D on the first sheet, B is alone on the second.
    assert form_8949_pages() == ["form_8949_0_0.pdf", "form_8949_1_0.pdf"]
