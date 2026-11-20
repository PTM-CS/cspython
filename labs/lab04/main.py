import argparse
import json
import os
import re
import sys

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../../")))

from labs.lab04.analysis import build_report, extract_record
from labs.lab04.api_client import fetch_response
from shared.student import (  #Імпорт персональних даних
    VARIANT_NUMBER,
)


def load_response(path): # читання файлу
    try:
        with open(path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError) as e:
        raise ValueError(f"Failed to read input file: {e}")

def main(argv=None): # перевірка варіанта
    if not isinstance(VARIANT_NUMBER, int) or isinstance(VARIANT_NUMBER, bool) or not (1 <= VARIANT_NUMBER <= 15):
        print("Invalid VARIANT_NUMBER", file=sys.stderr)
        return 2
        
    parser = argparse.ArgumentParser(description="NVD CVE Analyzer")
    parser.add_argument("--cve", required=True, help="CVE ID to analyze") #аргементи термінала
    parser.add_argument("--input", help="Path to local NVD JSON response")
    
    args = parser.parse_args(argv)
        
    if not re.fullmatch(r"CVE-[0-9]{4}-[0-9]{4,}", args.cve): #перевірка на відповідність стандарту
        print("Invalid CVE format", file=sys.stderr)
        return 2
        
    try: #якщо користувач дав щляї читається по шляху, якщо ні то через фетч
        if args.input:
            payload = load_response(args.input)
        else:
            payload = fetch_response(args.cve)
            
        record = extract_record(payload, args.cve)
        report = build_report(record, args.cve, VARIANT_NUMBER)
        
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0
    except ValueError as e:
        print(f"Data error: {e}", file=sys.stderr)
        return 1
    except Exception as e: # noqa: BLE001
        print(f"Unexpected error: {e}", file=sys.stderr)
        return 1

if __name__ == "__main__":
    sys.exit(main())
