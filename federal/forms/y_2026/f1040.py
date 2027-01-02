import json
import os

import form_fillout
import library


class form_1040_context:
    def __init__(self):
        self.line_1a = 0
        self.line_1b = 0
        self.line_1c = 0
        self.line_1d = 0
        self.line_1e = 0
        self.line_1f = 0
        self.line_1g = 0
        self.line_1h = 0
        self.line_1i = 0
        self.line_1z = 0
        self.line_2a = 0
        self.line_2b = 0
        self.line_3a = 0
        self.line_3b = 0
        self.line_3c_childs_dividends_included_in_line_3a = False
        self.line_3c_childs_dividends_included_in_line_3b = False
        self.line_4a = 0
        self.line_4b = 0
        self.line_4c_rollover = False
        self.line_4c_qcd = False
        self.line_4c_misc = False
        self.line_4c_misc_value = ""
        self.line_5a = 0
        self.line_5b = 0
        self.line_5c_rollover = False
        self.line_5c_pso = False
        self.line_5c_misc = False
        self.line_5c_misc_value = ""
        self.line_6a = 0
        self.line_6b = 0
        self.line_6c = False
        self.line_6d = False
        self.line_7a = 0
        self.line_7b_schedule_d_not_required = False
        self.line_7b_includes_childs_capital_gain_loss = False
        self.line_7b_includes_childs_capital_gain_loss_amt = 0
        self.line_8 = 0
        self.line_9 = 0
        self.line_10 = 0
        self.line_11a = 0
        self.line_11b = 0
        self.line_12a_you_are_claimed_as_dependent = False
        self.line_12a_spouse_is_claimed_as_dependent = False
        self.line_12b = False
        self.line_12c = False
        self.line_12d_you_are_age_65_plus = False
        self.line_12d_you_are_blind = False
        self.line_12d_spouse_is_age_65_plus = False
        self.line_12d_spouse_is_blind = False
        self.line_12e = 0
        self.line_13a = 0
        self.line_13b = 0
        self.line_14 = 0
        self.line_15 = 0
        self.line_16_amt = 0
        self.line_16_form_8814 = False
        self.line_16_form_4972 = False
        self.line_16_form_misc = False
        self.line_16_form_misc_value = ""
        self.line_17 = 0
        self.line_18 = 0
        self.line_19 = 0
        self.line_20 = 0
        self.line_21 = 0
        self.line_22 = 0
        self.line_23 = 0
        self.line_24 = 0
        self.line_25a = 0
        self.line_25b = 0
        self.line_25c = 0
        self.line_25d = 0
        self.line_26 = 0
        self.line_27a = 0
        self.line_27b = False
        self.line_27c = False
        self.line_28_reject_actc_claim = False
        self.line_28_actc_amt = 0
        self.line_29 = 0
        self.line_30 = 0
        self.line_31 = 0
        self.line_32 = 0
        self.line_33 = 0
        self.line_34 = 0
        self.line_35a_form_8888 = False
        self.line_35a_amt = 0
        self.line_35b_routing_number = ""
        self.line_35c_checking_account = False
        self.line_35c_saving_account = False
        self.line_35d_account_number = ""
        self.line_36 = 0
        self.line_37 = 0
        self.line_38 = 0


def collect_w2():
    print(
        "Please gather all of your W-2 forms from any jobs you have worked during the year."
    )

    total_wages = 0
    total_w2_fed_tax_withheld = 0

    form_data = {
        "wages": 0,
        "w2_federal_tax_withheld": 0,
    }

    while True:
        try:
            wages = float(input("Enter the total wages from a W-2 form (Box 1): "))

            w2_fed_tax_withheld = float(
                input(
                    "Enter the total federal income tax withheld from the W-2 form (Box 2): "
                )
            )

            total_wages += wages
            total_w2_fed_tax_withheld += w2_fed_tax_withheld

            more_w2 = None
            while True:
                more_w2 = (
                    input("Do you have another W-2 to enter? (yes/no): ")
                    .strip()
                    .lower()
                )
                if more_w2 == "no" or more_w2 == "yes":
                    break
                else:
                    print("Invalid input. Please enter 'yes' or 'no'.")

            if more_w2 == "no":
                break
        except ValueError:
            print("Invalid input. Please enter a numeric value.")

    # Populating return dict
    form_data["wages"] = library.irs_round(total_wages)
    form_data["w2_federal_tax_withheld"] = library.irs_round(total_w2_fed_tax_withheld)

    return form_data


