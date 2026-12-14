from __future__ import annotations
import pandas as pd
from .data import validate_audit_frame
from .metrics import audit_results, group_metrics
from .reporting import create_report
from .store import save_audit

def audit_dataframe(df,target_col,prediction_col,protected_col,intersection_col=None,db_path="reports/fairhire_history.sqlite3"):
    y,pred=validate_audit_frame(df,target_col,prediction_col,protected_col)
    groups=df[protected_col].astype(str).to_numpy()
    result=audit_results(y.to_numpy(),pred.to_numpy(),groups)
    intersection=None
    if intersection_col:
        if intersection_col not in df: raise ValueError(f"Intersection column '{intersection_col}' not found.")
        if df[intersection_col].isna().any(): raise ValueError("Intersection column contains missing values.")
        ix=(df[protected_col].astype(str)+" × "+df[intersection_col].astype(str)).to_numpy()
        result["intersection_table"]=group_metrics(y,pred,ix)
    report=create_report(df,target_col,prediction_col,protected_col,result)
    audit_id=save_audit(report["dataset_sha256"],len(df),protected_col,
        {"fairness_summary":result["summary"],"flags":result["flags"]},db_path=db_path)
    return result,report,audit_id
