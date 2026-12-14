from __future__ import annotations
import streamlit as st
import pandas as pd
import plotly.express as px
from fairhire.data import make_synthetic_data
from fairhire.service import audit_dataframe
from fairhire.reporting import save_json,save_pdf
from fairhire.store import list_audits
from fairhire.modeling import train_baseline
from fairhire.diagnostics import proxy_diagnostic

st.set_page_config(page_title="FairHire Intelligence",page_icon="⚖️",layout="wide")
st.title("⚖️ FairHire Intelligence")
st.caption("Responsible-AI hiring audit prototype | Measure disparities, inspect uncertainty, keep humans accountable.")
st.warning("Educational prototype only. Results are screening signals, not legal conclusions or proof of discrimination. Do not upload real applicant data without authorization and privacy/security review.")

with st.sidebar:
    st.header("Data source")
    mode=st.radio("Choose mode",["External model predictions","Generate demo dataset","Train baseline model"])
    if mode=="Generate demo dataset":
        n=st.slider("Demo records",300,5000,1500,100)
        bias=st.slider("Injected score penalty",0.0,1.5,0.6,0.1)
        df=make_synthetic_data(n,bias,42)
    elif mode=="External model predictions":
        up=st.file_uploader("Upload CSV",type=["csv"])
        if up is None:
            st.info("Upload a CSV with actual labels, predicted decisions and a protected attribute.")
            st.stop()
        try: df=pd.read_csv(up)
        except Exception as e: st.error(f"Could not read CSV: {e}"); st.stop()
    else:
        df=make_synthetic_data(1500,0.6,42)
        st.info("Demo baseline mode uses synthetic data. It trains Logistic Regression for demonstration.")
    st.header("Audit configuration")
    cols=df.columns.tolist()
    target_default="actual_hired" if "actual_hired" in cols else cols[-1]
    target=st.selectbox("Actual outcome",cols,index=cols.index(target_default))
    pred_default="predicted_hired" if "predicted_hired" in cols else None
    pred_opts=["(Train baseline model)"]+cols
    pred=st.selectbox("Predicted decision",pred_opts,index=(pred_opts.index(pred_default) if pred_default else 0))
    protected_default="gender" if "gender" in cols else cols[0]
    protected=st.selectbox("Protected attribute",cols,index=cols.index(protected_default))
    ix_opts=["(None)"]+cols
    ix_default=ix_opts.index("age_band") if "age_band" in ix_opts else 0
    ix=st.selectbox("Optional intersection attribute",ix_opts,index=ix_default)

st.subheader("Dataset preview")
st.write(f"{len(df):,} rows × {len(df.columns)} columns")
st.dataframe(df.head(15),use_container_width=True)

model_metrics={}
if pred=="(Train baseline model)":
    try:
        trained=train_baseline(df,target,protected,exclude_cols=["candidate_ref"])
        audit_df=df.loc[trained["X_test"].index].copy()
        audit_df["_actual"]=trained["y_test"].values
        audit_df["_predicted"]=trained["pred"]
        target_col,pred_col="_actual","_predicted"
        model_metrics=trained["metrics"]
        st.subheader("Baseline model performance")
        cols_m=st.columns(5)
        for c,(k,v) in zip(cols_m,model_metrics.items()): c.metric(k.upper(),f"{v:.3f}")
    except Exception as e: st.error(f"Model training failed: {e}"); st.stop()
else:
    audit_df=df.copy(); target_col=target; pred_col=pred
    if pred_col=="(Train baseline model)": st.stop()

try:
    result,report,audit_id=audit_dataframe(audit_df,target_col,pred_col,protected, None if ix=="(None)" else ix)
except Exception as e:
    st.error(f"Audit could not run: {e}")
    st.info("Check that actual outcome and predicted decision each contain exactly two classes, with no missing values.")
    st.stop()

st.subheader("Fairness overview")
summary=result["summary"]
m1,m2,m3,m4=st.columns(4)
m1.metric("Demographic parity gap",f"{summary['demographic_parity_difference']:.3f}")
m2.metric("Equal opportunity gap",f"{summary['equal_opportunity_difference']:.3f}" if summary["equal_opportunity_difference"] is not None else "N/A")
m3.metric("Equalized odds TPR gap",f"{summary['equalized_odds_tpr_gap']:.3f}" if summary["equalized_odds_tpr_gap"] is not None else "N/A")
m4.metric("Audit ID",str(audit_id))
table=result["table"].reset_index()
st.dataframe(table,use_container_width=True)
fig=px.bar(table,x="group",y="selection_rate",title="Selection rate by group",range_y=[0,1],text_auto=".2f")
st.plotly_chart(fig,use_container_width=True)

st.subheader("Impact ratios and uncertainty")
ci_rows=[]
for f in result["flags"]:
    ci=result["confidence_intervals"].get(f["group"])
    ci_rows.append({"group":f["group"],"impact_ratio":f["impact_ratio"],
      "95% CI lower":ci[0] if ci else None,"95% CI upper":ci[1] if ci else None,
      "point < 0.80":f["point_estimate_below_0_80"],
      "CI entirely < 0.80":f["ci_entirely_below_0_80"],
      "small group":f["small_sample_warning"]})
st.dataframe(pd.DataFrame(ci_rows),use_container_width=True)
if any(f["point_estimate_below_0_80"] for f in result["flags"]):
    st.warning("At least one group has an impact-ratio point estimate below 0.80. Treat this as a screening signal requiring investigation.")
