from app.exceptions import NotFoundError, ValidationError
from tests.base import BaseCase


class GuestTests(BaseCase):
    def test_register_guest_ok(self):                       # TS-01
        g = self.gs.register("Гость Второй", "8 (900) 123-45-67", "g2@example.com")
        self.assertIsNotNone(g.id)
        self.assertEqual(g.phone, "+79001234567")

    def test_register_without_name_rejected(self):          # TS-02
        with self.assertRaises(ValidationError) as cm:
            self.gs.register("   ", "+79001112233")
        self.assertEqual(cm.exception.field, "full_name")

    def test_bad_phone_rejected(self):                      # TS-03
        with self.assertRaises(ValidationError):
            self.gs.register("Гость", "12345")

    def test_duplicate_phone_rejected(self):                # TS-04
        with self.assertRaises(ValidationError):
            self.gs.register("Другой гость", "+7 900 000 00 01")

    def test_bad_email_rejected(self):
        with self.assertRaises(ValidationError):
            self.gs.register("Гость", "+79005556677", "not-an-email")

    def test_search_by_phone_fragment(self):
        self.assertEqual([g.id for g in self.gs.search("0000001")], [self.guest.id])

    def test_find_or_register_returns_existing(self):
        g = self.gs.find_or_register("Любое имя", "89000000001")
        self.assertEqual(g.id, self.guest.id)

    def test_update_unknown_guest(self):
        with self.assertRaises(NotFoundError):
            self.gs.update(999, full_name="Х")

    def test_phone_without_country_code(self):              # регрессия BUG-01
        g = self.gs.register("Гость Третий", "900 765-43-21")
        self.assertEqual(g.phone, "+79007654321")
