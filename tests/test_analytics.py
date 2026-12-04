import pytest
from datetime import date
from analytics import (
    count_unique_exercises,
    generate_volumes,
    create_training_dataframe,
    calculate_daily_volume,
    calculate_overall_statistics
)
from exceptions import InsufficientTrainingDataError


@pytest.fixture
def history():
    return [
        {
            "id": 1,
            "date": date(2026, 12, 1),
            "exercise_name": "Жим лёжа",
            "exercise_type": "Базовое",
            "weight_kg": 40,
            "reps": 10
        },
        {
            "id": 1,
            "date": date(2026, 12, 1),
            "exercise_name": "Жим лёжа",
            "exercise_type": "Базовое",
            "weight_kg": 50,
            "reps": 8
        },
        {
            "id": 2,
            "date": date(2026, 12, 3),
            "exercise_name": "Приседания",
            "exercise_type": "Базовое",
            "weight_kg": 60,
            "reps": 5
        }
    ]


def test_count_unique_exercises(history):
    assert count_unique_exercises(history) == 2


def test_count_unique_exercises_empty():
    assert count_unique_exercises([]) == 0


def test_generate_volumes(history):
    assert list(generate_volumes(history)) == [400, 400, 300]


def test_generate_volumes_empty():
    assert list(generate_volumes([])) == []


def test_create_training_dataframe(history):
    df = create_training_dataframe(history)

    assert len(df) == 3
    assert "workout_id" in df.columns
    assert "weight_kg" in df.columns


def test_calculate_daily_volume(history):
    result = calculate_daily_volume(history)

    assert len(result) == 2
    assert result["volume"].tolist() == [800, 300]


def test_calculate_overall_statistics(history):
    result = calculate_overall_statistics(history)

    assert result["total_workouts"] == 2
    assert result["unique_exercises"] == 2
    assert result["total_sets"] == 3
    assert result["total_reps"] == 23
    assert result["total_volume"] == 1100
    assert result["training_days"] == 2
    assert result["average_daily_volume"] == 550


def test_insufficient_training_data():
    with pytest.raises(InsufficientTrainingDataError):
        calculate_daily_volume([])


def test_average_rpe(history):
    history[0]["rpe"] = 8
    history[1]["rpe"] = 8
    history[2]["rpe"] = 6

    result = calculate_overall_statistics(history)

    assert result["average_rpe"] == 7.0
    assert result["rated_workouts"] == 2


def test_average_rpe_without_ratings(history):
    result = calculate_overall_statistics(history)

    assert result["average_rpe"] is None
    assert result["rated_workouts"] == 0


def test_rpe_with_unrated_workout(history):
    history[0]["rpe"] = 8
    history[1]["rpe"] = 8
    history[2]["rpe"] = None

    result = calculate_overall_statistics(history)

    assert result["average_rpe"] == 8.0
    assert result["rated_workouts"] == 1