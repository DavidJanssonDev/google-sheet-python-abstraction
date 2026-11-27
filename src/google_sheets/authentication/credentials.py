"""Build Google credentials and the Sheets API service."""

from collections.abc import Sequence
from enum import StrEnum
from pathlib import Path
from typing import Self

from google.auth.exceptions import GoogleAuthError
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials as OAuthCredentials
from google.oauth2.service_account import Credentials as ServiceAccountCredentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import Resource, build
from googleapiclient.errors import Error as GoogleApiError

from google_sheets.exceptions import AuthenticationError


class Scope(StrEnum):
    SHEETS = "https://www.googleapis.com/auth/spreadsheets"
    SHEETS_READONLY = "https://www.googleapis.com/auth/spreadsheets.readonly"
    DRIVE_FILE = "https://www.googleapis.com/auth/drive.file"
    DRIVE_READONLY = "https://www.googleapis.com/auth/drive.readonly"


DEFAULT_SCOPES: tuple[Scope, ...] = (Scope.SHEETS,)

type AnyCredentials = OAuthCredentials | ServiceAccountCredentials
type PathLike = str | Path


class CredentialsManager:
    """Owns the credentials and lazily builds the Sheets API service.

    Create it with `from_service_account()` or `from_oauth()`.
    """

    def __init__(
        self,
        credentials: AnyCredentials,
        scopes: Sequence[Scope | str] = DEFAULT_SCOPES,
    ) -> None:
        self._credentials = credentials
        self._scopes: tuple[str, ...] = tuple(str(s) for s in scopes)
        self._service: Resource | None = None

    # ---- constructors -------------------------------------------------

    @classmethod
    def from_service_account(
        cls,
        key_path: PathLike,
        scopes: Sequence[Scope | str] = DEFAULT_SCOPES,
    ) -> Self:
        path = Path(key_path)
        if not path.is_file():
            raise AuthenticationError(f"Service account key file not found: {path}")
        try:
            creds = ServiceAccountCredentials.from_service_account_file(str(path), scopes=[str(s) for s in scopes])
        except (ValueError, GoogleAuthError) as exc:
            raise AuthenticationError(f"Invalid service account key file: {path}") from exc
        return cls(creds, scopes)

    @classmethod
    def from_oauth(
        cls,
        client_secret_path: PathLike,
        token_path: PathLike = "token.json",
        scopes: Sequence[Scope | str] = DEFAULT_SCOPES,
    ) -> Self:
        """Log in as a user. The token is cached in `token_path` and refreshed.

        If you change `scopes`, delete the cached token file so you log in again.
        """
        token = Path(token_path)
        scope_list = [str(s) for s in scopes]

        creds = _load_cached_token(token, scope_list)
        if creds is not None and creds.valid:
            return cls(creds, scopes)

        if creds is not None and creds.expired and creds.refresh_token:
            try:
                creds.refresh(Request())
            except GoogleAuthError:
                creds = None  # refresh token revoked or expired: log in again
            else:
                _save_token(token, creds)
                return cls(creds, scopes)

        creds = _run_login_flow(Path(client_secret_path), scope_list)
        _save_token(token, creds)
        return cls(creds, scopes)

    # ---- access -------------------------------------------------------

    @property
    def credentials(self) -> AnyCredentials:
        return self._credentials

    @property
    def scopes(self) -> tuple[str, ...]:
        return self._scopes

    @property
    def service(self) -> Resource:
        """The raw Sheets API resource. Only the transport layer should use this."""
        if self._service is None:
            try:
                self._service = build("sheets", "v4", credentials=self._credentials, cache_discovery=False)
            except GoogleApiError as exc:
                raise AuthenticationError("Could not build the Sheets API service") from exc
        return self._service

    def ensure_valid(self) -> None:
        """Refresh the credentials now if they are not currently valid."""
        if self._credentials.valid:
            return
        try:
            self._credentials.refresh(Request())
        except GoogleAuthError as exc:
            raise AuthenticationError("Could not refresh credentials") from exc


# ---- helpers (module level so they are easy to test) -------------------


def _load_cached_token(path: Path, scopes: list[str]) -> OAuthCredentials | None:
    if not path.is_file():
        return None
    try:
        loaded = OAuthCredentials.from_authorized_user_file(str(path), scopes)
    except ValueError, KeyError:
        return None  # corrupt token file: treat as "not logged in"

    return loaded if isinstance(loaded, OAuthCredentials) else None


def _run_login_flow(client_secret: Path, scopes: list[str]) -> OAuthCredentials:

    if not client_secret.is_file():
        raise AuthenticationError(f"OAuth client secret file not found: {client_secret}")

    try:
        flow = InstalledAppFlow.from_client_secrets_file(str(client_secret), scopes)
        creds = flow.run_local_server(port=0)
    except (OSError, ValueError, GoogleAuthError) as exc:
        raise AuthenticationError("OAuth login failed") from exc

    if not isinstance(creds, OAuthCredentials):
        raise AuthenticationError("OAuth login returned an unexpected credentials type")

    return creds


def _save_token(path: Path, creds: OAuthCredentials) -> None:
    path.write_text(creds.to_json(), encoding="utf-8")
