class SheetsError(Exception):
    """Base class for every error raised by this library."""


class AuthenticationError(SheetsError):
    """Credentials are missing, invalid, expired or revoked."""


class SpreadsheetNotFoundError(SheetsError):
    """The spreadsheet does not exist or is not shared with the account."""


class WorksheetNotFoundError(SheetsError):
    """No worksheet with the given title or ID exists."""


class InvalidRangeError(SheetsError, ValueError):
    """An A1 range or grid range could not be parsed or is out of bounds."""


class QuotaExceededError(SheetsError):
    """The API rate limit was hit and retries were exhausted."""


class UnexpectedResponseError(SheetsError):
    """Google's response did not have the shape this library expects."""
