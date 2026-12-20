from datetime import datetime

from app.exceptions import (NotFoundError, TableCapacityError, TableUnavailableError,
                            ValidationError)
from app.models import Status
from tests.base import BaseCase, at


class ReservationTests(BaseCase):
    def test_create_reservation_ok(self):                   # TS-05
        r = self.rs.create(self.guest.id, self.t4.id, at(19), 3, 120, employee_id=self.host.id)
        self.assertEqual(r.status, Status.NEW)
        self.assertEqual(r.code, "R-20261218-0001")
        self.assertEqual(len(self.rs.repo.history(r.id)), 1)

    def test_auto_select_smallest_table(self):              # TS-06
        r = self.rs.create(self.guest.id, None, at(13), 3)
        self.assertEqual(r.table_id, self.t4.id)

    def test_party_exceeds_capacity(self):                  # TS-07
        with self.assertRaises(TableCapacityError):
            self.rs.create(self.guest.id, self.t2.id, at(19), 3)

    def test_overlap_rejected(self):                        # TS-08
        self.rs.create(self.guest.id, self.t4.id, at(19), 2, 120)
        with self.assertRaises(TableUnavailableError):
            self.rs.create(self.guest.id, self.t4.id, at(20), 2, 60)

    def test_cleanup_gap_respected(self):                   # TS-09
        self.rs.create(self.guest.id, self.t4.id, at(13), 2, 120)      # 13:00–15:00
        with self.assertRaises(TableUnavailableError):
            self.rs.create(self.guest.id, self.t4.id, at(15, 10), 2, 60)
        r = self.rs.create(self.guest.id, self.t4.id, at(15, 15), 2, 60)
        self.assertIsNotNone(r.id)

    def test_cancelled_reservation_frees_table(self):       # TS-10
        r = self.rs.create(self.guest.id, self.t4.id, at(19), 2)
        self.rs.cancel(r.id)
        r2 = self.rs.create(self.guest.id, self.t4.id, at(19), 4)
        self.assertEqual(r2.table_id, self.t4.id)

    def test_past_time_rejected(self):                      # TS-11
        with self.assertRaises(ValidationError):
            self.rs.create(self.guest.id, self.t4.id, datetime(2026, 12, 14, 19, 0), 2)

    def test_outside_working_hours_rejected(self):          # TS-12
        with self.assertRaises(ValidationError):
            self.rs.create(self.guest.id, self.t4.id, at(22), 2, 120)   # окончание в 00:00
        with self.assertRaises(ValidationError):
            self.rs.create(self.guest.id, self.t4.id, at(11), 2, 60)

    def test_zero_party_rejected(self):
        with self.assertRaises(ValidationError):
            self.rs.create(self.guest.id, self.t4.id, at(19), 0)

    def test_unknown_guest_rejected(self):
        with self.assertRaises(NotFoundError):
            self.rs.create(999, self.t4.id, at(19), 2)

    def test_no_free_tables(self):
        for t in (self.t2, self.t4, self.t6):
            self.rs.create(self.guest.id, t.id, at(19), 2)
        with self.assertRaises(TableUnavailableError):
            self.rs.create(self.guest.id, None, at(19, 30), 2)

    def test_find_free_tables(self):
        self.rs.create(self.guest.id, self.t4.id, at(19), 4)
        free = [t.number for t in self.rs.find_free_tables(at(19), 120, 2)]
        self.assertEqual(free, [1, 3])

    def test_reschedule(self):
        r = self.rs.create(self.guest.id, self.t4.id, at(13), 2)
        self.rs.reschedule(r.id, at(18))
        self.assertEqual(self.rs.get(r.id).start_at, at(18))

    def test_bool_party_size_rejected(self):                # регрессия BUG-02
        with self.assertRaises(ValidationError):
            self.rs.create(self.guest.id, self.t4.id, at(19), True)

    def test_fractional_duration_rejected(self):            # регрессия BUG-03
        with self.assertRaises(ValidationError):
            self.rs.create(self.guest.id, self.t4.id, at(19), 2, 90.5)

    def test_autoselect_prefers_smaller_table_with_bigger_number(self):   # регрессия BUG-04
        t4b = self.ts.add_table(9, 4, 1)                    # стол № 9 на 4 места
        self.rs.create(self.guest.id, self.t4.id, at(19), 4)  # стол № 2 (4 места) занят
        r = self.rs.create(self.guest.id, None, at(19), 4)
        self.assertEqual(r.table_id, t4b.id)                # выбран № 9 (4 места), а не № 3 (6 мест)
