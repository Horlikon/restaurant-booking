from app.exceptions import InvalidStatusTransitionError, ValidationError
from app.models import Status
from tests.base import BaseCase, at


class StatusTests(BaseCase):
    def setUp(self):
        super().setUp()
        self.r = self.rs.create(self.guest.id, self.t4.id, at(19), 2, employee_id=self.host.id)

    def test_full_lifecycle(self):                          # TS-13
        for step in (self.rs.confirm, self.rs.seat, self.rs.complete):
            step(self.r.id, self.waiter.id)
        hist = self.rs.repo.history(self.r.id)
        self.assertEqual([h[1] for h in hist],
                         ["Новая", "Подтверждена", "Гости за столом", "Завершена"])

    def test_invalid_transition(self):                      # TS-14
        with self.assertRaises(InvalidStatusTransitionError):
            self.rs.complete(self.r.id)
        self.assertEqual(self.rs.get(self.r.id).status, Status.NEW)
        self.assertEqual(len(self.rs.repo.history(self.r.id)), 1)

    def test_cancel_after_seating_forbidden(self):
        self.rs.confirm(self.r.id)
        self.rs.seat(self.r.id)
        with self.assertRaises(InvalidStatusTransitionError):
            self.rs.cancel(self.r.id)

    def test_no_show_only_after_15_minutes(self):           # TS-15
        self.rs.confirm(self.r.id)
        self.clock = at(19, 10)
        with self.assertRaises(ValidationError):
            self.rs.mark_no_show(self.r.id)
        self.clock = at(19, 20)
        self.assertEqual(self.rs.mark_no_show(self.r.id).status, Status.NO_SHOW)
