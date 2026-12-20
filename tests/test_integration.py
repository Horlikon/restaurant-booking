import sqlite3
from unittest import mock

from app.exceptions import PermissionDeniedError
from app.models import Status
from app.services import AuthService
from tests.base import BaseCase, at


class IntegrationTests(BaseCase):
    def test_rollback_when_history_fails(self):             # INT-05
        r = self.rs.create(self.guest.id, self.t4.id, at(19), 2)
        with mock.patch.object(self.rs.repo, "add_history", side_effect=sqlite3.OperationalError("disk I/O")):
            with self.assertRaises(sqlite3.OperationalError):
                self.rs.confirm(r.id)
        self.assertEqual(self.rs.get(r.id).status, Status.NEW)     # статус не изменился

    def test_rollback_on_create(self):
        with mock.patch.object(self.rs.repo, "add_history", side_effect=sqlite3.OperationalError("fail")):
            with self.assertRaises(sqlite3.OperationalError):
                self.rs.create(self.guest.id, self.t4.id, at(19), 2)
        self.assertEqual(self.rs.day_schedule("2026-12-18"), [])   # бронь не сохранилась

    def test_foreign_key_enforced(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.conn.execute("INSERT INTO reservations(code, guest_id, table_id, start_at, duration_min,"
                              " party_size, status) VALUES ('X', 999, 999, '2026-12-18 19:00', 60, 2, 'Новая')")

    def test_permissions(self):                             # INT-06
        auth = AuthService(self.emps)
        waiter = auth.login("waiter")
        auth.check_permission(waiter, "change_status")
        with self.assertRaises(PermissionDeniedError):
            auth.check_permission(waiter, "create_reservation")

    def test_report_after_day(self):                        # TS-16
        r1 = self.rs.create(self.guest.id, self.t4.id, at(13), 3, 120)
        r2 = self.rs.create(self.guest.id, self.t6.id, at(19), 5, 180)
        r3 = self.rs.create(self.guest.id, self.t2.id, at(20), 2, 60)
        for f in (self.rs.confirm, self.rs.seat, self.rs.complete):
            f(r1.id)
        self.rs.confirm(r2.id)
        self.rs.cancel(r3.id)
        summary = self.reports.status_summary("2026-12-18")
        self.assertEqual(summary["Завершена"], 1)
        self.assertEqual(summary["Отменена"], 1)
        self.assertEqual(summary["Подтверждена"], 1)
        load = {n: (m, p) for n, m, p in self.reports.table_load("2026-12-18")}
        self.assertEqual(load[2], (120, 18.2))
        self.assertEqual(load[3], (180, 27.3))
        self.assertEqual(load[1], (0, 0.0))
        self.assertEqual(self.reports.guests_count("2026-12-18"), 3)
