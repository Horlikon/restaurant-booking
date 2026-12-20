"""Модели предметной области."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Optional


class Role(str, Enum):
    ADMIN = "admin"            # системный администратор
    HOST = "host"              # администратор зала (хостес)
    WAITER = "waiter"          # официант
    MANAGER = "manager"        # управляющий рестораном


class Status(str, Enum):
    NEW = "Новая"
    CONFIRMED = "Подтверждена"
    SEATED = "Гости за столом"
    COMPLETED = "Завершена"
    CANCELLED = "Отменена"
    NO_SHOW = "Неявка"


# Допустимые переходы статусов (конечный автомат бронирования)
TRANSITIONS: dict[Status, set[Status]] = {
    Status.NEW: {Status.CONFIRMED, Status.CANCELLED},
    Status.CONFIRMED: {Status.SEATED, Status.CANCELLED, Status.NO_SHOW},
    Status.SEATED: {Status.COMPLETED},
    Status.COMPLETED: set(),
    Status.CANCELLED: set(),
    Status.NO_SHOW: set(),
}

# Статусы, при которых бронь занимает стол
ACTIVE_STATUSES = (Status.NEW, Status.CONFIRMED, Status.SEATED)


@dataclass
class Guest:
    full_name: str
    phone: str
    email: Optional[str] = None
    note: Optional[str] = None
    id: Optional[int] = None


@dataclass
class Hall:
    name: str
    id: Optional[int] = None


@dataclass
class DiningTable:
    number: int
    capacity: int
    hall_id: int
    is_active: bool = True
    id: Optional[int] = None


@dataclass
class Employee:
    full_name: str
    role: Role
    login: str
    id: Optional[int] = None


@dataclass
class Reservation:
    guest_id: int
    table_id: int
    start_at: datetime
    duration_min: int
    party_size: int
    status: Status = Status.NEW
    comment: Optional[str] = None
    created_by: Optional[int] = None
    code: Optional[str] = None
    id: Optional[int] = None

    @property
    def end_at(self) -> datetime:
        return self.start_at + timedelta(minutes=self.duration_min)


@dataclass
class StatusChange:
    reservation_id: int
    old_status: Optional[Status]
    new_status: Status
    changed_by: Optional[int]
    changed_at: datetime = field(default_factory=datetime.now)
    id: Optional[int] = None
