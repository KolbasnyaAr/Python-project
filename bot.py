import asyncio
import math
from asyncpg import Record
from typing import TypedDict
from pathlib import Path
from aiogram import Bot, Dispatcher, F
from aiogram.types import Message, CallbackQuery, ReplyKeyboardRemove, BufferedInputFile, FSInputFile, InlineKeyboardMarkup
from aiogram.fsm.context import FSMContext
from aiogram.filters import CommandStart, Command, StateFilter
from aiogram.fsm.storage.memory import SimpleEventIsolation
from ai_service import (
    prepare_training_statistics,
    build_training_prompt,
    ask_ai
)
from config import BOT_TOKEN
from database import add_user, get_user, update_user, save_workout, get_workout_history, get_workouts_page, count_workouts, get_workout_details, get_user_exercises, get_exercise_statistics, get_exercise_progress
from states import ProfileStates, WorkoutStates
from keyboards import main_menu, profile_keyboard, exercise_type_keyboard, workout_action_keyboard, history_keyboard, back_to_history_keyboard, statistics_keyboard, ai_recommendation_keyboard, ai_consent_keyboard
from metrics import calculate_volume, calculate_1rm, calculate_progress
from charts import create_weight_chart, create_volume_chart
from exceptions import InsufficientTrainingDataError
from analytics import calculate_overall_statistics

class WorkoutSet(TypedDict):
    exercise_name: str
    exercise_type: str
    weight: float
    reps: int

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher(
    events_isolation=SimpleEventIsolation()
)


# Старт
@dp.message(CommandStart())
async def start_handler(message: Message):
    user = message.from_user
    if user is None:
        return

    await add_user(user.id, user.first_name)

    await message.answer(
        "Привет! Здесь ты можешь записать свои тренировки, узнать свой рекорд и получить рекомендации по восстановлению.",
        reply_markup=main_menu
    )


@dp.message(Command("cancel"))
async def cancel_handler(message: Message, state: FSMContext):
    await state.clear()

    await message.answer(
        "❌ Действие отменено",
        reply_markup=main_menu
    )


#Просмотр профиля
@dp.message(StateFilter(None), F.text == "👤 Мой профиль")
async def profile_handler(message: Message) -> None:
    sender = message.from_user
    if sender is None:
        return

    user = await get_user(sender.id)

    if user is None:
        await message.answer("Для регистрации отправь /start")
        return

    await message.answer(
        f"👤 Твой профиль\n\n"
        f"Имя: {user['name']}\n"
        f"Telegram ID: {user['telegram_id']}\n"
        f"Возраст: {user['age'] or 'Не указан'}\n"
        f"Рост: {user['height_cm'] or 'Не указан'}\n"
        f"Вес: {user['body_weight_kg'] or 'Не указан'}\n"
        f"Цель: {user['goal'] or 'Не указана'}",
        reply_markup=profile_keyboard
    )

#Ввести возраст, редактирование профиля
@dp.callback_query(StateFilter(None), F.data == "edit_profile")
async def edit_profile_handler(callback: CallbackQuery, state: FSMContext):
    message = callback.message
    if not isinstance(message, Message):
        await callback.answer("Открой профиль заново.")
        return

    await state.set_state(ProfileStates.age)
    await message.answer(
        "Введите ваш возраст:\n"
        "Для отмены отправьте /cancel",
        reply_markup=ReplyKeyboardRemove()
    )
    await callback.answer()


@dp.message(ProfileStates.age)
async def process_age(message: Message, state: FSMContext):
    try:
        age = int(message.text or "")

        if not 1 <= age <= 120:
            raise ValueError

    except ValueError:
        await message.answer("Введите целое число от 1 до 120:")
        return

    await state.update_data(age=age)
    await state.set_state(ProfileStates.height)
    await message.answer("Введите ваш рост в сантиметрах:")


@dp.message(ProfileStates.height)
async def process_height(message: Message, state: FSMContext):
    try:
        height = int(message.text or "")

        if not 100 <= height <= 300:
            raise ValueError

    except ValueError:
        await message.answer("Введите целое число от 100 до 300:")
        return

    await state.update_data(height_cm=height)
    await state.set_state(ProfileStates.weight)
    await message.answer("Введите ваш вес в килограммах:")

