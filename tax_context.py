import library


class tax_context:
    def __init__(self, tax_year):
        self.tax_year = tax_year
        self.filing_status = None
        self.constants = None
        self.form_1040 = library.load_file_module("f1040", tax_year).form_1040_context()
        self.schedule_b = library.load_file_module(
            "schedule_b", tax_year
        ).schedule_b_context()
        self.form_8949 = library.load_file_module("f8949", tax_year).form_8949_context()
        self.schedule_d = library.load_file_module(
            "schedule_d", tax_year
        ).schedule_d_context()
        self.form_1099r = library.load_file_module(
            "f1099r", tax_year
        ).form_1099r_context()

        # Modules
        self.f1040_mod = library.load_file_module("f1040", tax_year)
        self.schedule_b_mod = library.load_file_module("schedule_b", tax_year)
        self.f8949_mod = library.load_file_module("f8949", tax_year)
        self.schedule_d_mod = library.load_file_module("schedule_d", tax_year)
        self.f1099r_mod = library.load_file_module("f1099r", tax_year)
