import os
import shutil

import library
import tax_context


def main():
    print("=== TAX ASSISTANT ===")

    while True:
        try:
            year = int(input("Enter the tax year you are filing for (e.g., 2026): "))
            tax_year = library.load_file_module("constants", year)
            break
        except ValueError:
            print("Invalid tax year. Please try again.")

    while True:
        filing_status = (
            input("Enter your filing status (single/married_filing_jointly): ")
            .strip()
            .lower()
        )
        if filing_status not in tax_year.STANDARD_DEDUCTION:
            print("Invalid filing status. Please try again.")
        else:
            break

    context = tax_context.tax_context(year)
    context.filing_status = filing_status
    context.constants = tax_year

    clear_output_dir(context)

    w2_data = context.f1040_mod.collect_w2()

    wages = w2_data["wages"]
    w2_federal_tax_withheld = w2_data["w2_federal_tax_withheld"]

    filing_data = {
        "year": year,
        "wages": wages,
        "w2_federal_tax_withheld": w2_federal_tax_withheld,
        "context": context,
        "amount_refunded_to_taxpayer": 0,
        "apply_estimated_tax_next_year": 0,
    }

    context.schedule_b_mod.collect_1099_int(context)
    context.schedule_b_mod.collect_1099_div(context)
    context.f8949_mod.collect_1099_b_short_term(context)
    context.f8949_mod.collect_1099_b_long_term(context)
    context.f1040_mod.calculate(filing_data)

    refund = context.form_1040.line_34
    if refund > 0:
        while True:
            filing_data["amount_refunded_to_taxpayer"] = library.irs_round(
                float(
                    input(
                        "Enter the amount based on line 34 that you want refunded to you. "
                        "Note: the amount you put will be rounded to the nearest whole number. "
                    )
                )
            )
            # TODO: Implement routing/account number and type of bank account.
            filing_data["apply_estimated_tax_next_year"] = library.irs_round(
                float(
                    input(
                        f"Enter the amount based on line 34 that you want applied to your {year + 1} estimated tax."
                        "Note: the amount you put will be rounded to the nearest whole number."
                    )
                )
            )

            if (
                filing_data["amount_refunded_to_taxpayer"] >= 0
                and filing_data["apply_estimated_tax_next_year"] >= 0
                and filing_data["amount_refunded_to_taxpayer"]
                + filing_data["apply_estimated_tax_next_year"]
                == refund
            ):
                break

            # If we reached here, the taxpayer's math is incorrect and needs to be redone.
            print(f"The two amounts must add up to ${refund}. Please try again.")

        # Calling calculate a second time just for refund and estimated tax.
        # Not sure if best way but for now, will suffice.
        context.f1040_mod.calculate(filing_data)

    context.f1040_mod.save_current_year_return(context)
    context.f1040_mod.print_summary(context)
    fill_out_forms(context)


# Fills out all IRS (and eventually state) forms. Checks if it is necessary to file form before filling out PDF.
# Arguments:
#   context: The tax context object containing the current tax year and other relevant information.
def fill_out_forms(context):
    if context.schedule_b_mod.is_filing_schedule_b(context):
        context.schedule_b_mod.schedule_b_fillout(context)

    context.f8949_mod.form_8949_fillout(context)

    if context.schedule_d_mod.is_filing_schedule_d(context):
        context.schedule_d_mod.schedule_d_fillout(context)


# Delete last run's output before filling anything, so each run starts from an empty folder
def clear_output_dir(context):
    base = f"{library.get_data_dir()}/{context.tax_year}"
    for sub in ("federal", "supplementary"):
        path = os.path.join(base, sub)
        if os.path.exists(path):
            shutil.rmtree(path)


if __name__ == "__main__":
    main()
