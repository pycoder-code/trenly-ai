"""Проверки ввода ответов анкеты."""

import unittest

from tgbot.services.onboarding.validators import height_validator, name_validator, weight_validator


class InputValidationTests(unittest.TestCase):
    """Границы полей анкеты совпадают с ограничениями API."""

    def test_name_length(self):
        """Имя обрезается по краям и должно содержать от 1 до 150 символов."""
        name = "А" * 150
        self.assertEqual(name_validator(f" {name} "), name)
        for value in ("  ", "А" * 151):
            with self.subTest(value=value), self.assertRaises(ValueError):
                name_validator(value)

    def test_height_bounds(self):
        """Допустимый рост передаётся целым числом."""
        self.assertEqual(height_validator("1"), 1)
        self.assertEqual(height_validator(" 00170 "), 170)
        self.assertEqual(height_validator("32767"), 32767)
        for value in ("", "0", "-1", "32768", "170.5", "²", "9" * 5000):
            with self.subTest(value=value), self.assertRaises(ValueError):
                height_validator(value)

    def test_weight_bounds(self):
        """Бот принимает десятичную запятую и отклоняет вес вне границ API."""
        self.assertEqual(weight_validator("0,1"), "0.1")
        self.assertEqual(weight_validator("9999,9"), "9999.9")
        for value in ("", "0", "-1", "10000", "60,55", "NaN", "Infinity", "1e2", "60."):
            with self.subTest(value=value), self.assertRaises(ValueError):
                weight_validator(value)

    def test_weight_normalization(self):
        """Вес сохраняется без ведущих нулей и с исходной точностью."""
        for raw, expected in (
            ("60", "60"),
            (" 060.5 ", "60.5"),
            ("00060,0", "60.0"),
            ("0000,1", "0.1"),
            ("0" * 1001 + "60,5", "60.5"),
        ):
            with self.subTest(raw=raw):
                self.assertEqual(weight_validator(raw), expected)
