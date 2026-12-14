# FairHire Intelligence

A modular Responsible-AI auditing prototype for evaluating group-level disparities in automated hiring decisions.

## Important scope statement
This is an engineering/academic prototype, **not** a certified compliance product, legal opinion, or proof of discrimination. Metrics identify patterns requiring human investigation. Do not upload real applicant personal data without organizational authorization, privacy review, access controls, retention rules, and security assessment.

## Capabilities
- Two audit modes: (1) external model predictions/scores, and (2) train a baseline model for demonstration.
- Dataset validation and configurable target, prediction, protected-attribute and optional intersection columns.
- Selection rates, disparate-impact ratios, demographic-parity difference, TPR/FPR, equal-opportunity and equalized-odds gaps, precision/PPV and false-negative rates.
- Bootstrap confidence intervals, Fisher exact/chi-square tests and Benjamini-Hochberg correction for multiple comparisons.
- Intersectional analysis and small-cell warnings.
- Proxy leakage diagnostic (cross-validated ROC-AUC for binary protected attributes; accuracy for multiclass).
- Counterfactual sensitivity diagnostic for binary protected attributes when a model and valid feature mapping are available.
- Optional Fairlearn mitigation experiment (Exponentiated Gradient / Demographic Parity), exposed in the dashboard when Fairlearn is installed.
- Model-agnostic permutation feature importance and optional capped SHAP analysis module.
- Basic numeric feature drift (PSI) between reference and current datasets, with dashboard snapshot comparison.
- SQLite audit history, SHA-256 dataset fingerprint, JSON and PDF reports.
- FastAPI service and Streamlit interface.

## Quick start (Windows PowerShell)
```powershell
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
streamlit run dashboard.py
```
Open the URL printed by Streamlit, normally http://localhost:8501.

## Quick start (macOS/Linux)
```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
cp .env.example .env
streamlit run dashboard.py
```

## API
In a second terminal:
```bash
uvicorn api:app --reload --port 8000
```
- `GET /health`
- `POST /audit` with CSV multipart upload and form fields: `target_col`, `protected_col`, `prediction_col` (external prediction mode), optional `intersection_col`.
- If `FAIRHIRE_API_KEY` is set, send header `X-API-Key: <key>`.

Example:
```bash
curl -X POST http://127.0.0.1:8000/audit \
  -H "X-API-Key: replace-with-a-long-random-secret" \
  -F "file=@data/sample_external_predictions.csv" \
  -F "target_col=actual_hired" -F "protected_col=gender" \
  -F "prediction_col=predicted_hired" -F "intersection_col=age_band"
```

## Tests
```bash
pytest -q
```

## External audit CSV schema
One row per candidate/decision. At minimum:
- `actual` / target: ground-truth outcome (binary).
- `prediction`: model decision (binary), OR `score`: probability/score with a configured threshold.
- `protected_attribute`: e.g. gender or age band.
Optional: other features for proxy and drift diagnostics. Do not include direct identifiers unless needed and authorized.

For the dashboard's external audit mode, select the actual outcome, prediction, and protected columns. The dashboard validates two-class binary labels and rejects missing values in required columns.

## Metric definitions
- Selection rate: mean of predicted positive decisions in a group.
- Impact ratio: group selection rate divided by the maximum group selection rate.
- Demographic parity difference: max selection rate minus min selection rate.
- TPR: TP/(TP+FN); FPR: FP/(FP+TN); FNR: FN/(TP+FN).
- Equal opportunity difference: max TPR minus min TPR.
- Equalized odds gaps: TPR gap and FPR gap.
- PPV: TP/(TP+FP).
- Bootstrap interval: percentile interval for the group-to-reference selection-rate ratio.
- p-values are adjusted using Benjamini-Hochberg when multiple group comparisons are made.

## Interpretation cautions
- The 0.80 four-fifths ratio is a screening heuristic used in some US employment contexts, not a universal legal test or automatic proof of unlawful discrimination.
- Fairness definitions can conflict. Choose metrics based on the use case and stakeholder/legal context.
- Small groups produce unstable estimates; suppress or carefully review small cells.
- Statistical significance is not practical significance, causation, intent, or a legal conclusion.
- Proxy predictability means other features encode information about a protected attribute; it does not prove the audited model relied on that information.
- Counterfactual swaps are only meaningful if the hypothetical change is coherent. Holding every other variable fixed can be unrealistic.
- UCI Adult is an income benchmark, not a hiring dataset. Do not present it as hiring ground truth.

## Security and production hardening still required
Before real organizational use: SSO/OIDC, authorization and tenant isolation, encryption in transit/at rest, secrets manager, malware scanning and file-size limits, PII minimization, retention/deletion policy, immutable audit logging, database migrations/backups, rate limiting, monitoring, threat modeling, accessibility review, legal review, and independent validation.
