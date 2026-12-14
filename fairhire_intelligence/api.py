from __future__ import annotations
import os,io
import pandas as pd
from dotenv import load_dotenv
load_dotenv()
from fastapi import FastAPI,UploadFile,File,Form,Header,HTTPException
from fastapi.responses import JSONResponse
from fairhire.service import audit_dataframe

app=FastAPI(title="FairHire Intelligence API",version="1.0.0",
 description="Prototype API for group fairness auditing. Not a compliance certification.")
def check_key(x_api_key):
    expected=os.getenv("FAIRHIRE_API_KEY")
    if expected and x_api_key!=expected: raise HTTPException(status_code=401,detail="Invalid or missing API key.")
@app.get("/health")
def health(): return {"status":"ok","service":"FairHire Intelligence"}
@app.post("/audit")
async def audit(file:UploadFile=File(...),target_col:str=Form(...),prediction_col:str=Form(...),
 protected_col:str=Form(...),intersection_col:str|None=Form(None),x_api_key:str|None=Header(None)):
    check_key(x_api_key)
    if not file.filename.lower().endswith(".csv"): raise HTTPException(status_code=400,detail="Only CSV files are supported.")
    raw=await file.read()
    if len(raw)>15*1024*1024: raise HTTPException(status_code=413,detail="File exceeds 15 MB limit.")
    try: df=pd.read_csv(io.BytesIO(raw))
    except Exception as exc: raise HTTPException(status_code=400,detail=f"CSV parsing failed: {exc}")
    try:
        result,report,audit_id=audit_dataframe(df,target_col,prediction_col,protected_col,intersection_col)
    except ValueError as exc: raise HTTPException(status_code=422,detail=str(exc))
    except Exception as exc: raise HTTPException(status_code=500,detail=f"Audit failed: {exc}")
    payload={"audit_id":audit_id,"report":report}
    return JSONResponse(payload)
