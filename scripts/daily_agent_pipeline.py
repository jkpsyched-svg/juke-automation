"""
Daily agent-repo crawl -> Claude summarize (50% compact) -> Markdown report.

Corrected vs. the original draft:
  * `agent_reach` has no Python SDK -> shell out to the `agent-reach` CLI.
  * There is no `client.beta.tools.skills.execute` -> use messages.create with
    a system prompt that carries the 50% compression + Midnight Gold constraints.
"""

import os
import json
import subprocess
import datetime
from pathlib import Path
from anthropic import Anthropic

PLANNER = "claude-sonnet-5"
AUDITOR = "claude-haiku-4-5-20251001"  # cheap pass for the compact/summary step

SYSTEM = (
    "You are the JKRLZ workspace summary compiler. Compress source to ~50% length "
    "while preserving every issue/PR signal. Style: Midnight_Luxury_Executive — "
    "restrained, no hype. HARD RULES: never use the word 'hustle'; never overclaim "
    "revenue, views, or growth. Output clean Markdown only."
)


def crawl() -> str:
    """Return raw JSON string of open agent-labeled issues (no API fee)."""
    out = subprocess.run(
        ["agent-reach", "search", "github",
         "--query", "is:issue is:open label:agent", "--limit", "20", "--json"],
        capture_output=True, text=True, check=True,
    )
    return out.stdout


def summarize(raw_json: str) -> str:
    client = Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
    msg = client.messages.create(
        model=AUDITOR,
        max_tokens=2000,
        system=SYSTEM,
        messages=[{
            "role": "user",
            "content": f"Summarize these agent-repo issues into an executive digest:\n\n{raw_json}",
        }],
    )
    return msg.content[0].text


def main():
    today = datetime.date.today().isoformat()
    report = summarize(crawl())
    out_dir = Path("reports")
    out_dir.mkdir(exist_ok=True)
    (out_dir / f"agent-crawl-{today}.md").write_text(
        f"# Daily Agent Crawl — {today}\n\n{report}\n", encoding="utf-8"
    )
    print(f"wrote reports/agent-crawl-{today}.md")


if __name__ == "__main__":
    main()
