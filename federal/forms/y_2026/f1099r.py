import form_fillout
import library


class form_1099r_context:
    def __init__(self):
        self.f1099r_entries = []


# Distributions from 1099-R forms
# Only the fields from the form that are expected from me are implemented.
# Not implemented:
# - Box 3: Capital gain
# - Box 6: NUA in employer's securities
# - Box 7c: Trump account
# - Box 7d: Earnings on excess contrib.
# - Box 8a: Other
# - Box 8b: Percentage of annuity contract
# - Box 9a: Percentage of total dist.
# - Box 9b: Total employee contrib.
# - Box 12: FATCA filing requirement
# - Box 13: Date of payment
# For boxes 14-19, it's unlikely these will be filled out. If they are, we can handle these manually.
def collect_1099_r(context):
    form_avail = input(
        "Please gather all of your 1099-R forms. If none, enter 'n', otherwise press Enter. "
    )

    if form_avail == "n":
        return

    while True:
        try:
            payer = input("Enter the name of the payer from a 1099-R form: ").strip()
            gross_distribution = float(
                input("Enter the total gross distribution from box 1 (0 if blank): ")
            )
            taxable_amount = float(
                input("Enter the total taxable amount from box 2a (0 if blank): ")
            )

            # If checked, don't trust taxable_amount value, will need to work it out ourselves.
            while True:
                taxable_amount_not_determined = (
                    input(
                        'In box 2b is the "Taxable amount not determined" checkbox checked (y/n)? '
                    )
                    .strip()
                    .lower()
                )

                match taxable_amount_not_determined:
                    case "y":
                        taxable_amount_not_determined = True
                        break
                    case "n":
                        taxable_amount_not_determined = False
                        break
                    case _:
                        print("Invalid input. Please enter 'y' or 'n'.")

            while True:
                total_distribution = (
                    input(
                        'In box 2b is the "Total distribution" checkbox checked (y/n)? '
                    )
                    .strip()
                    .lower()
                )

                match total_distribution:
                    case "y":
                        total_distribution = True
                        break
                    case "n":
                        total_distribution = False
                        break
                    case _:
                        print("Invalid input. Please enter 'y' or 'n'.")

            federal_tax_withheld = float(
                input(
                    "Enter the total federal income tax withheld from box 4 (0 if blank): "
                )
            )
            # A superior variable name could not be found.
            money_already_taxed = float(
                input(
                    "Enter the total employee contributions/designated Roth contributions or insurance premiums from box 5 (0 if blank):"
                )
            )
            distribution_code = (
                input(
                    "Enter the distribution code from box 7a (Warning: this should NOT be blank AND you should only see a max of 2 codes): "
                )
                .strip()
                .upper()
            )

            while True:
                account_ira_sep_simple = (
                    input('In box 7b is the "IRA/SEP/SIMPLE" checkbox checked (y/n)? ')
                    .strip()
                    .lower()
                )

                match account_ira_sep_simple:
                    case "y":
                        account_ira_sep_simple = True
                        break
                    case "n":
                        account_ira_sep_simple = False
                        break
                    case _:
                        print("Invalid input. Please enter 'y' or 'n'.")

            allocable_to_irr_within_5_years = float(
                input(
                    "Enter the amount allocable to IRR within 5 years from box 10 (0 if blank): "
                )
            )
            first_year_designated_roth_contribution = int(
                input(
                    "Enter the 1st year of designated Roth contributions (0 if blank): "
                )
            )

            entry = {
                "payer": payer,
                "gross_distribution": gross_distribution,
                "taxable_amount": taxable_amount,
                "taxable_amount_not_determined": taxable_amount_not_determined,
                "total_distribution": total_distribution,
                "federal_tax_withheld": federal_tax_withheld,
                "money_already_taxed": money_already_taxed,
                "distribution_code": distribution_code,
                "account_ira_sep_simple": account_ira_sep_simple,
                "allocable_to_irr_within_5_years": allocable_to_irr_within_5_years,
                "first_year_designated_roth_contribution": first_year_designated_roth_contribution,
            }

            if not any(c in distribution_code for c in "GH"):
                while True:
                    has_60_day_rollover = (
                        input(
                            "Was this money paid to you, and did you then put any of it into an IRA or workplace plan (y/n)? "
                        )
                        .strip()
                        .lower()
                    )

                    match has_60_day_rollover:
                        case "y":
                            raise SystemExit(
                                "STOP: This tool does not support 60-day rollovers."
                            )
                        case "n":
                            break
                        case _:
                            print("Invalid input. Please enter 'y' or 'n'.")

            # ira_rolled_over, ira_amount_rolled_over = (
            #     get_ira_rollover_status_and_amount(entry)
            # )

            # entry["ira_rolled_over"] = ira_rolled_over
            # entry["ira_amount_rolled_over"] = ira_amount_rolled_over

            context.form_1099r.f1099r_entries.append(entry)

            while True:
                more_1099_r = (
                    input("Do you have another 1099-R to enter? (yes/no): ")
                    .strip()
                    .lower()
                )
                if more_1099_r == "no" or more_1099_r == "yes":
                    break
                else:
                    print("Invalid input. Please enter 'yes' or 'no'.")

            if more_1099_r == "no":
                break
        except ValueError:
            print("Invalid input. Please enter a numeric value.")


# Asks user if IRA was rolled over, and if so, the amount rolled over.
# Arguments:
#   entry: The individual IRS Form 1099-R entry
# Return values:
#   ira_rolled_over -> bool: Status as to whether IRA was rolled over or not
#   ira_amount_rolled_over -> float: Amount rolled over (if at all)
# def get_ira_rollover_status_and_amount(entry):
#     ira_rolled_over = False
#     ira_amount_rolled_over = 0

#     if check_if_eligible_ira_rollover(entry) is True:
#         while True:
#             rolled_over = (
#                 input("Does this distribution include a 60-day rollover (y/n)? ")
#                 .strip()
#                 .lower()
#             )
#             if rolled_over == "y" or rolled_over == "n":
#                 break
#             else:
#                 print("Invalid input. Please enter 'y' or 'n'.")

#         if rolled_over == "y":
#             ira_rolled_over = True

#         if ira_rolled_over is True:
#             ira_amount_rolled_over = float(input("Enter the amount rolled over: "))

#     return ira_rolled_over, ira_amount_rolled_over


# Checks if we have an elgibie IRA rollover
# Arguments:
#   entry: The individual IRS Form 1099-R entry
# Return values:
#   bool: True if IRA rollover is eligible, false if ineligible


# TODO: there are more checks needed to see if the rollover was eligible as the codes don't say enough.
# TODO: Ask about the 1 rollover per year
# def check_if_eligible_ira_rollover(entry):
#     eligible_ira_rollover_codes = [
#         "1",
#         "2",
#         "3",
#         "7",
#         "J",
#         "K",
#         "Q",
#         "S",
#         "T",
#         "4",
#     ]
#     if context.form_1040_context.account_is_ira(entry) is True:
#         # Ensures the distribution code only contains eligible IRA rollover codes.
#         # Example: "7A" would return False since 'A' is not an eligible code.
#         # Example: "1K" would pass that test (not return True yet though) since both '1' and 'K' are eligible codes.
#         if not all(c in eligible_ira_rollover_codes for c in distribution_code):
#             return False
#         elif distribution_code == "4":
#             user_is_spouse = (
#                 input("Are you the spouse of the deceased person (y/n)? ")
#                 .strip()
#                 .lower()
#             )
#             if user_is_spouse == "n":
#                 return False

#     return False


# TODO: Handle codes in box 7a
