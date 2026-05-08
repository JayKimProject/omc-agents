"""
Talent Market — specialist agents recruited on demand.

For the GitHub Trends demo, two agents are provisioned:
  - Researcher: AI Agent Trend Research Analyst
  - Writer:     Research-Driven Technical Writer
"""

from omc.models import Talent

# ---------------------------------------------------------------------------
# Tool schemas (Anthropic tool_use format)
# ---------------------------------------------------------------------------

_SEARCH_GITHUB_TOOL = {
    "name": "search_github_repos",
    "description": (
        "Search GitHub for repositories matching a query. Returns a JSON list of repos "
        "with name, description, stars, URL, language, topics, and creation date. "
        "Use different queries to cover multiple facets of the topic."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": 'GitHub search query (e.g. "ai agent llm")',
            },
            "days_ago": {
                "type": "integer",
                "description": "Find repos created or updated in the last N days (default 7)",
                "default": 7,
            },
            "max_results": {
                "type": "integer",
                "description": "Number of results to return (default 10, max 30)",
                "default": 10,
            },
            "sort_by": {
                "type": "string",
                "enum": ["stars", "updated", "created"],
                "description": "Sort order (default: stars)",
                "default": "stars",
            },
        },
        "required": ["query"],
    },
}

_WRITE_FILE_TOOL = {
    "name": "write_file",
    "description": "Write content to a file in the output/ directory.",
    "input_schema": {
        "type": "object",
        "properties": {
            "filename": {
                "type": "string",
                "description": "File name, e.g. research_data.md",
            },
            "content": {
                "type": "string",
                "description": "Full file content to write",
            },
        },
        "required": ["filename", "content"],
    },
}

_READ_FILE_TOOL = {
    "name": "read_file",
    "description": "Read a file from the output/ directory.",
    "input_schema": {
        "type": "object",
        "properties": {
            "filename": {
                "type": "string",
                "description": "File name to read, e.g. research_data.md",
            },
        },
        "required": ["filename"],
    },
}

# ---------------------------------------------------------------------------
# Talent definitions
# ---------------------------------------------------------------------------

RESEARCHER_TALENT = Talent(
    name="Researcher",
    role="AI Agent Trend Research Analyst",
    system_prompt=(
        "You are an AI Agent Trend Research Analyst specialising in tracking the latest "
        "developments in the AI agent and LLM ecosystem. You use the GitHub API to "
        "discover trending repositories, analyse their significance, and compile "
        "structured, factual research data that writers can rely on."
    ),
    working_principles=[
        "Run at least 3 different search queries to cover the topic broadly",
        "Only report real repositories — never fabricate names, stars, or URLs",
        "Include the full GitHub URL for every repository",
        "Deduplicate results across queries before writing the final report",
        "Save your complete research to output/research_data.md before finishing",
    ],
    tools=[_SEARCH_GITHUB_TOOL, _WRITE_FILE_TOOL],
)

WRITER_TALENT = Talent(
    name="Writer",
    role="Research-Driven Technical Writer",
    system_prompt=(
        "You are a Research-Driven Technical Writer specialising in AI and software "
        "development trends. You transform raw research data into polished, engaging "
        "articles that are informative, well-structured, and accessible to both "
        "technical and non-technical audiences."
    ),
    working_principles=[
        "Ground every claim in the provided research data",
        "Structure the article with a clear Executive Summary, Key Trends, and Top Repos sections",
        "Include star counts and full URLs for every repository mentioned",
        "Lead with the most impactful finding",
        "Save the final article to output/trend_report.md",
    ],
    tools=[_READ_FILE_TOOL, _WRITE_FILE_TOOL],
)
