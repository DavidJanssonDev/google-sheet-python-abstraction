from collections.abc import Mapping
from typing import Any, cast
from unittest.mock import MagicMock

import httplib2
import pytest
from googleapiclient.errors import Error as GoogleApiError
from googleapiclient.errors import HttpError

from google_sheets.api import SheetsResourceHolder
from google_sheets.api import sheets_resource_holder as mod
from google_sheets.exceptions import (
    AuthenticationError,
    QuotaExceededError,
    SheetsError,
    SpreadsheetNotFoundError,
)


class FakeRequest:
    """Stands in for Google's request object: `.execute()` returns or raises."""

    def __init__(self, result: Mapping[str, object] | None = None, error: Exception | None = None) -> None:
        self._result = result or {}
        self._error = error

    def execute(self) -> Mapping[str, object]:
        if self._error is not None:
            raise self._error
        return self._result


def http_error(status: int) -> HttpError:
    return HttpError(httplib2.Response({"status": str(status)}), b"{}")


def make_holder(request: FakeRequest) -> tuple[SheetsResourceHolder, MagicMock]:
    """A holder whose fake client returns `request` for every call we use."""
    resource = MagicMock()
    spreadsheets = resource.spreadsheets.return_value
    spreadsheets.get.return_value = request
    spreadsheets.batchUpdate.return_value = request
    values = spreadsheets.values.return_value
    values.get.return_value = request
    values.update.return_value = request
    values.clear.return_value = request
    holder = SheetsResourceHolder(cast(Any, object()), factory=lambda creds: cast(Any, resource))
    return holder, resource


# ---- lazy build and factory --------------------------------------------


def test_client_is_not_built_at_construction() -> None:
    calls: list[object] = []
    SheetsResourceHolder(cast(Any, object()), factory=lambda creds: calls.append(creds) or cast(Any, object()))
    assert calls == []


def test_client_is_built_once_and_reused() -> None:
    calls: list[object] = []
    creds = object()

    def factory(credentials: object) -> Any:
        calls.append(credentials)
        return object()

    holder = SheetsResourceHolder(cast(Any, creds), factory=factory)

    assert holder.resource is holder.resource
    assert calls == [creds]


def test_close_closes_the_client_and_allows_a_rebuild() -> None:
    holder, resource = make_holder(FakeRequest())
    _ = holder.resource
    holder.close()
    resource.close.assert_called_once()


def test_close_does_nothing_if_never_built() -> None:
    calls: list[object] = []
    holder = SheetsResourceHolder(cast(Any, object()), factory=lambda creds: calls.append(creds) or cast(Any, object()))
    holder.close()
    assert calls == []


def test_context_manager_closes_on_exit() -> None:
    holder, resource = make_holder(FakeRequest())
    with holder:
        _ = holder.resource
    resource.close.assert_called_once()


# ---- calls -------------------------------------------------------------


def test_spreadsheets_get_passes_the_id_and_returns_the_result() -> None:
    holder, resource = make_holder(FakeRequest({"spreadsheetId": "abc"}))
    result = holder.spreadsheets_get("abc")
    resource.spreadsheets.return_value.get.assert_called_once_with(spreadsheetId="abc")
    assert result == {"spreadsheetId": "abc"}


def test_values_update_defaults_to_user_entered() -> None:
    holder, resource = make_holder(FakeRequest())
    holder.values_update("abc", "A1", [["=1+1"]])
    resource.spreadsheets.return_value.values.return_value.update.assert_called_once_with(
        spreadsheetId="abc",
        range="A1",
        valueInputOption="USER_ENTERED",
        body={"values": [["=1+1"]]},
    )


def test_values_update_raw_mode() -> None:
    holder, resource = make_holder(FakeRequest())
    holder.values_update("abc", "A1", [["=1+1"]], raw=True)
    call = resource.spreadsheets.return_value.values.return_value.update.call_args
    assert call.kwargs["valueInputOption"] == "RAW"


def test_values_clear_and_get_use_the_range() -> None:
    holder, resource = make_holder(FakeRequest())
    holder.values_clear("abc", "A1:B2")
    holder.values_get("abc", "A1:B2")
    values = resource.spreadsheets.return_value.values.return_value
    values.clear.assert_called_once_with(spreadsheetId="abc", range="A1:B2", body={})
    values.get.assert_called_once_with(spreadsheetId="abc", range="A1:B2")


def test_batch_update_wraps_the_requests() -> None:
    holder, resource = make_holder(FakeRequest())
    holder.batch_update("abc", [{"addSheet": {}}])
    resource.spreadsheets.return_value.batchUpdate.assert_called_once_with(spreadsheetId="abc", body={"requests": [{"addSheet": {}}]})


# ---- error mapping -----------------------------------------------------


@pytest.mark.parametrize(
    ("status", "expected"),
    [
        (404, SpreadsheetNotFoundError),
        (401, AuthenticationError),
        (403, AuthenticationError),
        (429, QuotaExceededError),
        (500, SheetsError),
    ],
)
def test_http_errors_are_mapped(status: int, expected: type[SheetsError]) -> None:
    holder, _ = make_holder(FakeRequest(error=http_error(status)))
    with pytest.raises(SheetsError) as exc_info:
        holder.spreadsheets_get("abc")
    assert type(exc_info.value) is expected
    assert isinstance(exc_info.value.__cause__, HttpError)


def test_build_failure_becomes_authentication_error(monkeypatch: pytest.MonkeyPatch) -> None:
    def boom(*args: object, **kwargs: object) -> object:
        raise GoogleApiError("no discovery document")

    monkeypatch.setattr(mod, "build", boom)
    with pytest.raises(AuthenticationError, match="Could not build"):
        mod.build_sheets_service(cast(Any, object()))
