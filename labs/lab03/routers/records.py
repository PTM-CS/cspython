from __future__ import annotations

import sqlite3
from contextlib import closing
from typing import Literal

from fastapi import APIRouter, HTTPException, Query, status

from .. import repository
from ..config import VALUE_MIN_LIMIT
from ..schemas import RecordCreate, RecordRead, RecordReplace

router = APIRouter(prefix="/records", tags=["Records"])


@router.get("", response_model=list[RecordRead])
def get_records( # список запитів
    category_id: int | None = Query(None, gt=0),
    status: Literal["new", "in_progress", "done"] | None = None,
    min_value: int | None = Query(None, ge=VALUE_MIN_LIMIT),
    q: str | None = Query(None, min_length=1, max_length=120),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
):
    return repository.get_records(category_id, status, min_value, q, limit, offset)


@router.get("/{record_id}", response_model=RecordRead) #отримання одного запису
def get_record(record_id: int):
    rec = repository.get_record(record_id)
    if not rec:
        raise HTTPException(status_code=404, detail="Record not found")
    return rec


@router.post("", response_model=RecordRead, status_code=status.HTTP_201_CREATED)
def create_record(record: RecordCreate): #створення нового запису
    with closing(repository.get_connection()) as conn:
        if not repository.category_exists(conn, record.category_id):
            raise HTTPException(status_code=404, detail="Category not found")
    try:
        return repository.create_record(record.model_dump())
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=409, detail="Code already exists")


@router.put("/{record_id}", response_model=RecordRead)
def update_record(record_id: int, record: RecordReplace): #оновлення запису
    if not repository.get_record(record_id):
        raise HTTPException(status_code=404, detail="Record not found")
    with closing(repository.get_connection()) as conn:
        if not repository.category_exists(conn, record.category_id):
            raise HTTPException(status_code=404, detail="Category not found")
    try:
        return repository.update_record(record_id, record.model_dump())
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=409, detail="Code already exists")


@router.delete("/{record_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_record(record_id: int): #видаляє запис
    if not repository.delete_record(record_id):
        raise HTTPException(status_code=404, detail="Record not found")


@router.post( # масове створення
    "/bulk", response_model=list[RecordRead], status_code=status.HTTP_201_CREATED
)
def create_records_bulk(records: list[RecordCreate]):
    if not (1 <= len(records) <= 100):
        raise HTTPException(
            status_code=422, detail="Bulk insert requires between 1 and 100 items"
        )

    codes = [r.code for r in records]
    if len(codes) != len(set(codes)):
        raise HTTPException(status_code=409, detail="Duplicate codes in payload")

    try:
        return repository.bulk_create_records([r.model_dump() for r in records])
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=409, detail="Conflict: duplicate code in DB")
