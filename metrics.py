def calculate_volume(weight: float, reps: int) -> float:
    volume = weight * reps
    return volume


def calculate_1rm(weight: float, reps: int) -> float:
    if reps == 1:
        return weight
    else:
        return round(weight * (1 + reps / 30), 2)


def calculate_progress(current: float, previous: float) -> float | None:
    if previous == 0:
        return None
    else:
        progress = ((current - previous) / previous) * 100
        return round(progress, 2)

if __name__ == "__main__":
    print(calculate_volume(60, 8))
    print(calculate_volume(42.5, 10))

    print(calculate_1rm(60, 8))
    print(calculate_1rm(80, 1))
    print(calculate_1rm(50, 5))

    print(calculate_progress(120, 100))
    print(calculate_progress(80, 100))
    print(calculate_progress(100, 0))