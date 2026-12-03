
# ==================
#  IMPORTS
# ==================

from dataclasses import dataclass

# ==================
#  CLASS
# ==================

@dataclass(frozen=True, slots=True)
class Color:
    """An RGB colour with each channel from 0.0 to 1.0, the way Google stores it."""

    red: float = 0.0
    green: float = 0.0
    blue: float = 0.0

    @property
    def hex(self) -> str:
        """The colour as `#rrggbb`."""
        hex_red, hex_green, hex_blue = (round(channel * 255) for channel in (self.red, self.green, self.blue))
        return f"#{hex_red:02x}{hex_green:02x}{hex_blue:02x}"

    