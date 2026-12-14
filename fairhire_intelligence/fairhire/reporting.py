from __future__ import annotations
import hashlib,json
from datetime import datetime,timezone
from pathlib import Path
def dataframe_hash(df):
    return hashlib.sha256(df.to_csv(index=False).encode("utf-8")).hexdigest()
def create_report(df,target_col,pred_col,protected_col,audit,model_metrics=None,notes=None):
    t=audit["table"]
    return {"report_version":"1.0","generated_at_utc":datetime.now(timezone.utc).isoformat(),
      "dataset_sha256":dataframe_hash(df),"row_count":int(len(df)),
      "columns":{"target":target_col,"prediction":pred_col,"protected":protected_col},
      "model_metrics":model_metrics or {},"group_metrics":t.reset_index().to_dict(orient="records"),
      "fairness_summary":audit["summary"],"reference_group":audit["reference_group"],
      "confidence_intervals":audit["confidence_intervals"],"significance_tests":audit["significance_tests"],
      "screening_flags":audit["flags"],"notes":notes or [],
      "limitations":["Disparity is not proof of causation, intent, or unlawful discrimination.",
      "The 0.80 impact-ratio threshold is a screening heuristic, not a universal legal test.",
      "Small group estimates may be unstable; human review is required."]}
def save_json(report,path="reports/latest_audit.json"):
    p=Path(path); p.parent.mkdir(parents=True,exist_ok=True); p.write_text(json.dumps(report,indent=2,default=str),encoding="utf-8"); return p
def save_pdf(report,path="reports/latest_audit.pdf"):
    from fpdf import FPDF
    pdf=FPDF(); pdf.set_auto_page_break(auto=True,margin=15); pdf.add_page()
    def mc(text,height=6):
        pdf.set_x(pdf.l_margin)
        pdf.multi_cell(pdf.epw,height,str(text))
    pdf.set_font("Helvetica","B",18); pdf.cell(0,12,"FairHire Intelligence Audit",new_x="LMARGIN",new_y="NEXT")
    pdf.set_font("Helvetica",size=9)
    digest=report["dataset_sha256"]
    for line in [f"Generated: {report['generated_at_utc']}",
                 f"Dataset SHA-256: {digest[:32]} {digest[32:]}",
                 f"Rows: {report['row_count']}",
                 f"Protected attribute: {report['columns']['protected']}"]:
        mc(line)
    pdf.ln(3); pdf.set_font("Helvetica","B",13); pdf.cell(0,9,"Group metrics",new_x="LMARGIN",new_y="NEXT"); pdf.set_font("Helvetica",size=8)
    for row in report["group_metrics"]:
        mc(f"{row['group']}: n={row['n']}, selection={row['selection_rate']:.3f}, TPR={row['tpr']}, FPR={row['fpr']}",5)
    pdf.ln(2); pdf.set_font("Helvetica","B",12); pdf.cell(0,8,"Fairness summary",new_x="LMARGIN",new_y="NEXT"); pdf.set_font("Helvetica",size=8)
    mc(json.dumps(report["fairness_summary"],default=str),5)
    for note in report["limitations"]: mc("- "+note,5)
    p=Path(path); p.parent.mkdir(parents=True,exist_ok=True); pdf.output(str(p)); return p
