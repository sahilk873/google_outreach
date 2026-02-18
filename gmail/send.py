"""Build MIME message, base64url encode, and send via Gmail API."""
import base64
import mimetypes
from pathlib import Path
from typing import Optional

from email import encoders
from email.message import EmailMessage
from email.mime.base import MIMEBase
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from .auth import get_credentials


def normalize_email(email: str) -> str:
    """Strip whitespace and trailing punctuation (e.g. period) so sends don't fail."""
    if not email:
        return email
    s = email.strip()
    # Remove trailing periods and other common trailing punctuation from copy-paste
    return s.rstrip(".,;:")


def send_message(
    to: str,
    subject: str,
    body: str,
    from_email: Optional[str] = None,
    credentials_path: Optional[Path] = None,
    attachments: Optional[list[str | Path]] = None,
) -> dict:
    """Send an email via Gmail API.

    Args:
        to: Recipient email address.
        subject: Email subject.
        body: Plain-text body.
        from_email: Optional From address; if None, Gmail uses the authenticated user.
        credentials_path: Optional path to credentials.json; uses config default if None.
        attachments: Optional list of file paths to attach.

    Returns:
        Gmail API message resource (includes id, threadId, etc.).

    Raises:
        HttpError: On Gmail API errors.
    """
    to = normalize_email(to)
    if from_email:
        from_email = normalize_email(from_email)

    creds = get_credentials(credentials_path)
    service = build("gmail", "v1", credentials=creds)

    if attachments:
        message = MIMEMultipart()
        message["To"] = to
        message["Subject"] = subject
        if from_email:
            message["From"] = from_email
        message.attach(MIMEText(body, "plain"))

        for file_path in attachments:
            path = Path(file_path).expanduser().resolve()
            if not path.exists():
                continue
            content_type, _ = mimetypes.guess_type(str(path))
            if content_type is None:
                content_type = "application/octet-stream"
            main_type, sub_type = content_type.split("/", 1)

            with open(path, "rb") as f:
                part = MIMEBase(main_type, sub_type)
                part.set_payload(f.read())
            encoders.encode_base64(part)
            part.add_header(
                "Content-Disposition",
                "attachment",
                filename=path.name,
            )
            message.attach(part)
    else:
        message = EmailMessage()
        message.set_content(body)
        message["To"] = to
        message["Subject"] = subject
        if from_email:
            message["From"] = from_email

    encoded = base64.urlsafe_b64encode(message.as_bytes()).decode()
    create_body = {"raw": encoded}

    sent = service.users().messages().send(userId="me", body=create_body).execute()
    return sent
