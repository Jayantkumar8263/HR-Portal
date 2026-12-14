from __future__ import annotations
import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedKFold,cross_val_score
from sklearn.ensemble import RandomForestClassifier
from .modeling import build_pipeline

def proxy_diagnostic(df,protected_col,exclude_cols=None):
    excluded=set(exclude_cols or [])|{protected_col}
    X=df.drop(columns=list(excluded),errors="ignore")
    y=df[protected_col]
    if y.nunique()<2: raise ValueError("Protected attribute needs at least two classes.")
    counts=y.value_counts()
    cv=min(5,int(counts.min()))
    if cv<2: raise ValueError("Not enough samples per protected class for cross-validation.")
    model=build_pipeline(X)
    scoring="roc_auc" if y.nunique()==2 else "accuracy"
    scores=cross_val_score(model,X,y,cv=StratifiedKFold(cv,shuffle=True,random_state=13),scoring=scoring)
    return {"metric":scoring,"mean":float(scores.mean()),"std":float(scores.std()),"folds":cv,
            "interpretation":"Predictability indicates proxy information may be present; it does not prove the audited decision model used it unfairly."}

def counterfactual_flip_rate(model,X,protected_col,mapping):
    if protected_col not in X: raise ValueError("Protected attribute is not a model feature.")
    changed=X.copy()
    changed[protected_col]=changed[protected_col].map(mapping).fillna(changed[protected_col])
    return float(np.mean(model.predict(X)!=model.predict(changed)))

def population_stability_index(reference,current,bins=10):
    """Numeric PSI; bins are defined from reference quantiles."""
    ref=pd.Series(reference).dropna().astype(float); cur=pd.Series(current).dropna().astype(float)
    if len(ref)==0 or len(cur)==0: raise ValueError("Both samples need non-null numeric values.")
    edges=np.unique(np.quantile(ref,np.linspace(0,1,bins+1)))
    if len(edges)<3: return 0.0
    edges[0]-=1e-9; edges[-1]+=1e-9
    rp=np.histogram(ref,bins=edges)[0]/len(ref)
    cp=np.histogram(cur,bins=edges)[0]/len(cur)
    rp=np.clip(rp,1e-6,None); cp=np.clip(cp,1e-6,None)
    return float(np.sum((cp-rp)*np.log(cp/rp)))
