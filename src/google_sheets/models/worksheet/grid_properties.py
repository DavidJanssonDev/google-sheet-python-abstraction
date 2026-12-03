
# ==================
#  IMPORTS
# ==================

from dataclasses import dataclass

# ==================
#  CLASS
# ==================

@dataclass(frozen=True, slots=True)
class GridProperties:
    """The size and frozen areas of a worksheet's cell grid."""

    row_count: int
    column_count: int
    frozen_row_count: int = 0
    frozen_column_count: int = 0
    hide_gridlines: bool = False
