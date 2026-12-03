import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from io import BytesIO


def create_weight_chart(progress: list, exercise_name: str):
    dates = []
    weights = []

    for row in progress:
        dates.append(row["date"].strftime("%d.%m.%Y"))
        weights.append(float(row["max_weight"]))

    fig, ax = plt.subplots(figsize=(10, 5))

    ax.plot(dates, weights, marker="o", color="royalblue")

    ax.set_title(f"Динамика веса: {exercise_name}")
    ax.set_xlabel("Дата")
    ax.set_ylabel("Вес, кг")
    ax.grid(True, alpha=0.3)

    plt.xticks(rotation=45)
    fig.tight_layout()

    buffer = BytesIO()
    fig.savefig(buffer, format="png", dpi=150)
    plt.close(fig)

    buffer.seek(0)

    return buffer


def create_volume_chart(progress: list, exercise_name: str):
    dates = []
    volumes = []

    for row in progress:
        dates.append(row["date"].strftime("%d.%m.%Y"))
        volumes.append(float(row["total_volume"]))

    fig, ax = plt.subplots(figsize=(10, 5))

    ax.bar(dates, volumes, color="seagreen")

    ax.set_title(f"Динамика тренировочного объёма: {exercise_name}")
    ax.set_xlabel("Дата")
    ax.set_ylabel("Объём, кг")
    ax.grid(True, axis="y", alpha=0.3)

    plt.xticks(rotation=45)
    fig.tight_layout()

    buffer = BytesIO()
    fig.savefig(buffer, format="png", dpi=150)
    plt.close(fig)

    buffer.seek(0)

    return buffer