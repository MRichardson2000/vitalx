import pytest
from unittest.mock import MagicMock


@pytest.fixture
def mock_db_engine():
    """Return a MagicMock SQLAlchemy engine so tests never touch the prod database."""
    engine = MagicMock()
    conn = MagicMock()
    engine.begin.return_value.__enter__.return_value = conn
    engine.begin.return_value.__exit__.return_value = False
    engine.connect.return_value.__enter__.return_value = conn
    engine.connect.return_value.__exit__.return_value = False
    return engine
