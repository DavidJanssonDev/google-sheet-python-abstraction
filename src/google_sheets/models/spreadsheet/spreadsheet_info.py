
# ==================
#  IMPORTS
# ==================

from dataclasses import dataclass

from google_sheets.models.worksheet.worksheet_info import WorksheetInfo

# ==================
#  CLASS
# ==================

@dataclass(frozen=True, slots=True)
class SpreadsheetInfo:
    """What Google tells us about a spreadsheet (the file), without any cell contents."""

    spreadsheet_id: str
    title: str
    worksheets: tuple[WorksheetInfo, ...]
    url: str | None = None
    locale: str | None = None
    time_zone: str | None = None

        