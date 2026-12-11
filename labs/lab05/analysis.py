from __future__ import annotations

import math
import re
from datetime import date
from typing import Any

import numpy as np
import pandas as pd
from scipy.stats import pearsonr

from labs.lab05.parsing import RAW_COLUMNS

VALID_GROUPS = {"group-1", "group-2", "group-3", "group-4"}  # назва груп
DATE_RE = re.compile(
    r"^\d{4}-\d{2}-\d{2}$"
)  # 4 цифри року дефіс 2 цифри місяця дефіс 2 цифри дня
REJECTED_COLUMNS = [*RAW_COLUMNS, "reason"]  # заголовки для порожнього режектед цсв
GROUP_COLUMNS = [
    "group",
    "rows",
    "known_y",
    "missing_y",
    "mean_y",
    "median_y",
    "above_count",
]


def _text(value: Any) -> str:  # нан і ноун на порожній рядок
    return "" if value is None or pd.isna(value) else str(value).strip()


def _parse_num(
    value: Any,
    *,
    allow_missing: bool,  # повертає пару х і у
) -> tuple[float | None, str | None]:
    if value is None or pd.isna(value):
        return (None, None) if allow_missing else (None, "missing")
    if isinstance(value, bool):
        return None, "invalid_number"

    text = str(value).strip()
    if allow_missing and text in {"", "—"}:
        return None, None
    if not text:
        return None, "missing"
    if "_" in text:
        return None, "invalid_number"

    try:
        num = float(text.replace(",", "."))  # коми на крапки
    except ValueError:
        return None, "invalid_number"

    if not math.isfinite(num):
        return None, "non_finite"
    if num < 0:
        return None, "negative"
    return num, None


def clean_records(
    raw_df: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, int]]:
    valid_rows: list[dict[str, Any]] = []
    rejected_rows: list[dict[str, Any]] = []

    for row in raw_df.to_dict(orient="records"):
        rec_id = _text(row.get("record_id"))
        obs = _text(row.get("observed_at"))
        grp = _text(row.get("group"))
        reason: str | None = None

        if not rec_id:  # чи порожній рядок
            reason = "missing_record_id"
        elif not DATE_RE.fullmatch(obs):  # чи існує в календарі
            reason = "invalid_date_format"
        else:
            try:
                date.fromisoformat(obs)
            except ValueError:
                reason = "invalid_calendar_date"

        if reason is None and grp not in VALID_GROUPS:  # якщо різон сирий то в режектед
            reason = "invalid_group"
        x_val = y_val = None
        if reason is None:
            x_val, err = _parse_num(
                row.get("x"), allow_missing=False
            )  # не сире в валід
            if err:
                reason = f"invalid_x:{err}"
        if reason is None:
            y_val, err = _parse_num(row.get("y"), allow_missing=True)
            if err:
                reason = f"invalid_y:{err}"

        if reason:
            rej = {col: row.get(col, "") for col in RAW_COLUMNS}  # запис в валід
            rej["reason"] = reason
            rejected_rows.append(rej)
        else:
            valid_rows.append(
                {
                    "source_file": row.get("source_file", ""),
                    "card_index": int(row["card_index"]),
                    "record_id": rec_id,
                    "observed_at": obs,
                    "group": grp,
                    "x": x_val,
                    "y": np.nan if y_val is None else y_val,
                }
            )

    rejected_df = pd.DataFrame(rejected_rows, columns=REJECTED_COLUMNS)
    if valid_rows:
        valid_df = pd.DataFrame(valid_rows, columns=RAW_COLUMNS)
        clean_df = valid_df.drop_duplicates(  # лишає тіки перший
            subset=["record_id"], keep="first"
        ).reset_index(drop=True)
        clean_df["observed_at"] = pd.to_datetime(
            clean_df["observed_at"], format="%Y-%m-%d"
        )
        clean_df[["x", "y"]] = clean_df[["x", "y"]].astype(float)
    else:
        valid_df = pd.DataFrame(columns=RAW_COLUMNS)
        clean_df = pd.DataFrame(columns=RAW_COLUMNS)

    quality = {
        "raw_count": len(raw_df),
        "rejected_count": len(rejected_df),
        "duplicate_count": len(valid_df) - len(clean_df),
        "clean_count": len(clean_df),
        "missing_y_count": int(clean_df["y"].isna().sum()) if len(clean_df) else 0,
    }
    total = (
        quality["rejected_count"] + quality["duplicate_count"] + quality["clean_count"]
    )
    if quality["raw_count"] != total:
        raise ValueError("Порушено контрольну рівність кількості рядків.")
    return clean_df, rejected_df, quality


def _pearson(df: pd.DataFrame) -> dict[str, Any]:
    paired = df.dropna(subset=["x", "y"])  # тільки повні пари
    n = len(paired)
    if n < 3:
        return {
            "pairs": n,
            "r": None,
            "status": "insufficient_data",
        }  # якщо пар менше 3

    xs = paired["x"].to_numpy(dtype=float)
    ys = paired["y"].to_numpy(dtype=float)
    if np.all(xs == xs[0]) or np.all(ys == ys[0]):
        return {
            "pairs": n,
            "r": None,
            "status": "constant_input",
        }  # всі однакові повертає констант

    r = float(pearsonr(xs, ys).statistic)
    if not math.isfinite(r):
        raise ValueError("Кореляція Пірсона повернула NaN або нескінченність.")
    return {"pairs": n, "r": r, "status": "ok"}


def run_analysis(
    raw_df: pd.DataFrame, *, variant: int, threshold: float
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, dict[str, Any]]:
    clean_df, rejected_df, quality = clean_records(raw_df)
    if quality["clean_count"] == 0:
        raise ValueError(
            "Після очищення не залишилося придатних записів."
        )  # нуль чистих

    group_rows = []
    for grp, gdf in clean_df.groupby("group", sort=True):
        known = gdf["y"].dropna()
        group_rows.append(
            {
                "group": str(grp),
                "rows": len(gdf),
                "known_y": len(known),
                "missing_y": len(gdf) - len(known),
                "mean_y": float(known.mean()) if len(known) else np.nan,
                "median_y": float(known.median()) if len(known) else np.nan,
                "above_count": int((known >= threshold).sum()) if len(known) else 0,
            }
        )
    group_summary_df = pd.DataFrame(group_rows, columns=GROUP_COLUMNS)

    all_y = clean_df["y"].dropna().to_numpy(dtype=float)
    if all_y.size == 0:
        numpy_summary: dict[str, float | None] = {"mean_y": None, "std_y": None}
    else:
        mean_y = float(np.mean(all_y))
        std_y = float(np.std(all_y, ddof=0))
        if not (math.isfinite(mean_y) and math.isfinite(std_y)):
            raise ValueError("Помилка NumPy: середнє або std є NaN/нескінченністю.")
        numpy_summary = {"mean_y": mean_y, "std_y": std_y}

    summary = {
        "variant": int(variant),
        "threshold": threshold,
        "quality": quality,
        "numpy_summary": numpy_summary,
        "correlation": {
            "overall": _pearson(clean_df),
            "by_group": {
                str(grp): _pearson(gdf)
                for grp, gdf in clean_df.groupby("group", sort=True)
            },
        },
    }
    return clean_df, rejected_df, group_summary_df, summary
