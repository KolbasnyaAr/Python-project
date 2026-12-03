from metrics import calculate_volume
from collections.abc import Iterator
import pandas as pd
from exceptions import InsufficientTrainingDataError

def count_unique_exercises(history: list) -> int:

    unique_exercises = set()

    for row in history:
        unique_exercises.add(row["exercise_name"])

    return len(unique_exercises)


def generate_volumes(history: list) -> Iterator[float]:

    for row in history:
        yield calculate_volume(
            weight=float(row["weight_kg"]),
            reps=row["reps"]
        )


def create_training_dataframe(history: list) -> pd.DataFrame:
    rows = []

    for row in history:
        rows.append({
            "workout_id": row["id"],
            "date": row["date"],
            "exercise_name": row["exercise_name"],
            "exercise_type": row["exercise_type"],
            "weight_kg": float(row["weight_kg"]),
            "reps": row["reps"],
            "rpe": row.get("rpe")
        })

    return pd.DataFrame(rows)


def calculate_daily_volume(history: list) -> pd.DataFrame:

    df = create_training_dataframe(history)

    if df.empty:
        raise InsufficientTrainingDataError(
            "Недостаточно данных для анализа тренировок."
        )

    df["volume"] = df["weight_kg"] * df["reps"]

    daily_volume = (
        df.groupby("date")["volume"]
        .sum()
        .reset_index()
    )

    return daily_volume


def calculate_overall_statistics(history: list) -> dict:
    daily_volume = calculate_daily_volume(history)
    df = create_training_dataframe(history)

    unique_workouts = df.drop_duplicates(subset="workout_id")

    rpe_values = unique_workouts["rpe"].dropna()

    average_rpe = (
        round(float(rpe_values.mean()), 2)
        if not rpe_values.empty
        else None
    )

    return {
        "total_workouts": int(df["workout_id"].nunique()),
        "unique_exercises": count_unique_exercises(history),
        "total_sets": len(history),
        "total_reps": int(df["reps"].sum()),
        "total_volume": sum(generate_volumes(history)),
        "training_days": len(daily_volume),
        "average_daily_volume": float(daily_volume["volume"].mean()),
        "average_rpe": average_rpe,
        "rated_workouts": len(rpe_values)
    }