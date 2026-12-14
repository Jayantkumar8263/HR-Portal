import pandas as pd, pytest
from fairhire.data import make_synthetic_data,validate_audit_frame
def test_synthetic_schema():
    d=make_synthetic_data(200,.4,1)
    assert len(d)==200 and set(d.actual_hired.unique())<={0,1}
def test_validate_frame():
    d=pd.DataFrame({"y":[0,1,0,1],"p":[0,1,1,0],"g":["a","a","b","b"]})
    y,p=validate_audit_frame(d,"y","p","g")
    assert list(y)==[0,1,0,1]
def test_missing_rejected():
    d=pd.DataFrame({"y":[0,1,None,1],"p":[0,1,0,1],"g":["a","a","b","b"]})
    with pytest.raises(ValueError): validate_audit_frame(d,"y","p","g")
