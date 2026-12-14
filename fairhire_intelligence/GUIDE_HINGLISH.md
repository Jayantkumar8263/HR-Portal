# FairHire Intelligence — Complete Setup & Hinglish Project Guide

## 1. Project kya hai?

FairHire Intelligence ek Responsible AI auditing platform hai. Iska kaam hiring decision automatically lena nahi hai. Iska kaam kisi hiring ML model ke decisions ko audit karna hai aur dekhna hai ki kya different demographic groups ke outcomes mein measurable disparity hai.

Example:
- Group A selection rate = 40%
- Group B selection rate = 28%
- Impact ratio = 28/40 = 0.70

0.70 ek screening signal hai. Iska matlab automatic legal discrimination prove hona nahi hai. Human investigation zaroori hai.

## 2. Problem statement

Hiring companies large number of resumes ko shortlist karne ke liye automated systems use kar sakti hain. Agar training data ya model behaviour mein historical patterns ya proxy features ka effect ho, to different demographic groups ke selection outcomes alag ho sakte hain. Aggregate accuracy is disparity ko hide kar sakti hai.

**Problem:** Aisa modular audit framework banana jo existing model predictions ko evaluate kare, group-wise fairness metrics calculate kare, uncertainty aur sample-size limitations dikhaye, intersectional disparities inspect kare, optional mitigation compare kare aur reproducible audit records save kare.

## 3. System ke do main modes

### Mode A — External Model Audit
Company ya researcher CSV upload karta hai jisme:
- actual outcome (ground truth)
- model prediction (0/1)
- protected attribute (gender, age group, etc.)
- optional intersection feature

FairHire model ko retrain kiye bina predictions audit karta hai. Ye mode model-agnostic auditing ka core hai.

### Mode B — Train Baseline Model
Demo ke liye FairHire synthetic dataset par Logistic Regression train karta hai. Is mode se model performance, permutation feature importance, counterfactual sensitivity experiment aur optional Fairlearn mitigation demonstrate kar sakte hain.

## 4. Architecture

1. Streamlit frontend: user data upload/configure karta hai aur charts dekhta hai.
2. FastAPI backend: programmatic `/audit` endpoint deta hai.
3. Data validation: required columns, missing values aur binary classes validate hoti hain.
4. Metrics engine: selection rate, impact ratio, TPR, FPR, FNR, PPV aur fairness gaps calculate karta hai.
5. Statistical engine: bootstrap confidence interval, Fisher/chi-square test aur Benjamini-Hochberg correction.
6. Diagnostics: proxy predictability, counterfactual sensitivity, feature importance aur numeric PSI drift.
7. Mitigation: optional Fairlearn Exponentiated Gradient with Demographic Parity.
8. Storage: SQLite mein audit metadata/history.
9. Reporting: JSON/PDF report with SHA-256 dataset fingerprint.

## 5. Windows setup

### Step 1 — ZIP extract karo
`fairhire_intelligence.zip` ko extract karo.

### Step 2 — VS Code
Extracted `fairhire_intelligence` folder VS Code mein open karo.

### Step 3 — Virtual environment
Terminal mein:
```powershell
py -3.11 -m venv .venv
```
Python 3.11 recommended hai. Python 3.12/3.13 par bhi dependencies compatible ho sakti hain, lekin package availability check karna.

### Step 4 — Activate
```powershell
.venv\Scripts\Activate.ps1
```
Agar PowerShell execution policy error aaye, current terminal ke liye:
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.venv\Scripts\Activate.ps1
```

### Step 5 — Install
```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```
Fairlearn/SHAP optional advanced features hain. Agar inki installation fail ho, core external auditing, metrics aur reports phir bhi chal sakte hain. Fairlearn mitigation button tabhi chalega jab fairlearn install ho.

### Step 6 — Dashboard
```powershell
streamlit run dashboard.py
```
Browser mein `http://localhost:8501` open karo.

### Step 7 — API (optional)
Naya terminal open karo, same environment activate karo:
```powershell
uvicorn api:app --reload --port 8000
```
Health check: `http://127.0.0.1:8000/health`
API docs: `http://127.0.0.1:8000/docs`

## 6. API security

`.env.example` ko `.env` copy karke strong `FAIRHIRE_API_KEY` set karo. App ko `.env` automatically load karne ke liye production dotenv loader configured nahi hai; API start karne se pehle environment variable set karo, ya `python-dotenv` add karke load karo.

PowerShell example:
```powershell
$env:FAIRHIRE_API_KEY="your-long-random-secret"
uvicorn api:app --reload --port 8000
```
Request mein `X-API-Key` header bhejo. Local academic demo mein API ko internet par expose mat karo.

