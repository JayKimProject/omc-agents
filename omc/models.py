"""Core data models: Talent, Employee, Task FSM, TaskTree DAG."""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


# ---------------------------------------------------------------------------
# Task lifecycle FSM
# ---------------------------------------------------------------------------

class TaskStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    ACCEPTED = "accepted"
    FAILED = "failed"
    FINISHED = "finished"
    CANCELLED = "cancelled"

    @property
    def is_terminal(self) -> bool:
        return self in (TaskStatus.FINISHED, TaskStatus.CANCELLED)


_VALID_TRANSITIONS: dict[TaskStatus, list[TaskStatus]] = {
    TaskStatus.PENDING:    [TaskStatus.PROCESSING, TaskStatus.CANCELLED],
    TaskStatus.PROCESSING: [TaskStatus.COMPLETED, TaskStatus.FAILED],
    TaskStatus.COMPLETED:  [TaskStatus.ACCEPTED, TaskStatus.FAILED],
    TaskStatus.ACCEPTED:   [TaskStatus.FINISHED],
    TaskStatus.FAILED:     [TaskStatus.PROCESSING, TaskStatus.CANCELLED],
}


@dataclass
class Task:
    description: str
    id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    status: TaskStatus = field(default=TaskStatus.PENDING)
    assigned_to: Optional[str] = None       # employee id
    result: Optional[str] = None
    parent_id: Optional[str] = None
    child_ids: list[str] = field(default_factory=list)
    dependency_ids: list[str] = field(default_factory=list)
    retry_count: int = 0
    max_retries: int = 3

    def transition(self, new_status: TaskStatus) -> None:
        allowed = _VALID_TRANSITIONS.get(self.status, [])
        if new_status not in allowed:
            raise ValueError(
                f"Invalid FSM transition: {self.status!r} → {new_status!r}"
            )
        self.status = new_status


# ---------------------------------------------------------------------------
# Talent — portable agent identity
# ---------------------------------------------------------------------------

@dataclass
class Talent:
    name: str
    role: str
    system_prompt: str
    tools: list[dict] = field(default_factory=list)
    working_principles: list[str] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Employee = Talent + Container (simplified: Anthropic API as container)
# ---------------------------------------------------------------------------

@dataclass
class Employee:
    talent: Talent
    id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    performance_score: float = 1.0
    task_history: list[str] = field(default_factory=list)

    @property
    def name(self) -> str:
        return self.talent.name

    @property
    def role(self) -> str:
        return self.talent.role


# ---------------------------------------------------------------------------
# TaskTree — AND-tree with DAG dependency edges
# ---------------------------------------------------------------------------

class TaskTree:
    def __init__(self) -> None:
        self.tasks: dict[str, Task] = {}
        self.root_id: Optional[str] = None

    def add(
        self,
        task: Task,
        parent_id: Optional[str] = None,
        deps: Optional[list[str]] = None,
    ) -> str:
        self.tasks[task.id] = task
        if parent_id:
            task.parent_id = parent_id
            self.tasks[parent_id].child_ids.append(task.id)
        else:
            self.root_id = task.id
        if deps:
            task.dependency_ids.extend(deps)
        return task.id

    def ready_tasks(self) -> list[Task]:
        """Return leaf tasks whose dependencies are all resolved."""
        out = []
        for t in self.tasks.values():
            if t.status != TaskStatus.PENDING:
                continue
            if t.child_ids:           # not a leaf
                continue
            deps_ok = all(
                self.tasks[d].status in (TaskStatus.ACCEPTED, TaskStatus.FINISHED)
                for d in t.dependency_ids
                if d in self.tasks
            )
            if deps_ok:
                out.append(t)
        return out

    def is_resolved(self, task_id: str) -> bool:
        t = self.tasks[task_id]
        if not t.child_ids:
            return t.status in (TaskStatus.ACCEPTED, TaskStatus.FINISHED)
        return all(self.is_resolved(cid) for cid in t.child_ids)

    def propagate_completion(self) -> None:
        """Bottom-up: promote interior nodes once all children are resolved."""
        changed = True
        while changed:
            changed = False
            for t in self.tasks.values():
                if (
                    t.child_ids
                    and t.status == TaskStatus.ACCEPTED
                    and all(self.is_resolved(cid) for cid in t.child_ids)
                ):
                    t.transition(TaskStatus.FINISHED)
                    changed = True
