"""Отчёты для управляющего."""
import sqlite3
from collections import Counter

from .. import config
from ..models import Status
from ..repositories import ReservationRepository, TableRepository


class ReportService:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn
        self.res = ReservationRepository(conn)
        self.tables = TableRepository(conn)

    def status_summary(self, day: str) -> dict[str, int]:
        cnt = Counter(r.status.value for r in self.res.search(day=day))
        return {s.value: cnt.get(s.value, 0) for s in Status}

    def table_load(self, day: str) -> list[tuple[int, int, float]]:
        """(номер стола, занято минут, загрузка в %) по неотменённым броням."""
        work_min = (config.CLOSE_TIME.hour - config.OPEN_TIME.hour) * 60
        busy = Counter()
        for r in self.res.search(day=day):
            if r.status not in (Status.CANCELLED, Status.NO_SHOW):
                busy[r.table_id] += r.duration_min
        return [(t.number, busy[t.id], round(100 * busy[t.id] / work_min, 1))
                for t in self.tables.all(only_active=True)]

    def guests_count(self, day: str) -> int:
        return sum(r.party_size for r in self.res.search(day=day)
                   if r.status in (Status.SEATED, Status.COMPLETED))

    def no_show_rate(self, day: str) -> float:
        rs = [r for r in self.res.search(day=day) if r.status != Status.CANCELLED]
        if not rs:
            return 0.0
        return round(100 * sum(r.status == Status.NO_SHOW for r in rs) / len(rs), 1)
