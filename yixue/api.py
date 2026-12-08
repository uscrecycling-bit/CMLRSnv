"""CMLRS private research API. No storage or external model calls."""
import os
import secrets
from datetime import datetime
from contextlib import redirect_stdout
from io import StringIO
from typing import Literal
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field
from .__main__ import main

app = FastAPI(title="CMLRS Research API", version="1.0.0", docs_url=None, redoc_url=None, openapi_url=None)

class Request(BaseModel):
    date: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    time: str = Field(pattern=r"^\d{2}:\d{2}$")
    gender: Literal["男", "女"]
    model: Literal["all", "bazi", "ziwei"] = "all"

@app.get("/health")
def health():
    return {"status": "ok", "service": "CMLRS", "version": "1.0.0"}

@app.post("/v1/predict")
async def predict(req: Request, authorization: str = Header(default="")):
    key = os.environ.get("CMLRS_API_KEY")
    if not key:
        raise HTTPException(503, "API key not configured")
    if not secrets.compare_digest(authorization.encode(), ("Bearer " + key).encode()):
        raise HTTPException(401, "Unauthorized")
    try:
        birth = datetime.strptime(req.date + " " + req.time, "%Y-%m-%d %H:%M")
        if not 1900 <= birth.year <= 2099:
            raise ValueError()
    except ValueError:
        raise HTTPException(422, "Invalid date/time or unsupported year")
    # No await inside this synchronous capture: requests on this event loop cannot interleave.
    # Do not enable other stdout-writing threads in this worker.
    buf = StringIO()
    try:
        with redirect_stdout(buf):
            main([req.model, req.date, req.time, req.gender])
    except Exception:
        raise HTTPException(500, "Model execution failed") from None
    return {"engine": "CMLRS", "api_version": "1.0.0", "model": req.model,
            "time_policy": "local_clock_no_solar_correction", "report": buf.getvalue(),
            "disclaimer": "传统术数，仅供学习研究，不作人生、医疗、投资决策依据。"}