## 7. Sample data kaise test karein?

Dashboard mein:
- External Model Predictions choose karo.
- `data/sample_external_predictions.csv` upload karo.
- Actual outcome = `actual_hired`
- Predicted decision = `predicted_hired`
- Protected attribute = `gender`
- Intersection = `age_band`

Audit output mein group selection rate, impact ratio, TPR/FPR, confidence intervals aur significance tests dekho.

Demo data mode mein synthetic bias strength slider change karo. Ye controlled demonstration hai, real-world hiring evidence nahi.

## 8. Tests run karo

```powershell
pytest -q
```
Tests metric calculations, bootstrap output, data validation aur end-to-end service audit cover karte hain.

## 9. Important concepts Hinglish mein

### Selection Rate
Kisi group ke total candidates mein se kitne candidates ko model ne select kiya.
Formula: selected predictions / total candidates.

### Disparate Impact Ratio
Kisi group ka selection rate divided by highest group selection rate.
Agar ratio 0.80 se kam hai, to further review ka signal ho sakta hai. Ye automatic legal verdict nahi hai.

### TPR / Equal Opportunity
Jo candidates actual mein positive/qualified the, unmein se model ne kitnon ko correctly select kiya.
TPR = TP / (TP + FN).

### FPR
Jo candidates actual mein negative/unqualified the, unmein se kitnon ko galti se select kiya.
FPR = FP / (FP + TN).

### Equalized Odds
Groups ke TPR aur FPR dono mein differences compare karta hai.

### Confidence Interval
Metric ka uncertainty range. Sirf point estimate dekhna enough nahi, especially jab sample size chhota ho.

### P-value
Statistical test ka result. Small p-value data ke under equal selection rates ke against evidence de sakti hai; ye effect ka size, causation ya discrimination prove nahi karti.

### Intersectional audit
Gender aur age ko separately dekhne se hidden pattern miss ho sakta hai. Gender × Age group jaisi combined categories inspect karte hain. Chhote groups ko caution ke saath interpret karo.

### Proxy detection
Protected attribute hata dene ke baad bhi baaki features us attribute ko predict kar sakte hain. High ROC-AUC/accuracy proxy information ka signal hai, proof nahi ki decision model ne unfairly use kiya.

### Counterfactual sensitivity
Same candidate ke baaki features same rakhkar protected value swap karte hain aur prediction change rate dekhte hain. Ye diagnostic hai; real-world counterfactual hamesha valid nahi hota.

### Mitigation
Fairlearn method model predictions ko fairness constraint ke under adjust karne ka experiment karta hai. Accuracy aur dusre fairness metrics worsen ho sakte hain; before/after comparison mandatory hai.

### Drift / PSI
Dashboard mein optional reference CSV upload karke current dataset ke numeric feature distributions compare kar sakte ho. PSI input distribution shift ka signal hai; fairness drift ka complete substitute nahi. Ye abhi manual snapshot comparison hai, scheduled continuous monitoring nahi.

## 10. Viva mein project kaise explain karna hai?

"FairHire Intelligence is a model-agnostic Responsible AI auditing prototype for hiring decisions. It accepts either externally generated model predictions or a baseline model workflow. It computes group-wise selection and error metrics, reports uncertainty through bootstrap confidence intervals, adjusts multiple statistical comparisons, and supports intersectional analysis. It also includes proxy diagnostics, counterfactual sensitivity experiments, optional mitigation, audit history and reproducible reports. The system does not make hiring decisions or certify legal compliance; it supports human investigation."

## 11. Project limitations — examiner ko honestly batana

- Synthetic data controlled validation ke liye hai, actual hiring evidence nahi.
- UCI Adult income benchmark ko hiring dataset kehna galat hoga.
- Fairness metrics mutually conflict kar sakte hain.
- Correlation/proxy predictability causation prove nahi karti.
- Small intersectional groups ke estimates unstable ho sakte hain.
- Fairlearn mitigation har scenario mein suitable nahi.
- Current SQLite/API security is local prototype level, enterprise deployment ready nahi.
- Continuous production monitoring, authentication/authorization, encrypted storage, access governance and legal review deploy karne se pehle zaroori hain.

## 12. Suggested next improvements

1. Add database migrations and role-based access control.
2. Add score-threshold analysis and fairness curves.
3. Add protected-class missingness and intersectional small-cell suppression.
4. Add model registry and model version comparison.
5. Add scheduled drift/fairness monitoring.
6. Add external independent validation datasets.
7. Add controlled LLM resume counterfactual experiments with repeated trials.
8. Conduct security, privacy, accessibility and legal review before real deployment.
