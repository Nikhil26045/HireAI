
from datetime import datetime
from typing import Optional
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session, joinedload

from app.db.database import get_db
from app.models.candidate import Candidate
from app.models.resume import Resume
from app.models.application import Application
from app.models.job import Job
from app.models.interview_session import InterviewSession
from app.models.user import User
from app.routers.auth import require_candidate


router = APIRouter(
    prefix="/candidates",
    tags=["Candidate Profile Management"],
)


# ---------------------------------------------------------
# REQUEST SCHEMA
# ---------------------------------------------------------

class CandidateProfileUpdate(BaseModel):
    first_name: Optional[str] = Field(
        default=None,
        min_length=1,
        max_length=100,
    )

    last_name: Optional[str] = Field(
        default=None,
        min_length=1,
        max_length=100,
    )

    phone: Optional[str] = Field(
        default=None,
        max_length=30,
    )

    location: Optional[str] = Field(
        default=None,
        max_length=255,
    )


# ---------------------------------------------------------
# HELPER FUNCTIONS
# ---------------------------------------------------------

def get_candidate(
    db: Session,
    user: User,
) -> Candidate:
    """
    Return the candidate profile belonging to the
    authenticated candidate account.
    """

    candidate = (
        db.query(Candidate)
        .filter(Candidate.user_id == user.id)
        .first()
    )

    if not candidate:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Candidate profile not found.",
        )

    return candidate


def get_latest_resume(
    db: Session,
    candidate_id: uuid.UUID,
):
    """
    Retrieve the most recently uploaded resume and its
    parsed information.
    """

    return (
        db.query(Resume)
        .options(joinedload(Resume.parsed_resume))
        .filter(Resume.candidate_id == candidate_id)
        .order_by(Resume.uploaded_at.desc())
        .first()
    )


def serialize_candidate(candidate: Candidate, user: User):
    """
    Serialize personal candidate information.
    """

    return {
        "candidate_id": str(candidate.id),
        "user_id": str(candidate.user_id),
        "email": user.email,
        "first_name": candidate.first_name,
        "last_name": candidate.last_name,
        "full_name": (
            f"{candidate.first_name} {candidate.last_name}"
        ),
        "phone": candidate.phone,
        "location": candidate.location,
        "profile_image_url": candidate.profile_image_url,
        "created_at": candidate.created_at,
        "updated_at": candidate.updated_at,
    }


def get_parsed_sections(parsed):
    """
    Safely extract professional information from parsed_data.
    """

    data = parsed.parsed_data or {}

    return {
        "summary": parsed.summary,
        "total_experience_years": (
            parsed.total_experience_years
        ),
        "skills": data.get("skills", []),
        "education": data.get("education", []),
        "experience": data.get("experience", []),
        "projects": data.get("projects", []),
        "certifications": data.get("certifications", []),
        "contact": data.get("contact", {}),
    }


def calculate_profile_completion(
    candidate: Candidate,
    parsed=None,
):
    """
    Calculate profile completion using eight equally
    weighted profile elements.

    Parsed resume fields are counted only when actual
    information is available.
    """

    data = parsed.parsed_data or {} if parsed else {}

    checks = {
        "first_name": bool(candidate.first_name),
        "last_name": bool(candidate.last_name),
        "phone": bool(candidate.phone),
        "location": bool(candidate.location),
        "summary": bool(
            parsed and parsed.summary
        ),
        "skills": bool(data.get("skills")),
        "education": bool(data.get("education")),
        "experience": bool(data.get("experience")),
    }

    completed = sum(checks.values())
    total = len(checks)

    percentage = round(
        (completed / total) * 100,
        2,
    )

    missing_fields = [
        field
        for field, is_complete in checks.items()
        if not is_complete
    ]

    return {
        "completion_percentage": percentage,
        "completed_fields": completed,
        "total_fields": total,
        "is_complete": completed == total,
        "missing_fields": missing_fields,
        "field_status": checks,
    }


# ---------------------------------------------------------
# 1. GET COMPLETE CANDIDATE PROFILE
# ---------------------------------------------------------

@router.get("/me")
def get_my_profile(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_candidate),
):
    """
    Retrieve the authenticated candidate's complete
    personal and professional profile.
    """

    candidate = get_candidate(db, current_user)
    resume = get_latest_resume(db, candidate.id)

    parsed = resume.parsed_resume if resume else None

    return {
        "profile": serialize_candidate(
            candidate,
            current_user,
        ),

        "professional_profile": (
            get_parsed_sections(parsed)
            if parsed else None
        ),

        "resume": {
            "resume_id": str(resume.id),
            "file_name": resume.file_name,
            "processing_status": (
                resume.processing_status.value
            ),
            "uploaded_at": resume.uploaded_at,
            "processed_at": resume.processed_at,
        } if resume else None,

        "completion": calculate_profile_completion(
            candidate,
            parsed,
        ),
    }


# ---------------------------------------------------------
# 2. UPDATE PERSONAL PROFILE
# ---------------------------------------------------------

