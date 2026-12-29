"""A small reading tracker with a SQLite-backed JSON API."""
import json
import sqlite3
from contextlib import closing
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parent
DB = ROOT / "reading.sqlite3"


def connect(path):
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    db.execute("""CREATE TABLE IF NOT EXISTS books (
        id INTEGER PRIMARY KEY, title TEXT NOT NULL, author TEXT NOT NULL,
        pages INTEGER NOT NULL CHECK(pages > 0),
        progress INTEGER NOT NULL DEFAULT 0 CHECK(progress >= 0 AND progress <= pages)
    )""")
    return db


def list_books(path, query="", status="all"):
    if status not in {"all", "unread", "reading", "finished"}:
        raise ValueError("Status must be all, unread, reading, or finished")
    if not isinstance(query, str) or len(query) > 200:
        raise ValueError("Search must contain at most 200 characters")
    query = query.strip().casefold()
    conditions = {
        "all": lambda book: True,
        "unread": lambda book: book["progress"] == 0,
        "reading": lambda book: 0 < book["progress"] < book["pages"],
        "finished": lambda book: book["progress"] == book["pages"],
    }
    with closing(connect(path)) as db:
        books = [dict(row) for row in db.execute("SELECT * FROM books ORDER BY id DESC")]
    return [book for book in books if conditions[status](book)
            and (not query or query in book["title"].casefold() or query in book["author"].casefold())]


def add_book(path, data):
    if not isinstance(data, dict):
        raise ValueError("Expected an object")
    title, author, pages = data.get("title"), data.get("author"), data.get("pages")
    if not isinstance(title, str) or not title.strip() or len(title) > 200:
        raise ValueError("Title must contain 1–200 characters")
    if not isinstance(author, str) or not author.strip() or len(author) > 200:
        raise ValueError("Author must contain 1–200 characters")
    if type(pages) is not int or not 1 <= pages <= 100000:
        raise ValueError("Pages must be an integer between 1 and 100000")
    with closing(connect(path)) as db:
        with db:
            cursor = db.execute("INSERT INTO books(title, author, pages) VALUES (?, ?, ?)",
                                (title.strip(), author.strip(), pages))
            return dict(db.execute("SELECT * FROM books WHERE id = ?", (cursor.lastrowid,)).fetchone())


def update_progress(path, book_id, progress):
    if type(progress) is not int or progress < 0:
        raise ValueError("Progress must be a nonnegative integer")
    with closing(connect(path)) as db:
        with db:
            row = db.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
            if row is None:
                raise KeyError("Book not found")
            if progress > row["pages"]:
                raise ValueError("Progress exceeds page count")
            db.execute("UPDATE books SET progress = ? WHERE id = ?", (progress, book_id))
            return dict(db.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone())


class Handler(BaseHTTPRequestHandler):
    def respond(self, status, payload):
        body = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        url = urlparse(self.path)
        path = url.path
        if path == "/api/books":
            params = parse_qs(url.query, keep_blank_values=True)
            try:
                books = list_books(DB, params.get("q", [""])[0], params.get("status", ["all"])[0])
            except ValueError as exc:
                return self.respond(400, {"error": str(exc)})
            return self.respond(200, books)
        if path == "/":
            body = (ROOT / "static" / "index.html").read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        self.respond(404, {"error": "Not found"})

    def do_POST(self):
        if self.path != "/api/books":
            return self.respond(404, {"error": "Not found"})
        self.handle_write(lambda data: add_book(DB, data), 201)

    def do_PATCH(self):
        parts = self.path.split("/")
        if len(parts) != 4 or parts[1:3] != ["api", "books"] or not parts[3].isdigit():
            return self.respond(404, {"error": "Not found"})
        self.handle_write(lambda data: update_progress(DB, int(parts[3]), data.get("progress")), 200)

    def handle_write(self, operation, status):
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 16384:
                raise ValueError("Invalid request size")
            data = json.loads(self.rfile.read(size))
            if not isinstance(data, dict):
                raise ValueError("Expected an object")
            result = operation(data)
        except (ValueError, UnicodeError) as exc:
            return self.respond(400, {"error": str(exc)})
        except KeyError:
            return self.respond(404, {"error": "Book not found"})
        self.respond(status, result)


if __name__ == "__main__":
    print("Reading Pulse listening on http://127.0.0.1:8000", flush=True)
    ThreadingHTTPServer(("127.0.0.1", 8000), Handler).serve_forever()
