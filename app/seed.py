"""Демонстрационные (обезличенные) данные."""
from datetime import datetime, timedelta

from .models import Employee, Role
from .repositories import EmployeeRepository
from .services import GuestService, ReservationService, TableService


def seed(conn, day: datetime = None) -> None:
    if conn.execute("SELECT COUNT(*) FROM tables").fetchone()[0]:
        return
    emps = EmployeeRepository(conn)
    for e in (Employee("Иванова А. С.", Role.HOST, "host"), Employee("Петров К. Н.", Role.MANAGER, "manager"),
              Employee("Сидоров М. В.", Role.WAITER, "waiter"), Employee("Администратор", Role.ADMIN, "admin")):
        emps.add(e)
    conn.commit()
    ts = TableService(conn)
    main_hall, veranda = ts.add_hall("Основной зал"), ts.add_hall("Веранда")
    for num, cap, hall in ((1, 2, main_hall), (2, 2, main_hall), (3, 4, main_hall), (4, 4, main_hall),
                           (5, 6, main_hall), (6, 8, main_hall), (7, 4, veranda), (8, 6, veranda)):
        ts.add_table(num, cap, hall.id)
    gs = GuestService(conn)
    guests = [gs.register("Гость Тестовый 1", "+7 900 000-00-01"),
              gs.register("Гость Тестовый 2", "8 (900) 000-00-02"),
              gs.register("Гость Тестовый 3", "+79000000003", "guest3@example.com"),
              gs.register("Гость Тестовый 4", "+79000000004")]
    day = (day or datetime.now() + timedelta(days=1)).replace(second=0, microsecond=0)
    rs = ReservationService(conn, clock=lambda: day.replace(hour=9, minute=0))
    r1 = rs.create(guests[0].id, None, day.replace(hour=13, minute=0), 2, 90, employee_id=1)
    r2 = rs.create(guests[1].id, None, day.replace(hour=19, minute=0), 4, 120, "День рождения", 1)
    r3 = rs.create(guests[2].id, None, day.replace(hour=19, minute=30), 6, 150, employee_id=1)
    rs.create(guests[3].id, None, day.replace(hour=20, minute=0), 3, 120, "У окна", 1)
    rs.confirm(r1.id, 1)
    rs.confirm(r2.id, 1)
    rs.cancel(r3.id, 1)
