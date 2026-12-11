import json
import math
import os
from itertools import zip_longest

import form_fillout
import library

ENTRIES_PER_FORM = 11

# Field numbers on f8949.pdf for each part of the form
SHORT_TERM_PART = {"checkboxes": {"A": 3, "B": 4, "C": 5}, "first_row": 9, "totals": 97}
LONG_TERM_PART = {
    "checkboxes": {"D": 104, "E": 105, "F": 106},
    "first_row": 110,
    "totals": 198,
}


class form_8949_context:
    def __init__(self):
        self.short_term_entries = {
            "A": [],
            "B": [],
            "C": [],
        }

        self.long_term_entries = {
            "D": [],
            "E": [],
            "F": [],
        }

        self.has_accrued_market_discount = False
        self.basis_worksheet_count = 0
        self.accrual_worksheet_count = 0


# Short term stock sales from 1099-B forms
def collect_1099_b_short_term(context):
    short_term_codes = input(
        "Enter the code(s) that are most applicable to you, based on your 1099-B(s), separated by spaces (Example: A B C)\n"
        "(A) Short-term transactions reported on Form(s) 1099-B showing basis was reported to the IRS\n"
        "(B) Short-term transactions reported on Form 1099-B without basis reported to the IRS\n"
        "(C) Short-term transactions, other than digital asset transactions, not reported to you on Form 1099-B or Form 1099-DA\n"
        "If you have no short-term transactions, enter X\n"
    )
    # "(G) Short-term transactions reported on Form(s) 1099-DA showing basis was reported to the IRS " \
    # "(H) Short-term transactions reported on Form(s) 1099-DA showing basis was not reported to the IRS" \
    # "(I) Short-term digital asset transactions not reported to you on Form 1099-DA or Form 1099-B")

    codes = short_term_codes.split(" ")
    for code in codes:
        if code.strip().upper() == "X":
            return  # No long-term transactions to enter

        print(f"Enter all sales associated with code {code} from you 1099-B(s): ")
        while True:
            try:
                payer = input("Enter the name of the Brokerage: ")
                description = input(
                    "Enter the description of the property (e.g., '100 shares of XYZ Corp'): "
                )
                date_acquired = input("Enter the date acquired (MM/DD/YYYY): ")
                date_sold = input("Enter the date sold (MM/DD/YYYY): ")
                proceeds = library.irs_round(
                    float(input("Enter the proceeds from the sale: "))
                )

                # Fees does not handle premiums that were paid out to the taxpayer.
                fees = library.irs_round(
                    float(
                        input(
                            f"IF there were any fees that {payer} didn't deduct from your proceeds, enter the amount as a positive number, otherwise enter 0: "
                        )
                    )
                )

                while True:
                    cost_basis_correct = (
                        input("Is the cost basis in box 1e correct? (Yes/No): ")
                        .strip()
                        .lower()
                    )
                    if cost_basis_correct == "yes":
                        cost_basis_correct = True
                        break
                    elif cost_basis_correct == "no":
                        cost_basis_correct = False
                        break
                    else:
                        print("Invalid response. Please try again.")

                corrected_cost_basis = 0
                if cost_basis_correct:
                    cost_basis = library.irs_round(
                        float(input("Enter the cost basis of the property: "))
                    )
                else:
                    if code.strip().upper() == "B":
                        cost_basis = library.irs_round(
                            float(
                                input("Enter the CORRECT cost basis of the property: ")
                            )
                        )
                    else:
                        cost_basis = library.irs_round(
                            float(
                                input(
                                    "Enter the INCORRECT cost basis of the property: "
                                )
                            )
                        )
                        corrected_cost_basis = library.irs_round(
                            float(
                                input("Enter the CORRECT cost basis of the property: ")
                            )
                        )

                accrual_market_discount = float(
                    input("Enter any accrual market discount (enter 0 if none): ")
                )
                wash_sale_loss = library.irs_round(
                    float(input("Enter any wash sale loss (enter 0 if none): "))
                )
                federal_tax_withheld = library.irs_round(
                    float(input("Enter any federal tax withheld (enter 0 if none): "))
                )
                state_tax_withheld = library.irs_round(
                    float(input("Enter any state tax withheld (enter 0 if none): "))
                )
                adjustment_codes, adjustments = handle_adjustment_codes(
                    {
                        "transaction_code": code.strip().upper(),
                        "payer": payer,
                        "proceeds": proceeds,
                        "fees": fees,
                        "cost_basis": cost_basis,
                        "corrected_cost_basis": corrected_cost_basis,
                        "cost_basis_correct": cost_basis_correct,
                        "accrual_market_discount": accrual_market_discount,
                        "wash_sale_loss": wash_sale_loss,
                    },
                    context,
                )

                gain = proceeds - cost_basis + adjustments

                context.form_8949.short_term_entries[code.strip().capitalize()].append(
                    {
                        "description": description,
                        "date_acquired": date_acquired,
                        "date_sold": date_sold,
                        "proceeds": proceeds,
                        "cost_basis": cost_basis,
                        "adjustments": adjustments,
                        "adjustment_code": adjustment_codes,
                        "gain": gain,
                        "federal_tax_withheld": federal_tax_withheld,
                        "state_tax_withheld": state_tax_withheld,
                    }
                )

                while True:
                    more_entries = (
                        input(
                            f"Do you have more short term entries for code {code} to add? (yes/no): "
                        )
                        .strip()
                        .lower()
                    )
                    if more_entries == "no" or more_entries == "yes":
                        break
                    else:
                        print("Invalid input. Please enter 'yes' or 'no'.")

                if more_entries == "no":
                    break
            except ValueError:
                print("Invalid input. Please enter a numeric value.")


