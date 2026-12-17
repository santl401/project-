CREATE TABLE IF NOT EXISTS clients (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    phone TEXT NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS staff (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    role TEXT NOT NULL,
    UNIQUE(name, role)
);
CREATE TABLE IF NOT EXISTS visits (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    client INTEGER NOT NULL REFERENCES clients(id),
    specialist INTEGER NOT NULL REFERENCES staff(id),
    day TEXT NOT NULL,
    start INTEGER NOT NULL CHECK(start >= 540),
    finish INTEGER NOT NULL CHECK(finish <= 1080 AND finish > start)
);
CREATE INDEX IF NOT EXISTS by_staff ON visits(day, specialist, start);
CREATE INDEX IF NOT EXISTS by_client ON visits(day, client, start);
