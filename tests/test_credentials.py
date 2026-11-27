from pathlib import Path
from typing import Any, cast

import pytest
from google_sheets.authentication import CredentialsManager, Scope
from google_sheets.authentication import credentials as mod
from google_sheets.exceptions import AuthenticationError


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
    sential = object()
    seen: dict[str, Any] = {}

    def fake_loader(path: str, scopes: list[str]) -> object:
        seen["path"], seen["scopes"] = path, scopes
        return sential

    monkeypatch.setattr(mod.ServiceAccountCredentials, "from_service_account_file", lambda path, scopes: fake_loader(path, scopes))

    manager = CredentialsManager.from_service_account(key, [Scope.SHEETS_READONLY])

    assert manager.credentials is sential
    assert manager.scopes == (Scope.SHEETS_READONLY.value,)
    assert seen["scopes"] == [Scope.SHEETS_READONLY.value]


def test_service_is_built_lazily_and_once(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[tuple[Any, ...]] = []

    def fake_build(*args: Any, **kwargs: Any) -> object:
        calls.append(args)
        return object()

    monkeypatch.setattr(mod, "build", fake_build)
    manager = CredentialsManager(cast(Any, object()))

    assert calls == []
    first = manager.service
    second = manager.service
    assert first is second
    assert calls == [("sheets", "v4")]
