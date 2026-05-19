import json
import os
import uuid
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from sqlalchemy.orm import Session
from typing import Optional

from ..database import get_db, PredictionHistory, UploadedFile
from ..schemas import PredictResponse
from ..predictor import CopyGuardPredictor
from ..recommender import get_alternatives
from ..auth import get_current_user
from ..database import User
from ..config import settings

router = APIRouter(tags=["predict"])
predictor = CopyGuardPredictor()

ALLOWED_TYPES = {
    "audio/mpeg", "audio/wav", "audio/wave", "audio/x-wav",
    "audio/mp3", "video/mp4", "audio/ogg", "audio/flac",
    "application/octet-stream",
}
ALLOWED_EXTENSIONS = {".mp3", ".wav", ".mp4", ".ogg", ".flac", ".m4a"}


@router.post("/upload")
async def upload_file(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user),
):
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail=f"Unsupported file type: {ext}")

    content = await file.read()
    file_size = len(content)

    if file_size > 50 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="File too large (max 50MB)")

    stored_name = f"{uuid.uuid4().hex}{ext}"
    file_path = os.path.join(settings.UPLOAD_DIR, stored_name)

    with open(file_path, "wb") as f:
        f.write(content)

    upload_record = UploadedFile(
        user_id=current_user.id if current_user else None,
        original_name=file.filename,
        stored_name=stored_name,
        file_size=file_size,
        file_type=ext,
    )
    db.add(upload_record)
    db.commit()

    return {"file_id": stored_name, "original_name": file.filename, "size": file_size}


@router.post("/predict", response_model=PredictResponse)
async def predict(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user),
):
    ext = os.path.splitext(file.filename or "audio.mp3")[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail=f"Unsupported file type: {ext}")

    content = await file.read()
    file_size = len(content)

    # Run prediction
    result = predictor.predict(
        filename=file.filename or "unknown",
        file_size=file_size,
        file_type=ext,
    )

    # ── Always get 4 smart alternatives based on genre/mood/language ──────
    # Pass the full prediction result so the recommender can match by
    # language, artist, tempo, and energy — not just risk score threshold.
    alts = get_alternatives(
        filename=file.filename or "",
        prediction=result,          # ← smart scoring uses this
        limit=4,                    # always exactly 4
    )

    # Save to history
    history = PredictionHistory(
        user_id=current_user.id if current_user else None,
        filename=file.filename or "unknown",
        file_type=ext,
        risk_score=result["risk_score"],
        risk_label=result["risk_label"],
        confidence=result["confidence"],
        explanation=result["explanation"],
        platform_scores=json.dumps(result["platform_scores"]),
        matches=json.dumps(result["matches"]),
        alternatives=json.dumps(alts),
        feature_data=json.dumps(result.get("audio_features", {})),
    )
    db.add(history)
    db.commit()

    return {**result, "alternatives": alts}


@router.get("/history")
def get_history(
    limit: int = 20,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user),
):
    query = db.query(PredictionHistory)
    if current_user:
        query = query.filter(PredictionHistory.user_id == current_user.id)
    records = query.order_by(PredictionHistory.created_at.desc()).limit(limit).all()

    result = []
    for r in records:
        result.append({
            "id": r.id,
            "filename": r.filename,
            "file_type": r.file_type,
            "risk_score": r.risk_score,
            "risk_label": r.risk_label,
            "confidence": r.confidence,
            "explanation": r.explanation,
            "platform_scores": json.loads(r.platform_scores or "{}"),
            "matches": json.loads(r.matches or "[]"),
            "alternatives": json.loads(r.alternatives or "[]"),
            "created_at": r.created_at.isoformat(),
        })
    return result


@router.get("/alternatives/{query}")
def alternatives_endpoint(query: str, risk: float = 50):
    return {"query": query, "alternatives": get_alternatives(filename=query, limit=4)}