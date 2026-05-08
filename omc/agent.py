"""Agent execution: run a Talent against a task using the Anthropic API (tool-use loop)."""

from __future__ import annotations

from typing import Any, Callable

import anthropic

from .models import Talent

MODEL = "claude-sonnet-4-6"
MAX_ITERATIONS = 25


def run_agent(
    talent: Talent,
    task_description: str,
    tool_executors: dict[str, Callable[..., Any]],
    *,
    client: anthropic.Anthropic | None = None,
    extra_context: str = "",
) -> str:
    """
    Run the standard Anthropic tool-use loop for one agent on one task.
    Returns the agent's final text response.
    """
    if client is None:
        client = anthropic.Anthropic()

    system = _build_system(talent)
    user_content = f"{extra_context}\n\n{task_description}".strip()
    messages: list[dict] = [{"role": "user", "content": user_content}]

    for iteration in range(MAX_ITERATIONS):
        kwargs: dict[str, Any] = {
            "model": MODEL,
            "max_tokens": 8096,
            "system": system,
            "messages": messages,
        }
        if talent.tools:
            kwargs["tools"] = talent.tools

        response = client.messages.create(**kwargs)

        tool_uses = [b for b in response.content if b.type == "tool_use"]
        text_parts = [b.text for b in response.content if b.type == "text"]

        # No tool calls → we're done
        if response.stop_reason == "end_turn" or not tool_uses:
            return "\n".join(text_parts)

        # Execute every tool call and collect results
        messages.append({"role": "assistant", "content": response.content})
        tool_results = []
        for tu in tool_uses:
            executor = tool_executors.get(tu.name)
            if executor is None:
                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": tu.id,
                    "content": f"Unknown tool: {tu.name}",
                    "is_error": True,
                })
                continue
            try:
                result = executor(**tu.input)
                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": tu.id,
                    "content": str(result),
                })
            except Exception as exc:
                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": tu.id,
                    "content": f"Tool error: {exc}",
                    "is_error": True,
                })

        messages.append({"role": "user", "content": tool_results})

    return f"[Agent stopped after {MAX_ITERATIONS} iterations]"


def _build_system(talent: Talent) -> str:
    parts = [talent.system_prompt]
    if talent.working_principles:
        parts.append(
            "\n\nWorking Principles:\n"
            + "\n".join(f"- {p}" for p in talent.working_principles)
        )
    return "\n".join(parts)
