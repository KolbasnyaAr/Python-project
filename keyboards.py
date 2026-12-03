from aiogram.types import (
    ReplyKeyboardMarkup,
    KeyboardButton,
    InlineKeyboardMarkup,
    InlineKeyboardButton
)
from aiogram.utils.keyboard import InlineKeyboardBuilder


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


def history_keyboard(workouts: list, page: int, total_pages: int):
    builder = InlineKeyboardBuilder()

    for workout in workouts:
        builder.button(
            text=f"📅 {workout['date']}",
            callback_data=f"workout_{workout['id']}"
        )

    builder.adjust(1)

    navigation = []

    if page > 1:
        navigation.append(
            InlineKeyboardButton(
                text="⬅️ Назад",
                callback_data=f"history_{page - 1}"
            )
        )

    if page < total_pages:
        navigation.append(
            InlineKeyboardButton(
                text="Вперёд ➡️",
                callback_data=f"history_{page + 1}"
            )
        )

    if navigation:
        builder.row(*navigation)

    return builder.as_markup()


back_to_history_keyboard = InlineKeyboardMarkup(
    inline_keyboard=[
        [
            InlineKeyboardButton(
                text="⬅️ К истории тренировок",
                callback_data="history_1"
            )
        ]
    ]
)


def statistics_keyboard(exercises: list):
    builder = InlineKeyboardBuilder()

    builder.button(
        text="📊 Общая статистика",
        callback_data="overall_statistics"
    )

    for number, exercise in enumerate(exercises):
        builder.button(
            text=exercise['exercise_name'],
            callback_data=f"stats_{number}"
        )

    builder.adjust(1)

    return builder.as_markup()


ai_recommendation_keyboard = InlineKeyboardMarkup(
    inline_keyboard=[
        [
            InlineKeyboardButton(
                text="📝 Получить рекомендации от ИИ",
                callback_data="get_ai_recommendations"
            )
        ]
    ]
)


ai_consent_keyboard = InlineKeyboardMarkup(
    inline_keyboard=[
        [
            InlineKeyboardButton(
                text="✅ Согласен, получить рекомендации",
                callback_data="ai_consent_yes"
            )
        ],
        [
            InlineKeyboardButton(
                text="❌ Отмена",
                callback_data="ai_consent_no"
            )
        ]
    ]
)