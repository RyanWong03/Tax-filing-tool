import form_fillout
import library


class form_1099r_context:
    def __init__(self):
        pass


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
            taxable_amount_not_determined = (
                input(
                    'In box 2b is the "Taxable amount not determined" checkbox checked (y/n)? '
                )
                .strip()
                .lower()
            )
            total_distribution = (
                input('In box 2b is the "Total distribution" checkbox checked (y/n)? ')
                .strip()
                .lower()
            )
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
                    "Enter the distribution code from box 7a (Warning: this should NOT be blank): "
                )
                .strip()
                .upper()
            )
            account_ira_sep_simple = (
                input('In box 7b is the "IRA/SEP/SIMPLE" checkbox checked (y/n)? ')
                .strip()
                .lower()
            )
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


# TODO: Handle codes in box 7a
