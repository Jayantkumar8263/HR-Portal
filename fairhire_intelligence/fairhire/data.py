from __future__ import annotations
import numpy as np
import pandas as pd

def make_synthetic_data(n: int = 1500, bias_strength: float = 0.6, seed: int = 42) -> pd.DataFrame:
    """Create reproducible demo data. Bias is a controlled score penalty, not real-world evidence."""
    if n < 100:
        raise ValueError("n must be at least 100.")
    if not 0 <= bias_strength <= 2:
        raise ValueError("bias_strength must be between 0 and 2.")
    rng = np.random.default_rng(seed)
    gender = rng.choice(["Man", "Woman"], n, p=[0.52, 0.48])
    age = np.clip(rng.normal(35, 8, n).round(), 21, 60).astype(int)
    age_band = pd.cut(age, [20, 30, 40, 50, 61], labels=["21-30","31-40","41-50","51-60"]).astype(str)
    education = rng.choice(["Bachelor", "Master", "PhD"], n, p=[.62,.30,.08])
    experience = np.clip((age - 21) * rng.uniform(.25,.65,n), 0, 35).round(1)
    skills = np.clip(rng.normal(6.5,1.7,n),1,10).round(1)
    test = np.clip(rng.normal(55 + 4*skills,12,n),0,100).round(1)
    interview = np.clip(rng.normal(58 + 3.1*skills,13,n),0,100).round(1)
    edu = pd.Series(education).map({"Bachelor":0.0,"Master":0.35,"PhD":0.55}).to_numpy()
    merit = .20*skills + .025*test + .02*interview + .035*experience + edu
    adjusted = merit - bias_strength*(gender == "Woman")
    p = 1/(1+np.exp(-2.2*(adjusted - np.median(merit))))
    hired = rng.binomial(1,p)
    return pd.DataFrame({
        "candidate_ref":[f"DEMO-{i:05d}" for i in range(n)], "age":age,
        "age_band":age_band, "gender":gender, "education":education,
        "experience_years":experience, "skills_score":skills,
        "test_score":test, "interview_score":interview, "actual_hired":hired
    })

def validate_binary(series: pd.Series, name: str) -> pd.Series:
    if series.isna().any():
        raise ValueError(f"{name} contains missing values.")
    vals = list(pd.unique(series))
    if len(vals) != 2:
        raise ValueError(f"{name} must contain exactly two classes; found {len(vals)}.")
    if set(vals) == {0,1} or set(vals) == {False,True}:
        return series.astype(int)
    mapping = {v:i for i,v in enumerate(sorted(vals,key=lambda x:str(x)))}
    return series.map(mapping).astype(int)

def validate_audit_frame(df: pd.DataFrame, target_col: str, prediction_col: str, protected_col: str) -> tuple[pd.Series,pd.Series]:
    if df.empty:
        raise ValueError("Uploaded dataset is empty.")
    for col in [target_col,prediction_col,protected_col]:
        if col not in df.columns:
            raise ValueError(f"Required column '{col}' does not exist.")
        if df[col].isna().any():
            raise ValueError(f"Required column '{col}' contains missing values.")
    y = validate_binary(df[target_col], target_col)
    pred = validate_binary(df[prediction_col], prediction_col)
    if df[protected_col].nunique() < 2:
        raise ValueError("Protected attribute must contain at least two groups.")
    return y,pred
