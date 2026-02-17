"""Email finder agent: finds contact email for a company using WebSearch."""
from agents import Agent, WebSearchTool

from config import OPENAI_EMAIL_FINDER_MODEL

EMAIL_FINDER_INSTRUCTIONS = """You find a contact email for a given company.

Use web_search to search for the company's contact page, "contact us", about page, or email.
Search for "[company name] contact email" or "[domain] contact" or "site:[domain] contact".
You may call web_search more than once (e.g. company site, then LinkedIn or press) if the first result is unclear.
Extract any clear contact or general info email (e.g. hello@, contact@, info@) from the search results.

Reply with exactly one email address if you find one, or the exact string "NOT_FOUND" if you cannot find any.
Do not include explanations—only the email or NOT_FOUND.
"""

email_finder_agent = Agent(
    name="Email Finder Agent",
    instructions=EMAIL_FINDER_INSTRUCTIONS,
    tools=[WebSearchTool()],
    model=OPENAI_EMAIL_FINDER_MODEL,
)
