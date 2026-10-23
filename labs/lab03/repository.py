from contextlib import closing

from .database import get_connection


def get_categories():  # показує категорії
    with closing(get_connection()) as conn:
        return [
            dict(r)
            for r in conn.execute("SELECT * FROM categories ORDER BY id").fetchall()
        ]


def create_category(name: str):  # створення категорії
    with closing(get_connection()) as conn:
        cur = conn.execute("INSERT INTO categories (name) VALUES (?)", (name,)) # захист від інєкцій
        conn.commit()
        return dict(
            conn.execute(
                "SELECT * FROM categories WHERE id = ?", (cur.lastrowid,)
            ).fetchone()
        )


def delete_category(category_id: int): #видалення категорії
    with closing(get_connection()) as conn:
        conn.execute("DELETE FROM categories WHERE id = ?", (category_id,))
        conn.commit()


def get_records(
    category_id=None, status=None, min_value=None, q=None, limit=20, offset=0
):
    query = """
        SELECT r.*, c.name as category_name 
        FROM records r 
        JOIN categories c ON r.category_id = c.id 
        WHERE 1=1
    """
    params = []
    if category_id:
        query += " AND r.category_id = ?"
        params.append(category_id)
    if status:
        query += " AND r.status = ?"
        params.append(status)
    if min_value is not None:
        query += " AND r.value >= ?"
        params.append(min_value)
    if q:
        query += " AND instr(r.title, ?) > 0"
        params.append(q)

    query += " ORDER BY r.id ASC LIMIT ? OFFSET ?"
    params.extend([limit, offset])

    with closing(get_connection()) as conn:
        return [dict(r) for r in conn.execute(query, params).fetchall()]


def get_record(record_id: int): #пошук конкретного запису
    with closing(get_connection()) as conn:
        row = conn.execute(
            """
            SELECT r.*, c.name as category_name 
            FROM records r 
            JOIN categories c ON r.category_id = c.id 
            WHERE r.id = ?
        """,
            (record_id,),
        ).fetchone()
        return dict(row) if row else None


def create_record(data: dict): #новий запис
    with closing(get_connection()) as conn:
        cur = conn.execute(
            """
            INSERT INTO records (code, title, category_id, value, status)
            VALUES (:code, :title, :category_id, :value, :status)
        """,
            data,
        )
        conn.commit()
        return get_record(cur.lastrowid)


def update_record(record_id: int, data: dict): #оновлення запису
    with closing(get_connection()) as conn:
        data["id"] = record_id
        conn.execute(
            """
            UPDATE records 
            SET code=:code, title=:title, category_id=:category_id, value=:value, status=:status
            WHERE id=:id
        """,
            data,
        )
        conn.commit()
        return get_record(record_id)


def delete_record(record_id: int): # видалення запису
    with closing(get_connection()) as conn:
        cur = conn.execute("DELETE FROM records WHERE id = ?", (record_id,))
        conn.commit()
        return cur.rowcount > 0


def category_exists(conn, cat_id): #перевірка чи категорія існує
    return (
        conn.execute("SELECT 1 FROM categories WHERE id=?", (cat_id,)).fetchone()
        is not None
    )


def bulk_create_records(records_data): # масове додавання списку записів
    created_ids = []
    with closing(get_connection()) as conn:
        try:
            conn.execute("BEGIN TRANSACTION;") #початок транзакції (заморожує стан)
            for data in records_data:
                if not category_exists(conn, data["category_id"]):
                    raise ValueError(f"Category {data['category_id']} not found")
                cur = conn.execute(
                    """
                    INSERT INTO records (code, title, category_id, value, status)
                    VALUES (:code, :title, :category_id, :value, :status)
                """,
                    data,
                )
                created_ids.append(cur.lastrowid)
            conn.commit()
        except Exception: #одна помилки се скасовує
            conn.rollback()
            raise

    return [get_record(rid) for rid in created_ids]
