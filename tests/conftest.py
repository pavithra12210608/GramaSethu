"""Keep the test suite away from a developer's local demonstration database."""

import os
import tempfile
from pathlib import Path
import sys


_db_fd, _test_db_path = tempfile.mkstemp(prefix="gramasethu-tests-", suffix=".db")
os.close(_db_fd)
os.environ["DATABASE_URL"] = f"sqlite:///{Path(_test_db_path).as_posix()}"


def pytest_unconfigure(config):
    database_module = sys.modules.get("backend.app.database.session")
    if database_module is not None:
        database_module.engine.dispose()
    try:
        Path(_test_db_path).unlink()
    except FileNotFoundError:
        pass
