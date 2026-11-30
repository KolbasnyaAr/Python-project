import asyncio
import asyncpg
from config import DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD

async def connect_db():
    connection = await asyncpg.connect(
        host=DB_HOST,
        port=DB_PORT,
        database=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD
    )
    return connection


async def add_user(telegram_id: int, name: str):
    connection = await connect_db()

    try:
        await connection.execute(
            """
            INSERT INTO users (telegram_id, name)
            VALUES ($1, $2)
            ON CONFLICT (telegram_id) DO NOTHING;
            """,
            telegram_id,
            name
        )
    finally:
        await connection.close()


async def get_user(telegram_id: int):
    connection = await connect_db()

    try:
        user = await connection.fetchrow(
            """
            SELECT * FROM users
            WHERE telegram_id = $1;
            """,
            telegram_id
        )
        return user
    finally:
        await connection.close()

async def test_connection():
    connection = await connect_db()

    try:
        result = await connection.fetchval("SELECT current_database();")
        print(f"Подключение успешно! База данных: {result}")
    finally:
        await connection.close()


if __name__ == "__main__":
    asyncio.run(test_connection())