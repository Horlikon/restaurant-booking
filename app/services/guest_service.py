import sqlite3

from .. import validators as v
from ..db import transaction
from ..exceptions import NotFoundError, ValidationError
from ..models import Guest
from ..repositories import GuestRepository


class GuestService:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn
        self.repo = GuestRepository(conn)

    def register(self, full_name: str, phone: str, email: str = None, note: str = None) -> Guest:
        guest = Guest(full_name=v.require_text("full_name", full_name),
                      phone=v.normalize_phone(phone), email=v.check_email(email), note=note)
        if self.repo.get_by_phone(guest.phone):
            raise ValidationError("phone", "гость с таким телефоном уже зарегистрирован")
        with transaction(self.conn):
            return self.repo.add(guest)

    def find_or_register(self, full_name: str, phone: str) -> Guest:
        existing = self.repo.get_by_phone(v.normalize_phone(phone))
        return existing or self.register(full_name, phone)

    def update(self, guest_id: int, **fields) -> Guest:
        guest = self.get(guest_id)
        if "full_name" in fields:
            guest.full_name = v.require_text("full_name", fields["full_name"])
        if "phone" in fields:
            guest.phone = v.normalize_phone(fields["phone"])
        if "email" in fields:
            guest.email = v.check_email(fields["email"])
        with transaction(self.conn):
            self.repo.update(guest)
        return guest

    def get(self, guest_id: int) -> Guest:
        guest = self.repo.get(guest_id)
        if guest is None:
            raise NotFoundError(f"гость id={guest_id} не найден")
        return guest

    def search(self, text: str) -> list[Guest]:
        return self.repo.search(text)
