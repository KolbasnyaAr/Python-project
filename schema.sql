CREATE TABLE users (
    telegram_id BIGINT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    age INTEGER,
    height_cm INTEGER,
    body_weight_kg NUMERIC(5,2),
    goal TEXT
);

CREATE TABLE workouts (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id BIGINT NOT NULL,
    date DATE DEFAULT CURRENT_DATE NOT NULL,
    comment TEXT,
    rpe INTEGER CHECK (rpe BETWEEN 1 AND 10),
    FOREIGN KEY (user_id) REFERENCES users (telegram_id)
);

CREATE TABLE workout_sets (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    workout_id BIGINT NOT NULL,
    exercise_name VARCHAR(150) NOT NULL,
    weight_kg NUMERIC(6,2) NOT NULL CHECK (weight_kg >= 0),
    reps INTEGER NOT NULL CHECK (reps > 0),
    exercise_type VARCHAR(50) NOT NULL,
    FOREIGN KEY (workout_id) REFERENCES workouts (id)
);