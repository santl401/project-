"""Доступ к локальной базе SQLite."""

import sqlite3
from contextlib import closing
from pathlib import Path

from models import label, phone


class Store:
    def __init__(self, path):
        self.path = path
        script = Path(__file__).with_name("schema.sql")
        with closing(self.connect()) as db:
            db.executescript(script.read_text(encoding="utf-8"))

    def connect(self):
        db = sqlite3.connect(self.path)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys = ON")
        return db

    def catalog(self, table):
        if table not in ("clients", "staff"):
            raise ValueError("Неизвестный справочник.")
        with closing(self.connect()) as db:
            return db.execute(
                f"SELECT * FROM {table} ORDER BY name"
            ).fetchall()

    def card(self, table, name, detail, key=0):
        if table == "clients":
            field, value = "phone", phone(detail)
        elif table == "staff":
            field, value = "role", label(detail)
        else:
            raise ValueError("Неизвестный справочник.")
        values = (label(name), value)
        with closing(self.connect()) as db, db:
            if key:
                sql = f"UPDATE {table} SET name=?, {field}=? WHERE id=?"
                if not db.execute(sql, (*values, key)).rowcount:
                    raise ValueError("Карточка уже удалена.")
                return key
            sql = f"INSERT INTO {table}(name, {field}) VALUES (?, ?)"
            return db.execute(sql, values).lastrowid

    def delete(self, table, key):
        if table not in ("clients", "staff", "visits"):
            raise ValueError("Неизвестная таблица.")
        with closing(self.connect()) as db, db:
            if not db.execute(
                f"DELETE FROM {table} WHERE id=?", (key,)
            ).rowcount:
                raise ValueError("Запись уже удалена.")
