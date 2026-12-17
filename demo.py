"""Отдельный пример для защиты. Рабочая база не изменяется."""

from schedule import Schedule


def seed(store):
    if store.catalog("staff") or store.catalog("clients"):
        return
    a = store.card("staff", "Ирина Волкова", "Консультации")
    b = store.card("staff", "Михаил Орлов", "Диагностика")
    people = ["Анна Белова", "Максим Серов", "Елена Громова", "Павел Зуев"]
    ids = [
        store.card("clients", n, f"7000000000{i}")
        for i, n in enumerate(people)
    ]
    plan = Schedule(store)
    for i, (who, time, length) in enumerate(
        [
            (a, "10:00", "30"),
            (b, "10:00", "45"),
            (a, "11:00", "60"),
            (b, "13:30", "30"),
        ]
    ):
        plan.book(ids[i], who, "2026-12-19", time, length)
