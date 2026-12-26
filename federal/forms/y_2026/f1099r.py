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
def aggregate_1099_r(context):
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

        except ValueError:
            print("Invalid input. Please enter a numeric value.")
