import sqlite3

from ..db import transaction
from ..exceptions import NotFoundError, ValidationError
from ..models import DiningTable, Hall
from ..repositories import HallRepository, TableRepository


class TableService:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn
        self.halls = HallRepository(conn)
        self.repo = TableRepository(conn)

    def add_hall(self, name: str) -> Hall:
        with transaction(self.conn):
            return self.halls.add(Hall(name=name.strip()))

    def add_table(self, number: int, capacity: int, hall_id: int) -> DiningTable:
        if number <= 0:
            raise ValidationError("number", "номер стола должен быть положительным")
        if not 1 <= capacity <= 20:
            raise ValidationError("capacity", "вместимость стола от 1 до 20 мест")
        if self.repo.get_by_number(number):
            raise ValidationError("number", f"стол № {number} уже существует")
        with transaction(self.conn):
            return self.repo.add(DiningTable(number=number, capacity=capacity, hall_id=hall_id))

    def get(self, table_id: int) -> DiningTable:
        t = self.repo.get(table_id)
        if t is None:
            raise NotFoundError(f"стол id={table_id} не найден")
        return t

    def deactivate(self, table_id: int) -> None:
        self.get(table_id)
        with transaction(self.conn):
            self.repo.set_active(table_id, False)

    def list(self, only_active: bool = True) -> list[DiningTable]:
        return self.repo.all(only_active)
