from __future__ import annotations
import numpy as np
import pandas as pd
from scipy.stats import chi2_contingency, fisher_exact
from statsmodels.stats.multitest import multipletests
from sklearn.metrics import confusion_matrix

def group_metrics(y_true, y_pred, groups) -> pd.DataFrame:
    y_true,y_pred,groups = map(np.asarray,(y_true,y_pred,groups))
    if not (len(y_true)==len(y_pred)==len(groups)):
        raise ValueError("Inputs must have equal lengths.")
    rows=[]
    for g in pd.unique(groups):
        m=groups==g
        tn,fp,fn,tp=confusion_matrix(y_true[m],y_pred[m],labels=[0,1]).ravel()
        pos=tp+fn; neg=tn+fp
        rows.append({
            "group":str(g),"n":int(m.sum()),
            "selection_rate":float(y_pred[m].mean()),
            "tpr":float(tp/pos) if pos else np.nan,
            "fpr":float(fp/neg) if neg else np.nan,
            "fnr":float(fn/pos) if pos else np.nan,
            "ppv":float(tp/(tp+fp)) if tp+fp else np.nan,
            "tp":int(tp),"fp":int(fp),"tn":int(tn),"fn":int(fn)
        })
    return pd.DataFrame(rows).set_index("group")

def fairness_summary(table: pd.DataFrame) -> dict:
    sr=table.selection_rate
    max_sr=float(sr.max())
    ratios=sr/max_sr if max_sr>0 else sr*np.nan
    return {
        "impact_ratios":ratios.to_dict(),
        "demographic_parity_difference":float(sr.max()-sr.min()),
        "equal_opportunity_difference":float(table.tpr.max()-table.tpr.min()) if table.tpr.notna().any() else None,
        "equalized_odds_tpr_gap":float(table.tpr.max()-table.tpr.min()) if table.tpr.notna().any() else None,
        "equalized_odds_fpr_gap":float(table.fpr.max()-table.fpr.min()) if table.fpr.notna().any() else None,
        "false_negative_rate_gap":float(table.fnr.max()-table.fnr.min()) if table.fnr.notna().any() else None,
        "ppv_gap":float(table.ppv.max()-table.ppv.min()) if table.ppv.notna().any() else None
    }

def bootstrap_ratio(y_pred, groups, group, reference, n_boot=1500, seed=7):
    y_pred=np.asarray(y_pred); groups=np.asarray(groups)
    a=np.flatnonzero(groups==group); b=np.flatnonzero(groups==reference)
    if not len(a) or not len(b): raise ValueError("Both groups must be present.")
    rng=np.random.default_rng(seed); values=[]
    for _ in range(n_boot):
        ra=y_pred[rng.choice(a,len(a),replace=True)].mean()
        rb=y_pred[rng.choice(b,len(b),replace=True)].mean()
        if rb>0: values.append(ra/rb)
    if not values: return [None,None]
    return [float(x) for x in np.percentile(values,[2.5,97.5])]

def compare_selection_rates(y_pred, groups, reference):
    y_pred=np.asarray(y_pred); groups=np.asarray(groups)
    records=[]
    for g in pd.unique(groups):
        if str(g)==str(reference): continue
        a=y_pred[groups==g]; b=y_pred[groups==reference]
        table=np.array([[int(a.sum()),int((a==0).sum())],[int(b.sum()),int((b==0).sum())]])
        if (table<5).any():
            _,p=fisher_exact(table); method="Fisher exact"
        else:
            _,p,_,_=chi2_contingency(table,correction=False); method="Chi-square"
        records.append({"group":str(g),"reference":str(reference),"method":method,"p_value":float(p)})
    if records:
        _,adj,_,_=multipletests([r["p_value"] for r in records],method="fdr_bh")
        for r,p in zip(records,adj): r["p_adjusted_bh"]=float(p)
    return records

def audit_results(y_true,y_pred,groups,n_boot=1500,seed=7):
    table=group_metrics(y_true,y_pred,groups)
    summary=fairness_summary(table)
    reference=table.selection_rate.idxmax()
    intervals={}
    for g in table.index:
        if g!=reference:
            intervals[g]=bootstrap_ratio(y_pred,groups,g,reference,n_boot=n_boot,seed=seed)
    tests=compare_selection_rates(y_pred,groups,reference)
    flags=[]
    for g,ratio in summary["impact_ratios"].items():
        ci=intervals.get(g)
        flags.append({
            "group":g,"impact_ratio":float(ratio),
            "point_estimate_below_0_80":bool(ratio<.80),
            "ci_entirely_below_0_80":bool(ci and ci[1] is not None and ci[1]<.80),
            "small_sample_warning":bool(table.loc[g,"n"]<30)
        })
    return {"table":table,"summary":summary,"reference_group":reference,
            "confidence_intervals":intervals,"significance_tests":tests,"flags":flags}
