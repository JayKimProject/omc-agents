"""
Explore-Execute-Review (E²R) orchestration loop.

Mirrors the OMC paper's three-stage search:
  Stage 1 EXPLORE  — COO decomposes goal into a DAG of subtasks
  Stage 2 EXECUTE  — assigned employees run each leaf task
  Stage 3 REVIEW   — COO accepts / rejects results; review signal propagates bottom-up
"""

from __future__ import annotations

import json
import re
from typing import TYPE_CHECKING

import anthropic

from .agent import MODEL, run_agent
from .models import Task, TaskStatus, TaskTree

if TYPE_CHECKING:
    from .org import Organisation


class E2ROrchestrator:
    def __init__(self, org: "Organisation") -> None:
        self.org = org
        self.tree = TaskTree()
        self.client = anthropic.Anthropic()

    # ------------------------------------------------------------------
    # Public entry point
    # ------------------------------------------------------------------

    def run(self, goal: str) -> str:
        """Execute a full E²R loop for the given top-level goal."""
        root = Task(description=goal)
        self.tree.add(root)

        _log("CEO", f"Project started: {goal}")
        _log("CEO", f"Root task ID: {root.id}")

        self._explore(root)
        self._execute_all()
        self._review_all()
        self.tree.propagate_completion()

        return self._collect_output()

    # ------------------------------------------------------------------
    # Stage 1: EXPLORE
    # ------------------------------------------------------------------

    def _explore(self, root: Task) -> None:
        _log("E2R", "Stage 1 — EXPLORE: COO decomposing goal into subtasks")
        coo = self.org.get_employee("COO")
        if coo is None:
            raise RuntimeError("COO not found in organisation")

        roster = "\n".join(
            f'  - "{e.name}" ({e.role})'
            for e in self.org.employees.values()
            if e.name not in ("COO", "HR", "EA")
        )

        prompt = f"""Decompose the following project goal into 2–3 concrete, sequential subtasks.

Available employees:
{roster}

Project goal: {root.description}

Return ONLY valid JSON in this exact format (no markdown, no explanation):
{{
  "subtasks": [
    {{"seq": 1, "description": "...", "assignee": "<exact employee name>", "depends_on": []}},
    {{"seq": 2, "description": "...", "assignee": "<exact employee name>", "depends_on": [1]}}
  ]
}}

Rules:
- "assignee" must exactly match one of the employee names listed above
- "depends_on" lists seq numbers that must finish before this task can start
- Each description must be a clear, self-contained task instruction
"""

        try:
            resp = self.client.messages.create(
                model=MODEL,
                max_tokens=1024,
                system=coo.talent.system_prompt,
                messages=[{"role": "user", "content": prompt}],
            )
            raw = resp.content[0].text
            data = _extract_json(raw)
            subtasks = self._build_subtask_list(data)
        except Exception as exc:
            _log("COO", f"Decomposition parse error ({exc}), using fallback")
            subtasks = self._fallback_decomposition(root.description)

        # Register tasks in tree
        seq_to_id: dict[int, str] = {}
        for st in subtasks:
            dep_task_ids = [seq_to_id[s] for s in st["depends_on"] if s in seq_to_id]
            task = Task(description=st["description"], assigned_to=st["assignee_id"])
            self.tree.add(task, parent_id=root.id, deps=dep_task_ids)
            seq_to_id[st["seq"]] = task.id
            _log("COO", f"  Subtask [{task.id}] '{task.description[:70]}' → {st['name']}")

        root.transition(TaskStatus.PROCESSING)

    def _build_subtask_list(self, data: dict) -> list[dict]:
        result = []
        for st in data.get("subtasks", []):
            emp = self.org.find_by_name(st["assignee"])
            result.append({
                "seq": st["seq"],
                "description": st["description"],
                "assignee_id": emp.id if emp else "",
                "name": emp.name if emp else st["assignee"],
                "depends_on": st.get("depends_on", []),
            })
        if not result:
            raise ValueError("No subtasks in decomposition response")
        return result

    def _fallback_decomposition(self, goal: str) -> list[dict]:
        researcher = self.org.find_by_name("Researcher")
        writer = self.org.find_by_name("Writer")
        return [
            {
                "seq": 1,
                "description": (
                    "Search GitHub for trending AI agent repositories from the past 7 days. "
                    "Collect repo names, star counts, URLs, descriptions, and languages. "
                    "Save your findings to output/research_data.md."
                ),
                "assignee_id": researcher.id if researcher else "",
                "name": researcher.name if researcher else "Researcher",
                "depends_on": [],
            },
            {
                "seq": 2,
                "description": (
                    "Read the research data from output/research_data.md and write a polished "
                    "weekly trend summary article. Include key trends, top repositories with "
                    "star counts and URLs, and your analysis. Save to output/trend_report.md."
                ),
                "assignee_id": writer.id if writer else "",
                "name": writer.name if writer else "Writer",
                "depends_on": [1],
            },
        ]

    # ------------------------------------------------------------------
    # Stage 2: EXECUTE
    # ------------------------------------------------------------------

    def _execute_all(self) -> None:
        _log("E2R", "Stage 2 — EXECUTE: running assigned tasks")
        for _ in range(20):  # max scheduling rounds (circuit breaker)
            ready = self.tree.ready_tasks()
            if not ready:
                break
            for task in ready:
                self._execute_task(task)

    def _execute_task(self, task: Task) -> None:
        emp = self.org.get_employee_by_id(task.assigned_to or "")
        if emp is None:
            _log("E2R", f"  No employee for task [{task.id}], cancelling")
            task.transition(TaskStatus.CANCELLED)
            return

        _log(emp.name, f"  Starting task [{task.id}]: {task.description[:70]}...")
        task.transition(TaskStatus.PROCESSING)

        # Inject upstream results as context
        dep_context = _build_dep_context(task, self.tree)

        try:
            result = run_agent(
                talent=emp.talent,
                task_description=task.description,
                tool_executors=self.org.get_tools_for(emp),
                client=self.client,
                extra_context=dep_context,
            )
            task.result = result
            task.transition(TaskStatus.COMPLETED)
            emp.task_history.append(task.id)
            _log(emp.name, f"  Completed task [{task.id}]")
        except Exception as exc:
            _log(emp.name, f"  Task [{task.id}] raised: {exc}")
            task.retry_count += 1
            if task.retry_count < task.max_retries:
                task.status = TaskStatus.PENDING  # bypass FSM for retry reset
            else:
                task.transition(TaskStatus.FAILED)

    # ------------------------------------------------------------------
    # Stage 3: REVIEW
    # ------------------------------------------------------------------

    def _review_all(self) -> None:
        _log("E2R", "Stage 3 — REVIEW: COO evaluating results")
        for task in self.tree.tasks.values():
            if task.status == TaskStatus.COMPLETED and not task.child_ids:
                preview = (task.result or "")[:120].replace("\n", " ")
                _log("COO", f"  Accepting task [{task.id}] — preview: {preview}...")
                task.transition(TaskStatus.ACCEPTED)
                task.transition(TaskStatus.FINISHED)

    # ------------------------------------------------------------------
    # Final output assembly
    # ------------------------------------------------------------------

    def _collect_output(self) -> str:
        parts = []
        for task in self.tree.tasks.values():
            if task.result and not task.child_ids:
                parts.append(f"### Task [{task.id}]: {task.description[:60]}\n\n{task.result}")
        return "\n\n---\n\n".join(parts)

    def print_tree(self) -> None:
        """Pretty-print the task tree for debugging."""
        def _print(tid: str, depth: int = 0) -> None:
            t = self.tree.tasks[tid]
            emp_name = ""
            if t.assigned_to:
                emp = self.org.get_employee_by_id(t.assigned_to)
                emp_name = f" → {emp.name}" if emp else ""
            print(f"{'  ' * depth}[{t.id}] {t.status.value:12s} {t.description[:55]}{emp_name}")
            for cid in t.child_ids:
                _print(cid, depth + 1)

        if self.tree.root_id:
            _print(self.tree.root_id)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _log(actor: str, msg: str) -> None:
    print(f"[{actor:12s}] {msg}")


def _extract_json(text: str) -> dict:
    m = re.search(r"\{.*\}", text, re.DOTALL)
    if not m:
        raise ValueError("No JSON object found in response")
    return json.loads(m.group())


def _build_dep_context(task: Task, tree: TaskTree) -> str:
    parts = []
    for dep_id in task.dependency_ids:
        dep = tree.tasks.get(dep_id)
        if dep and dep.result:
            parts.append(f"Output from upstream task [{dep_id}]:\n{dep.result}")
    return "\n\n".join(parts)
