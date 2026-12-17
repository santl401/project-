"""Правила записи на приём."""

from contextlib import closing

from models import Slot, calendar_day


class Schedule:
    def __init__(self, store):
        self.store = store

    def book(self, client, specialist, day, time, duration, key=0):
        slot = Slot.parse(day, time, duration)
        values = (client, specialist, slot.day, slot.start, slot.finish)
        with closing(self.store.connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            conflicts = db.execute(
                """SELECT client, specialist FROM visits
                   WHERE day=? AND start < ? AND finish > ? AND id <> ?
                   AND (client=? OR specialist=?)""",
                (slot.day, slot.finish, slot.start, key, client, specialist),
            ).fetchall()
            if any(row["specialist"] == specialist for row in conflicts):
                raise ValueError("Специалист занят. Выберите другое время.")
            if conflicts:
                raise ValueError("У клиента уже есть приём в это время.")
            if key:
                changed = db.execute(
                    """UPDATE visits SET client=?, specialist=?, day=?,
                       start=?, finish=? WHERE id=?""",
                    (*values, key),
                )
                if not changed.rowcount:
                    raise ValueError("Приём уже удалён.")
                return key
            return db.execute(
                """INSERT INTO visits(client,specialist,day,start,finish)
                   VALUES(?,?,?,?,?)""",
                values,
            ).lastrowid

    def find(self, day="", specialist=0, query="", order="time"):
        sql = """SELECT v.*, c.name AS person, c.phone,
                 s.name AS expert, s.role FROM visits v
                 JOIN clients c ON c.id=v.client
                 JOIN staff s ON s.id=v.specialist WHERE 1=1"""
        params = []
        if day:
            sql += " AND v.day=?"
            params.append(calendar_day(day))
        if specialist:
            sql += " AND v.specialist=?"
            params.append(specialist)
        with closing(self.store.connect()) as db:
            rows = db.execute(sql, params).fetchall()
        text = query.strip().casefold()
        rows = [
            r
            for r in rows
            if any(
                text in r[k].casefold()
                for k in ("person", "expert", "role", "phone")
            )
        ]

        def sort_key(row):
            name = row["person"].casefold() if order == "name" else ""
            return name, row["day"], row["start"], row["id"]

        return sorted(rows, key=sort_key, reverse=order == "late")
