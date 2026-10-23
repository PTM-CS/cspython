import sqlite3
from typing import List

from fastapi import APIRouter, HTTPException, status

from .. import repository
from ..schemas import CategoryCreate, CategoryRead

router = APIRouter(prefix="/categories", tags=["Categories"])


@router.get("", response_model=List[CategoryRead])
def get_categories(): # отримання списку категорій
    return repository.get_categories()


@router.post("", response_model=CategoryRead, status_code=status.HTTP_201_CREATED)
def create_category(category: CategoryCreate): #нова категорія
    try:
        return repository.create_category(category.name)
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=409, detail="Category already exists")


@router.delete("/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_category(category_id: int): #видалення категорії
    try:
        repository.delete_category(category_id)
    except sqlite3.IntegrityError:
        raise HTTPException(
            status_code=409, detail="Cannot delete category with records"
        )
