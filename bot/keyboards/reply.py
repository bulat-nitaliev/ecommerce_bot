# bot/keyboards/reply.py
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton
from aiogram.utils.keyboard import ReplyKeyboardBuilder

def get_main_menu():
    builder = ReplyKeyboardBuilder()
    builder.button(text="📂 Каталог")
    builder.button(text="🛒 Корзина")
    builder.button(text="🛠 Админка")
    builder.adjust(2, 1)  # 2 в первом ряду, 1 во втором
    return builder.as_markup(resize_keyboard=True)