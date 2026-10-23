import json
import sqlite3
from contextlib import closing
from pathlib import Path

from .database import get_connection

BASE_DIR = Path(__file__).resolve().parent
SEED_PATH = BASE_DIR / "data" / "seed.json"


def seed_db():
    with open(SEED_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)

    with closing(get_connection()) as conn:
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM categories")
        if cur.fetchone()[0] > 0:
            print("База даних вже містить дані. Заповнення скасовано.")
            return

        try:
            conn.execute("BEGIN TRANSACTION;")
            for cat in data["categories"]:
                conn.execute(
                    "INSERT INTO categories (id, name) VALUES (?, ?)",
                    (cat["id"], cat["name"]),
                )

            for rec in data["records"]:
                conn.execute(
                    """
                    INSERT INTO records (code, title, category_id, value, status)
                    VALUES (?, ?, ?, ?, ?)
                """,
                    (
                        rec["code"],
                        rec["title"],
                        rec["category_id"],
                        rec["value"],
                        rec["status"],
                    ),
                )
            conn.commit()
            print("Базу даних успішно заповнено!")
        except sqlite3.Error as e:
            conn.rollback()
            print(f"Помилка заповнення бази даних: {e}. Зміни скасовано.")


if __name__ == "__main__":
    seed_db()
