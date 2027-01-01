#!/usr/bin/env python3
"""Convert the dataset JSONL format into a queryable SQLite database."""

import argparse
import json
import sqlite3
from pathlib import Path


def convert(source: Path, destination: Path) -> int:
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists():
        destination.unlink()

    with source.open(encoding="utf-8") as dataset:
        metadata_line = dataset.readline()
        if not metadata_line:
            raise ValueError(f"{source} is empty")
        metadata = json.loads(metadata_line)
        if not isinstance(metadata, dict) or "lastUpdate" not in metadata:
            raise ValueError("the first JSONL record must be dataset metadata with lastUpdate")

        records = []
        for line_number, line in enumerate(dataset, start=2):
            if not line.strip():
                continue
            anime = json.loads(line)
            if not isinstance(anime, dict) or not isinstance(anime.get("title"), str) or not anime["title"].strip():
                raise ValueError(f"record on line {line_number} has no valid title")
            records.append(
                (
                    len(records) + 1,
                    anime["title"],
                    json.dumps(anime, ensure_ascii=False, separators=(",", ":")),
                )
            )

    if not records:
        raise ValueError("the dataset contains no anime records")

    metadata_json = json.dumps(metadata, ensure_ascii=False, separators=(",", ":"))
    with sqlite3.connect(destination) as database:
        database.execute("PRAGMA user_version = 1")
        database.execute(
            """
            CREATE TABLE dataset_metadata (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                last_update TEXT NOT NULL,
                data_json TEXT NOT NULL
            )
            """
        )
        database.execute(
            """
            CREATE TABLE anime (
                id INTEGER PRIMARY KEY,
                title TEXT NOT NULL,
                data_json TEXT NOT NULL
            )
            """
        )
        database.execute("CREATE INDEX anime_title_idx ON anime(title)")
        database.execute(
            "INSERT INTO dataset_metadata (id, last_update, data_json) VALUES (1, ?, ?)",
            (metadata["lastUpdate"], metadata_json),
        )
        database.executemany(
            "INSERT INTO anime (id, title, data_json) VALUES (?, ?, ?)",
            records,
        )

        check = database.execute("PRAGMA quick_check").fetchone()
        if check != ("ok",):
            raise sqlite3.DatabaseError(f"SQLite integrity check failed: {check}")

    return len(records)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="input anime-offline-database.jsonl")
    parser.add_argument("destination", type=Path, help="output SQLite .db file")
    arguments = parser.parse_args()
    count = convert(arguments.source, arguments.destination)
    print(f"Created {arguments.destination} with {count} anime records")


if __name__ == "__main__":
    main()
