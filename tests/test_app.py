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


if __name__ == "__main__":
    unittest.main()
