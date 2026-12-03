import pytest
from decimal import Decimal

from ai_service import prepare_training_statistics
from exceptions import InsufficientTrainingDataError


def test_prepare_training_statistics():
    statistics = {
        "max_weight": Decimal("60.00"),
        "max_1rm": Decimal("70.00"),
        "total_sets": 3,
        "total_reps": 15,
        "total_volume": Decimal("900.00")
    }

    result = prepare_training_statistics(
        exercise_name="Жим лёжа",
        statistics=statistics,
        progress_percent=20.0
    )

    assert result["exercise_name"] == "Жим лёжа"
    assert result["max_weight"] == 60.0
    assert result["max_1rm"] == 70.0
    assert result["total_volume"] == 900.0
    assert result["total_sets"] == 3
    assert result["total_reps"] == 15
    assert result["weight_progress_percent"] == 20.0
    assert isinstance(result["max_weight"], float)
    assert isinstance(result["total_volume"], float)


def test_prepare_training_statistics_empty():
    with pytest.raises(InsufficientTrainingDataError):
        prepare_training_statistics("Жим лёжа", None, None)


def test_prepare_training_statistics_zero_sets():
    with pytest.raises(InsufficientTrainingDataError):
        prepare_training_statistics(
            "Жим лёжа",
            {"total_sets": 0},
            None
        )