import json
import logging
from pathlib import Path
from typing import Any, Dict, List

from utils.budget_tracker.models import (
    Transaction, Goal, TransactionType,
    DEFAULT_EXPENSE_CATEGORIES, DEFAULT_INCOME_CATEGORIES,
)

logger = logging.getLogger(__name__)


class StorageError(Exception):
    """Ошибка работы с хранилищем."""
    pass


class BudgetStorage:
    """
    JSON-хранилище данных бюджета.

    Структура файла:
    {
        "transactions": [...],
        "goals": [...],
        "expense_categories": [...],
        "income_categories": [...]
    }
    """

    def __init__(self, filepath: Path) -> None:
        self.filepath = filepath
        self._data: Dict[str, Any] = self._default_data()
        self._load()

    @staticmethod
    def _default_data() -> Dict[str, Any]:
        return {
            "transactions": [],
            "goals": [],
            "expense_categories": list(DEFAULT_EXPENSE_CATEGORIES),
            "income_categories": list(DEFAULT_INCOME_CATEGORIES),
        }

    def _load(self) -> None:
        """Загружает данные из файла или создаёт файл с дефолтными данными."""
        if not self.filepath.exists():
            logger.info(f"Файл хранилища не найден, создаю новый: {self.filepath}")
            self._save()
            return

        try:
            with self.filepath.open("r", encoding="utf-8") as f:
                raw = json.load(f)
            # Сливаем с дефолтами, чтобы новые версии добавляли недостающие ключи
            for key, default_value in self._default_data().items():
                if key not in raw:
                    raw[key] = default_value
            self._data = raw
        except (json.JSONDecodeError, OSError) as e:
            logger.error(f"Ошибка чтения хранилища: {e}")
            raise StorageError(f"Не удалось загрузить данные: {e}") from e

    def _save(self) -> None:
        """Сохраняет данные в файл."""
        try:
            self.filepath.parent.mkdir(parents=True, exist_ok=True)
            with self.filepath.open("w", encoding="utf-8") as f:
                json.dump(self._data, f, ensure_ascii=False, indent=2)
        except OSError as e:
            logger.error(f"Ошибка сохранения хранилища: {e}")
            raise StorageError(f"Не удалось сохранить данные: {e}") from e

    # ---------- Транзакции ----------
    def get_transactions(self) -> List[Transaction]:
        return [Transaction.from_dict(t) for t in self._data["transactions"]]

    def add_transaction(self, transaction: Transaction) -> None:
        self._data["transactions"].append(transaction.to_dict())
        self._save()

    def get_last_transactions(self, limit: int = 10) -> List[Transaction]:
        """Последние N транзакций (от новых к старым)."""
        all_tx = self.get_transactions()
        # Сортируем по дате (ISO-формат позволяет лексикографическую сортировку)
        all_tx.sort(key=lambda t: t.date, reverse=True)
        return all_tx[:limit]

    # ---------- Цели ----------
    def get_goals(self) -> List[Goal]:
        return [Goal.from_dict(g) for g in self._data["goals"]]

    def add_goal(self, goal: Goal) -> None:
        self._data["goals"].append(goal.to_dict())
        self._save()

    def update_goal(self, goal: Goal) -> None:
        for i, g in enumerate(self._data["goals"]):
            if g["id"] == goal.id:
                self._data["goals"][i] = goal.to_dict()
                self._save()
                return
        raise StorageError(f"Цель {goal.id} не найдена")

    # ---------- Категории ----------
    def get_expense_categories(self) -> List[str]:
        return list(self._data["expense_categories"])

    def get_income_categories(self) -> List[str]:
        return list(self._data["income_categories"])

    def add_expense_category(self, name: str) -> bool:
        if name in self._data["expense_categories"]:
            return False
        self._data["expense_categories"].append(name)
        self._save()
        return True

    def add_income_category(self, name: str) -> bool:
        if name in self._data["income_categories"]:
            return False
        self._data["income_categories"].append(name)
        self._save()
        return True

    # ---------- Статистика ----------
    def get_balance(self) -> float:
        """Текущий баланс = сумма доходов − сумма расходов."""
        balance = 0.0
        for t in self.get_transactions():
            if t.type == TransactionType.INCOME:
                balance += t.amount
            else:
                balance -= t.amount
        return round(balance, 2)

    def get_expenses_by_category_for_month(self, year: int, month: int) -> Dict[str, float]:
        """Агрегирует расходы по категориям за указанный месяц."""
        result: Dict[str, float] = {}
        for t in self.get_transactions():
            if t.type != TransactionType.EXPENSE:
                continue
            try:
                tx_date = t.date[:7]  # 'YYYY-MM'
                target = f"{year:04d}-{month:02d}"
                if tx_date == target:
                    result[t.category] = result.get(t.category, 0.0) + t.amount
            except (ValueError, AttributeError):
                continue
        # Округляем
        return {k: round(v, 2) for k, v in result.items()}