#Ввести вес
@dp.message(ProfileStates.weight)
async def process_weight(message: Message, state: FSMContext):
    try:
        weight = float(message.text or "")

        if not 30 <= weight <= 300:
            raise ValueError

    except ValueError:
        await message.answer("Введите целое число от 30 до 300:")
        return

    await state.update_data(weight=weight)
    await state.set_state(ProfileStates.goal)
    await message.answer("Введите вашу цель:")


#Ввести цель
@dp.message(ProfileStates.goal)
async def process_goal(message: Message, state: FSMContext) -> None:
    sender = message.from_user
    if sender is None:
        return

    goal = (message.text or "").strip()

    if not goal:
        await message.answer("Напишите вашу цель:")
        return

    data = await state.get_data()

    await update_user(
        telegram_id=sender.id,
        age=data["age"],
        height_cm=data["height_cm"],
        weight=data["weight"],
        goal=goal
    )

    await state.clear()

    await message.answer(
        f"Ваши данные:\n\n"
        f"Возраст: {data['age']}\n"
        f"Рост: {data['height_cm']} см\n"
        f"Вес: {data['weight']} кг\n"
        f"Цель: {goal}",
        reply_markup=main_menu
    )


#Записать тренировку
@dp.message(StateFilter(None), F.text == "➕ Записать тренировку")
async def start_workout(message: Message, state: FSMContext):
    await state.clear()
    await state.update_data(sets=[])
    await state.set_state(WorkoutStates.exercise_name)
    await message.answer(
    "Введите название упражнения:\n"
    "Для отмены отправьте /cancel",
    reply_markup=ReplyKeyboardRemove()
)

@dp.message(WorkoutStates.exercise_name)
async def process_exercise_name(message: Message, state: FSMContext):
    exercise_name = (message.text or "").strip()

    if not exercise_name or len(exercise_name) > 150:
        await message.answer("Напишите название упражнения:")
        return

    await state.update_data(exercise_name=exercise_name)
    await state.set_state(WorkoutStates.exercise_type)

    await message.answer(
        "Выберите тип упражнения:",
        reply_markup=exercise_type_keyboard
    )


@dp.callback_query(
    WorkoutStates.exercise_type,
    F.data.in_(["exercise_basic", "exercise_isolation"])
)
async def process_exercise_type(
    callback: CallbackQuery, state: FSMContext
) -> None:
    message = callback.message
    if not isinstance(message, Message):
        await callback.answer("Сообщение недоступно. Используй /cancel.")
        return

    if callback.data == "exercise_basic":
        exercise_type = "Базовое"
    elif callback.data == "exercise_isolation":
        exercise_type = "Изолирующее"
    else:
        await callback.answer("Не удалось определить тип упражнения.")
        return

    await state.update_data(exercise_type=exercise_type)
    await state.set_state(WorkoutStates.weight)

    await message.answer(
        "Введите вес снаряда в килограммах.\n"
        "Для упражнений без дополнительного веса введите 0:"
    )
    await callback.answer()


@dp.message(WorkoutStates.weight)
async def process_exercise_weight(message: Message, state: FSMContext):
    try:
        weight_input = (message.text or "").replace(",", ".")
        weight = float(weight_input)

        if not 0 <= weight <= 1000:
            raise ValueError

    except ValueError:
        await message.answer("Введите вес, с которым работали:")
        return

    await state.update_data(weight=weight)
    await state.set_state(WorkoutStates.reps)
    await message.answer("Введите количество повторений:")