# Long term stock sales from 1099-B forms
def collect_1099_b_long_term(context):
    long_term_codes = input(
        "Enter the code(s) that are most applicable to you, based on your 1099-B(s), separated by spaces (Example: D E F)\n"
        "(D) Long-term transactions reported on Form(s) 1099-B showing basis was reported to the IRS\n"
        "(E) Long-term transactions reported on Form(s) 1099-B showing basis was not reported to the IRS\n"
        "(F) Long-term transactions, other than digital asset transactions, not reported to you on Form 1099-B or Form 1099-DA\n"
        "If you have no long-term transactions, enter X\n"
    )
    # "(J) Long-term transactions reported on Form(s) 1099-DA showing basis was reported to the IRS " \
    # "(K) Long-term transactions reported on Form(s) 1099-DA showing basis was not reported to the IRS" \
    # "(L) Long-term digital asset transactions not reported to you on Form 1099-DA or Form 1099-B")

    codes = long_term_codes.split(" ")
    for code in codes:
        if code.strip().upper() == "X":
            return  # No long-term transactions to enter

        print(f"Enter all sales associated with code {code} from you 1099-B(s): ")
        while True:
            try:
                payer = input("Enter the name of the Brokerage: ")
                description = input(
                    "Enter the description of the property (e.g., '100 shares of XYZ Corp'): "
                )
                date_acquired = input("Enter the date acquired (MM/DD/YYYY): ")
                date_sold = input("Enter the date sold (MM/DD/YYYY): ")
                proceeds = library.irs_round(
                    float(input("Enter the proceeds from the sale: "))
                )

                # Fees does not handle premiums that were paid out to the taxpayer.
                fees = library.irs_round(
                    float(
                        input(
                            f"IF there were any fees that {payer} didn't deduct from your proceeds, enter the amount as a positive number, otherwise enter 0: "
                        )
                    )
                )

                while True:
                    cost_basis_correct = (
                        input("Is the cost basis in box 1e correct? (Yes/No): ")
                        .strip()
                        .lower()
                    )
                    if cost_basis_correct == "yes":
                        cost_basis_correct = True
                        break
                    elif cost_basis_correct == "no":
                        cost_basis_correct = False
                        break
                    else:
                        print("Invalid response. Please try again.")

                corrected_cost_basis = 0
                if cost_basis_correct:
                    cost_basis = library.irs_round(
                        float(input("Enter the cost basis of the property: "))
                    )
                else:
                    if code.strip().upper() == "E":
                        cost_basis = library.irs_round(
                            float(
                                input("Enter the CORRECT cost basis of the property: ")
                            )
                        )
                    else:
                        cost_basis = library.irs_round(
                            float(
                                input(
                                    "Enter the INCORRECT cost basis of the property: "
                                )
                            )
                        )
                        corrected_cost_basis = library.irs_round(
                            float(
                                input("Enter the CORRECT cost basis of the property: ")
                            )
                        )

                accrual_market_discount = float(
                    input("Enter any accrual market discount (enter 0 if none): ")
                )
                wash_sale_loss = library.irs_round(
                    float(input("Enter any wash sale loss (enter 0 if none): "))
                )
                federal_tax_withheld = library.irs_round(
                    float(input("Enter any federal tax withheld (enter 0 if none): "))
                )
                state_tax_withheld = library.irs_round(
                    float(input("Enter any state tax withheld (enter 0 if none): "))
                )
                adjustment_codes, adjustments = handle_adjustment_codes(
                    {
                        "transaction_code": code.strip().upper(),
                        "payer": payer,
                        "proceeds": proceeds,
                        "fees": fees,
                        "cost_basis": cost_basis,
                        "corrected_cost_basis": corrected_cost_basis,
                        "cost_basis_correct": cost_basis_correct,
                        "accrual_market_discount": accrual_market_discount,
                        "wash_sale_loss": wash_sale_loss,
                    },
                    context,
                )

                gain = proceeds - cost_basis + adjustments

                context.form_8949.long_term_entries[code.strip().capitalize()].append(
                    {
                        "description": description,
                        "date_acquired": date_acquired,
                        "date_sold": date_sold,
                        "proceeds": proceeds,
                        "cost_basis": cost_basis,
                        "adjustments": adjustments,
                        "adjustment_code": adjustment_codes,
                        "gain": gain,
                        "federal_tax_withheld": federal_tax_withheld,
                        "state_tax_withheld": state_tax_withheld,
                    }
                )

                while True:
                    more_entries = (
                        input(
                            f"Do you have more long term entries for code {code} to add? (yes/no): "
                        )
                        .strip()
                        .lower()
                    )
                    if more_entries == "no" or more_entries == "yes":
                        break
                    else:
                        print("Invalid input. Please enter 'yes' or 'no'.")

                if more_entries == "no":
                    break
            except ValueError:
                print("Invalid input. Please enter a numeric value.")


