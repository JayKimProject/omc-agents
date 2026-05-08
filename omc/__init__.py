"""OneManCompany — OMC-style multi-agent system."""

from .models import Employee, Task, TaskStatus, TaskTree, Talent
from .org import Organisation
from .e2r import E2ROrchestrator

__all__ = [
    "Employee",
    "Task",
    "TaskStatus",
    "TaskTree",
    "Talent",
    "Organisation",
    "E2ROrchestrator",
]
