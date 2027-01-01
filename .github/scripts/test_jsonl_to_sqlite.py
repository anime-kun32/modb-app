import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from jsonl_to_sqlite import convert


class JsonlToSqliteTest(unittest.TestCase):
    def test_preserves_metadata_and_anime_records(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "dataset.jsonl"
            destination = Path(directory) / "dataset.db"
            metadata = {"lastUpdate": "2027-01-01", "repository": "https://example.test"}
            anime = {"title": "Example", "sources": ["https://example.test/1"], "tags": ["test"]}
            source.write_text(
                f"{json.dumps(metadata)}\n{json.dumps(anime)}\n",
                encoding="utf-8",
            )

            self.assertEqual(convert(source, destination), 1)

            with sqlite3.connect(destination) as database:
                self.assertEqual(database.execute("SELECT last_update FROM dataset_metadata").fetchone(), ("2027-01-01",))
                self.assertEqual(
                    json.loads(database.execute("SELECT data_json FROM anime WHERE title = 'Example'").fetchone()[0]),
                    anime,
                )
                self.assertEqual(database.execute("PRAGMA quick_check").fetchone(), ("ok",))

    def test_rejects_dataset_without_anime_records(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "dataset.jsonl"
            destination = Path(directory) / "dataset.db"
            source.write_text('{"lastUpdate":"2027-01-01"}\n', encoding="utf-8")

            with self.assertRaisesRegex(ValueError, "no anime records"):
                convert(source, destination)


if __name__ == "__main__":
    unittest.main()