@dp.message(WorkoutStates.reps)
async def process_exercise_reps(message: Message, state: FSMContext) -> None:
    try:
        reps = int(message.text or "")

        if not 1 <= reps <= 1000:
            raise ValueError
    except ValueError:
        await message.answer("Введите целое число от 1 до 1000:")
        return

    data = await state.get_data()

    workout_set: WorkoutSet = {
        "exercise_name": data["exercise_name"],
        "exercise_type": data["exercise_type"],
        "weight": data["weight"],
        "reps": reps
    }

    sets: list[WorkoutSet] = data["sets"]
    sets.append(workout_set)
    await state.update_data(sets=sets)

    volume = calculate_volume(workout_set["weight"], reps)
    one_rm = calculate_1rm(workout_set["weight"], reps)

    await state.set_state(WorkoutStates.next_action)
    await message.answer(
        f"✅ Подход записан!\n"
        f"Упражнение: {workout_set['exercise_name']}\n"
        f"Тип: {workout_set['exercise_type']}\n"
        f"Вес: {workout_set['weight']} кг\n"
        f"Повторения: {reps}\n"
        f"📊 Объем: {volume} кг\n"
        f"🏆 1RM: {one_rm} кг",
        reply_markup=workout_action_keyboard
    )


@dp.callback_query(WorkoutStates.next_action, F.data == "add_set")
async def add_set_handler(callback: CallbackQuery, state: FSMContext) -> None:
    message = callback.message
    if not isinstance(message, Message):
        await callback.answer("Сообщение недоступно. Используй /cancel.")
        return

    await state.set_state(WorkoutStates.weight)
    await message.answer("Введите вес снаряда:")
    await callback.answer()


@dp.callback_query(WorkoutStates.next_action, F.data == "add_exercise")
async def add_exercise_handler(
    callback: CallbackQuery, state: FSMContext
) -> None:
    message = callback.message
    if not isinstance(message, Message):
        await callback.answer("Сообщение недоступно. Используй /cancel.")
        return

    await state.set_state(WorkoutStates.exercise_name)
    await message.answer("Введите название упражнения:")
    await callback.answer()


@dp.callback_query(WorkoutStates.next_action, F.data == "finish_workout")
async def finish_workout_handler(
    callback: CallbackQuery, state: FSMContext
) -> None:
    message = callback.message
    if not isinstance(message, Message):
        await callback.answer("Сообщение недоступно. Используй /cancel.")
        return

    await state.set_state(WorkoutStates.rpe)

    await message.answer(
        "Оцените тяжесть тренировки по шкале от 1 до 10:\n\n"
        "1–3 — лёгкая\n"
        "4–6 — умеренная\n"
        "7–8 — тяжёлая\n"
        "9–10 — близкая к максимальной\n\n"
        "Введите целое число от 1 до 10."
    )
    await callback.answer()


@dp.message(WorkoutStates.rpe)
async def process_rpe(message: Message, state: FSMContext) -> None:
    sender = message.from_user
    if sender is None:
        return

    try:
        rpe = int(message.text or "")

        if not 1 <= rpe <= 10:
            raise ValueError
    except ValueError:
        await message.answer("Введите целое число от 1 до 10.")
        return

    data = await state.get_data()

    await save_workout(
        telegram_id=sender.id,
        sets=data["sets"],
        rpe=rpe
    )

    await state.clear()

    await message.answer(
        "✅ Тренировка успешно сохранена!\n\n"
        f"Субъективная оценка тяжести: {rpe}/10",
        reply_markup=main_menu
    )


async def prepare_history_page(
    telegram_id: int,
    page: int = 1
) -> tuple[str, InlineKeyboardMarkup | None]:
    limit = 5
    total = await count_workouts(telegram_id)

    if total == 0:
        return "У вас пока нет тренировок.", None

    total_pages = math.ceil(total / limit)
    page = max(1, min(page, total_pages))

    workouts = await get_workouts_page(telegram_id, page, limit)

    text = (
        f"📋 История тренировок\n\n"
        f"Всего тренировок: {total}\n"
        f"Страница {page} из {total_pages}\n\n"
        "Выберите тренировку для просмотра:"
    )

    return text, history_keyboard(workouts, page, total_pages)


@dp.message(StateFilter(None), F.text == "📋 История тренировок")
async def history_handler(message: Message) -> None:
    sender = message.from_user
    if sender is None:
        return

    text, keyboard = await prepare_history_page(
        telegram_id=sender.id,
        page=1
    )

    await message.answer(text, reply_markup=keyboard)


