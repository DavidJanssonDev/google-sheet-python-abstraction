"""OAuth scopes (permissions) that can be requested from Google."""

# ========================================================================
#                           IMPORT
# ========================================================================

from enum import StrEnum

# ========================================================================
#                           CLASS
# ========================================================================

class Scope(StrEnum):
    SHEETS = "https://www.googleapis.com/auth/spreadsheets"
    SHEETS_READONLY = "https://www.googleapis.com/auth/spreadsheets.readonly"
    DRIVE_FILE = "https://www.googleapis.com/auth/drive.file"
    DRIVE_READONLY = "https://www.googleapis.com/auth/drive.readonly"


DEFAULT_SCOPES: tuple[Scope, ...] = (Scope.SHEETS,)
