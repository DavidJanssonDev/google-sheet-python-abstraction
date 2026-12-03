from google_sheets.factories.base import Builder, Parser
from google_sheets.factories.spreadsheet_factory import SpreadsheetFactory
from google_sheets.factories.style_factory import ColorFactory
from google_sheets.factories.worksheet_factory import GridPropertiesFactory, WorksheetFactory


class ModelFactories:
    """Wires the factories together. Create one and use its attributes:

    factories = ModelFactories()
    info = factories.spreadsheet.parse(holder.spreadsheets_get(spreadsheet_id))
    """

    def __init__(self) -> None:
        self.color = ColorFactory()
        self.grid_properties = GridPropertiesFactory()
        self.worksheet = WorksheetFactory(self.grid_properties, self.color)
        self.spreadsheet = SpreadsheetFactory(self.worksheet)


__all__ = [
    "Builder",
    "ColorFactory",
    "GridPropertiesFactory",
    "ModelFactories",
    "Parser",
    "SpreadsheetFactory",
    "WorksheetFactory",
]
