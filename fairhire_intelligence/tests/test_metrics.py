import numpy as np, pandas as pd
from fairhire.metrics import group_metrics,fairness_summary,audit_results,bootstrap_ratio
def test_group_metrics():
    y=np.array([1,0,1,0,1,0,0,0]); p=np.array([1,0,1,0,1,0,0,0]); g=np.array(["A"]*4+["B"]*4)
    t=group_metrics(y,p,g)
    assert t.loc["A","selection_rate"]==.5
    assert t.loc["B","selection_rate"]==.25
    assert fairness_summary(t)["impact_ratios"]["B"]==.5
def test_audit_results_has_ci_and_tests():
    y=np.array([1,0]*100); p=np.array([1,1,0,0]*50); g=np.array(["A"]*100+["B"]*100)
    r=audit_results(y,p,g,n_boot=100)
    assert "B" in r["confidence_intervals"]
    assert len(r["significance_tests"])==1
def test_bootstrap_order():
    y=np.array([1]*40+[1]*20+[0]*20); g=np.array(["A"]*40+["B"]*40)
    lo,hi=bootstrap_ratio(y,g,"B","A",n_boot=100)
    assert lo<=hi
