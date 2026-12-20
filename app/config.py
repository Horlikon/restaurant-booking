"""Параметры работы ресторана и приложения."""
from datetime import time

DB_PATH = "restaurant.db"
OPEN_TIME = time(12, 0)          # начало приёма гостей
CLOSE_TIME = time(23, 0)         # окончание работы зала
MIN_DURATION_MIN = 30            # минимальная длительность брони, мин
MAX_DURATION_MIN = 240           # максимальная длительность брони, мин
DEFAULT_DURATION_MIN = 120
CLEANUP_GAP_MIN = 15             # технический интервал между бронями одного стола
MAX_DAYS_AHEAD = 60              # бронирование не далее чем на 60 дней вперёд
