# ========================================================================
#                           Imports
# ========================================================================

from google_sheets.factories._parse import Reader
from google_sheets.factories.base import Parser
from google_sheets.factories.worksheet_factory import WorksheetFactory
from google_sheets.models.spreadsheet.spreadsheet_info import SpreadsheetInfo
from google_sheets.models.worksheet.worksheet_info import WorksheetInfo

# ========================================================================
#                              Classes
# ========================================================================

class SpreadsheetFactory(Parser[SpreadsheetInfo]):
    """Reads the response of `spreadsheets().get()` (metadata only, no cell data)."""

    def __init__(self, worksheet: Parser[WorksheetInfo] | None = None) -> None:
        self._worksheet = worksheet or WorksheetFactory()

    def read(self, reader: Reader) -> SpreadsheetInfo:
        props = reader.require_object("properties")
        return SpreadsheetInfo(
            spreadsheet_id=reader.require_str("spreadsheetId"),
            title=props.require_str("title"),
            worksheets=tuple(self._worksheet.read(sheet) for sheet in reader.objects("sheets")),
            url=reader.optional_str("spreadsheetUrl"),
            locale=props.optional_str("locale"),
            time_zone=props.optional_str("timeZone"),
        )