import os

import requests

URL = "https://services.nvd.nist.gov/rest/json/cves/2.0"

def build_headers():  #створення заголовків
    headers = {"Accept": "application/json"}
    api_key = os.getenv("NVD_API_KEY")
    if api_key is not None:
        api_key = api_key.strip()
        if api_key:
            headers["apiKey"] = api_key
    return headers

def fetch_response(cve_id):  #виконаня запиту
    headers = build_headers()
    params = {"cveId": cve_id}
    try:
        response = requests.get(
            URL,
            params=params,
            headers=headers,
            timeout=(3.05, 10),
            allow_redirects=False
        )
        response.raise_for_status()
        return response.json()
    except requests.exceptions.HTTPError as e:
        raise ValueError(f"HTTP Error: {e.response.status_code}") from e
    except requests.exceptions.JSONDecodeError as e:
        raise ValueError("Invalid JSON response") from e
    except requests.exceptions.RequestException as e:
        raise ValueError(f"Network error: {e}") from e
