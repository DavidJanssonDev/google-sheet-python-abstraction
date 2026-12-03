"""Checked reading of Google's JSON.

Factories read a response through a `Reader`. It knows its position in the
response (for example `sheets[1].properties`), so a bad response fails with a
message naming exactly which field was wrong.

This is the only module that deals with untyped JSON values. Everything built
from it is fully typed.
"""

# ========================================================================
#                           IMPORTS
# ========================================================================

from collections.abc import Mapping
from typing import TypeGuard

from google_sheets.exceptions import UnexpectedResponseError

# ========================================================================
#                           GLOBALS
# ========================================================================
_TYPE_NAMES = {"NoneType": "null", "dict": "object", "list": "array"}


# ========================================================================
#                      HELPER FUNCTIONS
# ========================================================================

def _describe(value: object) -> str:
    name = type(value).__name__
    return _TYPE_NAMES.get(name, name)


def _is_object(value: object) -> TypeGuard[Mapping[str, object]]:
    return isinstance(value, Mapping)  # JSON object keys are always strings


def _is_array(value: object) -> TypeGuard[list[object]]:
    return isinstance(value, list)


def _is_int(value: object) -> TypeGuard[int]:
    return isinstance(value, int) and not isinstance(value, bool)  # bool is an int in Python


def _is_number(value: object) -> TypeGuard[int | float]:
    # Google sends whole numbers without a decimal point, so 1 is a valid 1.0.
    return isinstance(value, (int, float)) and not isinstance(value, bool)


# ========================================================================
#                           READER
# ========================================================================
class Reader:
    """One JSON object plus its position in the response."""

    def __init__(self, data: Mapping[str, object], path: str = "") -> None:
        self._data = data
        self._path = path


    def _at(self, key: str) -> str:
        return f"{self._path}.{key}" if self._path else key

    def _bad(self, key: str, expected: str) -> UnexpectedResponseError:
        if key not in self._data:
            return UnexpectedResponseError(f"{self._at(key)}: required field is missing")
        found = _describe(self._data[key])
        return UnexpectedResponseError(f"{self._at(key)}: expected {expected}, got {found}")

    def _absent(self, key: str) -> bool:
        return self._data.get(key) is None

    # ---- required fields: a missing or wrongly typed value is an error ------

    def require_str(self, key: str) -> str:
        value = self._data.get(key)
        if isinstance(value, str):
            return value
        raise self._bad(key, "str")

    def require_int(self, key: str) -> int:
        value = self._data.get(key)
        if _is_int(value):
            return value
        raise self._bad(key, "int")

    def require_object(self, key: str) -> Reader:
        value = self._data.get(key)
        if _is_object(value):
            return Reader(value, self._at(key))
        raise self._bad(key, "object")

    # ---- optional fields: absent (or null) gives a default; wrong type is an error

    def optional_str(self, key: str) -> str | None:
        if self._absent(key):
            return None
        return self.require_str(key)

    def optional_object(self, key: str) -> Reader | None:
        if self._absent(key):
            return None
        return self.require_object(key)

    def int_or(self, key: str, default: int) -> int:
        if self._absent(key):
            return default
        return self.require_int(key)

    def float_or(self, key: str, default: float) -> float:
        if self._absent(key):
            return default
        value = self._data[key]
        if _is_number(value):
            return float(value)
        raise self._bad(key, "number")

    def bool_or(self, key: str, default: bool) -> bool:
        if self._absent(key):
            return default
        value = self._data[key]
        if isinstance(value, bool):
            return value
        raise self._bad(key, "bool")

    # ---- arrays of objects ---------------------------------------------------

    def objects(self, key: str) -> list[Reader]:
        """The readers for each object in an array. A missing array is an empty list."""
        value = self._data.get(key)
        if value is None:
            return []
        if not _is_array(value):
            raise self._bad(key, "array")
        readers: list[Reader] = []
        for index, item in enumerate(value):
            path = f"{self._at(key)}[{index}]"
            if not _is_object(item):
                raise UnexpectedResponseError(f"{path}: expected object, got {_describe(item)}")
            readers.append(Reader(item, path))
        return readers