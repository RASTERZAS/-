from dataclasses import dataclass, field, asdict
from datetime import datetime
from enum import Enum
from typing import Optional, List
import uuid


class TransactionType(str, Enum):
    """Тип транзакции."""
    INCOME = "income"
    EXPENSE = "expense"


# Категории расходов по умолчанию
DEFAULT_EXPENSE_CATEGORIES: List[str] = [
    "Еда", "Транспорт", "Жильё", "Развлечения",
    "Здоровье", "Одежда", "Образование", "Накопления", "Прочее",
]

# Категории доходов по умолчанию
DEFAULT_INCOME_CATEGORIES: List[str] = [
    "Стипендия", "Подработка", "Подарок", "Возврат долга", "Прочее",
]


@dataclass
class Transaction:
    """Модель транзакции (доход или расход)."""
    type: str
    amount: float
    category: str
    description: str
    date: str = field(default_factory=lambda: datetime.now().isoformat(timespec="seconds"))
    id: str = field(default_factory=lambda: str(uuid.uuid4()))

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "Transaction":
        return cls(**data)


@dataclass
class Goal:
    """Модель цели накопления."""
    name: str
    target_amount: float
    current_amount: float = 0.0
    deadline: Optional[str] = None
    id: str = field(default_factory=lambda: str(uuid.uuid4()))

    @property
    def progress(self) -> float:
        """Прогресс в процентах (0..100)."""
        if self.target_amount <= 0:
            return 0.0
        return min(100.0, (self.current_amount / self.target_amount) * 100)

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "Goal":
        return cls(**data)