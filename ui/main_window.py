from __future__ import annotations

from typing import Sequence

import customtkinter as ctk

from core.base_utility import BaseUtility
from config import APP_NAME, WINDOW_SIZE, SIDEBAR_WIDTH


class MainWindow:
    """
    Главное окно приложения.

    Реализует паттерн "Master-Detail":
    - Слева: sidebar со списком утилит
    - Справа: рабочая область, в которую динамически подгружается виджет активной утилиты

    Окно не знает о конкретных реализациях утилит – оно работает только
    с интерфейсом BaseUtility.
    """

    def __init__(self, utilities: Sequence[BaseUtility]) -> None:
        self.utilities = utilities
        self._active_utility: BaseUtility | None = None
        self._content_frame: ctk.CTkFrame | None = None
        self._sidebar_buttons: list[ctk.CTkButton] = []

        self._setup_window()
        self._build_layout()
        self._select_utility(0)  # По умолчанию выбираем первую утилиту

    def _setup_window(self) -> None:
        """Настройка параметров главного окна."""
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        self.root = ctk.CTk()
        self.root.title(APP_NAME)
        self.root.geometry(f"{WINDOW_SIZE[0]}x{WINDOW_SIZE[1]}")
        self.root.minsize(800, 500)

    def _build_layout(self) -> None:
        """Строит основной layout: sidebar + content area."""
        # Контейнер-сетка
        self.root.grid_columnconfigure(1, weight=1)
        self.root.grid_rowconfigure(0, weight=1)

        # Sidebar
        self._sidebar = ctk.CTkFrame(self.root, width=SIDEBAR_WIDTH, corner_radius=0)
        self._sidebar.grid(row=0, column=0, sticky="nsew")
        self._sidebar.grid_propagate(False)

        # Заголовок sidebar
        header = ctk.CTkLabel(
            self._sidebar,
            text=f"🚀 {APP_NAME}",
            font=ctk.CTkFont(size=20, weight="bold"),
        )
        header.pack(pady=(20, 30))

        # Кнопки утилит
        for idx, utility in enumerate(self.utilities):
            btn = ctk.CTkButton(
                self._sidebar,
                text=f"{utility.get_icon()}  {utility.get_name()}",
                anchor="w",
                height=45,
                corner_radius=8,
                fg_color="transparent",
                text_color=("gray10", "gray90"),
                hover_color=("gray70", "gray30"),
                command=lambda i=idx: self._select_utility(i),
            )
            btn.pack(fill="x", padx=10, pady=4)
            self._sidebar_buttons.append(btn)

        # Область контента
        self._content_frame = ctk.CTkFrame(self.root, corner_radius=0)
        self._content_frame.grid(row=0, column=1, sticky="nsew")
        self._content_frame.grid_columnconfigure(0, weight=1)
        self._content_frame.grid_rowconfigure(0, weight=1)

    def _select_utility(self, index: int) -> None:
        """Активирует утилиту по индексу и загружает её виджет в контент."""
        if not (0 <= index < len(self.utilities)):
            return

        # Деактивируем предыдущую
        if self._active_utility is not None:
            self._active_utility.on_deactivate()

        # Подсвечиваем активную кнопку
        for i, btn in enumerate(self._sidebar_buttons):
            if i == index:
                btn.configure(fg_color=("gray75", "gray25"))
            else:
                btn.configure(fg_color="transparent")

        # Очищаем контент
        for widget in self._content_frame.winfo_children():
            widget.destroy()

        # Загружаем новую утилиту
        utility = self.utilities[index]
        self._active_utility = utility
        utility.on_activate()
        widget = utility.get_widget(self._content_frame)
        widget.grid(row=0, column=0, sticky="nsew", padx=0, pady=0)

    def run(self) -> None:
        """Запускает главный цикл приложения."""
        self.root.mainloop()