def calculate(filing_data):
    context = filing_data["context"]
    constants = filing_data["context"].constants
    filing_status = context.filing_status
    tax_year = context.tax_year
    wages = filing_data["wages"]
    w2_federal_tax_withheld = filing_data["w2_federal_tax_withheld"]
    standard_deduction = constants.STANDARD_DEDUCTION[filing_status]
    refund_amound_to_taxpayer = filing_data["amount_refunded_to_taxpayer"]
    estimated_tax_next_year = filing_data["apply_estimated_tax_next_year"]

    prior_year_return = library.load_prior_year_return(tax_year)

    context.form_1040.line_1a = wages
    # TODO: Check if any of line_1b-i need to be implemented
    context.form_1040.line_1z = context.form_1040.line_1a

    context.schedule_b_mod.aggregate_schedule_b(context)
    context.form_1040.line_2a = context.schedule_b.tax_exempt_interest
    context.form_1040.line_2b = context.schedule_b.taxable_interest
    context.form_1040.line_3a = context.schedule_b.qualified_dividends
    context.form_1040.line_3b = context.schedule_b.ordinary_dividends
    # Note: line 3c can be left blank since the applicant has no children.

    # TODO: Implement lines 4a-c

    # TODO: Implement lines 5a-c

    # TODO: Implement lines 6a-c

    # Line 7a is set inside aggregate_schedule_d
    context.schedule_d_mod.aggregate_schedule_d(context, prior_year_return)

    # Note: 7b "Schedule D not required": always unchecked. We file Schedule D whenever there are sales,
    # capital gain distributions, or a loss carryover, even when Exception 1 would let us skip it.
    # "Includes child's capital gain or (loss)": always unchecked (no Form 8814) since the applicant has no children.

    # TODO: Implement line 8

    # Total income
    # TODO: Append lines 4b, 5b, 6b, 8 once implemented
    context.form_1040.line_9 = sum(
        x or 0
        for x in (
            context.form_1040.line_1z,
            context.form_1040.line_2b,
            context.form_1040.line_3b,
            context.form_1040.line_7a,
        )
    )

    # TODO: Implement line 10

    # AGI
    context.form_1040.line_11a = context.form_1040.line_9 - context.form_1040.line_10
    context.form_1040.line_11b = context.form_1040.line_11a

    # Note: Line 12a-12d checkboxes: all unchecked. We assume: not claimable as a dependent, not MFS, not
    # dual-status, under 65, not blind. Revisit if any of these change (they change the standard deduction).

    # TODO: Implement Schedule A. Then, change line 12e so it picks between standard/itemized deduction depending on the
    # greater value.
    context.form_1040.line_12e = standard_deduction

    # TODO: Look into the necessity of implementing lines 13a-b

    # TODO: If lines 13a-b get implemented, append those to the sum of line 14
    context.form_1040.line_14 = context.form_1040.line_12e

    context.form_1040.line_15 = max(
        context.form_1040.line_11b - context.form_1040.line_14, 0
    )

    if context.schedule_d.line_20 is False:
        context.form_1040.line_16_amt = (
            context.schedule_d_mod.compute_schedule_d_tax_worksheet(context)
        )
    elif context.schedule_d.line_20 is True or context.schedule_d.line_22 is True:
        context.form_1040.line_16_amt = (
            compute_qualified_dividends_and_capital_gain_tax_worksheet(context)
        )
    else:
        context.form_1040.line_16_amt = library.calculate_income_tax(
            context.form_1040.line_15, constants.TAX_BRACKETS[filing_status]
        )

    # TODO: Implement line 17

    context.form_1040.line_18 = (
        context.form_1040.line_16_amt + context.form_1040.line_17
    )

    # TODO: Implement line 19

    # TODO: Implement line 20

    context.form_1040.line_21 = context.form_1040.line_19 + context.form_1040.line_20

    context.form_1040.line_22 = max(
        context.form_1040.line_18 - context.form_1040.line_21, 0
    )

    # TODO: Implement line 23

    context.form_1040.line_24 = context.form_1040.line_22 + context.form_1040.line_23

    # TODO: Implement line 25c
    context.form_1040.line_25a = w2_federal_tax_withheld
    context.form_1040.line_25b = sum(
        [
            context.schedule_b.federal_tax_withheld_interest,
            context.schedule_b.federal_tax_withheld_dividends,
            context.schedule_d.federal_tax_withheld,
        ]
    )
    context.form_1040.line_25d = sum(
        [
            context.form_1040.line_25a,
            context.form_1040.line_25b,
            context.form_1040.line_25c,
        ]
    )

    # TODO: Implement line 26

    # TODO: Implement lines 27a-c

    # TODO: Implement line 28

    # TODO: Implement line 29

    # TODO: Implement line 30

    # TODO: Implement line 31

    context.form_1040.line_32 = sum(
        [
            context.form_1040.line_27a,
            context.form_1040.line_28_actc_amt,
            context.form_1040.line_29,
            context.form_1040.line_30,
            context.form_1040.line_31,
        ]
    )

    context.form_1040.line_33 = sum(
        [
            context.form_1040.line_25d,
            context.form_1040.line_26,
            context.form_1040.line_32,
        ]
    )

    if context.form_1040.line_33 > context.form_1040.line_24:
        context.form_1040.line_34 = (
            context.form_1040.line_33 - context.form_1040.line_24
        )

    # Refund
    # TODO: Implement line_35a_form_8888
    if context.form_1040.line_34 > 0:
        context.form_1040.line_35a_amt = refund_amound_to_taxpayer
        # TODO: Implement lines 35b-d

        context.form_1040.line_36 = estimated_tax_next_year

    # Tax owed
    context.form_1040.line_37 = max(
        context.form_1040.line_24 - context.form_1040.line_33, 0
    )

    # TODO: Implement line 38


