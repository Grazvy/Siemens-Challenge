from pathlib import Path
from typing import Any

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from Playbook_engine import VALID_LABELS, load_playbook_xlsx, run_parallel_review


APP_DIR = Path(__file__).resolve().parent
DISPLAY_PLAYBOOK_NAME = "Playbook"

app = FastAPI(title="Siemens Living Playbook API")
uploaded_clauses: list[dict[str, Any]] = []


class ClassificationRequest(BaseModel):
    context: str


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.post("/api/playbook/upload")
async def upload_playbook(file: UploadFile = File(...)):
    if not file.filename or not file.filename.lower().endswith(".xlsx"):
        raise HTTPException(status_code=400, detail="Upload the playbook as an .xlsx file")

    content = await file.read()

    try:
        clauses = load_playbook_xlsx(content)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    global uploaded_clauses
    uploaded_clauses = clauses

    return {
        "playbook_name": DISPLAY_PLAYBOOK_NAME,
        "clauses": uploaded_clauses,
    }


@app.post("/api/playbook/classify")
def classify_playbook(request: ClassificationRequest):
    context = request.context.strip()
    if not uploaded_clauses:
        raise HTTPException(status_code=409, detail="Upload a playbook before asking a scenario")

    if not context:
        raise HTTPException(status_code=400, detail="Negotiation context is required")

    try:
        results = run_parallel_review(uploaded_clauses, context)
    except RuntimeError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    invalid_labels = [
        result.get("label")
        for result in results
        if result.get("label") not in VALID_LABELS
    ]
    if invalid_labels:
        raise HTTPException(status_code=500, detail="Backend returned an invalid classification label")

    return {"results": results}


@app.get("/")
def index():
    return FileResponse(APP_DIR / "v3.html")


app.mount("/static", StaticFiles(directory=APP_DIR), name="static")
