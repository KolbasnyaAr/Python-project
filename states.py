from aiogram.fsm.state import State, StatesGroup


class ProfileStates(StatesGroup):
    age = State()
    height = State()
    weight = State()
    goal = State()


class WorkoutStates(StatesGroup):
    exercise_name = State()
    exercise_type = State()
    weight = State()
    reps = State()
    next_action = State()
    rpe = State()