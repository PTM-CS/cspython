import pytest

from labs.lab04.analysis import build_report, extract_record


def test_extract_record_valid():
    payload = {
        "vulnerabilities": [
            {"cve": {"id": "CVE-2021-44228", "vulnStatus": "Analyzed"}}
        ]
    }
    record = extract_record(payload, "CVE-2021-44228")
    assert record["id"] == "CVE-2021-44228"

def test_extract_record_not_found():
    assert extract_record({"vulnerabilities": []}, "CVE-2021-44228") is None

def test_extract_record_invalid():
    with pytest.raises(TypeError):
        extract_record({"vulnerabilities": {}}, "CVE-2021-44228")

def test_build_report_review():
    record = {
        "id": "CVE-2021-44228",
        "vulnStatus": "Analyzed",
        "descriptions": [{"lang": "en", "value": "A critical vulnerability."}],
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
    report = build_report(record, "CVE-2021-44228", 4)
    assert report["decision"] == "review"
    assert report["score"] == 10.0
    assert report["observed"] == "NONE"

def test_build_report_other_low_score():
    record = {
        "id": "CVE-2021-44228",
        "vulnStatus": "Analyzed",
        "metrics": {
            "cvssMetricV31": [
                {
                    "type": "Primary",
                    "source": "nvd@nist.gov",
                    "cvssData": {
                        "version": "3.1",
                        "vectorString": "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:C/C:H/I:H/A:H",
                        "baseScore": 7.9,
                        "userInteraction": "NONE"
                    }
                }
            ]
        }
    }
    report = build_report(record, "CVE-2021-44228", 4)
    assert report["decision"] == "other"

def test_build_report_other_interaction_required():
    record = {
        "id": "CVE-2021-44228",
        "vulnStatus": "Analyzed",
        "metrics": {
            "cvssMetricV31": [
                {
                    "type": "Primary",
                    "source": "nvd@nist.gov",
                    "cvssData": {
                        "version": "3.1",
                        "vectorString": "CVSS:3.1/AV:N/AC:L/PR:N/UI:R/S:C/C:H/I:H/A:H",
                        "baseScore": 8.5,
                        "userInteraction": "REQUIRED"
                    }
                }
            ]
        }
    }
    report = build_report(record, "CVE-2021-44228", 4)
    assert report["decision"] == "other"

def test_build_report_rejected():
    record = {"id": "CVE-2021-44228", "vulnStatus": "Rejected"}
    report = build_report(record, "CVE-2021-44228", 4)
    assert report["decision"] == "rejected"

def test_build_report_insufficient_data():
    record = {"id": "CVE-2021-44228", "vulnStatus": "Analyzed", "metrics": {}}
    report = build_report(record, "CVE-2021-44228", 4)
    assert report["decision"] == "insufficient_data"

def test_build_report_invalid_score():
    record = {
        "id": "CVE-2021-44228",
        "vulnStatus": "Analyzed",
        "metrics": {
            "cvssMetricV31": [{"type": "Primary", "cvssData": {"baseScore": 11.0, "userInteraction": "NONE"}}]
        }
    }
    with pytest.raises(TypeError, match="baseScore must be a number between 0 and 10"):
        build_report(record, "CVE-2021-44228", 4)
