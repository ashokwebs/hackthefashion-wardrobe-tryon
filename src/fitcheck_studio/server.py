"""FastAPI server for FitCheck Studio (HackTheFashion Global '26)."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse

from .tryon import GARMENT_CATALOG, TryOnService

WEB_DIR = Path(__file__).resolve().parents[2] / "web"

app = FastAPI(title="FitCheck Studio — HackTheFashion Global '26", version="0.1.0")
service = TryOnService()


@app.get("/")
def index() -> FileResponse:
    return FileResponse(WEB_DIR / "index.html")


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok", "mode": service.mode, "garments": list(GARMENT_CATALOG.keys())}


@app.get("/api/catalog")
def catalog() -> dict:
    return {"mode": service.mode, "garments": GARMENT_CATALOG}


@app.post("/api/tryon")
async def tryon(
    garment_id: str = Form("linen_overshirt_olive"),
    chest_cm: float = Form(98.0),
    fit_pref: str = Form("regular"),
    person_image: UploadFile | None = File(None),
) -> dict:
    raw = await person_image.read() if person_image is not None else b""
    try:
        return await service.run_tryon(raw, garment_id=garment_id, chest_cm=chest_cm, fit_pref=fit_pref)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
