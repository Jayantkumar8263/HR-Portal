from __future__ import annotations
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import OneHotEncoder,StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score,precision_score,recall_score,f1_score,roc_auc_score

def build_pipeline(X):
    cat=X.select_dtypes(include=["object","category","bool"]).columns.tolist()
    num=[c for c in X.columns if c not in cat]
    transformers=[]
    if num: transformers.append(("num",Pipeline([("impute",SimpleImputer(strategy="median")),("scale",StandardScaler())]),num))
    if cat: transformers.append(("cat",Pipeline([("impute",SimpleImputer(strategy="most_frequent")),("ohe",OneHotEncoder(handle_unknown="ignore"))]),cat))
    return Pipeline([("prep",ColumnTransformer(transformers)),("model",LogisticRegression(max_iter=1500))])

def train_baseline(df,target_col,protected_col,exclude_cols=None,include_protected=False,seed=42):
    excluded=set(exclude_cols or [])|{target_col}
    if not include_protected: excluded.add(protected_col)
    X=df.drop(columns=list(excluded),errors="ignore")
    y=df[target_col].astype(int)
    Xtr,Xte,ytr,yte=train_test_split(X,y,test_size=.25,random_state=seed,stratify=y)
    model=build_pipeline(Xtr); model.fit(Xtr,ytr)
    pred=model.predict(Xte); scores=model.predict_proba(Xte)[:,1]
    metrics={"accuracy":float(accuracy_score(yte,pred)),
             "precision":float(precision_score(yte,pred,zero_division=0)),
             "recall":float(recall_score(yte,pred,zero_division=0)),
             "f1":float(f1_score(yte,pred,zero_division=0)),
             "roc_auc":float(roc_auc_score(yte,scores))}
    return {"model":model,"X_train":Xtr,"X_test":Xte,"y_train":ytr,"y_test":yte,
            "pred":pred,"scores":scores,"metrics":metrics}
