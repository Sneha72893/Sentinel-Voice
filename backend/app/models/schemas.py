"""Pydantic response / request schemas for the analysis API."""

from typing import List, Optional
from pydantic import BaseModel, Field


class Indicator(BaseModel):
    """A single forensic signal contributing to the verdict."""

    label: str
    severity: str = Field(description="low | medium | high")
    detail: str


class PhishingFlag(BaseModel):
    """A social-engineering keyword / phrase hit in the transcript."""

    keyword: str
    category: str
    context: str
    risk: str = Field(description="low | medium | high | critical")


class SpectrogramMeta(BaseModel):
    """Metadata + base64 PNG for the spectrogram preview."""

    image_base64: Optional[str] = None
    sample_rate: int
    duration_sec: float
    n_frames: int


class AnalysisResult(BaseModel):
    """Full pipeline response returned to the frontend."""

    verdict: str = Field(description="authentic | deepfake")
    confidence: float = Field(ge=0, le=100, description="Confidence percentage 0–100")
    label: str = Field(description="Human-readable label, e.g. '94.5% Deepfake'")
    indicators: List[Indicator]
    transcript: Optional[str] = None
    phishing_flags: List[PhishingFlag] = []
    phishing_risk_score: float = Field(ge=0, le=100, default=0)
    spectrogram: Optional[SpectrogramMeta] = None
    features_summary: dict = {}
    filename: Optional[str] = None
    processing_ms: float = 0