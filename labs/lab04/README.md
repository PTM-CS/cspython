# Lab 04 - NVD CVE Analyzer (Variant 4)

## Setup
1. Create and activate a virtual environment.
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Usage
Run the analyzer with an active internet connection to query NVD:
```bash
python -m labs.lab04.main --cve CVE-2021-44228
```

Run with local data (offline):
```bash
python -m labs.lab04.main --cve CVE-2021-44228 --input labs/lab04/data/nvd_sample.json
```

## Testing
Run unit and integration tests using pytest:
```bash
python -m pytest labs/lab04/tests/ -v
```
