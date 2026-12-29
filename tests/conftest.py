import pytest


@pytest.fixture(autouse=True)
def isolated_history_db(tmp_path, monkeypatch):
    """Point every test at a throwaway database so tests never touch real history."""
    monkeypatch.setenv("NEQSTRON_DB", str(tmp_path / "history-test.db"))