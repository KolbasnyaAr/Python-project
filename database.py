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

async def save_workout(
    telegram_id: int,
    sets: list,
    rpe: int | None = None
):
    connection = await connect_db()

    try:
        async with connection.transaction():

            workout_id = await connection.fetchval(
                """
                INSERT INTO workouts (user_id, rpe)
                VALUES ($1, $2)
                RETURNING id;
                """,
                telegram_id,
                rpe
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
                workouts.rpe,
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

async def get_workouts_page(telegram_id: int, page: int = 1, limit: int = 5):

    connection = await connect_db()

    try:
        offset = (page - 1) * limit
        workouts = await connection.fetch(
            """
            SELECT
                workouts.id,
                workouts.date
            FROM workouts
            WHERE workouts.user_id = $1
            ORDER BY workouts.date DESC,
                     workouts.id DESC
            LIMIT $2 OFFSET $3;
            """,
            telegram_id,
            limit,
            offset
        )

        return workouts

    finally:
        await connection.close()


async def count_workouts(telegram_id: int):
    connection = await connect_db()

    try:
        count = await connection.fetchval(
            """
            SELECT COUNT(*)
            FROM workouts
            WHERE workouts.user_id = $1;
            """,
            telegram_id
        )
        return count

    finally:
        await connection.close()


async def get_workout_details(telegram_id: int, workout_id: int):
    connection = await connect_db()

    try:
        details = await connection.fetch(
            """
            SELECT
                workouts.date,
                workouts.rpe,
                workout_sets.exercise_name,
                workout_sets.exercise_type,
                workout_sets.weight_kg,
                workout_sets.reps
            FROM workouts
            JOIN workout_sets
                ON workouts.id = workout_sets.workout_id
            WHERE workouts.user_id = $1
                AND workouts.id = $2
            ORDER BY workout_sets.id ASC;
            """,
            telegram_id,
            workout_id
        )

        return details

    finally:
        await connection.close()


async def get_user_exercises(telegram_id: int):
    connection = await connect_db()

    try:
        exercises = await connection.fetch(
            """
            SELECT DISTINCT workout_sets.exercise_name
            FROM workout_sets
            JOIN workouts
                ON workouts.id = workout_sets.workout_id
            WHERE workouts.user_id = $1
            ORDER BY workout_sets.exercise_name;
            """,
            telegram_id
        )

        return exercises

    finally:
        await connection.close()


async def get_exercise_statistics(telegram_id: int, exercise_name: str):
    connection = await connect_db()

    try:
        statistics = await connection.fetchrow(
            """
            SELECT
                MAX(weight_kg) AS max_weight,
                MAX(
                    CASE
                        WHEN reps = 1 THEN weight_kg
                        ELSE weight_kg * (1 + reps / 30.0)
                    END
                ) AS max_1rm,
                COUNT(*) AS total_sets,
                SUM(reps) AS total_reps,
                SUM(weight_kg * reps) AS total_volume
            FROM workout_sets
            JOIN workouts
                ON workouts.id = workout_sets.workout_id
            WHERE workouts.user_id = $1
                AND workout_sets.exercise_name = $2;
            """,
            telegram_id,
            exercise_name
        )

        return statistics

    finally:
        await connection.close()


async def get_exercise_progress(telegram_id: int, exercise_name: str):
    connection = await connect_db()

    try:
        progress = await connection.fetch(
            """
            SELECT
                workouts.date,
                MAX(weight_kg) AS max_weight,
                SUM(weight_kg * reps) AS total_volume
            FROM workout_sets
            JOIN workouts
                ON workouts.id = workout_sets.workout_id
            WHERE workouts.user_id = $1
                AND workout_sets.exercise_name = $2
            GROUP BY workouts.date
            ORDER BY workouts.date ASC;
            """,
            telegram_id,
            exercise_name
        )

        return progress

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