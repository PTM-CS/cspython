from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from labs.lab05.analysis import clean_records, run_analysis
from labs.lab05.main import main
from labs.lab05.parsing import parse_page


def _row(  # створює сирі рядки
    idx: int,
    record_id: str,
    x: str,
    y: str,
    *,
    group: str = "group-1",
    observed_at: str = "2026-10-19",
    source_file: str = "page_1.html",
) -> dict[str, object]:
    return {
        "source_file": source_file,
        "card_index": idx,
        "record_id": record_id,
        "observed_at": observed_at,
        "group": group,
        "x": x,
        "y": y,
    }


def test_parse_page_ignores_outside_elements() -> (
    None
):  # картка поза контейнером і в контейнері
    html = """<!doctype html><html><body>
      <aside><article class="measurement" data-id="BAD"><span class="y">999</span></article></aside>
      <main id="measurements">
        <article class="measurement featured" data-id="V04-001">
          <time datetime="2026-10-19">2026-10-19</time>
          <span class="group"> group-1 </span>
          <span class="x"> 10 </span><span class="y"> 250,50 </span>
        </article>
      </main>
    </body></html>"""
    rows = parse_page(html, "page_1.html")
    assert rows == [_row(1, "V04-001", "10", "250,50")]


def test_cleaning_comma_missing_y_and_invalid_y() -> (
    None
):  # рядки з комою прочерком і словом
    raw = pd.DataFrame(
        [
            _row(1, "R-1", "12,5", "100,25"),
            _row(2, "R-2", "0", "—"),
            _row(3, "R-3", "20", "помилка"),
        ]
    )
    clean_df, rejected_df, quality = clean_records(raw)

    assert quality == {
        "raw_count": 3,
        "rejected_count": 1,
        "duplicate_count": 0,
        "clean_count": 2,
        "missing_y_count": 1,
    }
    assert clean_df.loc[0, "x"] == pytest.approx(12.5)
    assert clean_df.loc[0, "y"] == pytest.approx(
        100.25
    )  # перевіряє чи кома стала флоатом прочерк нан а помилка в реджектед
    assert pd.isna(clean_df.loc[1, "y"])
    assert rejected_df.loc[0, "record_id"] == "R-3"


def test_duplicate_record_id_keeps_first_valid() -> None:  # передає буплікат
    raw = pd.DataFrame(
        [
            _row(1, "DUP-1", "10", "100,00", source_file="page_1.html"),
            _row(5, "DUP-1", "99", "999,00", source_file="page_2.html"),
        ]
    )
    clean_df, rejected_df, quality = clean_records(raw)

    assert len(rejected_df) == 0
    assert (
        quality["duplicate_count"] == 1
    )  # реджектед має бути пустим дупілкат = 1 а лишився тільки перший в чистій таблиці
    assert quality["clean_count"] == 1
    assert clean_df.loc[0, "source_file"] == "page_1.html"
    assert clean_df.loc[0, "y"] == pytest.approx(100.0)


def test_control_example_section_6_2() -> None:  # контрольний приклад з умови
    raw = pd.DataFrame(
        [_row(1, "C-1", "1", "10"), _row(2, "C-2", "2", ""), _row(3, "C-3", "3", "30")]
    )
    _, _, group_df, summary = run_analysis(raw, variant=4, threshold=30)

    g = group_df.iloc[0]
    assert (g["rows"], g["known_y"], g["missing_y"], g["above_count"]) == (3, 2, 1, 1)
    assert g["mean_y"] == pytest.approx(20.0)
    assert g["median_y"] == pytest.approx(20.0)
    assert summary["numpy_summary"]["mean_y"] == pytest.approx(20.0)
    assert summary["numpy_summary"]["std_y"] == pytest.approx(10.0)
    assert summary["correlation"]["overall"] == {
        "pairs": 2,
        "r": None,
        "status": "insufficient_data",
    }


def test_negative_correlation_and_constant_input() -> (
    None
):  # дві ситуації спадний ряд і констант
    neg = pd.DataFrame(
        [_row(1, "N-1", "1", "3"), _row(2, "N-2", "2", "2"), _row(3, "N-3", "3", "1")]
    )
    _, _, _, s_neg = run_analysis(neg, variant=4, threshold=2)
    assert s_neg["correlation"]["overall"]["status"] == "ok"
    assert s_neg["correlation"]["overall"]["r"] == pytest.approx(
        -1.0
    )  # негативна кореляція (спадає)

    const = pd.DataFrame(
        [_row(i, f"K-{i}", "100", str(i * 1000), group="group-4") for i in range(1, 4)]
    )
    _, _, _, s_const = run_analysis(const, variant=4, threshold=5000)
    assert (
        s_const["correlation"]["overall"]["status"] == "constant_input"
    )  # не змінюється
    assert s_const["correlation"]["overall"]["r"] is None


def test_cli_blocks_non_empty_output_dir(
    tmp_path: Path,
) -> None:  # чи повертає ненульовий код помилки без перезаписання каталогу
    inp, out = tmp_path / "in", tmp_path / "out"
    inp.mkdir()
    out.mkdir()
    (out / "old.txt").write_text("keep", encoding="utf-8")
    assert main(["--input-dir", str(inp), "--output-dir", str(out)]) != 0
