import unittest
from datetime import datetime

from app.db import connect
from app.models import Employee, Role
from app.repositories import EmployeeRepository
from app.services import GuestService, ReportService, ReservationService, TableService

NOW = datetime(2026, 12, 15, 10, 0)          # фиксированное «текущее» время для тестов
DAY = datetime(2026, 12, 18)


def at(h, m=0):
    return DAY.replace(hour=h, minute=m)


class BaseCase(unittest.TestCase):
    def setUp(self):
        self.conn = connect(":memory:")
        self.emps = EmployeeRepository(self.conn)
        self.host = self.emps.add(Employee("Хостес Тест", Role.HOST, "host"))
        self.waiter = self.emps.add(Employee("Официант Тест", Role.WAITER, "waiter"))
        self.conn.commit()
        self.gs = GuestService(self.conn)
        self.ts = TableService(self.conn)
        self.clock = NOW
        self.rs = ReservationService(self.conn, clock=lambda: self.clock)
        self.reports = ReportService(self.conn)
        hall = self.ts.add_hall("Основной зал")
        self.t2 = self.ts.add_table(1, 2, hall.id)
        self.t4 = self.ts.add_table(2, 4, hall.id)
        self.t6 = self.ts.add_table(3, 6, hall.id)
        self.guest = self.gs.register("Гость Тестовый", "+79000000001")

    def tearDown(self):
        self.conn.close()