# Computes the Qualified Dividends and Capital Gain Tax Worksheet and saves it to the user's local app data directory.
# Arguments:
#   context: The tax context object containing the current tax year and other relevant information.
# Return values:
#   line_25: The computed tax amount from the Qualified Dividends and Capital Gain Tax Worksheet.
def compute_qualified_dividends_and_capital_gain_tax_worksheet(context):
    worksheet = {"tax_year": context.tax_year}

    # Any lines mentioning Form 2555 are irrelevant to us.

    worksheet["line_1"] = context.form_1040.line_15
    worksheet["line_2"] = context.form_1040.line_3a

    if context.schedule_d_mod.is_filing_schedule_d(context):
        worksheet["line_3"] = [
            True,
            min(context.schedule_d.net_long_term_gain_loss, context.schedule_d.line_16),
        ]
        if (
            context.schedule_d.net_long_term_gain_loss <= 0
            or context.schedule_d.line_16 <= 0
        ):
            worksheet["line_3"] = [True, 0]
    else:
        worksheet["line_3"] = [False, context.form_1040.line_7a]

    worksheet["line_4"] = worksheet["line_2"] + worksheet["line_3"][1]
    worksheet["line_5"] = max(worksheet["line_1"] - worksheet["line_4"], 0)

    worksheet["line_6"] = context.constants.QDCGT_ZERO_RATE_MAX[context.filing_status]

    worksheet["line_7"] = min(worksheet["line_1"], worksheet["line_6"])
    worksheet["line_8"] = min(worksheet["line_5"], worksheet["line_7"])
    worksheet["line_9"] = (
        worksheet["line_7"] - worksheet["line_8"]
    )  # This is taxed at 0%
    worksheet["line_10"] = min(worksheet["line_1"], worksheet["line_4"])
    worksheet["line_11"] = worksheet["line_9"]
    worksheet["line_12"] = worksheet["line_10"] - worksheet["line_11"]

    worksheet["line_13"] = context.constants.QDCGT_FIFTEEN_RATE_MAX[
        context.filing_status
    ]

    worksheet["line_14"] = min(worksheet["line_1"], worksheet["line_13"])
    worksheet["line_15"] = worksheet["line_5"] + worksheet["line_9"]
    worksheet["line_16"] = max(worksheet["line_14"] - worksheet["line_15"], 0)
    worksheet["line_17"] = min(worksheet["line_12"], worksheet["line_16"])
    worksheet["line_18"] = library.irs_round(worksheet["line_17"] * 0.15)
    worksheet["line_19"] = worksheet["line_9"] + worksheet["line_17"]
    worksheet["line_20"] = worksheet["line_10"] - worksheet["line_19"]
    worksheet["line_21"] = library.irs_round(worksheet["line_20"] * 0.2)
    worksheet["line_22"] = library.calculate_income_tax(
        worksheet["line_5"], context.constants.TAX_BRACKETS[context.filing_status]
    )
    worksheet["line_23"] = (
        worksheet["line_18"] + worksheet["line_21"] + worksheet["line_22"]
    )
    worksheet["line_24"] = library.calculate_income_tax(
        worksheet["line_1"], context.constants.TAX_BRACKETS[context.filing_status]
    )
    worksheet["line_25"] = library.irs_round(
        min(worksheet["line_23"], worksheet["line_24"])
    )

    save_qualified_dividends_and_capital_gain_tax_worksheet(context, worksheet)
    qualified_dividends_and_capital_gain_tax_worksheet_fillout(context)
    return worksheet["line_25"]


