"""GitHub REST API tools for the Researcher agent."""

from __future__ import annotations

import json
import os
from datetime import datetime, timedelta

import requests

GITHUB_API = "https://api.github.com"
TIMEOUT = 15


def search_github_repos(
    query: str,
    days_ago: int = 7,
    max_results: int = 10,
    sort_by: str = "stars",
) -> str:
    """
    Search GitHub for repositories matching `query`.

    Returns a JSON string — list of dicts with:
      name, description, stars, url, language, topics, created_at, pushed_at
    """
    since_date = (datetime.utcnow() - timedelta(days=days_ago)).strftime("%Y-%m-%d")
    full_query = f"{query} created:>{since_date}"

    headers: dict[str, str] = {"Accept": "application/vnd.github.v3+json"}
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"

    params = {
        "q": full_query,
        "sort": sort_by if sort_by in ("stars", "updated", "created") else "stars",
        "order": "desc",
        "per_page": min(int(max_results), 30),
    }

    try:
        resp = requests.get(
            f"{GITHUB_API}/search/repositories",
            params=params,
            headers=headers,
            timeout=TIMEOUT,
        )
        if resp.status_code == 403:
            return json.dumps({
                "error": "GitHub API rate limit reached. Set GITHUB_TOKEN env var for higher limits.",
                "repos": [],
            })
        resp.raise_for_status()
        data = resp.json()
    except requests.RequestException as exc:
        return json.dumps({"error": str(exc), "repos": []})

    repos = []
    for item in data.get("items", []):
        repos.append({
            "name": item["full_name"],
            "description": item.get("description") or "",
            "stars": item["stargazers_count"],
            "url": item["html_url"],
            "language": item.get("language") or "Unknown",
            "topics": item.get("topics", []),
            "created_at": item["created_at"],
            "pushed_at": item.get("pushed_at", ""),
        })

    return json.dumps(
        {"query": full_query, "total_count": data.get("total_count", 0), "repos": repos},
        indent=2,
    )