@dp.callback_query(StateFilter(None), F.data.startswith("history_"))
async def history_page_handler(callback: CallbackQuery):
    message = callback.message
    if not isinstance(message, Message):
        await callback.answer("Открой историю заново.")
        return

    _, _, page_text = (callback.data or "").partition("_")
    if not page_text.isdecimal():
        await callback.answer("Не удалось открыть страницу.")
        return

    text, keyboard = await prepare_history_page(
        telegram_id=callback.from_user.id,
        page=int(page_text)
    )

    await message.edit_text(text, reply_markup=keyboard)
    await callback.answer()


@dp.callback_query(StateFilter(None), F.data.startswith("workout_"))
async def workout_details_handler(callback: CallbackQuery):
    message = callback.message
    if not isinstance(message, Message):
        await callback.answer("Открой историю заново.")
        return

    _, _, workout_id_text = (callback.data or "").partition("_")
    if not workout_id_text.isdecimal():
        await callback.answer("Не удалось открыть тренировку.")
        return

    workout_id = int(workout_id_text)

    details = await get_workout_details(
        telegram_id=callback.from_user.id,
        workout_id=workout_id
    )

    if not details:
        await callback.answer("Тренировка не найдена")
        return

    exercises: dict[str, list[Record]] = {}

    for row in details:
        name = row["exercise_name"]

        if name not in exercises:
            exercises[name] = []

        exercises[name].append(row)

    date = details[0]["date"].strftime("%d.%m.%Y")
    rpe = details[0]["rpe"]
    rpe_text = f"{rpe}/10" if rpe is not None else "Не указана"

    text = f"📋 Тренировка от {date}\n\n"
    total_volume = 0
    total_reps = 0

    for name, sets in exercises.items():
        text += f"🏋️ {name}\n"

        for number, workout_set in enumerate(sets, start=1):
            weight = workout_set["weight_kg"]
            reps = workout_set["reps"]

            total_volume += weight * reps
            total_reps += reps

            text += f"Подход {number}: {weight} кг × {reps}\n"

        text += "\n"

    text += (
        f"📊 Общий объём: {total_volume} кг\n"
        f"Количество упражнений: {len(exercises)}\n"
        f"Количество подходов: {len(details)}\n"
        f"Количество повторений: {total_reps}\n"
        f"Субъективная тяжесть: {rpe_text}"
    )

    await message.edit_text(
        text,
        reply_markup=back_to_history_keyboard
    )
    await callback.answer()


@dp.message(StateFilter(None), F.text == "📊 Статистика")
async def statistics_handler(message: Message, state: FSMContext) -> None:
    user = message.from_user
    if user is None:
        return

    exercises = await get_user_exercises(telegram_id=user.id)

    if not exercises:
        await message.answer("Вы пока не записали ни одного упражнения.")
        return

    exercise_names: list[str] = [
        exercise["exercise_name"] for exercise in exercises
    ]
    await state.update_data(exercise_names=exercise_names)

    await message.answer(
        "📊 Статистика тренировок\n\n"
        "Выберите упражнение:",
        reply_markup=statistics_keyboard(exercises)
    )