def save_qualified_dividends_and_capital_gain_tax_worksheet(context, worksheet):
    local_app_data_dir = library.get_data_dir()
    worksheet_file = os.path.join(
        local_app_data_dir,
        f"qualified_dividends_and_capital_gain_tax_worksheet_{context.tax_year}.json",
    )

    with open(worksheet_file, "w") as f:
        json.dump(worksheet, f, indent=4)


def load_qualified_dividends_and_capital_gain_tax_worksheet(context):
    path = os.path.join(
        library.get_data_dir(),
        f"qualified_dividends_and_capital_gain_tax_worksheet_{context.tax_year}.json",
    )
    with open(path, "r") as f:
        return json.load(f)


def save_current_year_return(context):
    tax_return = {
        "tax_year": context.tax_year,
        "form_1040_line_15": context.form_1040.line_11b - context.form_1040.line_14,
        "schedule_d_line_7": context.schedule_d.net_short_term_gain_loss,
        "schedule_d_line_15": context.schedule_d.net_long_term_gain_loss,
        "schedule_d_line_16": context.schedule_d.line_16,
        "schedule_d_line_21": context.schedule_d.line_21,
    }
    library.save_tax_return(context.tax_year, tax_return)


def print_summary(context):
    f = context.form_1040
    d = context.schedule_d
    rows = [
        ("Total income (line 9)", f.line_9),
        ("Adjusted gross income (line 11)", f.line_11b),
        ("Standard deduction (line 12e)", f.line_12e),
        ("Taxable income (line 15)", f.line_15),
        ("Tax (line 16)", f.line_16_amt),
        ("Total tax (line 24)", f.line_24),
        ("Total payments (line 33)", f.line_33),
        ("Overpaid / refund (line 34)", f.line_34),
        ("Refunded to you (line 35a)", f.line_35a_amt),
        ("Applied to estimated tax (line 36)", f.line_36),
        ("Amount you owe (line 37)", f.line_37),
        ("Capital gain or loss (line 7a)", f.line_7a),
        ("Schedule D net short-term (line 7)", d.net_short_term_gain_loss),
        ("Schedule D net long-term (line 15)", d.net_long_term_gain_loss),
    ]
    print("\n=== RETURN SUMMARY ===")
    for label, value in rows:
        print(f"{label:<40} ${value:,}")


