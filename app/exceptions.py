"""Прикладные исключения системы бронирования."""


class BookingError(Exception):
    """Базовое исключение предметной области."""


class ValidationError(BookingError, ValueError):
    """Некорректные входные данные."""

    def __init__(self, field: str, message: str):
        super().__init__(f"{field}: {message}")
        self.field = field
        self.message = message


class NotFoundError(BookingError, LookupError):
    """Запрошенная запись не найдена."""


class TableCapacityError(BookingError):
    """Количество гостей превышает вместимость стола."""


class TableUnavailableError(BookingError):
    """Стол занят на выбранное время."""


class InvalidStatusTransitionError(BookingError):
    """Недопустимый переход статуса бронирования."""


class PermissionDeniedError(BookingError):
    """Операция запрещена для роли пользователя."""
