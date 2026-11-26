import google_sheets
from google_sheets import AuthenticationError, SheetsError, WorksheetNotFoundError


def test_vertion_is_set() -> None:
    assert google_sheets.__version__ == "0.1.0"


def test_exceptions_share_base() -> None:
    assert issubclass(AuthenticationError, SheetsError)
    assert issubclass(WorksheetNotFoundError, SheetsError)
