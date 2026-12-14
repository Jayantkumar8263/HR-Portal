import pandas as pd
from fairhire.service import audit_dataframe
def test_end_to_end_audit(tmp_path):
    d=pd.read_csv("data/sample_external_predictions.csv")
    result,report,audit_id=audit_dataframe(d,"actual_hired","predicted_hired","gender","age_band",str(tmp_path/"history.sqlite3"))
    assert audit_id==1
    assert len(result["table"])==2
    assert "dataset_sha256" in report
    assert "intersection_table" in result
