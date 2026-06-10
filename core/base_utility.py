from abc import ABC, abstractmethod
import customtkinter as ctk


class BaseUtility(ABC):
    """
    Базовый класс-контракт для всех утилит SuperApp.

    Каждая утилита обязана реализовать три метода:
    - get_name(): отображаемое имя в меню
    - get_icon(): иконка/эмодзи для меню
    - get_widget(): возвращает готовый CTk-виджет для встраивания в главное окно
    """

    @abstractmethod
    def get_name(self) -> str:
        ...

    @abstractmethod
    def get_icon(self) -> str:
        ...

    @abstractmethod
    def get_widget(self, parent: ctk.CTkFrame) -> ctk.CTkFrame:
        ...

    def on_activate(self) -> None:
        pass

    def on_deactivate(self) -> None:
        pass