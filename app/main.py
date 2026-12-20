"""Точка входа: python -m app.main [--db путь] [--demo]."""
import argparse

from . import config
from .db import connect
from .seed import seed


def main() -> None:
    parser = argparse.ArgumentParser(description="Система бронирования столиков ресторана")
    parser.add_argument("--db", default=config.DB_PATH, help="файл базы данных SQLite")
    parser.add_argument("--demo", action="store_true", help="заполнить базу демонстрационными данными")
    args = parser.parse_args()
    conn = connect(args.db)
    if args.demo:
        seed(conn)
    from .ui.gui import BookingApp
    BookingApp(conn).run()


if __name__ == "__main__":
    main()
