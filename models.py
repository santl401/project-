"""Проверка полей формы и представление времени в минутах."""

import re
from dataclasses import dataclass
from datetime import date


def label(value):
    value = " ".join(value.split())
    if not 2 <= len(value) <= 60 or not any(c.isalpha() for c in value):
        raise ValueError("Введите от 2 до 60 знаков, включая буквы.")
    return value


def phone(value):
    value = re.sub(r"[() -]", "", value)
    if not re.fullmatch(r"\+?[0-9]{7,15}", value):
        raise ValueError("Укажите телефон из 7–15 цифр.")
    return value.lstrip("+")


def calendar_day(value):
    try:
        return date.fromisoformat(value).isoformat()
    except ValueError:
        raise ValueError("Укажите существующую дату.") from None


def clock(minutes):
    return f"{minutes // 60:02}:{minutes % 60:02}"


@dataclass(frozen=True)
class Slot:
    day: str
    start: int
    finish: int

    @classmethod
    def parse(cls, day, time, duration):
        if not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", time):
            raise ValueError("Проверьте время начала.")
        hour, minute = map(int, time.split(":"))
        start = hour * 60 + minute
        if duration not in ("15", "30", "45", "60", "90"):
            raise ValueError("Выберите длительность из списка.")
        finish = start + int(duration)
        if start < 540 or finish > 1080 or start % 15:
            raise ValueError("Приём с 09:00 до 18:00 с шагом 15 минут.")
        return cls(calendar_day(day), start, finish)
