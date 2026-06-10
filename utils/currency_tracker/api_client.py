import logging
from datetime import date, timedelta
from typing import Any, Dict, Tuple, List

import requests

from config import CBR_API_URL, CBR_ARCHIVE_URL

logger = logging.getLogger(__name__)


class CBRApiError(Exception):
    pass


class CBRApiClient:
    """
    Клиент для получения курсов валют с ЦБ РФ.

    Использует JSON-зеркало https://www.cbr-xml-daily.ru/, которое предоставляет
    удобный формат данных как для текущего курса, так и для исторических архивов.
    """

    TIMEOUT: int = 10

    def get_current_rates(self) -> Dict[str, Any]:
        try:
            response = requests.get(CBR_API_URL, timeout=self.TIMEOUT)
            response.raise_for_status()
            data: Dict[str, Any] = response.json()

            return {
                "date": data.get("Date", "")[:10],
                "rates": self._parse_rates(data.get("Valute", {})),
            }
        except requests.RequestException as e:
            logger.error(f"Сетевая ошибка при запросе курсов: {e}")
            raise CBRApiError(f"Не удалось получить данные от ЦБ РФ: {e}") from e
        except (ValueError, KeyError) as e:
            logger.error(f"Ошибка парсинга ответа ЦБ РФ: {e}")
            raise CBRApiError(f"Невалидный формат данных от ЦБ РФ: {e}") from e

    def get_historical_rates(
            self,
            currency_code: str,
            days: int = 30,
    ) -> Tuple[List[str], List[float]]:
        """
        Получить исторические данные по одной валюте за указанный период.

        :param currency_code: код валюты (например, 'USD')
        :param days: количество дней в ретроспективе
        :return: кортеж (список дат в формате 'YYYY-MM-DD', список курсов)
        :raises CBRApiError: при ошибках запроса
        """
        dates: List[str] = []
        rates: List[float] = []
        today = date.today()

        for i in range(days - 1, -1, -1):
            day = today - timedelta(days=i)
            url = CBR_ARCHIVE_URL.format(
                year=day.year,
                month=f"{day.month:02d}",
                day=f"{day.day:02d}",
            )
            try:
                response = requests.get(url, timeout=self.TIMEOUT)
                if response.status_code == 404:
                    continue
                response.raise_for_status()
                data: Dict[str, Any] = response.json()
                valute = data.get("Valute", {}).get(currency_code)
                if valute:
                    nominal = valute.get("Nominal", 1)
                    value = valute.get("Value", 0)
                    dates.append(day.strftime("%Y-%m-%d"))
                    rates.append(round(value / nominal, 4))
            except requests.RequestException as e:
                logger.warning(f"Пропуск дня {day}: {e}")
                continue

        if not dates:
            raise CBRApiError(f"Не удалось получить исторические данные для {currency_code}")

        return dates, rates

    @staticmethod
    def _parse_rates(valute_dict: Dict[str, Dict[str, Any]]) -> Dict[str, float]:
        """Преобразовать сырой словарь валют в формат {код: курс_за_1_единицу}."""
        rates: Dict[str, float] = {}
        for code, info in valute_dict.items():
            nominal = info.get("Nominal", 1)
            value = info.get("Value", 0)
            rates[code] = round(value / nominal, 4)
        return rates
