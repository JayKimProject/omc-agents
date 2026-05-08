"""
Demo: GitHub AI Agent Weekly Trends Report
==========================================

Recreates OneManCompany Case Study 1 from the paper:
  "From Skills to Talent: Organising Heterogeneous Agents as a Real-World Company"

Flow:
  CEO prompt → COO decomposes → HR assembles team
  → Researcher queries GitHub API → Writer drafts article
  → COO reviews → output/trend_report.md produced

Usage:
  export ANTHROPIC_API_KEY=sk-...
  export GITHUB_TOKEN=ghp_...   # optional, raises rate limit
  python demo.py
"""

import os
import sys

from agents import COO_TALENT, HR_TALENT, EA_TALENT, RESEARCHER_TALENT, WRITER_TALENT
from omc import Organisation, E2ROrchestrator
from tools import search_github_repos, read_file, write_file

DIVIDER = "=" * 65

# CEO prompt — same spirit as the paper's Case Study 1
CEO_PROMPT = (
    "Produce a weekly trend summary article of the hottest AI Agent repositories "
    "on GitHub from the past 7 days. Cover diverse aspects: new frameworks, tools, "
    "demos, and research implementations. Include each repository's name, star count, "
    "URL, and a brief description. Identify the top 3 trends emerging from the data. "
    "Save the raw research data to research_data.md and the final polished article "
    "to trend_report.md."
)


def main() -> None:
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        print("ERROR: ANTHROPIC_API_KEY environment variable not set.", file=sys.stderr)
        sys.exit(1)

    print(DIVIDER)
    print("  OneManCompany — GitHub AI Agent Trends Demo")
    print(DIVIDER)

    # ------------------------------------------------------------------
    # Bootstrap the organisation
    # ------------------------------------------------------------------
    org = Organisation()

    # Hire founding team (always present)
    org.hire(COO_TALENT)
    org.hire(HR_TALENT)
    org.hire(EA_TALENT)

    # Recruit specialists from the Talent Market
    org.hire(
        RESEARCHER_TALENT,
        tools={
            "search_github_repos": search_github_repos,
            "write_file": write_file,
        },
    )
    org.hire(
        WRITER_TALENT,
        tools={
            "read_file": read_file,
            "write_file": write_file,
        },
    )

    print("\n[HR] Team roster:")
    print(org.roster())
    print()

    # ------------------------------------------------------------------
    # Run the E²R loop
    # ------------------------------------------------------------------
    orchestrator = E2ROrchestrator(org)
    orchestrator.run(CEO_PROMPT)

    # ------------------------------------------------------------------
    # Report results
    # ------------------------------------------------------------------
    print()
    print(DIVIDER)
    print("  Project complete — task tree:")
    print(DIVIDER)
    orchestrator.print_tree()

    output_files = sorted(os.listdir("output")) if os.path.isdir("output") else []
    if output_files:
        print(f"\nOutput files in output/: {', '.join(output_files)}")

    # Preview the article
    article_path = os.path.join("output", "trend_report.md")
    if os.path.exists(article_path):
        print("\n" + DIVIDER)
        print("  Trend Report Preview (first 800 chars):")
        print(DIVIDER)
        with open(article_path, encoding="utf-8") as fh:
            preview = fh.read(800)
        print(preview)
        if os.path.getsize(article_path) > 800:
            print("...\n[truncated — see output/trend_report.md for full article]")
    else:
        print("\n[WARN] trend_report.md not found in output/")


if __name__ == "__main__":
    main()
