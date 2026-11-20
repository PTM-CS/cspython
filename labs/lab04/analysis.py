def extract_record(payload, cve_id):  #витягує запис переіряє чи дані це словник
    if not isinstance(payload, dict):
        raise TypeError("Payload must be a dictionary")
    
    vulnerabilities = payload.get("vulnerabilities")
    if not isinstance(vulnerabilities, list):
        raise TypeError("vulnerabilities must be a list")
        
    if len(vulnerabilities) == 0: # чи порожній
        return None
        
    if len(vulnerabilities) > 1:
        raise TypeError("Expected at most one vulnerability record")
        
    record = vulnerabilities[0]
    if not isinstance(record, dict) or "cve" not in record:
        raise TypeError("Invalid vulnerability record structure")
        
    cve_data = record["cve"]
    if not isinstance(cve_data, dict) or cve_data.get("id") != cve_id:
        raise TypeError("CVE ID mismatch or invalid structure")
        
    return cve_data

def build_report(record, cve_id, variant): #звіт
    threshold = 8.0
    field = "userInteraction"
    expected = "NONE"
    
    rule = {"threshold": threshold, "field": field, "expected": expected}
    
    report = {
        "cve_id": cve_id,
        "variant": variant,
        "description": None,
        "vuln_status": None,
        "cvss_version": None,
        "score": None,
        "score_source": None,
        "vector": None,
        "rule": rule,
        "observed": None,
        "decision": "not_found"
    }
    
    if record is None:
        return report

    vuln_status = record.get("vulnStatus")
    if vuln_status is not None and (
        not isinstance(vuln_status, str) or not vuln_status
    ):
        raise TypeError("vulnStatus must be a non-empty string")
    
    report["vuln_status"] = vuln_status
    
    descriptions = record.get("descriptions")
    if descriptions is not None:
        if not isinstance(descriptions, list):
            raise TypeError("descriptions must be a list")
        for desc in descriptions:
            if isinstance(desc, dict) and desc.get("lang") == "en" and desc.get("value"):
                report["description"] = desc.get("value")
                break
    
    if vuln_status == "Rejected":
        report["decision"] = "rejected"
        return report
        
    if vuln_status is None:
        report["decision"] = "insufficient_data"
        return report
        
    metrics = record.get("metrics")
    if metrics is None:
        report["decision"] = "insufficient_data"
        return report
        
    if not isinstance(metrics, dict):
        raise TypeError("metrics must be a dictionary")
        
    cvss_metrics = metrics.get("cvssMetricV31")
    if not cvss_metrics:
        report["decision"] = "insufficient_data"
        return report
        
    if not isinstance(cvss_metrics, list):
        raise TypeError("cvssMetricV31 must be a list")
        
    selected_metric = None
    for metric in cvss_metrics:
        if not isinstance(metric, dict):
            raise TypeError("cvssMetricV31 elements must be dictionaries")
        if metric.get("type") == "Primary":
            selected_metric = metric
            break
    
    if selected_metric is None:
        selected_metric = cvss_metrics[0]
        
    cvss_data = selected_metric.get("cvssData")
    if not isinstance(cvss_data, dict):
        raise TypeError("cvssData must be a dictionary")
        
    base_score = cvss_data.get("baseScore")
    if base_score is None:
        report["decision"] = "insufficient_data"
        return report
    
    if not isinstance(base_score, (int, float)) or isinstance(base_score, bool) or not (0 <= base_score <= 10):
        raise TypeError("baseScore must be a number between 0 and 10")
        
    version = cvss_data.get("version")
    if version is not None:
        if version != "3.1":
            raise TypeError("version must be 3.1")
        report["cvss_version"] = version
        
    vector = cvss_data.get("vectorString")
    if vector is not None:
        if not isinstance(vector, str) or not vector:
            raise TypeError("vectorString must be a non-empty string")
        report["vector"] = vector
        
    source = selected_metric.get("source")
    if source is not None:
        if not isinstance(source, str) or not source:
            raise TypeError("source must be a non-empty string")
        report["score_source"] = source
        
    report["score"] = float(base_score)
    
    observed_val = cvss_data.get(field)
    if observed_val is None:
        report["decision"] = "insufficient_data"
        return report
        
    valid_user_interactions = ["NONE", "REQUIRED"]
    if observed_val not in valid_user_interactions:
        raise TypeError(f"Invalid userInteraction value: {observed_val}")
        
    report["observed"] = observed_val
    
    if report["score"] >= threshold and report["observed"] == expected:
        report["decision"] = "review"
    else:
        report["decision"] = "other"
        
    return report
