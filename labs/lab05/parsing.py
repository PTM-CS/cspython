from __future__ import annotations

from bs4 import BeautifulSoup, Tag

RAW_COLUMNS = [  # список назв колонок
    "source_file",
    "card_index",
    "record_id",
    "observed_at",
    "group",
    "x",
    "y",
]


def _text(
    card: Tag, selector: str
) -> str:  # шукає перший елемент за селектором, якщо нема повертає пусто а не ерор
    el = card.select_one(selector)
    return el.get_text().strip() if el is not None else ""


def parse_page(html: str, source_file: str) -> list[dict[str, object]]:
    soup = BeautifulSoup(html, "html.parser")  # будує дерево html
    container = soup.select_one("main#measurements")  # шукає головний контейнер
    if container is None:
        raise ValueError(f"У '{source_file}' відсутній контейнер main#measurements.")

    cards = container.select("article.measurement")  # картки всеередині контейнера
    if not cards:
        raise ValueError(f"У '{source_file}' відсутні картки article.measurement.")

    records: list[dict[str, object]] = []
    for idx, card in enumerate(
        cards, start=1
    ):  # цикл нумерує дістає дата айді datetime тексти group x y
        time_el = card.find("time")
        records.append(
            {
                "source_file": source_file,
                "card_index": idx,
                "record_id": str(card.get("data-id") or "").strip(),
                "observed_at": (
                    str(time_el.get("datetime") or "").strip() if time_el else ""
                ),
                "group": _text(card, ".group"),
                "x": _text(card, ".x"),
                "y": _text(card, ".y"),
            }
        )
    return records
