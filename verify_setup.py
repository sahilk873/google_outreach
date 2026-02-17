"""Quick verification: imports, config, credentials. No network calls."""
import sys
from pathlib import Path

_root = Path(__file__).resolve().parent
if str(_root) not in sys.path:
    sys.path.insert(0, str(_root))

def main():
    ok = True
    print("1. Checking imports...")
    try:
        from agents import Runner, WebSearchTool
        from outreach_agents.discovery_agent import discovery_agent
        from gmail.send import send_message
        from config import GMAIL_CREDENTIALS_PATH, OPENAI_API_KEY
        print("   OK")
    except Exception as e:
        print(f"   FAIL: {e}")
        ok = False
        return 1

    print("2. Checking config...")
    try:
        from config import GMAIL_CREDENTIALS_PATH
        if GMAIL_CREDENTIALS_PATH.exists():
            print(f"   OK (credentials at {GMAIL_CREDENTIALS_PATH})")
        else:
            print(f"   FAIL: credentials not found at {GMAIL_CREDENTIALS_PATH}")
            ok = False
    except Exception as e:
        print(f"   FAIL: {e}")
        ok = False

    print("3. Checking OPENAI_API_KEY...")
    from config import OPENAI_API_KEY
    if OPENAI_API_KEY and OPENAI_API_KEY.startswith("sk-"):
        print("   OK (set)")
    else:
        print("   FAIL: set OPENAI_API_KEY in .env")
        ok = False

    print("4. Checking token.json (Gmail OAuth)...")
    token_path = GMAIL_CREDENTIALS_PATH.parent / "token.json"
    if token_path.exists():
        print("   OK (token exists, Gmail already authorized)")
    else:
        print("   PENDING: token.json missing. First test_send.py run will open a browser to authorize.")

    if ok:
        print("\nAll checks passed. Run: python test_send.py --to your@email.com")
        return 0
    return 1

if __name__ == "__main__":
    sys.exit(main())
