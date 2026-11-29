"""
Thin holder around the Google Sheets API client.

This is the only module that touches `googleapiclient`. It owns the client,
calls `.execute()`, and turns Google's HTTP errors into this library's own
exceptions. It knows nothing about worksheets, cells or A1 notation.
"""

from collections.abc import Callable, Mapping, Sequence
from functools import cached_property
from types import TracebackType
from typing import TYPE_CHECKING, Protocol, Self

from google.auth.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import Error as GoogleApiError
from googleapiclient.errors import HttpError

from google_sheets.exceptions import (
    AuthenticationError,
    QuotaExceededError,
    SheetsError,
    SpreadsheetNotFoundError,
)

if TYPE_CHECKING:
    # Type-only: the stub class does not exist at runtime.
    from googleapiclient._apis.sheets.v4 import SheetsResource  # pyright: ignore[reportMissingModuleSource]

type ServiceFactory = Callable[[Credentials], SheetsResource]


def build_sheets_service(credentials: Credentials) -> SheetsResource:
    """Build the Sheets v4 client. This makes no network call by itself."""

    try:
        return build("sheets", "v4", credentials=credentials, cache_discovery=False)
    except GoogleApiError as exc:
        raise AuthenticationError("Could not build the Sheets API service") from exc


class _Executable(Protocol):
    """Anything with `.execute()`, which is what Google's request objects provide."""

    def execute(self) -> Mapping[str, object]: ...


class SheetsResourceHolder:
    """
    Owns the Google API client and exposes one method per Google call we use.

    Arguments are plain Python values and results are plain mappings, so
    nothing above this class needs to know about Google's types.
    """

    def __init__(self, credentials: Credentials, *, factory: ServiceFactory = build_sheets_service) -> None:
        self._credentials = credentials
        self._factory = factory

    @cached_property
    def resource(self) -> SheetsResource:
        """
        The Google API client.

        Built on first access and reused after that. Expired tokens are
        refreshed automatically when a request is made, so the client never
        needs to be rebuilt. The client is not thread-safe: use one holder
        per thread.
        """

        return self._factory(self._credentials)

    # ---- spreadsheet-level calls --------------------------------------

    def spreadsheets_get(self, spreadsheet_id: str) -> Mapping[str, object]:
        request = self.resource.spreadsheets().get(spreadsheetId=spreadsheet_id)
        return self._execute(request)

    def batch_update(self, spreadsheet_id: str, requests: Sequence[Mapping[str, object]]) -> Mapping[str, object]:
        """Send structural and formatting requests (worksheets, rows, formats...)."""
        request = self.resource.spreadsheets().batchUpdate(
            spreadsheetId=spreadsheet_id,
            body={"requests": list(requests)},  # pyright: ignore[reportArgumentType]
        )
        return self._execute(request)

    # ---- cell value calls ---------------------------------------------

    def values_get(self, spreadsheet_id: str, range_: str) -> Mapping[str, object]:
        request = self.resource.spreadsheets().values().get(spreadsheetId=spreadsheet_id, range=range_)
        return self._execute(request)

    def values_update(
        self,
        spreadsheet_id: str,
        range_: str,
        values: Sequence[Sequence[object]],
        *,
        raw: bool = False,
    ) -> Mapping[str, object]:
        """Write a 2D block of values. By default Google parses them like typed input
        (so "=SUM(A1:A3)" becomes a formula); `raw=True` stores them exactly as given.
        """
        request = (
            self.resource.spreadsheets()
            .values()
            .update(
                spreadsheetId=spreadsheet_id,
                range=range_,
                valueInputOption="RAW" if raw else "USER_ENTERED",
                body={"values": [list(row) for row in values]},
            )
        )
        return self._execute(request)

    def values_clear(self, spreadsheet_id: str, range_: str) -> Mapping[str, object]:
        request = self.resource.spreadsheets().values().clear(spreadsheetId=spreadsheet_id, range=range_, body={})
        return self._execute(request)

    # ---- lifecycle ----------------------------------------------------

    def close(self) -> None:
        """Close the client if it was ever built. A later access builds a new one."""
        if "resource" in self.__dict__:
            self.resource.close()
            del self.__dict__["resource"]

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        self.close()

    # ---- the one place that talks to the network ----------------------

    @staticmethod
    def _execute(request: _Executable) -> Mapping[str, object]:
        try:
            return request.execute()
        except HttpError as exc:
            raise _map_http_error(exc) from exc


def _map_http_error(exc: HttpError) -> SheetsError:
    status = int(exc.resp.status)
    message = f"Google Sheets API returned HTTP {status}: {exc}"
    if status == 404:
        return SpreadsheetNotFoundError(message)
    if status in (401, 403):
        return AuthenticationError(message)
    if status == 429:
        return QuotaExceededError(message)
    return SheetsError(message)
