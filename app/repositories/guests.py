import sqlite3
from typing import Optional

from ..models import Guest


class GuestRepository:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    @staticmethod
    def _row(r) -> Guest:
        return Guest(id=r["id"], full_name=r["full_name"], phone=r["phone"],
                     email=r["email"], note=r["note"])

    def add(self, g: Guest) -> Guest:
        cur = self.conn.execute(
            "INSERT INTO guests(full_name, phone, email, note) VALUES (?, ?, ?, ?)",
            (g.full_name, g.phone, g.email, g.note))
        g.id = cur.lastrowid
        return g

    def update(self, g: Guest) -> None:
        self.conn.execute(
            "UPDATE guests SET full_name = ?, phone = ?, email = ?, note = ? WHERE id = ?",
            (g.full_name, g.phone, g.email, g.note, g.id))

    def get(self, guest_id: int) -> Optional[Guest]:
        r = self.conn.execute("SELECT * FROM guests WHERE id = ?", (guest_id,)).fetchone()
        return self._row(r) if r else None

    def get_by_phone(self, phone: str) -> Optional[Guest]:
        r = self.conn.execute("SELECT * FROM guests WHERE phone = ?", (phone,)).fetchone()
        return self._row(r) if r else None

    def search(self, text: str) -> list[Guest]:
        like = f"%{text.strip()}%"
        rows = self.conn.execute(
            "SELECT * FROM guests WHERE full_name LIKE ? OR phone LIKE ? ORDER BY full_name",
            (like, like)).fetchall()
        return [self._row(r) for r in rows]

    def all(self) -> list[Guest]:
        return [self._row(r) for r in
                self.conn.execute("SELECT * FROM guests ORDER BY full_name").fetchall()]