@dp.callback_query(StateFilter(None), F.data.startswith("stats_"))
async def exercise_statistics_handler(
    callback: CallbackQuery, state: FSMContext
) -> None:
    message = callback.message
    if not isinstance(message, Message):
        await callback.answer("Открой статистику заново.")
        return

    _, _, index_text = (callback.data or "").partition("_")
    if not index_text.isdecimal():
        await callback.answer("Не удалось открыть статистику.")
        return

    index = int(index_text)
    data = await state.get_data()
    exercise_names: list[str] = data.get("exercise_names", [])

    if not 0 <= index < len(exercise_names):
        await callback.answer("Открой статистику заново.")
        return

    exercise_name = exercise_names[index]

    statistics = await get_exercise_statistics(
        telegram_id=callback.from_user.id,
        exercise_name=exercise_name
    )

    if not statistics or statistics["total_sets"] == 0:
        await callback.answer("Нет данных об упражнении")
        return

    progress = await get_exercise_progress(
        telegram_id=callback.from_user.id,
        exercise_name=exercise_name
    )

    progress_text = "Недостаточно данных"

    if len(progress) >= 2:
        first_weight = float(progress[0]["max_weight"])
        last_weight = float(progress[-1]["max_weight"])
        change = calculate_progress(last_weight, first_weight)

        if change is not None:
            progress_text = f"{change:+.2f}%"
        else:
            progress_text = "Начальный вес равен 0 кг"

    text = (
        f"📊 Статистика: {exercise_name}\n\n"
        f"🏋️ Максимальный вес: {statistics['max_weight']:.2f} кг\n"
        f"🏆 Расчётный 1ПМ: {statistics['max_1rm']:.2f} кг\n"
        f"Количество подходов: {statistics['total_sets']}\n"
        f"Количество повторений: {statistics['total_reps']}\n"
        f"Общий объём: {statistics['total_volume']:.2f} кг\n"
        f"📈 Прогресс рабочего веса: {progress_text}"
    )

    statistics_message = await message.answer(
        text,
        reply_markup=ai_recommendation_keyboard
    )

    await state.update_data(
        selected_exercise=exercise_name,
        statistics_message_id=statistics_message.message_id
    )

    if len(progress) >= 2:
        with create_weight_chart(progress, exercise_name) as chart:
            photo = BufferedInputFile(
                chart.getvalue(),
                filename="weight_progress.png"
            )
            await message.answer_photo(
                photo=photo,
                caption="📈 Динамика максимального рабочего веса"
            )

        with create_volume_chart(progress, exercise_name) as chart:
            photo = BufferedInputFile(
                chart.getvalue(),
                filename="volume_progress.png"
            )
            await message.answer_photo(
                photo=photo,
                caption="📊 Динамика тренировочного объёма"
            )

    await callback.answer()



@dp.callback_query(StateFilter(None), F.data == "overall_statistics")
async def overall_statistics_handler(callback: CallbackQuery) -> None:
    message = callback.message
    if not isinstance(message, Message):
        await callback.answer("Открой статистику заново.")
        return

    history = await get_workout_history(
        telegram_id=callback.from_user.id
    )

    try:
        statistics = calculate_overall_statistics(history)
    except InsufficientTrainingDataError as error:
        await message.answer(str(error))
        await callback.answer()
        return

    average_rpe = statistics["average_rpe"]
    rpe_text = f"{average_rpe:.2f}/10" if average_rpe is not None else "Нет данных"

    text = (
        "📊 Общая статистика тренировок\n"
        "За весь период\n\n"
        f"Количество тренировок: {statistics['total_workouts']}\n"
        f"Тренировочных дней: {statistics['training_days']}\n"
        f"Уникальных упражнений: {statistics['unique_exercises']}\n"
        f"Количество подходов: {statistics['total_sets']}\n"
        f"Количество повторений: {statistics['total_reps']}\n"
        f"Общий объём: {statistics['total_volume']:.2f} кг\n\n"
        f"Средняя тяжесть тренировок: {rpe_text}\n"
        f"Тренировок с оценкой: {statistics['rated_workouts']}\n"
        f"Средний дневной объём: {statistics['average_daily_volume']:.2f} кг"
    )

    await message.answer(text)
    await callback.answer()


@dp.callback_query(StateFilter(None), F.data == "get_ai_recommendations")
async def ai_recommendation_handler(
    callback: CallbackQuery, state: FSMContext
) -> None:
    message = callback.message
    if not isinstance(message, Message):
        await callback.answer("Открой статистику заново.")
        return

    data = await state.get_data()
    exercise_name = data.get("selected_exercise")
    statistics_message_id = data.get("statistics_message_id")

    if message.message_id != statistics_message_id or not exercise_name:
        await callback.answer(
            "Эта статистика устарела. Открой её заново.",
            show_alert=True
        )
        return

    consent_message = await message.answer(
        f"🤖 Рекомендации ИИ: {exercise_name}\n\n"
        "Для получения рекомендаций OpenRouter и поставщику модели "
        "передаются цель тренировок, статистика упражнения, средний RPE "
        "и количество тренировок с оценкой.\n\n"
        "Вы согласны на передачу данных?",
        reply_markup=ai_consent_keyboard
    )

    await state.update_data(
        pending_ai_exercise=exercise_name,
        ai_consent_message_id=consent_message.message_id
    )
    await callback.answer()


