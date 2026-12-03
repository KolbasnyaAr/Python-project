from metrics import calculate_volume, calculate_1rm

try:
    # Ввод веса
    weight_input = input("Введите вес штанги (кг): ")
    weight_input = weight_input.replace(",", ".")
    weight = float(weight_input)
    if not 0 <= weight <= 500:
        raise ValueError("Вес должен быть от 0 до 500 кг")
    
    # Ввод количества повторений
    reps = int(input("Введите количество повторений: "))
    if not 1 <= reps <= 100:
        raise ValueError("Количество повторений должно быть от 1 до 100")

    # Расчёт тоннажа
    volume = calculate_volume(weight, reps)

    # Расчёт 1RM
    one_rep_max = calculate_1rm(weight, reps)

    # Вывод результатов
    print(f"Объем подхода: {volume} кг")
    print(f"Расчётный одноповторный максимум: {one_rep_max} кг")

    # Вывод результатов
except ValueError as error:
    print(f"Ошибка ввода! {error}")
