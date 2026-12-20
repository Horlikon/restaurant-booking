"""Проверка входных данных."""
import re
from datetime import datetime, timedelta

from . import config
from .exceptions import ValidationError

PHONE_RE = re.compile(r"^\+7\d{10}$")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[a-zA-Zа-яА-Я]{2,}$")


def normalize_phone(phone: str) -> str:
    """Приводит номер к виду +7XXXXXXXXXX (допускаются пробелы, скобки, дефисы, 8 в начале)."""
    digits = re.sub(r"\D", "", phone or "")
    if len(digits) == 10 and digits[0] == "9":        # номер без кода страны: 9XXXXXXXXX
        digits = "7" + digits
    if len(digits) == 11 and digits[0] in "78":
        digits = "7" + digits[1:]
    phone_n = "+" + digits
    if not PHONE_RE.match(phone_n):
        raise ValidationError("phone", "телефон должен содержать 11 цифр и начинаться с +7 или 8")
    return phone_n


def require_text(field: str, value: str, max_len: int = 100) -> str:
    value = (value or "").strip()
    if not value:
        raise ValidationError(field, "поле обязательно для заполнения")
    if len(value) > max_len:
        raise ValidationError(field, f"длина не должна превышать {max_len} символов")
    return value


def check_email(email):
    if email in (None, ""):
        return None
    if not EMAIL_RE.match(email.strip()):
        raise ValidationError("email", "некорректный адрес электронной почты")
    return email.strip()


def check_party_size(n: int) -> int:
    # bool является подклассом int, поэтому True/False отсекаются явно
    if isinstance(n, bool) or not isinstance(n, int) or n <= 0:
        raise ValidationError("party_size", "количество гостей должно быть положительным целым числом")
    return n


def check_slot(start: datetime, duration_min: int, now: datetime) -> None:
    """Проверяет, что бронь лежит в рабочих часах, не в прошлом и не слишком далеко."""
    if isinstance(duration_min, bool) or not isinstance(duration_min, int):
        raise ValidationError("duration", "длительность задаётся целым числом минут")
    if not (config.MIN_DURATION_MIN <= duration_min <= config.MAX_DURATION_MIN):
        raise ValidationError("duration", f"длительность от {config.MIN_DURATION_MIN} до "
                                          f"{config.MAX_DURATION_MIN} минут")
    if start < now:
        raise ValidationError("start_at", "нельзя забронировать стол на прошедшее время")
    if start > now + timedelta(days=config.MAX_DAYS_AHEAD):
        raise ValidationError("start_at", f"бронирование возможно не более чем на "
                                          f"{config.MAX_DAYS_AHEAD} дней вперёд")
    end = start + timedelta(minutes=duration_min)
    open_dt = start.replace(hour=config.OPEN_TIME.hour, minute=config.OPEN_TIME.minute)
    close_dt = start.replace(hour=config.CLOSE_TIME.hour, minute=config.CLOSE_TIME.minute)
    if start < open_dt or end > close_dt:
        raise ValidationError("start_at", f"бронь должна укладываться в часы работы "
                                          f"{config.OPEN_TIME:%H:%M}–{config.CLOSE_TIME:%H:%M}")
