
# ========================================================================
#                           IMPORTS
# ========================================================================

from google_sheets.factories._parse import Reader
from google_sheets.factories.base import Parser
from google_sheets.models.style.color import Color

# ========================================================================
#                           CLASS
# ========================================================================

class ColorFactory(Parser[Color]):
    """Google omits a channel that is 0, so missing channels are 0.0."""

    def read(self, reader: Reader) -> Color:
        return Color(
            red=reader.float_or("red", 0.0),
            green=reader.float_or("green", 0.0),
            blue=reader.float_or("blue", 0.0),
        )

    def build(self, model: Color) -> dict[str, object]:
        return {"red": model.red, "green": model.green, "blue": model.blue}