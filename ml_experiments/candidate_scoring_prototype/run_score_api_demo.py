#!/usr/bin/env python3
"""
HireAI - Standalone Demo Runner for Candidate Scoring API
=========================================================
Mounts score_api.router in a minimal FastAPI application for local testing
with uvicorn without modifying the main backend/ directory.
"""

from fastapi import FastAPI
import uvicorn
from score_api import router as scoring_router

app = FastAPI(
    title="HireAI Candidate Scoring API (Standalone Demo)",
    version="1.0.0",
    description="Isolated demo app for Member 3 Candidate Scoring Model.",
)
app.include_router(scoring_router)


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8001)