# Handles all necessary adjustment codes we may have for any transaction.
# Arguments:
#   transaction: The 1099-B transaction pertaining to the adjustment.
#       Contains:
#           - payer
#           - proceeds
#           - fees
#           - cost basis
#           - accrual market discount
#           - wash sale loss
#   context: The tax context object containing the current tax year and other relevant information.
# Return values:
#   adjustment_codes: The string of adjustment codes for the transaction.
#   adjustments: The sum of adjustments for the transaction.
def handle_adjustment_codes(transaction, context):
    adjustment_code_handlers = [
        handle_adjustment_code_b,
        handle_adjustment_code_d,
        handle_adjustment_code_e,
        handle_adjustment_code_w,
    ]
    adjustment_codes = ""
    adjustments = 0

    for handler in adjustment_code_handlers:
        code, amount = handler(transaction, context)
        adjustment_codes += code
        adjustments += amount

    return adjustment_codes, adjustments


# Per IRS Form 8949 instructions:
# You received a Form 1099-B or Form 1099-DA (or substitute statement) and the basis shown in box 1e on Form 1099-B or box 1g on Form 1099-DA is incorrect
def handle_adjustment_code_b(transaction, context):
    if transaction["cost_basis_correct"] is False:
        match transaction["transaction_code"]:
            case "B" | "E":
                return "B", 0
            case "A" | "D":
                return "B", compute_basis_adjustments_worksheet(transaction, context)

    return "", 0


# Per IRS Form 8949 instructions:
# You received a Form 1099-B or Form 1099-DA (or substitute statement) showing accrued market discount in box 1f on Form 1099-B or box 1h on Form 1099-DA
def handle_adjustment_code_d(transaction, context):
    # Note that the IRS has listed 2 exceptions to filling out the accrual market discount worksheet.
    # However, it's improbable that we'll ever encounter these exceptions.
    # Therefore, they're excluded for the foreseeable future.
    if transaction["accrual_market_discount"] > 0:
        accrued_market_discount = compute_accrual_market_discount_adjustment_worksheet(
            transaction, context
        )
        context.schedule_b.interest_entries.append(
            {
                "payer": transaction["payer"],
                "amount": abs(accrued_market_discount),
                "bond_interest": 0,
                "early_withdrawal_penalty": 0,
                "federal_tax_withheld": 0,
                "tax_exempt_interest": 0,
            }
        )

        return "D", accrued_market_discount

    return "", 0


# Per IRS Form 8949 instructions:
# You received a Form 1099-B, Form 1099-DA, or Form 1099-S (or substitute statement) for a transaction and
# there are selling expenses, option premiums, or digital asset transaction costs that aren't reflected on
# the form or statement by an adjustment to either the proceeds or basis shown
def handle_adjustment_code_e(transaction, context):
    if transaction["fees"] <= 0:
        return "", 0

    return "E", -transaction["fees"]


# Per IRS Form 8949 instructions:
# You have a nondeductible loss from a wash sale
def handle_adjustment_code_w(transaction, _context):
    if transaction["wash_sale_loss"] <= 0:
        return "", 0

    return "W", transaction["wash_sale_loss"]


