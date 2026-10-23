from typing import Literal

from pydantic import BaseModel, Field

from .config import VALUE_MIN_LIMIT


class CategoryCreate(BaseModel):  # категорії
    name: str = Field(..., min_length=2, max_length=40, strip_whitespace=True)
    model_config = {"extra": "forbid"}


class CategoryRead(BaseModel):
    id: int
    name: str


class RecordCreate(BaseModel):  # записи
    code: str = Field(..., min_length=3, max_length=40, strip_whitespace=True)
    title: str = Field(..., min_length=3, max_length=120, strip_whitespace=True)
    category_id: int = Field(..., gt=0)
    value: int = Field(
        ..., ge=VALUE_MIN_LIMIT, description="Кількість подій у спостереженні"
    )
    status: Literal["new", "in_progress", "done"]
    model_config = {"extra": "forbid"}


class RecordReplace(RecordCreate):
    pass


class RecordRead(RecordCreate):
    id: int
    category_name: str
