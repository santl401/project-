"""Локальное HTTP-приложение для одного оператора."""

import argparse
import json
import secrets
import sqlite3
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from demo import seed
from models import clock
from schedule import Schedule
from storage import Store

ROOT = Path(__file__).resolve().parent
TOKEN = secrets.token_hex(24)


def dispatch(store, data):
    plan = Schedule(store)
    action = data.get("action")
    key = int(data.get("key") or 0)
    if action == "delete":
        store.delete(data["table"], key)
    elif action == "card":
        store.card(data["table"], data["name"], data["detail"], key)
    elif action == "book":
        plan.book(
            int(data["client"]),
            int(data["specialist"]),
            data["day"],
            data["time"],
            data["duration"],
            key,
        )
    elif action != "list":
        raise ValueError("Неизвестная операция.")
    rows = plan.find(
        data.get("date", ""),
        int(data.get("who") or 0),
        data.get("query", ""),
        data.get("order", "time"),
    )
    return dict(
        clients=list(map(dict, store.catalog("clients"))),
        staff=list(map(dict, store.catalog("staff"))),
        visits=[
            dict(r, begin=clock(r["start"]), end=clock(r["finish"]))
            for r in rows
        ],
    )


class Handler(BaseHTTPRequestHandler):
    def reply(self, body, kind="application/json", status=200):
        payload = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(payload)

    def valid_host(self):
        return (
            self.headers.get("Host") == f"127.0.0.1:{self.server.server_port}"
        )

    def do_GET(self):
        if self.path != "/" or not self.valid_host():
            return self.send_error(404)
        page = (ROOT / "index.html").read_text(encoding="utf-8")
        self.reply(page.replace("TOKEN_HERE", TOKEN), "text/html")

    def do_POST(self):
        if (
            self.path != "/api"
            or not self.valid_host()
            or self.headers.get("X-Token") != TOKEN
        ):
            return self.send_error(403)
        try:
            size = int(self.headers.get("Content-Length", 0))
            if not 0 < size < 16384:
                raise ValueError("Недопустимый размер запроса.")
            result = dispatch(
                self.server.store, json.loads(self.rfile.read(size))
            )
            return self.reply(json.dumps(result))
        except sqlite3.IntegrityError:
            msg = "Дубликат или нарушение связи. Проверьте карточку и приёмы."
        except sqlite3.Error:
            msg = "База недоступна. Проверьте файл и повторите попытку."
        except (KeyError, AttributeError, TypeError, OverflowError):
            msg = "Проверьте поля формы."
        except ValueError as error:
            msg = str(error)
        self.reply(json.dumps({"error": msg}), status=400)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--demo", action="store_true")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    store = Store(ROOT / ("demo.sqlite" if args.demo else "data.sqlite"))
    if args.demo:
        seed(store)
    with HTTPServer(("127.0.0.1", args.port), Handler) as server:
        server.store = store
        url = f"http://127.0.0.1:{server.server_port}/"
        print(url, "Для остановки нажмите Ctrl+C")
        webbrowser.open(url)
        server.serve_forever()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
    except (OSError, sqlite3.Error) as exc:
        print("Ошибка запуска. Проверьте порт и доступ к папке.", exc)
