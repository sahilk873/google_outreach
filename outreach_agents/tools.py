"""Function tools: Gmail send."""
from typing import Optional

from agents import function_tool


@function_tool
def send_email(
    to: str,
    subject: str,
    body: str,
    from_email: Optional[str] = None,
    attachments: Optional[list[str]] = None,
) -> str:
    """Send an email via Gmail.

    Args:
        to: Recipient email address.
        subject: Email subject line.
        body: Plain-text body of the email.
        from_email: Optional From address; if omitted, Gmail uses the authenticated user.
        attachments: Optional list of file paths to attach.
    """
    from gmail.send import send_message as gmail_send
    from config import GMAIL_CREDENTIALS_PATH

    result = gmail_send(
        to=to,
        subject=subject,
        body=body,
        from_email=from_email,
        credentials_path=GMAIL_CREDENTIALS_PATH,
        attachments=attachments,
    )
    return f"Sent; message id: {result.get('id', 'unknown')}"
