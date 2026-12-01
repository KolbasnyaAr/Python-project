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

async def update_user(
    telegram_id: int,
    age: int,
    height_cm: int,
    weight: float,
    goal: str
):
    connection = await connect_db()

    try:
        await connection.execute(
            """
            UPDATE users
            SET age = $2,
                height_cm = $3,
                body_weight_kg = $4,
                goal = $5
            WHERE telegram_id = $1;
            """,
            telegram_id,
            age,
            height_cm,
            weight,
            goal
        )
    finally:
        await connection.close()

async def save_workout(telegram_id: int, sets: list):
    connection = await connect_db()

    try:
        async with connection.transaction():
            workout_id = await connection.fetchval(
                """
                INSERT INTO workouts (user_id)
                VALUES ($1)
                RETURNING id;
                """,
                telegram_id
            )

            for workout_set in sets:
                await connection.execute(
                    """
                    INSERT INTO workout_sets (
                        workout_id,
                        exercise_name,
                        exercise_type,
                        weight_kg,
                        reps
                    )
                    VALUES ($1, $2, $3, $4, $5);
                    """,
                    workout_id,
                    workout_set["exercise_name"],
                    workout_set["exercise_type"],
                    workout_set["weight"],
                    workout_set["reps"]
                )

    finally:
        await connection.close()


async def get_workout_history(telegram_id: int):
    connection = await connect_db()

    try:
        history = await connection.fetch(
            """
            SELECT
                workouts.id,
                workouts.date,
                workout_sets.exercise_name,
                workout_sets.exercise_type,
                workout_sets.weight_kg,
                workout_sets.reps
            FROM workouts
            JOIN workout_sets
                ON workouts.id = workout_sets.workout_id
            WHERE workouts.user_id = $1
            ORDER BY workouts.date DESC,
                     workouts.id DESC,
                     workout_sets.id ASC;
            """,
            telegram_id
        )

        return history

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