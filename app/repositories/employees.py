import sqlite3
from typing import Optional

from ..models import Employee, Role


class EmployeeRepository:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    @staticmethod
    def _row(r) -> Employee:
        return Employee(id=r["id"], full_name=r["full_name"], role=Role(r["role"]), login=r["login"])

    def add(self, e: Employee) -> Employee:
        e.id = self.conn.execute(
            "INSERT INTO employees(full_name, role, login) VALUES (?, ?, ?)",
            (e.full_name, e.role.value, e.login)).lastrowid
        return e

    def get(self, emp_id: int) -> Optional[Employee]:
        r = self.conn.execute("SELECT * FROM employees WHERE id = ?", (emp_id,)).fetchone()
        return self._row(r) if r else None

    def get_by_login(self, login: str) -> Optional[Employee]:
        r = self.conn.execute("SELECT * FROM employees WHERE login = ?", (login,)).fetchone()
        return self._row(r) if r else None