@dp.callback_query(StateFilter(None), F.data == "ai_consent_no")
async def ai_cancel_handler(
    callback: CallbackQuery, state: FSMContext
) -> None:
    message = callback.message
    if not isinstance(message, Message):
        await callback.answer("Открой статистику заново.")
        return

    data = await state.get_data()
    consent_message_id = data.get("ai_consent_message_id")

    if message.message_id != consent_message_id:
        await callback.answer("Запрос уже неактуален.", show_alert=True)
        return

    await state.update_data(
        pending_ai_exercise=None,
        ai_consent_message_id=None
    )

    await message.edit_text("❌ Запрос отменён.", reply_markup=None)
    await callback.answer()



@dp.callback_query(StateFilter(None), F.data == "ai_consent_yes")
async def ai_consent_handler(
    callback: CallbackQuery, state: FSMContext
) -> None:
    message = callback.message
    if not isinstance(message, Message):
        await callback.answer("Открой статистику заново.")
        return

    data = await state.get_data()
    exercise_name = data.get("pending_ai_exercise")
    consent_message_id = data.get("ai_consent_message_id")

    if not exercise_name or message.message_id != consent_message_id:
        await callback.answer(
            "Запрос устарел. Получите рекомендации заново.",
            show_alert=True
        )
        return

    await state.update_data(
        pending_ai_exercise=None,
        ai_consent_message_id=None
    )

    await message.edit_text(
        f"🤖 Анализ упражнения: {exercise_name}\n\n"
        "Формируем рекомендации...",
        reply_markup=None
    )
    await callback.answer()

    telegram_id = callback.from_user.id
    user = await get_user(telegram_id=telegram_id)
    statistics = await get_exercise_statistics(
        telegram_id=telegram_id,
        exercise_name=exercise_name
    )
    progress = await get_exercise_progress(
        telegram_id=telegram_id,
        exercise_name=exercise_name
    )

    profile = {"goal": user["goal"] if user else None}
    change = None

    if len(progress) >= 2:
        first_weight = float(progress[0]["max_weight"])
        last_weight = float(progress[-1]["max_weight"])
        change = calculate_progress(last_weight, first_weight)

    try:
        training_statistics = prepare_training_statistics(
            exercise_name=exercise_name,
            statistics=statistics,
            progress_percent=change
        )

        history = await get_workout_history(telegram_id)
        overall_statistics = calculate_overall_statistics(history)

        training_statistics["average_rpe"] = overall_statistics["average_rpe"]
        training_statistics["rated_workouts"] = overall_statistics["rated_workouts"]
    except InsufficientTrainingDataError as error:
        await message.edit_text(str(error))
        return

    prompt = build_training_prompt(
        profile=profile,
        statistics=training_statistics
    )
    answer = await ask_ai(prompt)

    await message.edit_text(
        f"🤖 Рекомендации ИИ: {exercise_name}\n\n"
        f"{answer}\n\n"
        "Рекомендации носят информационный характер."
    )



@dp.message(StateFilter(None), F.text == "🍎 Питание")
async def nutrition_handler(message: Message) -> None:
    file_path = Path(__file__).resolve().parent / "materials" / "nutrition.pdf"

    if not file_path.is_file():
        await message.answer("Материал по питанию временно недоступен.")
        return

    document = FSInputFile(file_path)

    await message.answer_document(
        document=document,
        caption="🍎 Рекомендации по питанию"
    )


@dp.message(StateFilter(None), F.text == "🧘 Восстановление")
async def recovery_handler(message: Message) -> None:
    file_path = Path(__file__).resolve().parent / "materials" / "recovery.pdf"

    if not file_path.is_file():
        await message.answer("Материал по восстановлению временно недоступен.")
        return

    document = FSInputFile(file_path)

    await message.answer_document(
        document=document,
        caption="🧘 Рекомендации по восстановлению"
    )



async def main():
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())