else: st.success("No group has a point estimate below the configured 0.80 screening threshold. This does not prove fairness.")
st.caption("The 0.80 threshold is a screening heuristic, not a universal legal standard. Review confidence intervals, sample sizes, adjusted p-values and context.")
st.subheader("Statistical comparisons")
st.dataframe(pd.DataFrame(result["significance_tests"]),use_container_width=True)

if "intersection_table" in result:
    st.subheader("Intersectional audit")
    st.dataframe(result["intersection_table"].reset_index(),use_container_width=True)
    st.caption("Small intersectional cells can produce unstable estimates. Do not interpret tiny groups without specialist review.")

st.subheader("Proxy leakage diagnostic")
if st.button("Run proxy diagnostic"):
    try:
        diag=proxy_diagnostic(df,protected,exclude_cols=[target,pred_col] if pred_col in df.columns else [target,"candidate_ref"])
        st.metric(f"Cross-validated {diag['metric']}",f"{diag['mean']:.3f} ± {diag['std']:.3f}")
        st.caption(diag["interpretation"])
    except Exception as e: st.error(f"Proxy diagnostic unavailable: {e}")

if mode=="Train baseline model":
    st.subheader("Model explainability")
    st.caption("Permutation importance measures how much predictive performance changes when a feature is shuffled. It is not causal attribution.")
    if st.button("Calculate permutation feature importance"):
        try:
            from fairhire.explainability import permutation_feature_importance
            imp=permutation_feature_importance(trained["model"],trained["X_test"],trained["y_test"])
            st.dataframe(imp,use_container_width=True)
            st.plotly_chart(px.bar(imp.head(15),x="importance_mean",y="feature",orientation="h",
                                   title="Permutation feature importance"),use_container_width=True)
        except Exception as e: st.error(f"Feature importance failed: {e}")

    st.subheader("Counterfactual sensitivity diagnostic")
    st.caption("This experiment intentionally trains a separate model with the protected attribute included. It measures prediction sensitivity to a group swap; it is not a causal or legal conclusion.")
    if st.button("Run protected-attribute sensitivity test"):
        try:
            from fairhire.modeling import train_baseline
            from fairhire.diagnostics import counterfactual_flip_rate
            cf=train_baseline(df,target,protected,exclude_cols=["candidate_ref"],include_protected=True)
            vals=list(df[protected].dropna().unique())
            if len(vals)!=2: raise ValueError("This demonstration currently requires exactly two protected groups.")
            flip=counterfactual_flip_rate(cf["model"],cf["X_test"],protected,{vals[0]:vals[1],vals[1]:vals[0]})
            st.metric("Prediction flip rate after swapping group",f"{flip:.1%}")
        except Exception as e: st.error(f"Counterfactual test unavailable: {e}")

    st.subheader("Experimental mitigation")
    st.caption("Fairlearn is optional. Mitigation can improve one fairness criterion while worsening another.")
    if st.button("Run Fairlearn demographic-parity mitigation"):
        try:
            from fairhire.mitigation import fairlearn_demographic_parity
            from fairhire.metrics import group_metrics,fairness_summary
            Xtr=trained["model"].named_steps["prep"].transform(trained["X_train"])
            Xte=trained["model"].named_steps["prep"].transform(trained["X_test"])
            sens=df.loc[trained["X_train"].index,protected].astype(str).to_numpy()
            _,mit_pred=fairlearn_demographic_parity(Xtr,trained["y_train"],Xte,sens)
            before=group_metrics(trained["y_test"],trained["pred"],df.loc[trained["X_test"].index,protected].astype(str))
            after=group_metrics(trained["y_test"],mit_pred,df.loc[trained["X_test"].index,protected].astype(str))
            st.write("Before mitigation"); st.dataframe(before,use_container_width=True)
            st.write("After mitigation"); st.dataframe(after,use_container_width=True)
            from sklearn.metrics import accuracy_score
            st.metric("Mitigated accuracy",f"{accuracy_score(trained['y_test'],mit_pred):.3f}")
            st.json(fairness_summary(after))
        except Exception as e: st.error(f"Mitigation could not run: {e}")

st.subheader("Dataset drift snapshot")
st.caption("Upload a reference-period CSV to compare numeric feature distributions with the current dataset. PSI is a distribution-shift signal, not a fairness metric.")
reference_upload=st.file_uploader("Optional reference dataset CSV",type=["csv"],key="reference_drift")
if reference_upload is not None:
    try:
        reference_df=pd.read_csv(reference_upload)
        numeric_common=[c for c in df.select_dtypes(include="number").columns if c in reference_df.select_dtypes(include="number").columns]
        if numeric_common:
            drift_col=st.selectbox("Numeric feature to compare",numeric_common)
            from fairhire.diagnostics import population_stability_index
            psi=population_stability_index(reference_df[drift_col],df[drift_col])
            st.metric(f"PSI — {drift_col}",f"{psi:.3f}")
            st.caption("Common rough interpretation: below 0.10 often considered limited shift, 0.10–0.25 moderate, above 0.25 larger shift. These are heuristics, not universal thresholds.")
        else:
            st.info("No shared numeric columns were found.")
    except Exception as e: st.error(f"Drift comparison failed: {e}")

st.subheader("Reports")
json_bytes=__import__("json").dumps(report,indent=2,default=str).encode()
st.download_button("Download JSON report",json_bytes,"fairhire_audit.json","application/json")
if st.button("Generate PDF report"):
    p=save_pdf(report)
    st.download_button("Download PDF report",p.read_bytes(),"fairhire_audit.pdf","application/pdf")
with st.expander("Recent audit history"):
    st.dataframe(pd.DataFrame(list_audits()),use_container_width=True)

st.divider()
st.caption("FairHire Intelligence v1.0 | Human review required | No automatic hiring decisions.")
