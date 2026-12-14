from __future__ import annotations
import pandas as pd
from sklearn.inspection import permutation_importance

def permutation_feature_importance(model,X,y,n_repeats=8,seed=11):
    """Model-agnostic feature importance on held-out raw columns."""
    result=permutation_importance(model,X,y,n_repeats=n_repeats,random_state=seed,scoring="roc_auc")
    table=pd.DataFrame({"feature":X.columns,"importance_mean":result.importances_mean,
                        "importance_std":result.importances_std})
    return table.sort_values("importance_mean",ascending=False).reset_index(drop=True)

def shap_summary(model,X,background_size=30,explain_size=30):
    """Optional model-agnostic SHAP. Kernel-based and intentionally capped for demo use."""
    try:
        import shap
    except ImportError as exc:
        raise RuntimeError("SHAP is not installed. Install it with: pip install shap") from exc
    background=X.sample(min(background_size,len(X)),random_state=1)
    sample=X.sample(min(explain_size,len(X)),random_state=2)
    explainer=shap.Explainer(lambda z:model.predict_proba(pd.DataFrame(z,columns=X.columns))[:,1],
                             background,algorithm="permutation")
    values=explainer(sample)
    return values,sample
