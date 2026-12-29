import tempfile
import unittest
from pathlib import Path
from app import add_book, list_books, update_progress


class BookTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db = Path(self.tmp.name) / "test.sqlite3"

    def test_create_and_list(self):
        book = add_book(self.db, {"title": "  Atlas ", "author": "A", "pages": 120})
        self.assertEqual(book["title"], "Atlas")
        self.assertEqual(book["progress"], 0)
        self.assertEqual(list_books(self.db), [book])

    def test_progress_persists(self):
        book = add_book(self.db, {"title": "Atlas", "author": "A", "pages": 120})
        update_progress(self.db, book["id"], 80)
        self.assertEqual(list_books(self.db)[0]["progress"], 80)
        with self.assertRaises(ValueError):
            update_progress(self.db, book["id"], 121)

    def test_invalid_input(self):
        for data in [{}, {"title": "X", "author": "A", "pages": True},
                     {"title": " ", "author": "A", "pages": 2}]:
            with self.assertRaises(ValueError):
                add_book(self.db, data)

    def test_missing_book(self):
        with self.assertRaises(KeyError):
            update_progress(self.db, 99, 1)

    def test_search_and_status(self):
        first = add_book(self.db, {"title": "Atlas", "author": "Mira", "pages": 120})
        second = add_book(self.db, {"title": "Orbit", "author": "Mira", "pages": 90})
        third = add_book(self.db, {"title": "River", "author": "Lee", "pages": 50})
        update_progress(self.db, first["id"], 20)
        update_progress(self.db, second["id"], 90)
        self.assertEqual([b["id"] for b in list_books(self.db, "MIRA")],
                         [second["id"], first["id"]])
        self.assertEqual([b["id"] for b in list_books(self.db, "atl", "reading")], [first["id"]])
        self.assertEqual([b["id"] for b in list_books(self.db, status="finished")], [second["id"]])
        self.assertEqual([b["id"] for b in list_books(self.db, status="unread")], [third["id"]])
        self.assertEqual(list_books(self.db, "missing"), [])

    def test_invalid_filters(self):
        with self.assertRaises(ValueError):
            list_books(self.db, status="unknown")
        with self.assertRaises(ValueError):
            list_books(self.db, query="x" * 201)


if __name__ == "__main__":
    unittest.main()
