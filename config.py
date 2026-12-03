import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
DB_HOST = os.getenv("DB_HOST")

db_port = os.getenv("DB_PORT")

if not db_port:
    raise ValueError("Порт PostgreSQL не указан")

DB_PORT = int(db_port)

DB_NAME = os.getenv("DB_NAME")
DB_USER = os.getenv("DB_USER")
DB_PASSWORD = os.getenv("DB_PASSWORD")

if not BOT_TOKEN:
    raise ValueError("Токен Telegram-бота не найден")

OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")