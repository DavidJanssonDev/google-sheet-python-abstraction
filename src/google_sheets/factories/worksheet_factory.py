from google_sheets.factories._parse import Reader
from google_sheets.factories.base import Parser
from google_sheets.factories.style_factory import ColorFactory
from google_sheets.models.style.color import Color
from google_sheets.models.worksheet.grid_properties import GridProperties
from google_sheets.models.worksheet.sheet_type import SheetType
from google_sheets.models.worksheet.worksheet_info import WorksheetInfo


class GridPropertiesFactory(Parser[GridProperties]):
    def read(self, reader: Reader) -> GridProperties:
        return GridProperties(
            row_count=reader.require_int("rowCount"),
            column_count=reader.require_int("columnCount"),
            frozen_row_count=reader.int_or("frozenRowCount", 0),
            frozen_column_count=reader.int_or("frozenColumnCount", 0),
            hide_gridlines=reader.bool_or("hideGridlines", False),
        )


class WorksheetFactory(Parser[WorksheetInfo]):
    """Reads one entry of the response's `sheets` array. Cell data is not handled here."""

    def __init__(
        self,
        grid_properties: Parser[GridProperties] | None = None,
        color: Parser[Color] | None = None,
    ) -> None:
        self._grid_properties = grid_properties or GridPropertiesFactory()
        self._color = color or ColorFactory()

    def read(self, reader: Reader) -> WorksheetInfo:
        props = reader.require_object("properties")
        grid = props.optional_object("gridProperties")
        tab_color = props.optional_object("tabColor")
        
        return WorksheetInfo(
            sheet_id=props.require_int("sheetId"),
            title=props.require_str("title"),
            index=props.require_int("index"),
            sheet_type=_sheet_type(props.optional_str("sheetType")),
            grid=self._grid_properties.read(grid) if grid is not None else None,
            hidden=props.bool_or("hidden", False),
            right_to_left=props.bool_or("rightToLeft", False),
            tab_color=self._color.read(tab_color) if tab_color is not None else None,
        )


def _sheet_type(value: str | None) -> SheetType:
    """Unknown or missing types become OTHER, so a new Google value never crashes parsing."""
    try:
        return SheetType(value) if value is not None else SheetType.OTHER
    except ValueError:
        return SheetType.OTHER