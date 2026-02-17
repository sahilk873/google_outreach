"""OAuth2 credential loading and token refresh for Gmail API."""
import os
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow

# If modifying scopes, delete token.json so it is re-created
SCOPES = ["https://www.googleapis.com/auth/gmail.send"]


def get_credentials(credentials_path: Path | None = None) -> Credentials:
    """Load or refresh Gmail OAuth2 credentials.

    Uses credentials_path for client secrets; stores/reads token from
    token.json in the same directory as credentials.
    """
    if credentials_path is None:
        from config import GMAIL_CREDENTIALS_PATH
        credentials_path = GMAIL_CREDENTIALS_PATH

    credentials_path = Path(credentials_path).expanduser().resolve()
    if not credentials_path.exists():
        raise FileNotFoundError(
            f"Gmail credentials not found at {credentials_path}. "
            "Download from Google Cloud Console (OAuth 2.0 Client ID, Desktop app) "
            "and set GMAIL_CREDENTIALS_PATH or save as credentials.json."
        )

    token_path = credentials_path.parent / "token.json"
    creds = None

    if token_path.exists():
        creds = Credentials.from_authorized_user_file(str(token_path), SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(str(credentials_path), SCOPES)
            creds = flow.run_local_server(port=0)
        with open(token_path, "w") as f:
            f.write(creds.to_json())

    return creds
