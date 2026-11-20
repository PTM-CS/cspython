import json

import pytest

from labs.lab04 import main


def test_cli_missing_cve(capsys):
    with pytest.raises(SystemExit) as excinfo:
        main.main([])
    assert excinfo.value.code == 2

def test_cli_invalid_cve(capsys):
    code = main.main(["--cve", "INVALID-CVE"])
    assert code == 2
    err = capsys.readouterr().err
    assert "Invalid CVE format" in err

def test_cli_local_input_success(tmp_path, capsys):
    payload = {
        "vulnerabilities": [
            {
                "cve": {
                    "id": "CVE-2021-44228",
                    "vulnStatus": "Analyzed",
                    "descriptions": [{"lang": "en", "value": "Test desc"}],
                    "metrics": {
                        "cvssMetricV31": [
                            {
                                "type": "Primary",
                                "source": "nvd@nist.gov",
                                "cvssData": {
                                    "version": "3.1",
                                    "vectorString": "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:C/C:H/I:H/A:H",
                                    "baseScore": 10.0,
                                    "userInteraction": "NONE"
                                }
                            }
                        ]
                    }
                }
            }
        ]
    }
    file_path = tmp_path / "nvd_sample.json"
    file_path.write_text(json.dumps(payload), encoding="utf-8")
    
    code = main.main(["--cve", "CVE-2021-44228", "--input", str(file_path)])
    assert code == 0
    
    out = capsys.readouterr().out
    report = json.loads(out)
    assert report["decision"] == "review"
    assert report["cve_id"] == "CVE-2021-44228"

def test_cli_fetch_error(monkeypatch, capsys):
    def fake_fetch(cve):
        raise ValueError("Network error: timeout")
    monkeypatch.setattr(main, "fetch_response", fake_fetch)
    
    code = main.main(["--cve", "CVE-2021-44228"])
    assert code == 1
    err = capsys.readouterr().err
    assert "Network error" in err
