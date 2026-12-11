from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path

import pandas as pd

from labs.lab05.analysis import run_analysis
from labs.lab05.parsing import RAW_COLUMNS, parse_page
from shared.student import VARIANT_NUMBER

EXPECTED_VARIANT = 4
THRESHOLD = 5000
INPUT_FILES = ("page_1.html", "page_2.html")


def _load_raw(input_dir: Path) -> pd.DataFrame:
    if not input_dir.is_dir():  # чи існує
        raise ValueError(f"Вхідний каталог не знайдено: '{input_dir}'.")

    records = []
    for name in INPUT_FILES:  # читання
        path = input_dir / name
        if not path.is_file():
            raise ValueError(f"Відсутній файл '{path}'.")
        try:
            html = path.read_text(encoding="utf-8")
        except UnicodeDecodeError as exc:
            raise ValueError(
                f"Неправильне кодування UTF-8 у '{path}': {exc.reason}."
            ) from exc
        except OSError as exc:
            raise OSError(f"Не вдалося прочитати '{path}': {exc.strerror}.") from exc
        records.extend(parse_page(html, source_file=name))  # передає в парспейдж

    return pd.DataFrame(records, columns=RAW_COLUMNS)  # всі записи в один датафрейм


def _check_output_dir(output_dir: Path) -> None:
    if not output_dir.exists():
        return
    if not output_dir.is_dir():
        raise ValueError(f"Шлях результатів не є каталогом: '{output_dir}'.")
    if any(output_dir.iterdir()):
        raise ValueError(
            f"Каталог '{output_dir}' не порожній. Оберіть інший каталог."  # щоб не перезаписати минулі дані
        )


def _write_results(
    output_dir: Path,
    clean_df: pd.DataFrame,
    rejected_df: pd.DataFrame,
    group_summary_df: pd.DataFrame,
    summary: dict[str, object],
) -> None:
    summary_text = (
        json.dumps(summary, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    )
    output_dir.mkdir(parents=True, exist_ok=True)

    started = False
    target = output_dir / "clean.csv"
    try:
        clean_df.to_csv(target, index=False, encoding="utf-8", date_format="%Y-%m-%d")
        started = True
        target = output_dir / "rejected.csv"
        rejected_df.to_csv(target, index=False, encoding="utf-8")
        target = output_dir / "group_summary.csv"
        group_summary_df.to_csv(target, index=False, encoding="utf-8")
        target = output_dir / "summary.json"
        target.write_text(summary_text, encoding="utf-8")
    except OSError as exc:
        note = " Результат неповний." if started else ""  # якщо диск повний
        raise OSError(
            f"Не вдалося записати '{target}': {exc.strerror or exc}.{note}"
        ) from exc


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Лабораторна робота 5 (варіант 4).")
    parser.add_argument("--input-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args(argv)  # легше пайтест робити

    if VARIANT_NUMBER != EXPECTED_VARIANT:  # якщо якимось чином не знайде варіант
        print(
            f"Помилка: очікувався варіант {EXPECTED_VARIANT}, "
            f"а в shared/student.py задано {VARIANT_NUMBER}.",
            file=sys.stderr,
        )
        return 1

    try:
        _check_output_dir(args.output_dir)
        raw_df = _load_raw(args.input_dir)
        clean_df, rejected_df, group_df, summary = run_analysis(
            raw_df, variant=VARIANT_NUMBER, threshold=THRESHOLD
        )
        _write_results(args.output_dir, clean_df, rejected_df, group_df, summary)
    except (ValueError, OSError) as exc:
        print(f"Помилка: {exc}", file=sys.stderr)
        return 1

    print(f"Готово. Результати збережено у '{args.output_dir}'.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
