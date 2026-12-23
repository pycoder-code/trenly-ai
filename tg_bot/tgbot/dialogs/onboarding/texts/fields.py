"""Вопросы анкеты и ошибки ввода."""

FIRST_NAME = "Как вас зовут?"
LAST_NAME = "Фамилия"
HEIGHT = "Рост в сантиметрах"
WEIGHT = "Вес в килограммах"

INVALID_NAME = "Введите имя или фамилию."
INVALID_HEIGHT = "Введите рост в сантиметрах целым числом."
INVALID_WEIGHT = "Введите вес в килограммах, например 75,5."

INPUT_ERRORS = {
    "first_name": INVALID_NAME,
    "last_name": INVALID_NAME,
    "height": INVALID_HEIGHT,
    "weight": INVALID_WEIGHT,
}
