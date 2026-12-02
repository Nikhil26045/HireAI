#!/usr/bin/env python3
"""
HireAI - Candidate Scoring FastAPI Router
=========================================
Author: Member 3 (Candidate Scoring Model & Recruiter Frontend)
Project: HireAI - AI-Based Candidate Evaluation System

Provides an isolated APIRouter (/api/v1) for candidate scoring, batch scoring,
model metadata inspection, and health checks. Designed to be mounted into
the main FastAPI backend with a single app.include_router(router) call.
"""

import json
from pathlib import Path
from typing import Any, Dict, List
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from score_service import score_candidate_payload
from scoring_schema import CandidateScoreRequest, CandidateScoreResponse

BASE_DIR = Path(__file__).resolve().parent
METRICS_PATH = BASE_DIR / "model_metrics.json"

router = APIRouter(prefix="/api/v1", tags=["Candidate Scoring"])


class BatchScoreRequest(BaseModel):
    """Batch request wrapper accepting up to 100 candidates."""

    candidates: List[CandidateScoreRequest] = Field(..., min_length=1, max_length=100)


@router.get("/health")
def health_check() -> Dict[str, str]:
    """Simple health check endpoint for the candidate scoring module."""
    return {"status": "ok", "service": "candidate-scoring"}


@router.get("/score/model-info")
def get_model_info() -> Dict[str, Any]:
    """Return trained model version, metrics, scikit-learn version, and feature order."""
    if not METRICS_PATH.exists():
        raise HTTPException(status_code=503, detail="Model metrics file not found.")

    with open(METRICS_PATH, "r", encoding="utf-8") as f:
        metrics = json.load(f)

    return {
        "model_version": metrics.get("model_version"),
        "chosen_model": metrics.get("chosen_model"),
        "scikit_learn_version": metrics.get("scikit_learn_version"),
        "feature_order": metrics.get("feature_order"),
        "model_performance": metrics.get("model_performance"),
    }


@router.post("/score", response_model=CandidateScoreResponse)
def score_single_candidate(request: CandidateScoreRequest) -> CandidateScoreResponse:
    """
    Score a single candidate.
    Returns 200 OK even for INCOMPLETE or INTERVIEW_PENDING candidates.
    Returns 422 Unprocessable Entity for invalid types, out-of-range values, or unknown fields.
    """
    return score_candidate_payload(request)


@router.post("/score/batch", response_model=List[CandidateScoreResponse])
def score_batch_candidates(request: BatchScoreRequest) -> List[CandidateScoreResponse]:
    """Score a batch of up to 100 candidates."""
    return [score_candidate_payload(candidate) for candidate in request.candidates]
