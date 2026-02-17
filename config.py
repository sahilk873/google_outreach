"""Load configuration from environment. No secrets in code."""
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

OPENAI_API_KEY: str | None = os.getenv("OPENAI_API_KEY")

# Gmail OAuth2: path to credentials.json (Desktop app client secret)
_GMAIL_CREDENTIALS_PATH = os.getenv("GMAIL_CREDENTIALS_PATH", "credentials.json")
GMAIL_CREDENTIALS_PATH: Path = Path(_GMAIL_CREDENTIALS_PATH).expanduser().resolve()

# Path to JSON file tracking companies we have already emailed (domain -> last_emailed_at)
_EMAILED_PATH = os.getenv("EMAILED_COMPANIES_PATH", "emailed_companies.json")
EMAILED_COMPANIES_PATH: Path = Path(_EMAILED_PATH).expanduser().resolve()

# Optional per-agent OpenAI model (use a cheaper model for discovery/email-finder, keep a stronger one for writer)
# If unset, the OpenAI Agents SDK uses OPENAI_DEFAULT_MODEL or its default (e.g. gpt-4.1)
OPENAI_DISCOVERY_MODEL: str | None = os.getenv("OPENAI_DISCOVERY_MODEL") or None
OPENAI_EMAIL_FINDER_MODEL: str | None = os.getenv("OPENAI_EMAIL_FINDER_MODEL") or None
OPENAI_WRITER_MODEL: str | None = os.getenv("OPENAI_WRITER_MODEL") or None
