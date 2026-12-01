from aiogram.types import (
    ReplyKeyboardMarkup,
    KeyboardButton,
    InlineKeyboardMarkup,
    InlineKeyboardButton
)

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


profile_keyboard = InlineKeyboardMarkup(
    inline_keyboard=[
        [
            InlineKeyboardButton(
                text="✏️ Редактировать профиль",
                callback_data="edit_profile"
            )
        ]
    ]
)


exercise_type_keyboard = InlineKeyboardMarkup(
    inline_keyboard=[
        [
            InlineKeyboardButton(
                text="Базовое",
                callback_data="exercise_basic"
            ),
            InlineKeyboardButton(
                text="Изолирующее",
                callback_data="exercise_isolation"
            )
        ]
    ]
)

workout_action_keyboard = InlineKeyboardMarkup(
    inline_keyboard=[
        [
            InlineKeyboardButton(
                text="➕ Добавить подход",
                callback_data="add_set"
            )],
        [   
            InlineKeyboardButton(
                text="🏋️ Добавить другое упражнение",
                callback_data="add_exercise"
            )],
        [
            InlineKeyboardButton(
                text="✅ Завершить тренировку",
                callback_data="finish_workout"
            )
        ]
    ]
)