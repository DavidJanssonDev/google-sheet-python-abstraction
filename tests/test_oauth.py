from pathlib import Path
from typing import Any, cast

import pytest
from google.auth.exceptions import RefreshError

from google_sheets.authentication import CredentialsManager
from google_sheets.authentication import oauth as oauth_mod
from google_sheets.exceptions import AuthenticationError


class FakeCreds:
    def __init__(self, *, valid: bool = True, expired: bool = False, refresh_fails: bool = False) -> None:
        self.valid = valid
        self.expired = expired
        self.refresh_token = "refresh"
        self._refresh_fails = refresh_fails

    def refresh(self, request: object) -> None:
        if self._refresh_fails:
            raise RefreshError("revoked")
        self.valid, self.expired = True, False

    def to_json(self) -> str:
        return '{"fake": true}'


def patch_login(monkeypatch: pytest.MonkeyPatch, creds: FakeCreds) -> list[int]:
    calls: list[int] = []

    def fake_flow(secret: Path, scopes: list[str]) -> FakeCreds:
        calls.append(1)
        return creds

    monkeypatch.setattr(oauth_mod, "run_login_flow", fake_flow)
    return calls


def test_valid_cached_token_skips_login(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    cached = FakeCreds(valid=True)
    monkeypatch.setattr(oauth_mod, "load_cached_token", lambda path, scopes: cached)
    calls = patch_login(monkeypatch, FakeCreds())

    manager = CredentialsManager.from_oauth(tmp_path / "secret.json", tmp_path / "token.json")

    assert manager.credentials is cast(Any, cached)
    assert calls == []


def test_expired_token_is_refreshed_and_saved(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    cached = FakeCreds(valid=False, expired=True)
    monkeypatch.setattr(oauth_mod, "load_cached_token", lambda path, scopes: cached)
    calls = patch_login(monkeypatch, FakeCreds())
    token = tmp_path / "token.json"

    CredentialsManager.from_oauth(tmp_path / "secret.json", token)

    assert cached.valid is True
    assert calls == []
    assert token.read_text(encoding="utf-8") == '{"fake": true}'


def test_revoked_refresh_token_triggers_new_login(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    cached = FakeCreds(valid=False, expired=True, refresh_fails=True)
    monkeypatch.setattr(oauth_mod, "load_cached_token", lambda path, scopes: cached)
    fresh = FakeCreds()
    calls = patch_login(monkeypatch, fresh)

    manager = CredentialsManager.from_oauth(tmp_path / "secret.json", tmp_path / "token.json")

    assert calls == [1]
    assert manager.credentials is cast(Any, fresh)


def test_no_token_runs_login_and_saves(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    calls = patch_login(monkeypatch, FakeCreds())
    token = tmp_path / "token.json"

    CredentialsManager.from_oauth(tmp_path / "secret.json", token)

    assert calls == [1]
    assert token.is_file()


def test_missing_client_secret_raises(tmp_path: Path) -> None:
    with pytest.raises(AuthenticationError, match="not found"):
        CredentialsManager.from_oauth(tmp_path / "missing.json", tmp_path / "token.json")


def test_corrupt_token_file_counts_as_not_logged_in(tmp_path: Path) -> None:
    token = tmp_path / "token.json"
    token.write_text("not json", encoding="utf-8")
    assert oauth_mod.load_cached_token(token, []) is None
