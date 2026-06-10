from __future__ import annotations

import logging
from datetime import datetime
from pathlib import Path

import customtkinter as ctk
import matplotlib

matplotlib.use("TkAgg")
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
from core.base_utility import BaseUtility
from utils.budget_tracker.models import Transaction, Goal, TransactionType
from utils.budget_tracker.storage import BudgetStorage, StorageError

logger = logging.getLogger(__name__)

# Путь к хранилищу (рядом с main.py)
STORAGE_PATH = Path("user_data") / "budget.json"


class BudgetUtility(BaseUtility):
    """Модуль управления бюджетом и целями накоплений."""

    def __init__(self) -> None:
        self._tabview = None
        self.storage = BudgetStorage(STORAGE_PATH)
        self._current_frame: ctk.CTkFrame | None = None

    def get_name(self) -> str:
        return "Бюджет и цели"

    def get_icon(self) -> str:
        return "💰"

    def get_widget(self, parent: ctk.CTkFrame) -> ctk.CTkFrame:
        """Создаёт главный виджет утилиты с вкладками."""
        self._current_frame = ctk.CTkFrame(parent, fg_color="transparent")
        self._current_frame.pack(fill="both", expand=True, padx=20, pady=20)

        title = ctk.CTkLabel(
            self._current_frame,
            text="💰 Бюджет и цели",
            font=ctk.CTkFont(size=24, weight="bold"),
        )
        title.pack(pady=(0, 15), anchor="w")

        # Вкладки
        self._tabview = ctk.CTkTabview(self._current_frame)
        self._tabview.pack(fill="both", expand=True)

        self._tabview.add("Обзор")
        self._tabview.add("Транзакции")
        self._tabview.add("Цели")
        self._tabview.add("Категории")

        self._build_overview_tab(self._tabview.tab("Обзор"))
        self._build_transactions_tab(self._tabview.tab("Транзакции"))
        self._build_goals_tab(self._tabview.tab("Цели"))
        self._build_categories_tab(self._tabview.tab("Категории"))

        return self._current_frame

    def _build_overview_tab(self, parent: ctk.CTkFrame) -> None:
        parent.grid_columnconfigure(0, weight=1)
        parent.grid_rowconfigure(1, weight=1)

        # Баланс
        balance_frame = ctk.CTkFrame(parent)
        balance_frame.grid(row=0, column=0, sticky="ew", pady=(0, 15), padx=5)
        balance = self.storage.get_balance()
        ctk.CTkLabel(
            balance_frame,
            text="Текущий баланс",
            font=ctk.CTkFont(size=14),
            text_color="gray",
        ).pack(pady=(15, 0))
        ctk.CTkLabel(
            balance_frame,
            text=f"{balance:,.2f} ₽".replace(",", " "),
            font=ctk.CTkFont(size=32, weight="bold"),
            text_color="#4CAF50" if balance >= 0 else "#F44336",
        ).pack(pady=(0, 15))

        # Две колонки: последние транзакции + диаграмма
        content = ctk.CTkFrame(parent, fg_color="transparent")
        content.grid(row=1, column=0, sticky="nsew")
        content.grid_columnconfigure(0, weight=1)
        content.grid_columnconfigure(1, weight=1)
        content.grid_rowconfigure(0, weight=1)

        # Последние транзакции
        last_frame = ctk.CTkFrame(content)
        last_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 5))
        ctk.CTkLabel(
            last_frame,
            text="Последние 10 транзакций",
            font=ctk.CTkFont(size=14, weight="bold"),
        ).pack(anchor="w", padx=15, pady=(10, 5))

        self._last_tx_container = ctk.CTkScrollableFrame(last_frame)
        self._last_tx_container.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        self._refresh_last_transactions()

        # Круговая диаграмма
        chart_frame = ctk.CTkFrame(content)
        chart_frame.grid(row=0, column=1, sticky="nsew", padx=(5, 0))
        ctk.CTkLabel(
            chart_frame,
            text="Расходы за месяц",
            font=ctk.CTkFont(size=14, weight="bold"),
        ).pack(anchor="w", padx=15, pady=(10, 5))
        self._pie_container = ctk.CTkFrame(chart_frame, fg_color="transparent")
        self._pie_container.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        self._refresh_pie_chart()

    def _refresh_last_transactions(self) -> None:
        for w in self._last_tx_container.winfo_children():
            w.destroy()

        transactions = self.storage.get_last_transactions(10)
        if not transactions:
            ctk.CTkLabel(
                self._last_tx_container,
                text="Пока нет транзакций",
                text_color="gray",
            ).pack(pady=20)
            return

        for tx in transactions:
            row = ctk.CTkFrame(self._last_tx_container, fg_color="transparent")
            row.pack(fill="x", pady=2)

            icon = "⬆️" if tx.type == TransactionType.INCOME else "⬇️"
            color = "#4CAF50" if tx.type == TransactionType.INCOME else "#F44336"
            sign = "+" if tx.type == TransactionType.INCOME else "−"

            ctk.CTkLabel(row, text=icon, width=30).pack(side="left")
            ctk.CTkLabel(
                row,
                text=f"{tx.category}",
                font=ctk.CTkFont(weight="bold"),
                width=120, anchor="w",
            ).pack(side="left")
            ctk.CTkLabel(
                row,
                text=tx.description or "—",
                text_color="gray",
                width=140, anchor="w",
            ).pack(side="left")
            ctk.CTkLabel(
                row,
                text=f"{sign}{tx.amount:,.2f} ₽".replace(",", " "),
                text_color=color,
                font=ctk.CTkFont(weight="bold"),
            ).pack(side="right", padx=10)

    def _refresh_pie_chart(self) -> None:
        for w in self._pie_container.winfo_children():
            w.destroy()

        now = datetime.now()
        data = self.storage.get_expenses_by_category_for_month(now.year, now.month)

        fig = Figure(figsize=(4, 3), dpi=80)
        ax = fig.add_subplot(111)

        if not data:
            ax.text(
                0.5, 0.5, "Нет расходов за месяц",
                ha="center", va="center", transform=ax.transAxes,
                color="gray", fontsize=11,
            )
            ax.set_xticks([])
            ax.set_yticks([])
        else:
            labels = list(data.keys())
            values = list(data.values())
            ax.pie(
                values, labels=labels, autopct="%1.1f%%",
                startangle=90, textprops={"fontsize": 8},
            )
            ax.set_title(f"{now.strftime('%B %Y')}", fontsize=10)

        fig.tight_layout()
        canvas = FigureCanvasTkAgg(fig, master=self._pie_container)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True)

    def _build_transactions_tab(self, parent: ctk.CTkFrame) -> None:
        parent.grid_columnconfigure(0, weight=1)
        parent.grid_rowconfigure(1, weight=1)

        # Форма добавления
        form = ctk.CTkFrame(parent)
        form.grid(row=0, column=0, sticky="ew", pady=(0, 10), padx=5)
        ctk.CTkLabel(
            form, text="➕ Новая транзакция",
            font=ctk.CTkFont(size=14, weight="bold"),
        ).grid(row=0, column=0, columnspan=8, sticky="w", padx=15, pady=(10, 5))

        # Тип
        ctk.CTkLabel(form, text="Тип:").grid(row=1, column=0, padx=5, pady=5, sticky="e")
        self._tx_type_var = ctk.StringVar(value=TransactionType.EXPENSE.value)
        self._tx_type_menu = ctk.CTkOptionMenu(
            form, values=[TransactionType.EXPENSE.value, TransactionType.INCOME.value],
            variable=self._tx_type_var, width=120,
            command=lambda _: self._refresh_category_options(),
        )
        self._tx_type_menu.grid(row=1, column=1, padx=5, pady=5)

        # Сумма
        ctk.CTkLabel(form, text="Сумма:").grid(row=1, column=2, padx=5, pady=5, sticky="e")
        self._tx_amount_entry = ctk.CTkEntry(form, width=100, placeholder_text="0.00")
        self._tx_amount_entry.grid(row=1, column=3, padx=5, pady=5)

        # Категория
        ctk.CTkLabel(form, text="Категория:").grid(row=1, column=4, padx=5, pady=5, sticky="e")
        self._tx_category_var = ctk.StringVar()
        self._tx_category_menu = ctk.CTkOptionMenu(form, values=[], variable=self._tx_category_var, width=130)
        self._tx_category_menu.grid(row=1, column=5, padx=5, pady=5)
        self._refresh_category_options()

        # Описание
        ctk.CTkLabel(form, text="Описание:").grid(row=1, column=6, padx=5, pady=5, sticky="e")
        self._tx_desc_entry = ctk.CTkEntry(form, width=150, placeholder_text="необязательно")
        self._tx_desc_entry.grid(row=1, column=7, padx=5, pady=5)

        # Кнопка
        ctk.CTkButton(
            form, text="Добавить", command=self._on_add_transaction, width=120,
        ).grid(row=2, column=0, columnspan=8, pady=(5, 10))

        # Статус
        self._tx_status = ctk.CTkLabel(form, text="", text_color="gray")
        self._tx_status.grid(row=3, column=0, columnspan=8, pady=(0, 10))

        # Список всех транзакций
        list_frame = ctk.CTkFrame(parent)
        list_frame.grid(row=1, column=0, sticky="nsew", padx=5)
        ctk.CTkLabel(
            list_frame, text="Все транзакции",
            font=ctk.CTkFont(size=14, weight="bold"),
        ).pack(anchor="w", padx=15, pady=(10, 5))

        self._all_tx_container = ctk.CTkScrollableFrame(list_frame)
        self._all_tx_container.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        self._refresh_all_transactions()

    def _refresh_category_options(self) -> None:
        tx_type = self._tx_type_var.get()
        if tx_type == TransactionType.INCOME.value:
            categories = self.storage.get_income_categories()
        else:
            categories = self.storage.get_expense_categories()
        self._tx_category_menu.configure(values=categories)
        if categories:
            self._tx_category_var.set(categories[0])

    def _on_add_transaction(self) -> None:
        try:
            amount = float(self._tx_amount_entry.get().replace(",", "."))
            if amount <= 0:
                raise ValueError("Сумма должна быть больше 0")
        except ValueError:
            self._tx_status.configure(text="❌ Некорректная сумма", text_color="red")
            return

        category = self._tx_category_var.get()
        if not category:
            self._tx_status.configure(text="❌ Выберите категорию", text_color="red")
            return

        tx = Transaction(
            type=self._tx_type_var.get(),
            amount=amount,
            category=category,
            description=self._tx_desc_entry.get().strip(),
        )
        try:
            self.storage.add_transaction(tx)
            self._tx_status.configure(text="✅ Транзакция добавлена", text_color="green")
            self._tx_amount_entry.delete(0, "end")
            self._tx_desc_entry.delete(0, "end")
            self._refresh_all_transactions()
            self._refresh_last_transactions()
            self._refresh_pie_chart()
        except StorageError as e:
            self._tx_status.configure(text=f"❌ Ошибка сохранения: {e}", text_color="red")

    def _refresh_all_transactions(self) -> None:
        for w in self._all_tx_container.winfo_children():
            w.destroy()
        transactions = self.storage.get_transactions()
        transactions.sort(key=lambda t: t.date, reverse=True)

        if not transactions:
            ctk.CTkLabel(
                self._all_tx_container, text="Пока нет транзакций", text_color="gray",
            ).pack(pady=20)
            return

        for tx in transactions:
            row = ctk.CTkFrame(self._all_tx_container, fg_color="transparent")
            row.pack(fill="x", pady=2)
            icon = "⬆️" if tx.type == TransactionType.INCOME else "⬇️"
            color = "#4CAF50" if tx.type == TransactionType.INCOME else "#F44336"
            sign = "+" if tx.type == TransactionType.INCOME else "−"

            ctk.CTkLabel(row, text=icon, width=30).pack(side="left")
            ctk.CTkLabel(row, text=tx.date[:10], width=100, anchor="w").pack(side="left")
            ctk.CTkLabel(
                row, text=tx.category, font=ctk.CTkFont(weight="bold"), width=120, anchor="w",
            ).pack(side="left")
            ctk.CTkLabel(row, text=tx.description or "—", text_color="gray").pack(side="left", fill="x", expand=True)
            ctk.CTkLabel(
                row, text=f"{sign}{tx.amount:,.2f} ₽".replace(",", " "),
                text_color=color, font=ctk.CTkFont(weight="bold"),
            ).pack(side="right", padx=10)

    def _build_goals_tab(self, parent: ctk.CTkFrame) -> None:
        parent.grid_columnconfigure(0, weight=1)
        parent.grid_rowconfigure(1, weight=1)

        # Форма добавления цели
        form = ctk.CTkFrame(parent)
        form.grid(row=0, column=0, sticky="ew", pady=(0, 10), padx=5)
        ctk.CTkLabel(
            form, text="🎯 Новая цель накопления",
            font=ctk.CTkFont(size=14, weight="bold"),
        ).grid(row=0, column=0, columnspan=6, sticky="w", padx=15, pady=(10, 5))

        ctk.CTkLabel(form, text="Название:").grid(row=1, column=0, padx=5, pady=5, sticky="e")
        self._goal_name_entry = ctk.CTkEntry(form, width=150, placeholder_text="Например: Ноутбук")
        self._goal_name_entry.grid(row=1, column=1, padx=5, pady=5)

        ctk.CTkLabel(form, text="Цель, ₽:").grid(row=1, column=2, padx=5, pady=5, sticky="e")
        self._goal_target_entry = ctk.CTkEntry(form, width=100, placeholder_text="50000")
        self._goal_target_entry.grid(row=1, column=3, padx=5, pady=5)

        ctk.CTkButton(
            form, text="Добавить цель", command=self._on_add_goal, width=140,
        ).grid(row=1, column=4, padx=10, pady=5)

        self._goal_status = ctk.CTkLabel(form, text="", text_color="gray")
        self._goal_status.grid(row=2, column=0, columnspan=6, pady=(0, 10))

        # Список целей
        list_frame = ctk.CTkFrame(parent)
        list_frame.grid(row=1, column=0, sticky="nsew", padx=5)
        ctk.CTkLabel(
            list_frame, text="Мои цели",
            font=ctk.CTkFont(size=14, weight="bold"),
        ).pack(anchor="w", padx=15, pady=(10, 5))

        self._goals_container = ctk.CTkScrollableFrame(list_frame)
        self._goals_container.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        self._refresh_goals()

    def _on_add_goal(self) -> None:
        name = self._goal_name_entry.get().strip()
        if not name:
            self._goal_status.configure(text="❌ Введите название", text_color="red")
            return
        try:
            target = float(self._goal_target_entry.get().replace(",", "."))
            if target <= 0:
                raise ValueError()
        except ValueError:
            self._goal_status.configure(text="❌ Некорректная сумма цели", text_color="red")
            return

        goal = Goal(name=name, target_amount=target)
        try:
            self.storage.add_goal(goal)
            self._goal_status.configure(text="✅ Цель добавлена", text_color="green")
            self._goal_name_entry.delete(0, "end")
            self._goal_target_entry.delete(0, "end")
            self._refresh_goals()
        except StorageError as e:
            self._goal_status.configure(text=f"❌ {e}", text_color="red")

    def _refresh_goals(self) -> None:
        for w in self._goals_container.winfo_children():
            w.destroy()

        goals = self.storage.get_goals()
        if not goals:
            ctk.CTkLabel(
                self._goals_container, text="Пока нет целей. Добавьте первую!",
                text_color="gray",
            ).pack(pady=20)
            return

        for goal in goals:
            card = ctk.CTkFrame(self._goals_container)
            card.pack(fill="x", pady=5, padx=5)

            header = ctk.CTkFrame(card, fg_color="transparent")
            header.pack(fill="x", padx=15, pady=(10, 5))
            ctk.CTkLabel(
                header, text=f"🎯 {goal.name}",
                font=ctk.CTkFont(size=14, weight="bold"),
            ).pack(side="left")
            ctk.CTkLabel(
                header,
                text=f"{goal.current_amount:,.2f} / {goal.target_amount:,.2f} ₽".replace(",", " "),
                font=ctk.CTkFont(size=12),
            ).pack(side="right")

            progress_bar = ctk.CTkProgressBar(card, orientation="horizontal")
            progress_bar.pack(fill="x", padx=15, pady=5)
            progress_bar.set(goal.progress / 100)

            footer = ctk.CTkFrame(card, fg_color="transparent")
            footer.pack(fill="x", padx=15, pady=(0, 10))
            ctk.CTkLabel(
                footer, text=f"{goal.progress:.1f}% достигнуто",
                font=ctk.CTkFont(size=11), text_color="gray",
            ).pack(side="left")

            # Кнопка "Отложить"
            deposit_entry = ctk.CTkEntry(footer, width=80, placeholder_text="Сумма")
            deposit_entry.pack(side="right", padx=5)
            ctk.CTkButton(
                footer, text="💵 Отложить", width=100,
                command=lambda g=goal, e=deposit_entry: self._deposit_to_goal(g, e),
            ).pack(side="right", padx=5)

    def _deposit_to_goal(self, goal: Goal, entry: ctk.CTkEntry) -> None:
        """Откладывает сумму на цель: создаёт расход + увеличивает current_amount."""
        try:
            amount = float(entry.get().replace(",", "."))
            if amount <= 0:
                raise ValueError()
        except ValueError:
            return

        # Создаём транзакцию расхода с категорией "Накопления"
        tx = Transaction(
            type=TransactionType.EXPENSE.value,
            amount=amount,
            category="Накопления",
            description=f"На цель: {goal.name}",
        )
        try:
            self.storage.add_transaction(tx)
            goal.current_amount += amount
            self.storage.update_goal(goal)
            self._refresh_goals()
            self._refresh_last_transactions()
            self._refresh_pie_chart()
        except StorageError as e:
            logger.error(f"Ошибка отложения на цель: {e}")

    def _build_categories_tab(self, parent: ctk.CTkFrame) -> None:
        parent.grid_columnconfigure(0, weight=1)
        parent.grid_columnconfigure(1, weight=1)
        parent.grid_rowconfigure(1, weight=1)

        ctk.CTkLabel(
            parent, text="Управление категориями",
            font=ctk.CTkFont(size=14, weight="bold"),
        ).grid(row=0, column=0, columnspan=2, sticky="w", padx=15, pady=(0, 10))

        # Расходы
        exp_frame = ctk.CTkFrame(parent)
        exp_frame.grid(row=1, column=0, sticky="nsew", padx=(0, 5))
        ctk.CTkLabel(
            exp_frame, text="Категории расходов",
            font=ctk.CTkFont(size=13, weight="bold"),
        ).pack(anchor="w", padx=15, pady=(10, 5))

        self._exp_cat_container = ctk.CTkScrollableFrame(exp_frame)
        self._exp_cat_container.pack(fill="both", expand=True, padx=10, pady=(0, 5))

        add_exp = ctk.CTkFrame(exp_frame, fg_color="transparent")
        add_exp.pack(fill="x", padx=10, pady=(0, 10))
        self._new_exp_cat_entry = ctk.CTkEntry(add_exp, placeholder_text="Новая категория")
        self._new_exp_cat_entry.pack(side="left", fill="x", expand=True, padx=(0, 5))
        ctk.CTkButton(
            add_exp, text="+", width=40,
            command=lambda: self._add_category("expense"),
        ).pack(side="right")
        self._refresh_categories_list()

        # Доходы
        inc_frame = ctk.CTkFrame(parent)
        inc_frame.grid(row=1, column=1, sticky="nsew", padx=(5, 0))
        ctk.CTkLabel(
            inc_frame, text="Категории доходов",
            font=ctk.CTkFont(size=13, weight="bold"),
        ).pack(anchor="w", padx=15, pady=(10, 5))

        self._inc_cat_container = ctk.CTkScrollableFrame(inc_frame)
        self._inc_cat_container.pack(fill="both", expand=True, padx=10, pady=(0, 5))

        add_inc = ctk.CTkFrame(inc_frame, fg_color="transparent")
        add_inc.pack(fill="x", padx=10, pady=(0, 10))
        self._new_inc_cat_entry = ctk.CTkEntry(add_inc, placeholder_text="Новая категория")
        self._new_inc_cat_entry.pack(side="left", fill="x", expand=True, padx=(0, 5))
        ctk.CTkButton(
            add_inc, text="+", width=40,
            command=lambda: self._add_category("income"),
        ).pack(side="right")

    def _refresh_categories_list(self) -> None:
        for w in self._exp_cat_container.winfo_children():
            w.destroy()
        for w in self._inc_cat_container.winfo_children():
            w.destroy()

        for cat in self.storage.get_expense_categories():
            ctk.CTkLabel(
                self._exp_cat_container, text=f"• {cat}", anchor="w",
            ).pack(fill="x", padx=10, pady=2)

        for cat in self.storage.get_income_categories():
            ctk.CTkLabel(
                self._inc_cat_container, text=f"• {cat}", anchor="w",
            ).pack(fill="x", padx=10, pady=2)

    def _add_category(self, kind: str) -> None:
        if kind == "expense":
            name = self._new_exp_cat_entry.get().strip()
            if not name:
                return
            if self.storage.add_expense_category(name):
                self._new_exp_cat_entry.delete(0, "end")
                self._refresh_categories_list()
                self._refresh_category_options()
        else:
            name = self._new_inc_cat_entry.get().strip()
            if not name:
                return
            if self.storage.add_income_category(name):
                self._new_inc_cat_entry.delete(0, "end")
                self._refresh_categories_list()
                self._refresh_category_options()

    def on_activate(self) -> None:
        """При активации перечитываем данные (могли измениться)."""
        # Перезагружаем хранилище на случай внешних изменений
        self.storage._load()
