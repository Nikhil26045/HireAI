#!/usr/bin/env python3
"""
HireAI - Pydantic Request & Response Schemas for Candidate Scoring API
======================================================================
Author: Member 3 (Candidate Scoring Model & Recruiter Frontend)
Project: HireAI - AI-Based Candidate Evaluation System

Defines strict input validation (rejecting out-of-range values, booleans,
and unknown fields) while explicitly accepting and ignoring protected
demographic attributes (name, gender, college, photo, age) so they can be
stripped and logged in response flags.
"""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field, field_validator


FEATURE_FIELDS = (
    "skills_relevance",
    "relevant_experience",
    "education_relevance",
    "required_skills_matched",
    "missing_required_skills",
    "overall_jd_relevance",
    "interview_answer_relevance",
    "communication_assessment",
)


class CandidateScoreRequest(BaseModel):
    """Input payload for scoring a single candidate."""

    model_config = ConfigDict(extra="forbid")

    candidate_id: str = Field(..., min_length=1, description="Unique identifier for the candidate.")

    # Resume features (0.0 to 1.0, optional/nullable for incomplete evaluations)
    skills_relevance: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    relevant_experience: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    education_relevance: Optional[float] = Field(default=None, ge=0.0, le=1.0)

    # Job matching features (0.0 to 1.0, optional/nullable)
    required_skills_matched: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    missing_required_skills: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    overall_jd_relevance: Optional[float] = Field(default=None, ge=0.0, le=1.0)

    # Interview features (0.0 to 1.0, optional/nullable)
    interview_answer_relevance: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    communication_assessment: Optional[float] = Field(default=None, ge=0.0, le=1.0)

    # Protected demographic attributes: accepted in payload so they can be
    # explicitly ignored during scoring and recorded in response flags.
    name: Optional[Any] = None
    gender: Optional[Any] = None
    college: Optional[Any] = None
    photo: Optional[Any] = None
    age: Optional[Any] = None

    @field_validator(*FEATURE_FIELDS, mode="before")
    @classmethod
    def reject_booleans(cls, value: Any) -> Any:
        if isinstance(value, bool):
            raise ValueError("Boolean values are not valid numerical feature scores.")
        return value


class CategoryScores(BaseModel):
    """Category-level scores on a 0-100 scale (nullable when not evaluated)."""

    resume: Optional[float] = None
    job_matching: Optional[float] = None
    interview: Optional[float] = None


class CandidateScoreResponse(BaseModel):
    """Structured scoring output returned to the recruiter dashboard / backend."""

    model_config = ConfigDict(protected_namespaces=())

    candidate_id: str
    evaluation_status: str
    is_complete: bool
    overall_candidate_score: Optional[float] = None
    pre_interview_score: Optional[float] = None
    category_scores: CategoryScores
    feature_contributions: Optional[Dict[str, float]] = None
    scoring_engine: str
    model_version: Optional[str] = None
    flags: List[str] = Field(default_factory=list)
    human_summary: str
