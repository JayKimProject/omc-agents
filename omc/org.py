"""Organisation: manages employees and their tool registries."""

from __future__ import annotations

from typing import Any, Callable

from .models import Employee, Talent


class Organisation:
    def __init__(self, name: str = "OneManCompany") -> None:
        self.name = name
        self.employees: dict[str, Employee] = {}          # id → Employee
        self._name_index: dict[str, str] = {}             # name → id
        self._tool_registry: dict[str, dict[str, Callable]] = {}  # emp_id → tools

    # ------------------------------------------------------------------
    # Hiring
    # ------------------------------------------------------------------

    def hire(
        self,
        talent: Talent,
        tools: dict[str, Callable[..., Any]] | None = None,
    ) -> Employee:
        emp = Employee(talent=talent)
        self.employees[emp.id] = emp
        self._name_index[talent.name] = emp.id
        if tools:
            self._tool_registry[emp.id] = tools
        return emp

    # ------------------------------------------------------------------
    # Lookups
    # ------------------------------------------------------------------

    def get_employee(self, name: str) -> Employee | None:
        eid = self._name_index.get(name)
        return self.employees.get(eid) if eid else None

    def get_employee_by_id(self, eid: str) -> Employee | None:
        return self.employees.get(eid)

    def find_by_name(self, name: str) -> Employee | None:
        """Case-insensitive partial-name lookup."""
        if name in self._name_index:
            return self.get_employee(name)
        name_lower = name.lower()
        for emp_name, eid in self._name_index.items():
            if name_lower in emp_name.lower() or emp_name.lower() in name_lower:
                return self.employees[eid]
        return None

    def get_tools_for(self, employee: Employee) -> dict[str, Callable]:
        return self._tool_registry.get(employee.id, {})

    # ------------------------------------------------------------------
    # Display
    # ------------------------------------------------------------------

    def roster(self) -> str:
        lines = [f"  {e.name} ({e.role})" for e in self.employees.values()]
        return "\n".join(lines)
