from pathlib import Path

import pytest

import apps
import apps.db as db
from apps.seed import seed

# apps/main.py mounts apps/static at import time. If the frontend folder is not
# in the checkout (for example in CI), create a placeholder so the API can load.
_static = Path(apps.__file__).parent / "static"
if not _static.exists():
    _static.mkdir()
    (_static / "index.html").write_text("<!doctype html><title>RevenueOS</title>")


@pytest.fixture()
def seeded_db(tmp_path, monkeypatch):
    """Point the app at a throwaway SQLite file and load the demo data."""
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "test.db")
    seed()
    return db.DB_PATH
