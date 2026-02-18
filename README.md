# Gmail Automation – Startup Outreach

Agentic pipeline built with the [OpenAI Agents SDK](https://github.com/openai/openai-agents-python): discover startups, find contact emails, draft personalized emails, and send via the Gmail API.

## Flow

1. **Discovery** – By default you describe criteria (e.g. “Seed-stage B2B SaaS in fintech”); the discovery agent uses **multiple web searches** to produce a structured list of startups (name, domain, one-liner). To **skip discovery**, provide a company list file via `list_file` in config or `--list-file`: one company per line as `domain.com` or `Company Name, domain.com` (or `Name | domain.com`). Optionally include an email to skip the email-finder step: `domain.com, email@domain.com` or `Company Name, domain.com, email@domain.com`. No web search is run for discovery in that case.
2. **Per company (one at a time)** – For each startup in order: the email-finder agent uses Web Search to resolve a contact email; the writer drafts a short, personalized email (subject + body); then the email is sent (or skipped). Processing one company at a time improves focus and quality.
3. **Review & send** – By default you are prompted “Send this email? [y/N]” after each draft; you can send, skip, or continue. With `--no-confirm` each draft is sent immediately without prompting. Sending uses the Gmail API.

## Setup

### 1. Python and dependencies

- Python 3.10+
- From the project root (use a virtual environment; the SDK package is `agents`, so avoid naming your local package `agents`):

  ```bash
  python3 -m venv .venv
  source .venv/bin/activate   # Windows: .venv\Scripts\activate
  pip install -r requirements.txt
  ```

### 2. Environment variables

Copy `.env.example` to `.env` and set:

- **`OPENAI_API_KEY`** (required) – OpenAI API key for the Agents SDK.
- **`GMAIL_CREDENTIALS_PATH`** – Path to your Gmail OAuth2 `credentials.json` (default: `./credentials.json`).
- **`OPENAI_DEFAULT_MODEL`** – Default model for all agents (e.g. `gpt-5-mini`, `gpt-4.1`). Used when per-agent overrides are not set.
- **`OPENAI_DISCOVERY_MODEL`**, **`OPENAI_EMAIL_FINDER_MODEL`**, **`OPENAI_WRITER_MODEL`** – Optional per-agent model. Use a cheaper model for discovery and email-finder to save cost; keep a stronger one for the writer (e.g. `OPENAI_DISCOVERY_MODEL=gpt-4.1-mini`, `OPENAI_WRITER_MODEL=gpt-5-mini`).

### 3. Gmail API

1. In [Google Cloud Console](https://console.cloud.google.com/), create or select a project and enable the **Gmail API**.
2. Configure the **OAuth consent screen** (e.g. External or Internal).
3. Create **OAuth 2.0 Client ID** (Desktop app), download the JSON, and save it as `credentials.json` in the project root (or set `GMAIL_CREDENTIALS_PATH`).
4. On first run, the app will open a browser to sign in; tokens are stored in `token.json` next to the credentials file.

See [Gmail API Python quickstart](https://developers.google.com/gmail/api/quickstart/python) for details.

## Verify setup

Run a quick check (no network):

```bash
python verify_setup.py
```

Then send one test email (opens a browser on first run to authorize Gmail):

```bash
python test_send.py --to your@email.com
```

## Usage

From the project root:

**Using a config file (recommended):** copy `outreach.example.yaml` to e.g. `outreach.yaml`, edit it with your criteria, purpose, tone, attachments, etc., then run:

```bash
python main.py --config outreach.yaml
# or
python main.py -c outreach.yaml
```

**Using CLI only:**

```bash
# Discover startups by criteria, draft emails, then confirm before send
python main.py --criteria "Y Combinator W25 fintech startups" --purpose "partnership intro"

# Skip discovery: use a list of companies (one per line: "domain.com", "Name, domain.com", or "domain.com, email@domain.com" to skip finder)
python main.py --list-file companies.txt --purpose "sales intro" --tone friendly

# Limit to 3 startups and send without confirmation (use with care)
python main.py --criteria "B2B SaaS seed stage" --max-startups 3 --no-confirm

# Attach files (e.g. pitch deck) to each email
python main.py --criteria "Seed-stage B2B SaaS" --attach pitch.pdf deck.docx --purpose "partnership"
```

- **Default**: After each draft you are prompted “Send this email? [y/N]”; you can send or skip per email.
- **`--no-confirm`**: Sends each draft immediately without asking. Use only when you trust the flow.
- **`--attach FILE [FILE ...]`**: Attach files to each outgoing email. Same files are attached to all recipients.

**Smallest run (validate pipeline):** At most one email using the validate config:

```bash
python main.py -c outreach.validate.yaml
# or
./run_validate.sh
```

## Safety and compliance

- **Human-in-the-loop**: Prefer the default (confirm before send). Use `--no-confirm` only in controlled settings.
- **Secrets**: Keep `OPENAI_API_KEY` and `credentials.json` out of version control; use `.env` and `.gitignore`.
- **Rate limits**: The manager processes startups one at a time (find email → draft → send, then next) to reduce rate-limit risk and improve response quality.

## Project layout

- `main.py` – CLI entry; parses args and runs the manager.
- `outreach.example.yaml` – Example config file; copy and edit, then run with `--config`.
- `outreach.validate.yaml` – Minimal config for a single-email validation run; use with `./run_validate.sh`.
- `manager.py` – Orchestrator: discovery (multi-search), then per startup find email → draft → (optional confirm) → send.
- `config.py` – Loads env (OpenAI key, Gmail credentials path).
- `gmail/auth.py` – Gmail OAuth2 credential loading and token refresh.
- `gmail/send.py` – Build MIME message and send via Gmail API.
- `outreach_agents/tools.py` – `@function_tool` for Gmail send.
- `outreach_agents/models.py` – Pydantic models for discovery and draft outputs.
- `outreach_agents/discovery_agent.py` – Discovery agent (multiple WebSearch calls, structured list of startups).
- `outreach_agents/email_finder_agent.py` – Email finder agent (WebSearch).
- `outreach_agents/writer_agent.py` – Writer agent (structured subject + body).

## References

- [OpenAI Agents SDK (Python)](https://github.com/openai/openai-agents-python)
- [Gmail API – Sending](https://developers.google.com/workspace/gmail/api/guides/sending)
- [Gmail API – Python quickstart](https://developers.google.com/gmail/api/quickstart/python)
