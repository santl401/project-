import sqlite3
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from schedule import Schedule
from storage import Store

DAY = "2026-12-19"


class TestSchedule(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.db = Store(Path(temp.name) / "test.sqlite")
        self.plan = Schedule(self.db)
        self.db.card("clients", "Анна", "7000001")
        self.db.card("clients", "Борис", "7000002")
        self.db.card("staff", "Ирина", "Консультации")
        self.db.card("staff", "Иван", "Диагностика")
        self.plan.book(1, 1, DAY, "10:00", "30")

    def test_01_read(self):
        self.assertEqual(
            Schedule(Store(self.db.path)).find()[0]["finish"], 630
        )

    def test_02_staff(self):
        with self.assertRaisesRegex(ValueError, "Специалист"):
            self.plan.book(2, 1, DAY, "10:15", "30")

    def test_03_client(self):
        with self.assertRaisesRegex(ValueError, "клиента"):
            self.plan.book(1, 2, DAY, "10:00", "15")

    def test_04_cover(self):
        with self.assertRaises(ValueError):
            self.plan.book(2, 1, DAY, "09:45", "60")

    def test_05_adjacent(self):
        self.plan.book(2, 1, DAY, "10:30", "30")
        self.assertEqual(len(self.plan.find()), 2)

    def test_06_parallel(self):
        self.plan.book(2, 2, DAY, "10:00", "30")
        self.assertEqual(len(self.plan.find()), 2)

    def test_07_edit(self):
        self.plan.book(1, 1, DAY, "10:15", "45", 1)
        self.assertEqual([r["finish"] for r in self.plan.find()], [660])

    def test_08_rollback(self):
        self.plan.book(2, 1, DAY, "11:00", "30")
        with self.assertRaises(ValueError):
            self.plan.book(2, 1, DAY, "10:00", "30", 2)
        self.assertEqual(self.plan.find()[1]["start"], 660)

    def test_09_invalid(self):
        for d, t, n in [
            ("2026-02-29", "10:00", "30"),
            (DAY, "10:07", "30"),
            (DAY, "17:45", "30"),
            (DAY, "12:00", "17"),
        ]:
            with self.subTest(d=d, t=t), self.assertRaises(ValueError):
                self.plan.book(2, 2, d, t, n)

    def test_10_close(self):
        self.plan.book(2, 1, DAY, "17:45", "15")
        self.assertEqual(self.plan.find()[-1]["finish"], 1080)

    def test_11_link(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.delete("clients", 1)

    def test_12_cancel(self):
        self.db.delete("visits", 1)
        self.db.delete("clients", 1)
        self.assertFalse(self.plan.find())

    def test_13_card(self):
        self.db.card("clients", "Ольга", "7000003", 1)
        self.assertEqual(self.plan.find(query="ОЛЬ")[0]["person"], "Ольга")

    def test_14_filter(self):
        self.plan.book(2, 2, "2026-12-20", "10:00", "30")
        self.assertFalse(self.plan.find(DAY, 2))
        self.assertEqual(self.plan.find(order="late")[0]["client"], 2)

    def test_15_duplicate(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.card("clients", "Кирилл", "+7 000-001")

    def test_16_bad_card(self):
        with self.assertRaises(ValueError):
            self.db.card("clients", "   ", "7000004")
        with self.assertRaises(ValueError):
            self.db.card("clients", "Иван", "abc")

    def test_17_unknown(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.plan.book(2, 99, DAY, "12:00", "30")

    def test_18_day(self):
        self.plan.book(1, 1, "2026-12-20", "10:00", "30")
        self.assertEqual(len(self.plan.find(DAY)), 1)
