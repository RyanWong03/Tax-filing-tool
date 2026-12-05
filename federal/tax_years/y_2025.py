# Tax year constants for 2025
# Filed in early 2026

tax_year = 2025

STANDARD_DEDUCTION = {
    "single": 15750,
    "married_filing_jointly": 31500,
}

TAX_BRACKETS = {
    "single": [
        (0, 11925, 0.10),
        (11925, 48475, 0.12),
        (48475, 103350, 0.22),
        (103350, 197300, 0.24),
        (197300, 250525, 0.32),
        (250525, 626350, 0.35),
        (626350, float("inf"), 0.37),
    ],
    "married_filing_jointly": [
        (0, 23850, 0.10),
        (23850, 96950, 0.12),
        (96950, 206700, 0.22),
        (206700, 394600, 0.24),
        (394600, 501050, 0.32),
        (501050, 751600, 0.35),
        (751600, float("inf"), 0.37),
    ],
}

# Qualified Dividends and Capital Gain Tax Worksheet thresholds for 2025
QDCGT_ZERO_RATE_MAX = {
    "single": 48350,
    #'married_filing_separately': 48350,
    "married_filing_jointly": 96700,
    #'qualifying_surviving_spouse': 96700,
    #'head_of_household': 64750,
}

QDCGT_FIFTEEN_RATE_MAX = {
    "single": 533400,
    #'married_filing_separately': 300000,
    "married_filing_jointly": 600050,
    #'qualifying_surviving_spouse': 600050,
    #'head_of_household': 566700,
}

# Schedule D: Max capital losses deductible in a year against ordinary income
SCHEDULE_D_CAPITAL_LOSS_DEDUCTION_LIMIT = {
    "single": 3000,  # Includes everything except married filing separately
    "married_filing_jointly": 3000,
    #'married_filing_separately': 1500,
}

SCHEDULE_B_THRESHOLD = 1500
