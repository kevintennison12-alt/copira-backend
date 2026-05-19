from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List, Dict, Any
from datetime import datetime


# ── Auth ──────────────────────────────────────────────────────────────────────
class UserRegister(BaseModel):
    email: EmailStr
    username: str = Field(..., min_length=3, max_length=50)
    password: str = Field(..., min_length=6)

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: Dict[str, Any]

class UserOut(BaseModel):
    id: int
    email: str
    username: str
    created_at: datetime
    class Config:
        from_attributes = True


# ── Prediction ────────────────────────────────────────────────────────────────
class MatchDetail(BaseModel):
    title: str
    artist: Optional[str] = None
    similarity: float
    confidence: Optional[float] = None
    label: Optional[str] = None
    copyright_owner: Optional[str] = None
    language: Optional[str] = None
    platform_detection: Optional[Dict[str, float]] = None

class Alternative(BaseModel):
    title: str
    artist: str
    genre: str
    # mood and source were required but recommender never sent them → 500 error.
    # Made optional with sensible defaults so old + new data both validate.
    mood:             Optional[str]   = "Various"
    source:           Optional[str]   = "CopyGuard Originals"
    risk_score:       Optional[float] = 0.0
    duration:         Optional[str]   = None
    bpm:              Optional[int]   = None
    audio_url:        Optional[str]   = None
    audio_file:       Optional[str]   = None
    download_url:     Optional[str]   = None
    similarity_score: Optional[float] = None
    filename:         Optional[str]   = None   # used by frontend player

class PredictResponse(BaseModel):
    risk_score:         float
    risk_label:         str
    confidence:         float
    explanation:        str
    platform_scores:    Dict[str, float]
    matches:            List[MatchDetail]
    alternatives:       List[Alternative]
    feature_importance: Optional[Dict[str, float]] = None
    audio_features:     Optional[Dict[str, Any]]   = None

class HistoryItem(BaseModel):
    id: int
    filename: str
    file_type: str
    risk_score: float
    risk_label: str
    confidence: float
    explanation: str
    created_at: datetime
    class Config:
        from_attributes = True

class HealthResponse(BaseModel):
    status:       str
    model_loaded: bool
    db_connected: bool
    version:      str = "1.0.0"