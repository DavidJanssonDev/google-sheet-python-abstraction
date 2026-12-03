
# ==================
#  IMPORTS
# ==================

from dataclasses import dataclass

from google_sheets.models.style.color import Color
from google_sheets.models.worksheet.grid_properties import GridProperties
from google_sheets.models.worksheet.sheet_type import SheetType

# ==================
#  CLASS
# ==================

@dataclass(frozen=True, slots=True)
class WorksheetInfo:
    """What Google tells us about one worksheet (a tab), without its cell contents."""

    sheet_id: int  # stable id; unlike the title or index it never changes
    title: str
    index: int  # position among the tabs, starting at 0
    sheet_type: SheetType
    grid: GridProperties | None  # None for tabs with no cell grid, such as chart tabs
    hidden: bool = False
    right_to_left: bool = False
    tab_color: Color | None = None
    