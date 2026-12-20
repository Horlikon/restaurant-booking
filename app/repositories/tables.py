import sqlite3
from typing import Optional

from ..models import DiningTable, Hall


class HallRepository:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    def add(self, h: Hall) -> Hall:
        h.id = self.conn.execute("INSERT INTO halls(name) VALUES (?)", (h.name,)).lastrowid
        return h

    def all(self) -> list[Hall]:
        return [Hall(id=r["id"], name=r["name"]) for r in
                self.conn.execute("SELECT * FROM halls ORDER BY id").fetchall()]


class TableRepository:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    @staticmethod
    def _row(r) -> DiningTable:
        return DiningTable(id=r["id"], number=r["number"], capacity=r["capacity"],
                           hall_id=r["hall_id"], is_active=bool(r["is_active"]))

    def add(self, t: DiningTable) -> DiningTable:
        t.id = self.conn.execute(
            "INSERT INTO tables(number, capacity, hall_id, is_active) VALUES (?, ?, ?, ?)",
            (t.number, t.capacity, t.hall_id, int(t.is_active))).lastrowid
        return t

    def get(self, table_id: int) -> Optional[DiningTable]:
        r = self.conn.execute("SELECT * FROM tables WHERE id = ?", (table_id,)).fetchone()
        return self._row(r) if r else None

    def get_by_number(self, number: int) -> Optional[DiningTable]:
        r = self.conn.execute("SELECT * FROM tables WHERE number = ?", (number,)).fetchone()
        return self._row(r) if r else None

    def set_active(self, table_id: int, active: bool) -> None:
        self.conn.execute("UPDATE tables SET is_active = ? WHERE id = ?", (int(active), table_id))

    def all(self, only_active: bool = False) -> list[DiningTable]:
        sql = "SELECT * FROM tables" + (" WHERE is_active = 1" if only_active else "")
        return [self._row(r) for r in self.conn.execute(sql + " ORDER BY number").fetchall()]
