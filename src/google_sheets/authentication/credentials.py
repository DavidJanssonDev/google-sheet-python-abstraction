"""Hold Google credentials and keep them valid. Nothing else."""

# ========================================================================
#                           IMPORTS
# ========================================================================

from collections.abc import Sequence
from pathlib import Path
from typing import Self

from google.auth.exceptions import GoogleAuthError
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials as OAuthCredentials
from google.oauth2.service_account import Credentials as ServiceAccountCredentials

from google_sheets.authentication.oauth import load_oauth_credentials
from google_sheets.authentication.scopes import DEFAULT_SCOPES, Scope
from google_sheets.exceptions import AuthenticationError

# ========================================================================
#                            TYPES
# ========================================================================

type AnyCredentials = OAuthCredentials | ServiceAccountCredentials

# ========================================================================
#                           CLASSES
# ========================================================================


class CredentialsManager:
    """
    Gives the rest of the library valid Google credentials.

    Create it with `from_service_account()` or `from_oauth()`. It does not build
    an API client; pass `manager.credentials` to `SheetsResourceHolder` for that.
    """

    def __init__(self, credentials: AnyCredentials, scopes: Sequence[Scope | str] = DEFAULT_SCOPES) -> None:
        self._credentials = credentials
        self._scopes: tuple[str, ...] = tuple(str(s) for s in scopes)

    # ========================================================================
    #                             CONSTRUCTORS
    # ========================================================================

    @classmethod
    def from_service_account(cls, key_path: str | Path, scopes: Sequence[Scope | str] = DEFAULT_SCOPES) -> Self:
        path = Path(key_path)

        if not path.is_file():
            raise AuthenticationError(f"Service account key file not found: {path}")

        try:
            creds = ServiceAccountCredentials.from_service_account_file(str(path), scopes=[str(s) for s in scopes])
        except (ValueError, GoogleAuthError) as exc:
            raise AuthenticationError(f"Invalid service account key file: {path}") from exc

        return cls(creds, scopes)

    @classmethod
    def from_oauth(cls, client_secret_path: str | Path, token_path: str | Path = "token.json", scopes: Sequence[Scope | str] = DEFAULT_SCOPES) -> Self:
        """Log in as a user. See `load_oauth_credentials` for the token handling."""

        creds = load_oauth_credentials(client_secret_path, token_path, [str(s) for s in scopes])
        return cls(creds, scopes)

    
    # ========================================================================
    #                                ACCESS
    # ========================================================================

    @property
    def credentials(self) -> AnyCredentials:
        return self._credentials

    @property
    def scopes(self) -> tuple[str, ...]:
        return self._scopes

    def ensure_valid(self) -> None:
        """Refresh the credentials now if they are not currently valid."""
        if self._credentials.valid:
            return
        try:
            self._credentials.refresh(Request())
        except GoogleAuthError as exc:
            raise AuthenticationError("Could not refresh credentials") from exc
