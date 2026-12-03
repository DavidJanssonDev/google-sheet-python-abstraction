"""OAuth user login: token cache, refresh and the browser flow."""


# ========================================================================
#                           IMPORTS
# ========================================================================

from collections.abc import Sequence
from pathlib import Path

from google.auth.exceptions import GoogleAuthError
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials as OAuthCredentials
from google_auth_oauthlib.flow import InstalledAppFlow

from google_sheets.exceptions import AuthenticationError

# ========================================================================
#                   OAUTH + LOADERS + CACHED 
# ========================================================================


def load_oauth_credentials(client_secret_path: str | Path, token_path: str | Path, scopes: Sequence[str]) -> OAuthCredentials:
    """
    Return valid user credentials, logging in only when necessary.

    Order of attempts:
      1. a cached token that is still valid
      2. a cached token that is expired but can be refreshed
      3. a new browser login

    The token is saved to `token_path` whenever it changes. If you change
    `scopes`, delete the token file so you log in again.
    """

    token = Path(token_path)
    scope_list = list(scopes)

    creds = load_cached_token(token, scope_list)
    if creds is not None and creds.valid:
        return creds

    if creds is not None and creds.expired and creds.refresh_token:
        try:
            creds.refresh(Request())
        except GoogleAuthError:
            pass  # refresh token revoked or expired: fall through to a new login
        else:
            save_token(token, creds)
            return creds

    creds = run_login_flow(Path(client_secret_path), scope_list)
    save_token(token, creds)
    return creds


def load_cached_token(path: Path, scopes: list[str]) -> OAuthCredentials | None:
    """Read the cached token. A missing, corrupt or foreign file counts as "not logged in"."""
    if not path.is_file():
        return None
    try:
        loaded = OAuthCredentials.from_authorized_user_file(str(path), scopes)
    except ValueError, KeyError:
        return None
    return loaded if isinstance(loaded, OAuthCredentials) else None


def run_login_flow(client_secret: Path, scopes: list[str]) -> OAuthCredentials:
    """Open the browser, let the user approve access and return the credentials."""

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


def save_token(path: Path, creds: OAuthCredentials) -> None:
    path.write_text(creds.to_json(), encoding="utf-8")
