from aiogram.types import ReplyKeyboardMarkup, KeyboardButton

main_menu = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="➕ Записать тренировку")],
        [
            KeyboardButton(text="📋 История тренировок"),
            KeyboardButton(text="📊 Статистика")
        ],
        [KeyboardButton(text="👤 Мой профиль")],
        [
            KeyboardButton(text="🍎 Питание"),
            KeyboardButton(text="🧘 Восстановление")
        ]
    ],
    resize_keyboard=True
)