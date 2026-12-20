"""Слой доступа к данным (репозитории)."""
from .guests import GuestRepository
from .tables import TableRepository, HallRepository
from .reservations import ReservationRepository
from .employees import EmployeeRepository

__all__ = ["GuestRepository", "TableRepository", "HallRepository",
           "ReservationRepository", "EmployeeRepository"]
