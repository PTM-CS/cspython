import os
import sys
from contextlib import asynccontextmanager

from fastapi import FastAPI

from .config import UNIT_NAME
from .database import initialize_database
from .routers import categories, records

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../../")))
try:
    from shared.student import GROUP_NAME, STUDENT_NAME, VARIANT_NUMBER
except ImportError:
    STUDENT_NAME, GROUP_NAME, VARIANT_NUMBER = "Student", "Group", 4


@asynccontextmanager #до прийняття запитів створить таблиці в базі даних якщо їх ще немає
async def lifespan(app: FastAPI):
    initialize_database()
    yield


app = FastAPI( #ініціалізація fastapi
    title="Authentication Events API",
    description=f"Сервіс збереження підсумків спостереження за автентифікацією. Одиниця вимірювання - кількість подій ({UNIT_NAME}).",
    lifespan=lifespan,
)

app.include_router(categories.router)
app.include_router(records.router) #підключення маршрутизаторів


@app.get("/ping", tags=["System"]) #перевірка статусу
def ping():
    return {"status": "ok"}


@app.get("/student", tags=["System"]) #особисті дані
def student():
    return {
        "student_name": STUDENT_NAME,
        "group_name": GROUP_NAME,
        "variant_number": VARIANT_NUMBER,
    }