# Computes the basis adjustment worksheet as per Form 8949 instructions regarding column (g) for adjustment code B.
# Arguments:
#   transaction:
#       Contains:
#           - proceeds
#           - cost basis
#           - corrected cost basis
#   context: The tax context object containing the current tax year and other relevant information.
# Return values:
#   adjustment_amount: difference between incorrect and correct cost basis.
def compute_basis_adjustments_worksheet(transaction, context):
    context.form_8949.basis_worksheet_count += 1
    worksheet = {"tax_year": context.tax_year}
    adjustment_amount = 0

    # Incorrect cost basis
    worksheet["line_1"] = transaction["cost_basis"]
    # Correct cost basis
    worksheet["line_2"] = transaction["corrected_cost_basis"]

    if worksheet["line_1"] >= worksheet["line_2"]:
        worksheet["line_3"] = 0
        worksheet["line_4"] = worksheet["line_1"] - worksheet["line_2"]
        adjustment_amount = worksheet["line_4"]
    else:
        worksheet["line_3"] = worksheet["line_2"] - worksheet["line_1"]
        worksheet["line_4"] = 0
        adjustment_amount = -worksheet["line_3"]

    save_basis_adjustment_worksheet(
        context, context.form_8949.basis_worksheet_count, worksheet
    )
    basis_adjustment_worksheet_fillout(context, context.form_8949.basis_worksheet_count)

    return adjustment_amount


def save_basis_adjustment_worksheet(context, worksheet_number, worksheet):
    local_app_data_dir = library.get_data_dir()
    worksheet_file = os.path.join(
        local_app_data_dir,
        f"basis_adjustment_worksheet_{worksheet_number}_{context.tax_year}.json",
    )

    with open(worksheet_file, "w") as f:
        json.dump(worksheet, f, indent=4)


def load_basis_adjustment_worksheet(context, worksheet_number):
    local_app_data_dir = library.get_data_dir()
    worksheet_file = os.path.join(
        local_app_data_dir,
        f"basis_adjustment_worksheet_{worksheet_number}_{context.tax_year}.json",
    )

    with open(worksheet_file, "r") as f:
        return json.load(f)


def basis_adjustment_worksheet_fillout(context, worksheet_number):
    form = form_fillout.Form(
        f"{library.FED_FORM_DIR}{context.tax_year}/f_basis_adjustment_worksheet.pdf"
    )
    basis_adjustment_worksheet = load_basis_adjustment_worksheet(
        context, worksheet_number
    )

    form.put(4, basis_adjustment_worksheet["line_1"])
    form.put(7, basis_adjustment_worksheet["line_2"])

    if basis_adjustment_worksheet["line_3"] > 0:
        form.put(10, basis_adjustment_worksheet["line_3"])

    if basis_adjustment_worksheet["line_4"] > 0:
        form.put(13, basis_adjustment_worksheet["line_4"])

    form.save(
        f"{library.get_data_dir()}/{context.tax_year}/supplementary/federal/f_basis_adjustment_worksheet_{worksheet_number}.pdf"
    )


# Computes the accrual market discount adjustment worksheet as per Form 8949 instructions regarding column (g) for adjustment code D.
# Arguments:
#   transaction: The 1099-B transaction pertaining to the adjustment.
#       Contains:
#           - proceeds
#           - cost basis
#           - accrual market discount
#   context: The tax context object containing the current tax year and other relevant information.
# Return values:
#   adjustment_amount: Amount counted as accrued market discount.
def compute_accrual_market_discount_adjustment_worksheet(transaction, context):
    context.form_8949.accrual_worksheet_count += 1
    worksheet = {"tax_year": context.tax_year}
    adjustment_amount = 0

    worksheet["line_1"] = transaction["proceeds"]
    worksheet["line_2"] = transaction["cost_basis"]
    worksheet["line_3"] = max(worksheet["line_1"] - worksheet["line_2"], 0)
    worksheet["line_4"] = transaction["accrual_market_discount"]
    worksheet["line_5"] = min(worksheet["line_3"], worksheet["line_4"])
    adjustment_amount = worksheet["line_5"]

    save_accrual_market_discount_adjustment_worksheet(
        context.tax_year, context.form_8949.accrual_worksheet_count, worksheet
    )
    accrual_market_discount_adjustment_worksheet_fillout(
        context, context.form_8949.accrual_worksheet_count
    )

    if adjustment_amount > 0:
        context.form_8949.has_accrued_market_discount = True

    return -adjustment_amount