@router.patch("/me")
def update_my_profile(
    request: CandidateProfileUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_candidate),
):
    """
    Update the candidate's personal profile.

    Only supplied fields are modified.
    """

    candidate = get_candidate(db, current_user)

    updates = request.model_dump(exclude_unset=True)

    if not updates:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No profile fields were provided.",
        )

    for field, value in updates.items():
        if isinstance(value, str):
            value = value.strip()

            if not value:
                raise HTTPException(
                    status_code=400,
                    detail=f"{field} cannot be empty.",
                )

        setattr(candidate, field, value)

    try:
        db.commit()
        db.refresh(candidate)

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Unable to update candidate profile.",
        )

    return {
        "message": "Candidate profile updated successfully.",
        "profile": serialize_candidate(
            candidate,
            current_user,
        ),
    }


# ---------------------------------------------------------
# 3. PROFILE COMPLETION
# ---------------------------------------------------------

@router.get("/me/completion")
def get_profile_completion(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_candidate),
):
    """
    Calculate the candidate's profile completion
    percentage and identify missing information.
    """

    candidate = get_candidate(db, current_user)
    resume = get_latest_resume(db, candidate.id)

    parsed = resume.parsed_resume if resume else None

    completion = calculate_profile_completion(
        candidate,
        parsed,
    )

    completion["resume_uploaded"] = resume is not None
    completion["resume_processed"] = bool(parsed)

    return completion


# ---------------------------------------------------------
# 4. PROFESSIONAL PROFILE
# ---------------------------------------------------------

@router.get("/me/professional-profile")
def get_professional_profile(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_candidate),
):
    """
    Retrieve parsed professional information from the
    candidate's latest resume.
    """

    candidate = get_candidate(db, current_user)
    resume = get_latest_resume(db, candidate.id)

    if not resume:
        raise HTTPException(
            status_code=404,
            detail="No resume has been uploaded yet.",
        )

    if not resume.parsed_resume:
        return {
            "message": "Resume has not been parsed yet.",
            "resume_id": str(resume.id),
            "processing_status": (
                resume.processing_status.value
            ),
            "professional_profile": None,
        }

    return {
        "resume_id": str(resume.id),
        "file_name": resume.file_name,
        "professional_profile": get_parsed_sections(
            resume.parsed_resume
        ),
    }


# ---------------------------------------------------------
# 5. CANDIDATE RESUME HISTORY
# ---------------------------------------------------------

@router.get("/me/resumes")
def get_my_resumes(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_candidate),
):
    """
    Retrieve all resumes uploaded by the candidate.
    """

    candidate = get_candidate(db, current_user)

    resumes = (
        db.query(Resume)
        .filter(Resume.candidate_id == candidate.id)
        .order_by(Resume.uploaded_at.desc())
        .all()
    )

    results = []

    for resume in resumes:
        results.append({
            "resume_id": str(resume.id),
            "file_name": resume.file_name,
            "file_type": resume.file_type,
            "file_size": resume.file_size,
            "storage_provider": resume.storage_provider,
            "processing_status": (
                resume.processing_status.value
            ),
            "uploaded_at": resume.uploaded_at,
            "processed_at": resume.processed_at,
        })

    return {
        "total_resumes": len(results),
        "resumes": results,
    }


# ---------------------------------------------------------
# 6. CANDIDATE APPLICATION AND INTERVIEW ACTIVITY
# ---------------------------------------------------------

@router.get("/me/activity")
def get_my_activity(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_candidate),
):
    """
    Retrieve application history and interview activity
    for the authenticated candidate.
    """

    candidate = get_candidate(db, current_user)

    applications = (
        db.query(Application)
        .options(
            joinedload(Application.job),
            selectinload(Application.interview_sessions),
        )
        .filter(
            Application.candidate_id == candidate.id
        )
        .order_by(Application.applied_at.desc())
        .all()
    )

    application_history = []

    for application in applications:
        job = application.job

        interviews = []

        for session in sorted(
            application.interview_sessions,
            key=lambda item: item.created_at,
            reverse=True,
        ):
            interviews.append({
                "session_id": str(session.id),
                "status": (
                    session.status.value
                    if hasattr(session.status, "value")
                    else str(session.status)
                ),
                "started_at": session.started_at,
                "completed_at": session.completed_at,
                "created_at": session.created_at,
            })

        application_history.append({
            "application_id": str(application.id),
            "application_status": (
                application.status.value
                if hasattr(application.status, "value")
                else str(application.status)
            ),
            "applied_at": application.applied_at,
            "updated_at": application.updated_at,

            "job": {
                "job_id": str(job.id),
                "title": job.title,
                "location": job.location,
                "employment_type": job.employment_type,
                "status": (
                    job.status.value
                    if hasattr(job.status, "value")
                    else str(job.status)
                ),
            } if job else None,

            "interviews": interviews,
        })

    return {
        "total_applications": len(application_history),
        "application_history": application_history,
    }
