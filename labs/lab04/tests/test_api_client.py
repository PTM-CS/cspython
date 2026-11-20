from unittest.mock import Mock

import pytest
import requests

from labs.lab04 import api_client


def test_build_headers_no_key(monkeypatch):
    monkeypatch.delenv("NVD_API_KEY", raising=False)
    headers = api_client.build_headers()
    assert "apiKey" not in headers
    assert headers["Accept"] == "application/json"

def test_build_headers_with_key(monkeypatch):
    monkeypatch.setenv("NVD_API_KEY", " secret_key ")
    headers = api_client.build_headers()
    assert headers["apiKey"] == "secret_key"

def test_fetch_uses_expected_request(monkeypatch):
    payload = {"vulnerabilities": []}
    response = Mock(spec=requests.Response)
    response.status_code = 200
    response.headers = {"Content-Type": "application/json; charset=utf-8"}
    response.json.return_value = payload
    fake_get = Mock(return_value=response)
    
    monkeypatch.setattr(api_client.requests, "get", fake_get)
    
    assert api_client.fetch_response("CVE-2021-44228") == payload
    fake_get.assert_called_once_with(
        "https://services.nvd.nist.gov/rest/json/cves/2.0",
        params={"cveId": "CVE-2021-44228"},
        headers={"Accept": "application/json"},
        timeout=(3.05, 10),
        allow_redirects=False,
    )
    response.raise_for_status.assert_called_once_with()

def test_fetch_http_error(monkeypatch):
    response = Mock(spec=requests.Response)
    response.status_code = 404
    
    def raise_err():
        raise requests.exceptions.HTTPError(response=response)
    response.raise_for_status.side_effect = raise_err
    
    fake_get = Mock(return_value=response)
    monkeypatch.setattr(api_client.requests, "get", fake_get)
    
    with pytest.raises(ValueError, match="HTTP Error: 404"):
        api_client.fetch_response("CVE-2021-44228")
