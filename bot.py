import asyncio
from aiogram import Bot, Dispatcher, F
from aiogram.types import Message, CallbackQuery, ReplyKeyboardRemove
from aiogram.fsm.context import FSMContext
from aiogram.filters import CommandStart, Command, StateFilter
from config import BOT_TOKEN
from database import add_user, get_user, update_user, save_workout, get_workout_history
from states import ProfileStates, WorkoutStates
from keyboards import main_menu, profile_keyboard, exercise_type_keyboard, workout_action_keyboard
from metrics import calculate_volume, calculate_1rm


bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()


# Старт
@dp.message(CommandStart())
async def start_handler(message: Message):
    await add_user(
        message.from_user.id,
        message.from_user.first_name
    )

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
async def profile_handler(message: Message):
    user = await get_user(message.from_user.id)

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
    await state.set_state(ProfileStates.age)
    await callback.message.answer(
    "Введите ваш возраст:\n"
    "Для отмены отправьте /cancel",
    reply_markup=ReplyKeyboardRemove())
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
async def process_goal(message: Message, state: FSMContext):
    goal = (message.text or "").strip()

    if not goal:
        await message.answer("Напишите вашу цель:")
        return

    await state.update_data(goal=goal)

    data = await state.get_data()

    await update_user(
    telegram_id=message.from_user.id,
    age=data['age'],
    height_cm=data['height_cm'],
    weight=data['weight'],
    goal=data['goal']
    )

    await state.clear()

    await message.answer(
    f"Ваши данные:\n\n"
    f"Возраст: {data['age']}\n"
    f"Рост: {data['height_cm']} см\n"
    f"Вес: {data['weight']} кг\n"
    f"Цель: {data['goal']}",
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
async def process_exercise_type(callback: CallbackQuery, state: FSMContext):
    if callback.data == "exercise_basic":
        exercise_type = "Базовое"
    else:
        exercise_type = "Изолирующее"

    await state.update_data(exercise_type=exercise_type)
    await state.set_state(WorkoutStates.weight)

    await callback.message.answer(
        "Введите вес снаряда в килограммах.\n"
        "Для упражнений без дополнительного веса введите 0:"
    )

    await callback.answer()

@dp.message(WorkoutStates.weight)
async def process_exercise_weight(message: Message, state: FSMContext):
    try:
        weight = (message.text or "").replace(",", ".")
        weight = float(weight)

        if not 0 <= weight <= 1000:
            raise ValueError

    except ValueError:
        await message.answer("Введите вес, с которым работали:")
        return

    await state.update_data(weight=weight)
    await state.set_state(WorkoutStates.reps)
    await message.answer("Введите количество повторений:")

@dp.message(WorkoutStates.reps)
async def process_exercise_reps(message: Message, state: FSMContext):
    try:
        reps = int(message.text or "")

        if not 1 <= reps <= 1000:
            raise ValueError

    except ValueError:
        await message.answer("Введите целое число от 1 до 1000:")
        return

    await state.update_data(reps=reps)
    data = await state.get_data()

    workout_set = {
    "exercise_name": data["exercise_name"],
    "exercise_type": data["exercise_type"],
    "weight": data["weight"],
    "reps": data["reps"]
    }
    sets = data["sets"]
    sets.append(workout_set)
    await state.update_data(sets=sets)

    volume = calculate_volume(data["weight"], data["reps"])
    one_rm = calculate_1rm(data["weight"], data["reps"])

    await state.set_state(WorkoutStates.next_action)
    await message.answer(
    f"✅ Подход записан!\n"
    f"Упражнение: {data['exercise_name']}\n"
    f"Тип: {data['exercise_type']}\n"
    f"Вес: {data['weight']} кг\n"
    f"Повторения: {data['reps']}\n"
    f"📊 Объем: {volume} кг\n"
    f"🏆 1RM: {one_rm} кг",
    reply_markup=workout_action_keyboard
    )

@dp.callback_query(WorkoutStates.next_action, F.data == "add_set")
async def add_set_handler(callback: CallbackQuery, state: FSMContext):
    await state.set_state(WorkoutStates.weight)
    await callback.message.answer("Введите вес снаряда:")
    await callback.answer()

@dp.callback_query(WorkoutStates.next_action, F.data == "add_exercise")
async def add_exercise_handler(callback: CallbackQuery, state: FSMContext):
    await state.set_state(WorkoutStates.exercise_name)
    await callback.message.answer("Введите название упражнения:")
    await callback.answer()

@dp.callback_query(WorkoutStates.next_action, F.data == "finish_workout")
async def finish_workout_handler(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()

    await save_workout(callback.from_user.id, data["sets"])
    await state.clear()

    await callback.message.answer(
        "✅ Тренировка успешно сохранена!",
        reply_markup=main_menu
    )

    await callback.answer()


@dp.message(StateFilter(None), F.text == "📋 История тренировок")
async def history_handler(message: Message):
    history = await get_workout_history(message.from_user.id)

    if not history:
        await message.answer("У вас пока нет тренировок.")
        return

    workouts = {}

    for row in history:
        workout_id = row["id"]

        if workout_id not in workouts:
            workouts[workout_id] = []

        workouts[workout_id].append(row)

    text = "📋 История тренировок\n"

    for workout_id, sets in workouts.items():
        date = sets[0]["date"]

        text += f"📅 {date}\n"
        total_volume = 0

        for workout_set in sets:
            name = workout_set["exercise_name"]
            weight = workout_set["weight_kg"]
            reps = workout_set["reps"]

            volume = weight * reps
            total_volume += volume

            text += f"🏋️ {name}: {weight} кг × {reps}\n"

        text += f"Общий объём: {total_volume} кг\n"

    await message.answer(text)

async def main():
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())


