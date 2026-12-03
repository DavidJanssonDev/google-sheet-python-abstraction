
# ==================
#  IMPORTS
# ==================

from enum import StrEnum

# ==================
#  CLASS
# ==================

class SheetType(StrEnum):
    GRID = "GRID"  # a normal worksheet of cells
    OBJECT = "OBJECT"  # a chart or image on its own tab, with no cell grid
    DATA_SOURCE = "DATA_SOURCE"
    OTHER = "OTHER"  # a type this library does not know yet