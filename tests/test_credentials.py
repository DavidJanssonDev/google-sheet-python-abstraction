from pathlib import Path
from typing import Any, cast

import pytest
from google.auth.exceptions import RefreshError

from google_sheets.authentication import CredentialsManager, Scope
from google_sheets.authentication import credentials as mod
from google_sheets.exceptions import AuthenticationError


class FakeCreds:
    def __init__(self, *, valid: bool, refresh_fails: bool = False) -> None:
        self.valid = valid
        self.refresh_calls = 0
        self._refresh_fails = refresh_fails

    def refresh(self, request: object) -> None:
        self.refresh_calls += 1
        if self._refresh_fails:
            raise RefreshError("revoked")
        self.valid = True


def test_service_account_missing_file(tmp_path: Path) -> None:
    with pytest.raises(AuthenticationError, match="not found"):
        CredentialsManager.from_service_account(tmp_path / "nope.json")


def test_service_account_invalid_file(tmp_path: Path) -> None:
    bad = tmp_path / "key.json"
    bad.write_text("not json", encoding="utf-8")
    with pytest.raises(AuthenticationError, match="Invalid"):
        CredentialsManager.from_service_account(bad)


def test_service_account_loads(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    key = tmp_path / "key.json"
    key.write_text("{}", encoding="utf-8")
    sentinel = object()
    seen: dict[str, Any] = {}

    def fake_loader(path: str, scopes: list[str]) -> object:
        seen["path"], seen["scopes"] = path, scopes
        return sentinel

    monkeypatch.setattr(
        mod.ServiceAccountCredentials,
        "from_service_account_file",
        lambda path, scopes: fake_loader(path, scopes),
    )
    manager = CredentialsManager.from_service_account(key, [Scope.SHEETS_READONLY])

    assert manager.credentials is sentinel
    assert manager.scopes == (Scope.SHEETS_READONLY.value,)
    assert seen["scopes"] == [Scope.SHEETS_READONLY.value]


def test_ensure_valid_does_not_refresh_valid_credentials() -> None:
    creds = FakeCreds(valid=True)
    CredentialsManager(cast(Any, creds)).ensure_valid()
    assert creds.refresh_calls == 0


def test_ensure_valid_refresh_failure_raises() -> None:
    creds = FakeCreds(valid=False, refresh_fails=True)
    with pytest.raises(AuthenticationError, match="refresh"):
        CredentialsManager(cast(Any, creds)).ensure_valid()
