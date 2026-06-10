import logging

import customtkinter as ctk
import matplotlib

matplotlib.use("TkAgg")
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

from core.base_utility import BaseUtility
from utils.currency_tracker.api_client import CBRApiClient, CBRApiError
from config import DEFAULT_CURRENCIES

logger = logging.getLogger(__name__)


class CurrencyTrackerUtility(BaseUtility):
    """
    Отслеживание динамики стоимости валют к рублю по данным ЦБ РФ.

    Поддерживает:
    - Просмотр текущего курса выбранных валют
    - Построение графика динамики за выбранный период (7/30/90 дней)
    """

    def __init__(self) -> None:
        self._status_label = None
        self._chart_frame = None
        self._rates_frame = None
        self.api = CBRApiClient()
        self._current_frame: ctk.CTkFrame | None = None

    def get_name(self) -> str:
        return "Трекер валют"

    def get_icon(self) -> str:
        return "💱"

    def get_widget(self, parent: ctk.CTkFrame) -> ctk.CTkFrame:
        """Создаёт и возвращает UI утилиты."""
        self._current_frame = ctk.CTkFrame(parent, fg_color="transparent")
        self._current_frame.pack(fill="both", expand=True, padx=20, pady=20)

        # Заголовок
        title = ctk.CTkLabel(
            self._current_frame,
            text="💱 Трекер валют ЦБ РФ",
            font=ctk.CTkFont(size=24, weight="bold"),
        )
        title.pack(pady=(0, 20), anchor="w")

        # Панель управления
        self._build_controls(self._current_frame)

        # Область текущего курса
        self._rates_frame = ctk.CTkFrame(self._current_frame)
        self._rates_frame.pack(fill="x", pady=(0, 20), padx=5)

        # Область графика
        self._chart_frame = ctk.CTkFrame(self._current_frame)
        self._chart_frame.pack(fill="both", expand=True, padx=5)

        # Статус-бар
        self._status_label = ctk.CTkLabel(
            self._current_frame,
            text="Нажмите 'Загрузить' для получения данных",
            font=ctk.CTkFont(size=12),
            text_color="gray",
        )
        self._status_label.pack(anchor="w", pady=(10, 0))

        return self._current_frame

    def _build_controls(self, parent: ctk.CTkFrame) -> None:
        """Создаёт панель управления: выбор валюты, периода, кнопка загрузки."""
        controls = ctk.CTkFrame(parent, fg_color="transparent")
        controls.pack(fill="x", pady=(0, 15))

        # Выбор валюты
        ctk.CTkLabel(controls, text="Валюта:").pack(side="left", padx=(0, 5))
        self._currency_var = ctk.StringVar(value=DEFAULT_CURRENCIES[0])
        self._currency_menu = ctk.CTkOptionMenu(
            controls,
            values=DEFAULT_CURRENCIES,
            variable=self._currency_var,
            width=120,
        )
        self._currency_menu.pack(side="left", padx=(0, 15))

        # Выбор периода
        ctk.CTkLabel(controls, text="Период:").pack(side="left", padx=(0, 5))
        self._period_var = ctk.StringVar(value="30")
        self._period_menu = ctk.CTkOptionMenu(
            controls,
            values=["7", "30", "90"],
            variable=self._period_var,
            width=120,
        )
        self._period_menu.pack(side="left", padx=(0, 15))

        # Кнопка загрузки
        self._load_btn = ctk.CTkButton(
            controls,
            text="📊 Загрузить",
            command=self._on_load_clicked,
            width=140,
        )
        self._load_btn.pack(side="left")

    def _on_load_clicked(self) -> None:
        """Обработчик кнопки 'Загрузить'."""
        self._load_btn.configure(state="disabled", text="Загрузка...")
        self._status_label.configure(text="Загрузка данных...", text_color="orange")

        # Обновляем UI перед блокирующей операцией
        self._current_frame.update_idletasks()

        try:
            self._load_current_rates()
            self._load_chart()
            self._status_label.configure(
                text="✅ Данные успешно загружены",
                text_color="green",
            )
        except CBRApiError as e:
            self._status_label.configure(
                text=f"❌ Ошибка: {e}",
                text_color="red",
            )
            logger.error(f"Ошибка загрузки: {e}")
        except Exception as e:
            self._status_label.configure(
                text=f"❌ Непредвиденная ошибка: {e}",
                text_color="red",
            )
            logger.exception("Непредвиденная ошибка")
        finally:
            self._load_btn.configure(state="normal", text="📊 Загрузить")

    def _load_current_rates(self) -> None:
        """Загружает и отображает текущие курсы валют."""
        # Очистка
        for widget in self._rates_frame.winfo_children():
            widget.destroy()

        data = self.api.get_current_rates()
        date_str = data["date"]
        rates = data["rates"]

        header = ctk.CTkLabel(
            self._rates_frame,
            text=f"📅 Курсы на {date_str}",
            font=ctk.CTkFont(size=14, weight="bold"),
        )
        header.pack(anchor="w", padx=15, pady=(10, 5))

        # Показываем курсы для выбранных валют
        for code in DEFAULT_CURRENCIES:
            value = rates.get(code)
            if value is None:
                continue
            row = ctk.CTkFrame(self._rates_frame, fg_color="transparent")
            row.pack(fill="x", padx=15, pady=2)
            ctk.CTkLabel(
                row,
                text=f"{code} → RUB",
                font=ctk.CTkFont(size=13, weight="bold"),
                width=100,
            ).pack(side="left")
            ctk.CTkLabel(
                row,
                text=f"{value:.4f} ₽",
                font=ctk.CTkFont(size=13),
            ).pack(side="left")

    def _load_chart(self) -> None:
        """Загружает исторические данные и строит график."""
        # Очистка
        for widget in self._chart_frame.winfo_children():
            widget.destroy()

        currency = self._currency_var.get()
        days = int(self._period_var.get())

        dates, rates = self.api.get_historical_rates(currency, days=days)

        # Построение графика matplotlib
        fig = Figure(figsize=(8, 4), dpi=100)
        ax = fig.add_subplot(111)
        ax.plot(dates, rates, marker="o", linewidth=2, color="#1f77b4", markersize=4)
        ax.set_title(f"Динамика курса {currency}/RUB за {days} дней", fontsize=12)
        ax.set_ylabel("Курс, ₽")
        ax.grid(True, alpha=0.3)
        fig.autofmt_xdate(rotation=45)
        fig.tight_layout()

        # Встраиваем в CTk
        canvas = FigureCanvasTkAgg(fig, master=self._chart_frame)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True)
