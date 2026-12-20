import sqlite3
from datetime import datetime
from typing import Optional

from ..models import ACTIVE_STATUSES, Reservation, Status, StatusChange

FMT = "%Y-%m-%d %H:%M"


class ReservationRepository:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    @staticmethod
    def _row(r) -> Reservation:
        return Reservation(
            id=r["id"], code=r["code"], guest_id=r["guest_id"], table_id=r["table_id"],
            start_at=datetime.strptime(r["start_at"], FMT), duration_min=r["duration_min"],
            party_size=r["party_size"], status=Status(r["status"]), comment=r["comment"],
            created_by=r["created_by"])

    def add(self, res: Reservation) -> Reservation:
        cur = self.conn.execute(
            "INSERT INTO reservations(code, guest_id, table_id, start_at, duration_min,"
            " party_size, status, comment, created_by) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (res.code, res.guest_id, res.table_id, res.start_at.strftime(FMT), res.duration_min,
             res.party_size, res.status.value, res.comment, res.created_by))
        res.id = cur.lastrowid
        return res

    def get(self, res_id: int) -> Optional[Reservation]:
        r = self.conn.execute("SELECT * FROM reservations WHERE id = ?", (res_id,)).fetchone()
        return self._row(r) if r else None

    def get_by_code(self, code: str) -> Optional[Reservation]:
        r = self.conn.execute("SELECT * FROM reservations WHERE code = ?", (code,)).fetchone()
        return self._row(r) if r else None

    def set_status(self, res_id: int, status: Status) -> None:
        self.conn.execute("UPDATE reservations SET status = ? WHERE id = ?", (status.value, res_id))

    def active_for_table_on_day(self, table_id: int, day: str,
                                exclude_id: Optional[int] = None) -> list[Reservation]:
        marks = ",".join("?" * len(ACTIVE_STATUSES))
        sql = (f"SELECT * FROM reservations WHERE table_id = ? AND substr(start_at, 1, 10) = ?"
               f" AND status IN ({marks})")
        params: list = [table_id, day, *[s.value for s in ACTIVE_STATUSES]]
        if exclude_id is not None:
            sql += " AND id <> ?"
            params.append(exclude_id)
        return [self._row(r) for r in self.conn.execute(sql, params).fetchall()]

    def search(self, day: Optional[str] = None, status: Optional[Status] = None,
               guest_id: Optional[int] = None) -> list[Reservation]:
        sql, params = "SELECT * FROM reservations WHERE 1 = 1", []
        if day:
            sql += " AND substr(start_at, 1, 10) = ?"
            params.append(day)
        if status:
            sql += " AND status = ?"
            params.append(status.value)
        if guest_id:
            sql += " AND guest_id = ?"
            params.append(guest_id)
        return [self._row(r) for r in self.conn.execute(sql + " ORDER BY start_at", params).fetchall()]

    def add_history(self, ch: StatusChange) -> None:
        self.conn.execute(
            "INSERT INTO status_history(reservation_id, old_status, new_status, changed_by, changed_at)"
            " VALUES (?, ?, ?, ?, ?)",
            (ch.reservation_id, ch.old_status.value if ch.old_status else None, ch.new_status.value,
             ch.changed_by, ch.changed_at.strftime("%Y-%m-%d %H:%M:%S")))

    def history(self, res_id: int) -> list[tuple]:
        return [tuple(r) for r in self.conn.execute(
            "SELECT old_status, new_status, changed_by, changed_at FROM status_history"
            " WHERE reservation_id = ? ORDER BY id", (res_id,)).fetchall()]