def qualified_dividends_and_capital_gain_tax_worksheet_fillout(context):
    form = form_fillout.Form(
        f"{library.FED_FORM_DIR}{context.tax_year}/f_qualified_dividends_and_capital_gain_tax_worksheet.pdf"
    )
    qualified_dividends_and_capital_gain_tax_worksheet = (
        load_qualified_dividends_and_capital_gain_tax_worksheet(context)
    )

    form.put(1, qualified_dividends_and_capital_gain_tax_worksheet["line_1"])
    form.put(2, qualified_dividends_and_capital_gain_tax_worksheet["line_2"])
    form.put(3, qualified_dividends_and_capital_gain_tax_worksheet["line_3"][1])

    if qualified_dividends_and_capital_gain_tax_worksheet["line_3"][0] is True:
        form.put(4, True)
    else:
        form.put(6, True)

    form.put(
        7,
        library.pdf_amount(
            qualified_dividends_and_capital_gain_tax_worksheet["line_4"]
        ),
    )
    form.put(8, qualified_dividends_and_capital_gain_tax_worksheet["line_5"])
    form.put(10, qualified_dividends_and_capital_gain_tax_worksheet["line_6"])
    form.put(11, qualified_dividends_and_capital_gain_tax_worksheet["line_7"])
    form.put(12, qualified_dividends_and_capital_gain_tax_worksheet["line_8"])
    form.put(13, qualified_dividends_and_capital_gain_tax_worksheet["line_9"])
    form.put(14, qualified_dividends_and_capital_gain_tax_worksheet["line_10"])
    form.put(15, qualified_dividends_and_capital_gain_tax_worksheet["line_11"])
    form.put(16, qualified_dividends_and_capital_gain_tax_worksheet["line_12"])
    form.put(20, qualified_dividends_and_capital_gain_tax_worksheet["line_13"])
    form.put(22, qualified_dividends_and_capital_gain_tax_worksheet["line_14"])
    form.put(24, qualified_dividends_and_capital_gain_tax_worksheet["line_15"])
    form.put(25, qualified_dividends_and_capital_gain_tax_worksheet["line_16"])
    form.put(26, qualified_dividends_and_capital_gain_tax_worksheet["line_17"])
    form.put(27, qualified_dividends_and_capital_gain_tax_worksheet["line_18"])
    form.put(28, qualified_dividends_and_capital_gain_tax_worksheet["line_19"])
    form.put(29, qualified_dividends_and_capital_gain_tax_worksheet["line_20"])
    form.put(30, qualified_dividends_and_capital_gain_tax_worksheet["line_21"])
    form.put(31, qualified_dividends_and_capital_gain_tax_worksheet["line_22"])
    form.put(32, qualified_dividends_and_capital_gain_tax_worksheet["line_23"])
    form.put(33, qualified_dividends_and_capital_gain_tax_worksheet["line_24"])
    form.put(34, qualified_dividends_and_capital_gain_tax_worksheet["line_25"])

    form.save(
        f"{library.get_data_dir()}/{context.tax_year}/supplementary/federal/f_qualified_dividends_and_capital_gain_tax_worksheet.pdf"
    )


# This handles IRA distributions.
def f1040_compute_lines_4a_to_4c(context):
    for entry in context.form_1099r.f1099r_entries:
        if account_is_ira(entry) is True:
            pass


# Checks if the retirement account is an IRA
# Arguments:
#   entry: The individual IRS Form 1099-R entry
# Return values:
#   bool: True if account is IRA, false if not IRA.
def account_is_ira(entry):
    ira_distribution_codes = ["J", "K", "N", "Q", "R", "S", "T", "Y"]
    if entry["account_ira_sep_simple"] is True or (
        any(c in entry["distribution_code"] for c in ira_distribution_codes)
    ):
        return True

    return False


# Checks exception 1 as per IRS Form 1040 instructions lines 4a-4b
# Arguments:
#   entry: The individual IRS Form 1099-R entry
def check_ira_exception_one(entry):
    # TODO: Code G with box 7b checked is automatic rollover, check box 4c.
    pass

    # First check if the distribution can even possibly be considered a rollover.
    # This can be done by checking the distribution code they have in box 7a.
    # TODO: This check may now be unnecessary. When collecting 1099-R data,
    # we ask the user if the distribution contained a rollover and amount if so.
    # Therefore this check becomes irrevelant.
    # ineligible_rollover_codes = ["5", "8", "N", "P", "R", "Y"]
    # if any(c in entry["distribution_code"] for c in ineligible_rollover_codes):
    #     return
