import pytest

import library


@pytest.fixture(autouse=True)
def temp_data_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(library, "get_data_dir", lambda: str(tmp_path))
