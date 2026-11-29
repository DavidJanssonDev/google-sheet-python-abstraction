"""OAuth scopes (permissions) that can be requested from Google."""

from enum import StrEnum


class Scope(StrEnum):
    SHEETS = "https://www.googleapis.com/auth/spreadsheets"
    SHEETS_READONLY = "https://www.googleapis.com/auth/spreadsheets.readonly"
    DRIVE_FILE = "https://www.googleapis.com/auth/drive.file"
    DRIVE_READONLY = "https://www.googleapis.com/auth/drive.readonly"


DEFAULT_SCOPES: tuple[Scope, ...] = (Scope.SHEETS,)
