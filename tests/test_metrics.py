from metrics import calculate_1rm, calculate_volume, calculate_progress

def test_calculate_volume():
    assert calculate_volume(50, 10) == 500



def test_calculate_1rm():
    assert calculate_1rm(60, 5) == 70


def test_calculate_progress():
    assert calculate_progress(120, 100) == 20


def test_calculate_progress_zero():
    assert calculate_progress(100, 0) is None


def test_calculate_volume_zero_weight():
    assert calculate_volume(0, 10) == 0


def test_calculate_1rm_single_rep():
    assert calculate_1rm(80, 1) == 80


def test_calculate_negative_progress():
    assert calculate_progress(80, 100) == -20