import logging

from typing import List

from ui.main_window import MainWindow
from utils.budget_tracker.utility import BudgetUtility
from utils.currency_tracker.utility import CurrencyTrackerUtility
from core.base_utility import BaseUtility


class PlaceholderUtility(BaseUtility):
    """Заглушка для ещё не реализованных утилит."""

    def __init__(self, name: str, icon: str) -> None:
        self._name = name
        self._icon = icon

    def get_name(self) -> str:
        return self._name

    def get_icon(self) -> str:
        return self._icon

    def get_widget(self, parent) -> "ctk.CTkFrame":  # type: ignore[name-defined]
        import customtkinter as ctk
        frame = ctk.CTkFrame(parent, fg_color="transparent")
        frame.pack(fill="both", expand=True)
        ctk.CTkLabel(
            frame,
            text=f"{self._icon}\n\n{self._name}\n\n🚧 В разработке",
            font=ctk.CTkFont(size=28, weight="bold"),
            text_color="gray",
            justify="center",
        ).pack(expand=True)
        return frame


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    # Реестр утилит – именно здесь регистрируются все модули SuperApp.
    # Чтобы добавить новую утилиту, достаточно:
    # 1. Создать класс-наследник BaseUtility
    # 2. Добавить его в этот список
    utilities: List[BaseUtility] = [
        CurrencyTrackerUtility(),
        BudgetUtility(),
        PlaceholderUtility("Утилита 3", "📝"),
        PlaceholderUtility("Утилита 4", "🔧"),
        PlaceholderUtility("Утилита 5", "⚙️"),
    ]

    app = MainWindow(utilities)
    app.run()


if __name__ == "__main__":
    main()
