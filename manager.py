"""Orchestrator: discovery -> find emails -> draft -> (optional approve) -> send."""
import json
import re
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from agents import Runner
from googleapiclient.errors import HttpError

from outreach_agents.discovery_agent import discovery_agent
from outreach_agents.email_finder_agent import email_finder_agent
from outreach_agents.models import DiscoveryOutput, EmailDraft, StartupItem
from outreach_agents.writer_agent import writer_agent
from gmail.send import send_message
from config import GMAIL_CREDENTIALS_PATH, EMAILED_COMPANIES_PATH

# Simple email regex to detect if finder returned an address
EMAIL_PATTERN = re.compile(r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+")


def _normalize_domain(domain: str) -> str:
    """Lowercase and strip for consistent lookup."""
    return (domain or "").strip().lower()


def _load_emailed_companies(path: Path) -> dict[str, str]:
    """Load dict of domain -> last_emailed_at (iso) from JSON file."""
    if not path.exists():
        return {}
    try:
        with open(path) as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (json.JSONDecodeError, OSError):
        return {}


def _save_emailed_company(path: Path, domain: str) -> None:
    """Append one domain to the emailed-companies file (merge with existing)."""
    data = _load_emailed_companies(path)
    data[_normalize_domain(domain)] = datetime.now(timezone.utc).isoformat()
    with open(path, "w") as f:
        json.dump(data, f, indent=2)


@dataclass
class DraftWithMeta:
    """A draft plus startup/recipient info for review or send."""

    startup: StartupItem
    to_email: str
    subject: str
    body: str


@dataclass
class OutreachResult:
    """Result of a full outreach run."""

    discovered: list[StartupItem] = field(default_factory=list)
    attachments: list[str] = field(default_factory=list)
    with_email: list[tuple[StartupItem, str]] = field(default_factory=list)
    drafts: list[DraftWithMeta] = field(default_factory=list)
    sent: list[str] = field(default_factory=list)
    failed_send: list[str] = field(default_factory=list)
    skipped_no_email: list[str] = field(default_factory=list)
    skipped_already_emailed: list[str] = field(default_factory=list)


async def _discover_startups(criteria: str) -> list[StartupItem]:
    """Run discovery agent once and return structured list of startups (unique by domain)."""
    result = await Runner.run(discovery_agent, criteria)
    discovery = result.final_output_as(DiscoveryOutput)
    seen: set[str] = set()
    unique: list[StartupItem] = []
    for s in discovery.startups:
        d = _normalize_domain(s.domain)
        if d and d not in seen:
            seen.add(d)
            unique.append(s)
    return unique


def _parse_email_from_finder_output(text: str) -> str | None:
    """Extract a single email from agent response, or None if NOT_FOUND."""
    if not text or "NOT_FOUND" in text.strip().upper():
        return None
    # One email per line or in text
    for part in text.replace(",", " ").split():
        m = EMAIL_PATTERN.search(part)
        if m:
            return m.group(0)
    return None


async def _find_email(startup: StartupItem) -> str | None:
    """Run email finder agent for one startup; return email or None."""
    input_text = (
        f"Company name: {startup.name}\n"
        f"Domain: {startup.domain}\n"
        "Find the best contact email (e.g. hello@, contact@, or founder)."
    )
    result = await Runner.run(email_finder_agent, input_text)
    raw = str(result.final_output).strip()
    return _parse_email_from_finder_output(raw)


async def _draft_email(
    startup: StartupItem,
    to_email: str,
    purpose: str,
    tone: str = "professional",
    extra_notes: str = "",
    subject_hint: str = "",
) -> EmailDraft:
    """Run writer agent to produce subject and body."""
    input_text = (
        f"Startup: {startup.name} ({startup.domain})\n"
        f"Recipient email: {to_email}\n"
        f"One-liner: {startup.one_liner}\n"
        f"Purpose: {purpose}\n"
        f"Tone: {tone}\n"
    )
    if subject_hint:
        input_text += f"Subject line or hint (use or adapt): {subject_hint}\n"
    if extra_notes:
        input_text += f"Notes or bullets to include: {extra_notes}\n"
    result = await Runner.run(writer_agent, input_text)
    return result.final_output_as(EmailDraft)


def _send_one(draft: DraftWithMeta, attachments: list[str]) -> bool:
    """Send one email via Gmail API. Returns True on success."""
    try:
        send_message(
            to=draft.to_email,
            subject=draft.subject,
            body=draft.body,
            credentials_path=GMAIL_CREDENTIALS_PATH,
            attachments=attachments if attachments else None,
        )
        return True
    except HttpError:
        return False


class OutreachManager:
    """Manager-driven pipeline: discover -> find emails -> draft -> optional confirm -> send."""

    def __init__(self, *, confirm_before_send: bool = True):
        self.confirm_before_send = confirm_before_send
        self.result = OutreachResult()
        self.attachments: list[str] = []

    async def run(
        self,
        criteria: str,
        purpose: str,
        tone: str = "professional",
        extra_notes: str = "",
        subject_hint: str = "",
        max_startups: int | None = None,
        attachments: list[str] | None = None,
        confirm_callback: Callable[[DraftWithMeta], bool] | None = None,
    ) -> OutreachResult:
        """
        Run the full pipeline: discover startups, then for each company find email -> draft -> send.

        - criteria: e.g. "Seed-stage B2B SaaS in fintech" or "Y Combinator W25"
        - purpose: why we're reaching out (e.g. "partnership intro")
        - tone: e.g. "professional", "friendly"
        - extra_notes: optional template or bullet points for the writer
        - subject_hint: optional subject line or hint for the email (writer uses or adapts it)
        - max_startups: max number of emails to send in this run (None = no cap; process all discovered).
          When set, discovery may be run repeatedly until that many emails are sent or no new companies are found.
        - attachments: optional list of file paths to attach to each email
        - confirm_callback: when confirm_before_send is True, called after each draft with the draft;
          if it returns True the email is sent, else skipped. Optional; if None and confirm_before_send,
          no email is sent (skip).
        """
        self.attachments = list(attachments) if attachments else []
        self.result.attachments = self.attachments
        sent_so_far = 0

        while True:
            # Reload so we see companies we just added in this run
            emailed = _load_emailed_companies(EMAILED_COMPANIES_PATH)
            raw_list = await _discover_startups(criteria)
            to_process: list[StartupItem] = []
            for startup in raw_list:
                if _normalize_domain(startup.domain) in emailed:
                    self.result.skipped_already_emailed.append(startup.name)
                else:
                    to_process.append(startup)

            if max_startups is not None:
                batch = to_process[: max_startups - sent_so_far]
            else:
                batch = to_process

            if not batch:
                break

            if max_startups is None:
                # Single run: discovered = this batch only
                self.result.discovered = batch
            else:
                self.result.discovered.extend(batch)

            for startup in batch:
                email = await _find_email(startup)
                if not email:
                    self.result.skipped_no_email.append(startup.name)
                    continue
                self.result.with_email.append((startup, email))

                draft_data = await _draft_email(
                    startup=startup,
                    to_email=email,
                    purpose=purpose,
                    tone=tone,
                    extra_notes=extra_notes,
                    subject_hint=subject_hint,
                )
                draft = DraftWithMeta(
                    startup=startup,
                    to_email=email,
                    subject=draft_data.subject,
                    body=draft_data.body_plain,
                )
                self.result.drafts.append(draft)

                should_send = True
                if self.confirm_before_send:
                    should_send = confirm_callback(draft) if confirm_callback else False

                if should_send:
                    if _send_one(draft, self.attachments):
                        self.result.sent.append(draft.to_email)
                        _save_emailed_company(EMAILED_COMPANIES_PATH, startup.domain)
                        sent_so_far += 1
                    else:
                        self.result.failed_send.append(draft.to_email)

            if max_startups is None:
                break
            if sent_so_far >= max_startups:
                break

        return self.result