def save_accrual_market_discount_adjustment_worksheet(
    tax_year, worksheet_number, worksheet
):
    local_app_data_dir = library.get_data_dir()
    worksheet_file = os.path.join(
        local_app_data_dir,
        f"accrual_market_discount_adjustment_worksheet_{worksheet_number}_{tax_year}.json",
    )

    with open(worksheet_file, "w") as f:
        json.dump(worksheet, f, indent=4)


def load_accrual_market_discount_adjustment_worksheet(context, worksheet_number):
    local_app_data_dir = library.get_data_dir()
    worksheet_file = os.path.join(
        local_app_data_dir,
        f"accrual_market_discount_adjustment_worksheet_{worksheet_number}_{context.tax_year}.json",
    )

    with open(worksheet_file, "r") as f:
        return json.load(f)


def accrual_market_discount_adjustment_worksheet_fillout(context, worksheet_number):
    form = form_fillout.Form(
        f"{library.FED_FORM_DIR}{context.tax_year}/f_accrual_market_discount_adjustment_worksheet.pdf"
    )
    accrual_market_discount_adjustment_worksheet = (
        load_accrual_market_discount_adjustment_worksheet(context, worksheet_number)
    )

    form.put(17, accrual_market_discount_adjustment_worksheet["line_1"])
    form.put(20, accrual_market_discount_adjustment_worksheet["line_2"])
    form.put(23, accrual_market_discount_adjustment_worksheet["line_3"])
    form.put(26, accrual_market_discount_adjustment_worksheet["line_4"])
    form.put(
        28,
        library.pdf_amount(accrual_market_discount_adjustment_worksheet["line_5"]),
    )

    form.save(
        f"{library.get_data_dir()}/{context.tax_year}/supplementary/federal/f_accrual_market_discount_adjustment_worksheet_{worksheet_number}.pdf"
    )


def page_path(context, i, x):
    return f"{library.get_data_dir()}/{context.tax_year}/federal/form_8949_{i}_{x}.pdf"


def fill_part(context, entries, code, x, part, i):
    """Fills one page (up to 11 rows) of Part I or Part II. Short-term and long-term
    for the same i/x share one physical sheet, so reuse the page if it already exists."""
    path = page_path(context, i, x)
    source = (
        path
        if os.path.exists(path)
        else f"{library.FED_FORM_DIR}{context.tax_year}/f8949.pdf"
    )
    form = form_fillout.Form(source)

    form.put(part["checkboxes"][code], True)

    proceeds_sum = 0
    cost_basis_sum = 0
    adjustments_sum = 0
    gain_sum = 0

    field = part["first_row"]
    start = x * ENTRIES_PER_FORM
    end = min(len(entries), start + ENTRIES_PER_FORM)
    for entry in entries[start:end]:
        form.put(field, entry["description"])
        form.put(field + 1, entry["date_acquired"])
        form.put(field + 2, entry["date_sold"])
        form.put(field + 3, entry["proceeds"])
        form.put(field + 4, entry["cost_basis"])
        if entry["adjustment_code"]:
            form.put(field + 5, entry["adjustment_code"])
            form.put(field + 6, library.pdf_amount(entry["adjustments"]))
        form.put(field + 7, library.pdf_amount(entry["gain"]))

        proceeds_sum += entry["proceeds"]
        cost_basis_sum += entry["cost_basis"]
        adjustments_sum += entry["adjustments"]
        gain_sum += entry["gain"]
        field += 8

    totals = part["totals"]
    form.put(totals, proceeds_sum)
    form.put(totals + 1, cost_basis_sum)
    if adjustments_sum != 0:
        form.put(
            totals + 3, library.pdf_amount(adjustments_sum)
        )  # field totals+2 is skipped (code column)
    form.put(totals + 4, library.pdf_amount(gain_sum))

    form.save(path)


def form_8949_fillout(context):
    short = context.form_8949.short_term_entries
    long = context.form_8949.long_term_entries

    present_short = [k for k, v in short.items() if v]
    present_long = [k for k, v in long.items() if v]

    # i = which code pair (A with D, B with E, ...). x = which continuation page for that code.
    for i, (short_code, long_code) in enumerate(
        zip_longest(present_short, present_long)
    ):
        if short_code is not None:
            for x in range(math.ceil(len(short[short_code]) / ENTRIES_PER_FORM)):
                fill_part(context, short[short_code], short_code, x, SHORT_TERM_PART, i)

        if long_code is not None:
            for x in range(math.ceil(len(long[long_code]) / ENTRIES_PER_FORM)):
                fill_part(context, long[long_code], long_code, x, LONG_TERM_PART, i)
