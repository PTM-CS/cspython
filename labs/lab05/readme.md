# Лабораторна робота 5 — Варіант 4

- **Сфера та одиниця:** Освітні курси — курс (`VARIANT_NUMBER = 4`)
- **Показники:** `x` — тривалість (год), `y` — вартість (грн), поріг `T = 5000` грн

## Встановлення та запуск

```bash
pip install beautifulsoup4 "numpy>=2,<3" "pandas>=2.2.2,<4" "scipy>=1.13,<2"
python -m labs.lab05.main --input-dir labs/lab05/data/variant_04 --output-dir labs/lab05/results/run_01
python -m pytest labs/lab05/tests -q
ruff check labs/lab05 && ruff format --check labs/lab05