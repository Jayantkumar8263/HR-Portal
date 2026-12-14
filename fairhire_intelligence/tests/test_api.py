import pandas as pd
from fastapi.testclient import TestClient
from api import app
def test_health():
    c=TestClient(app)
    assert c.get("/health").json()["status"]=="ok"
def test_api_audit():
    c=TestClient(app)
    d=pd.read_csv("data/sample_external_predictions.csv").to_csv(index=False).encode()
    r=c.post("/audit",files={"file":("sample.csv",d,"text/csv")},
      data={"target_col":"actual_hired","prediction_col":"predicted_hired","protected_col":"gender","intersection_col":"age_band"})
    assert r.status_code==200, r.text
    payload=r.json()
    assert payload["audit_id"]>0
    assert "fairness_summary" in payload["report"]
