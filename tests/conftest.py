"""Pytest configuration: isolates tests from the real farmtwin.db and
forces Demo Mode so tests never depend on network access or API keys."""
import os
import sys
import tempfile
from pathlib import Path

# Must run BEFORE any project module (esp. config.py) is imported.
os.environ["FORCE_DEMO_MODE"] = "true"
_tmp_db = Path(tempfile.gettempdir()) / "farmtwin_test.db"
if _tmp_db.exists():
    _tmp_db.unlink()
os.environ["FARMTWIN_DB_PATH"] = str(_tmp_db)

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest  # noqa: E402

from database.database import init_db  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def _init_test_db():
    init_db()
    yield
