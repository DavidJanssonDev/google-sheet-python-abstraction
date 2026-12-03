# ========================================================================
#                           IMPORTS
# ========================================================================

from abc import ABC, abstractmethod
from collections.abc import Mapping
from typing import Protocol

from google_sheets.factories._parse import Reader

# ========================================================================
#                        CLASSES
# ========================================================================

class Parser[T](ABC):
    """Turns Google's JSON into a model. Subclasses implement `read`."""

    @abstractmethod
    def read(self, reader: Reader) -> T:
        """Parse from a reader. Parent factories call this, so error paths carry through."""

    def parse(self, data: Mapping[str, object]) -> T:
        """Parse a whole response object."""
        return self.read(Reader(data))


class Builder[T](Protocol):
    """Turns a model into the JSON Google expects. Used by the style factories from M7."""

    def build(self, model: T) -> dict[str, object]: ...