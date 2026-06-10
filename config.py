"""Конфигурация приложения SuperApp."""

from typing import Final, Tuple, List

APP_NAME: Final[str] = "SuperApp"
APP_VERSION: Final[str] = "0.1.0"
WINDOW_SIZE: Final[Tuple[int, int]] = (1100, 700)
SIDEBAR_WIDTH: Final[int] = 220

# API ЦБ РФ (JSON-зеркало)
CBR_API_URL: Final[str] = "https://www.cbr-xml-daily.ru/daily_json.js"
CBR_ARCHIVE_URL: Final[str] = "https://www.cbr-xml-daily.ru/archive/{year}/{month}/{day}/daily_json.js"

# Валюты по умолчанию
DEFAULT_CURRENCIES: Final[List[str]] = ["USD", "EUR", "CNY"]