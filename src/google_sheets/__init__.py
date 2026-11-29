from google_sheets.api import SheetsResourceHolder, build_sheets_service
from google_sheets.authentication import DEFAULT_SCOPES, CredentialsManager, Scope
from google_sheets.exceptions import (
    AuthenticationError,
    InvalidRangeError,
    QuotaExceededError,
    SheetsError,
    SpreadsheetNotFoundError,
    WorksheetNotFoundError,
)

__version__ = "0.1.0"

__all__ = [
    "DEFAULT_SCOPES",
    "AuthenticationError",
    "CredentialsManager",
    "InvalidRangeError",
    "QuotaExceededError",
    "Scope",
    "SheetsError",
    "SheetsResourceHolder",
    "SpreadsheetNotFoundError",
    "WorksheetNotFoundError",
    "__version__",
    "build_sheets_service",
]
