import pandas as pd
from fairhire.service import audit_dataframe
from fairhire.reporting import save_pdf,save_json
def test_reports_create(tmp_path):
    d=pd.read_csv("data/sample_external_predictions.csv")
    _,report,_=audit_dataframe(d,"actual_hired","predicted_hired","gender",db_path=str(tmp_path/"db.sqlite"))
    j=save_json(report,str(tmp_path/"audit.json"))
    p=save_pdf(report,str(tmp_path/"audit.pdf"))
    assert j.stat().st_size>100
    assert p.stat().st_size>500
