"""Бизнес-логика бронирования столиков."""
import sqlite3
from datetime import datetime, timedelta
from typing import Callable, Optional

from .. import config
from .. import validators as v
from ..db import transaction
from ..exceptions import (InvalidStatusTransitionError, NotFoundError, TableCapacityError,
                          TableUnavailableError, ValidationError)
from ..models import TRANSITIONS, Reservation, Status, StatusChange
from ..repositories import GuestRepository, ReservationRepository, TableRepository


class ReservationService:
    def __init__(self, conn: sqlite3.Connection, clock: Callable[[], datetime] = datetime.now):
        self.conn = conn
        self.clock = clock                       # источник текущего времени (подменяется в тестах)
        self.repo = ReservationRepository(conn)
        self.tables = TableRepository(conn)
        self.guests = GuestRepository(conn)

    # ---------- проверки ----------
    @staticmethod
    def _overlaps(a_start: datetime, a_end: datetime, b_start: datetime, b_end: datetime) -> bool:
        gap = timedelta(minutes=config.CLEANUP_GAP_MIN)
        return a_start < b_end + gap and b_start < a_end + gap

    def is_table_free(self, table_id: int, start: datetime, duration_min: int,
                      exclude_id: Optional[int] = None) -> bool:
        end = start + timedelta(minutes=duration_min)
        for r in self.repo.active_for_table_on_day(table_id, start.strftime("%Y-%m-%d"), exclude_id):
            if self._overlaps(start, end, r.start_at, r.end_at):
                return False
        return True

    def find_free_tables(self, start: datetime, duration_min: int, party_size: int):
        """Свободные столы подходящей вместимости, от меньшего к большему."""
        v.check_party_size(party_size)
        free = [t for t in self.tables.all(only_active=True)
                if t.capacity >= party_size and self.is_table_free(t.id, start, duration_min)]
        return sorted(free, key=lambda t: (t.capacity, t.number))

    # ---------- создание ----------
    def _next_code(self, start: datetime) -> str:
        n = self.conn.execute("SELECT COUNT(*) FROM reservations").fetchone()[0] + 1
        return f"R-{start:%Y%m%d}-{n:04d}"

    def create(self, guest_id: int, table_id: Optional[int], start: datetime, party_size: int,
               duration_min: int = config.DEFAULT_DURATION_MIN, comment: str = None,
               employee_id: int = None) -> Reservation:
        v.check_party_size(party_size)
        v.check_slot(start, duration_min, self.clock())
        if self.guests.get(guest_id) is None:
            raise NotFoundError(f"гость id={guest_id} не найден")
        if table_id is None:                      # автоподбор стола
            free = self.find_free_tables(start, duration_min, party_size)
            if not free:
                raise TableUnavailableError("на выбранное время нет свободных столов подходящей вместимости")
            table_id = free[0].id
        table = self.tables.get(table_id)
        if table is None or not table.is_active:
            raise NotFoundError(f"стол id={table_id} не найден или выведен из эксплуатации")
        if party_size > table.capacity:
            raise TableCapacityError(f"стол № {table.number} рассчитан на {table.capacity} гостей")
        res = Reservation(guest_id=guest_id, table_id=table_id, start_at=start,
                          duration_min=duration_min, party_size=party_size, comment=comment,
                          created_by=employee_id, code=self._next_code(start))
        with transaction(self.conn):
            # повторная проверка внутри транзакции исключает двойное бронирование
            if not self.is_table_free(table_id, start, duration_min):
                raise TableUnavailableError(f"стол № {table.number} занят на выбранное время")
            self.repo.add(res)
            self.repo.add_history(StatusChange(res.id, None, Status.NEW, employee_id, self.clock()))
        return res

    # ---------- изменение ----------
    def get(self, res_id: int) -> Reservation:
        res = self.repo.get(res_id)
        if res is None:
            raise NotFoundError(f"бронь id={res_id} не найдена")
        return res

    def change_status(self, res_id: int, new_status: Status, employee_id: int = None) -> Reservation:
        res = self.get(res_id)
        if new_status not in TRANSITIONS[res.status]:
            raise InvalidStatusTransitionError(
                f"переход «{res.status.value}» → «{new_status.value}» недопустим")
        with transaction(self.conn):
            self.repo.set_status(res_id, new_status)
            self.repo.add_history(StatusChange(res_id, res.status, new_status, employee_id, self.clock()))
        res.status = new_status
        return res

    def confirm(self, res_id, employee_id=None):
        return self.change_status(res_id, Status.CONFIRMED, employee_id)

    def seat(self, res_id, employee_id=None):
        return self.change_status(res_id, Status.SEATED, employee_id)

    def complete(self, res_id, employee_id=None):
        return self.change_status(res_id, Status.COMPLETED, employee_id)

    def cancel(self, res_id, employee_id=None):
        return self.change_status(res_id, Status.CANCELLED, employee_id)

    def mark_no_show(self, res_id, employee_id=None):
        res = self.get(res_id)
        if self.clock() < res.start_at + timedelta(minutes=15):
            raise ValidationError("status", "неявку можно отметить не ранее чем через 15 минут после начала")
        return self.change_status(res_id, Status.NO_SHOW, employee_id)

    def reschedule(self, res_id: int, new_start: datetime, duration_min: int = None) -> Reservation:
        res = self.get(res_id)
        if res.status not in (Status.NEW, Status.CONFIRMED):
            raise InvalidStatusTransitionError("перенести можно только новую или подтверждённую бронь")
        duration_min = duration_min or res.duration_min
        v.check_slot(new_start, duration_min, self.clock())
        with transaction(self.conn):
            if not self.is_table_free(res.table_id, new_start, duration_min, exclude_id=res_id):
                raise TableUnavailableError("стол занят на новое время")
            self.conn.execute("UPDATE reservations SET start_at = ?, duration_min = ? WHERE id = ?",
                              (new_start.strftime("%Y-%m-%d %H:%M"), duration_min, res_id))
        res.start_at, res.duration_min = new_start, duration_min
        return res

    def day_schedule(self, day: str) -> list[Reservation]:
        return self.repo.search(day=day)
