"""Send one dummy email to verify Gmail integration. Run: python test_send.py --to your@email.com"""
import argparse
import os
import sys
from pathlib import Path

# Ensure project root on path
_root = Path(__file__).resolve().parent
if str(_root) not in sys.path:
    sys.path.insert(0, str(_root))

from gmail.send import send_message
from config import GMAIL_CREDENTIALS_PATH


def main() -> None:
    parser = argparse.ArgumentParser(description="Send one test email via Gmail API")
    parser.add_argument("--to", type=str, help="Recipient email (or set TEST_EMAIL)")
    parser.add_argument(
        "--attach",
        type=str,
        nargs="+",
        metavar="FILE",
        help="Paths to files to attach.",
    )
    args = parser.parse_args()

    to_email = args.to or os.getenv("TEST_EMAIL")
    if not to_email:
        print("Provide --to your@email.com or set TEST_EMAIL", file=sys.stderr)
        sys.exit(1)

    print("Sending test email to", to_email, "...")
    result = send_message(
        to=to_email,
        subject="Test from gmail-automation",
        body="This is a test email to verify Gmail API integration is working.",
        credentials_path=GMAIL_CREDENTIALS_PATH,
        attachments=args.attach,
    )
    print("Sent successfully. Message ID:", result.get("id", "unknown"))


if __name__ == "__main__":
    main()
