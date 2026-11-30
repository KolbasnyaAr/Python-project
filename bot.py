import asyncio
from aiogram import Bot, Dispatcher, F
from aiogram.types import Message
from aiogram.filters import CommandStart
from config import BOT_TOKEN
from keyboards import main_menu
from database import add_user, get_user


bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()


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

@dp.message(F.text == "👤 Мой профиль")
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
        f"Цель: {user['goal'] or 'Не указана'}"
    )

async def main():
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())


