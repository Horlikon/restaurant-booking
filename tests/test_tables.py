from app.exceptions import ValidationError
from tests.base import BaseCase


class TableTests(BaseCase):
    def test_add_table_ok(self):
        t = self.ts.add_table(10, 4, 1)
        self.assertEqual(self.ts.get(t.id).capacity, 4)

    def test_duplicate_number_rejected(self):
        with self.assertRaises(ValidationError):
            self.ts.add_table(1, 2, 1)

    def test_capacity_bounds(self):
        with self.assertRaises(ValidationError):
            self.ts.add_table(11, 0, 1)
        with self.assertRaises(ValidationError):
            self.ts.add_table(12, 25, 1)

    def test_deactivated_table_not_listed(self):
        self.ts.deactivate(self.t6.id)
        self.assertNotIn(self.t6.id, [t.id for t in self.ts.list()])
