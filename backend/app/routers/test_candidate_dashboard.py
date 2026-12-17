
import uuid

from collections import Counter
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload, selectinload

from app.db.database import get_db
from app.models.user import User
from app.models.candidate import Candidate
from app.models.application import Application, ApplicationStatus
from app.models.job import Job
from app.models.resume import Resume
from app.models.parsed_resume import ParsedResume
from app.models.candidate_score import CandidateScore
from app.models.interview_session import InterviewSession, InterviewStatus
from app.models.interview_response import InterviewResponse
from app.routers.auth import get_current_user

router = APIRouter(
    prefix="/candidate/dashboard",
    tags=["Candidate Dashboard"],
)


# ---------------------------------------------------------
# HELPER FUNCTIONS
# ---------------------------------------------------------

def get_candidate_profile(user: User, db: Session) -> Candidate:
    """
    Retrieve the candidate profile belonging to the
    authenticated user.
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


def enum_value(value):
    """
    Safely convert SQLAlchemy enum values into strings.
    """

    if value is None:
        return None

    return value.value if hasattr(value, "value") else str(value)


def serialize_score(score):
    """
    Convert a CandidateScore model into a dictionary.
    """

    if not score:
        return None

    return {
        "resume_score": score.resume_score,
        "interview_score": score.interview_score,
        "job_relevance_score": score.job_relevance_score,
        "overall_score": score.overall_score,
        "scoring_model": score.scoring_model,
        "model_version": score.model_version,
        "updated_at": score.updated_at,
    }


def serialize_application(application):
    """
    Return application information along with related
    job, resume and candidate score details.
    """

    job = application.job
    resume = application.resume

    return {
        "application_id": str(application.id),
        "status": enum_value(application.status),
        "applied_at": application.applied_at,
        "updated_at": application.updated_at,

        "job": {
            "id": str(job.id),
            "title": job.title,
            "location": job.location,
            "employment_type": job.employment_type,
            "experience_min": job.experience_min,
            "experience_max": job.experience_max,
            "status": enum_value(job.status),
        } if job else None,

        "resume": {
            "id": str(resume.id),
            "file_name": resume.file_name,
            "processing_status": enum_value(
                resume.processing_status
            ),
            "uploaded_at": resume.uploaded_at,
        } if resume else None,

        "score": serialize_score(application.candidate_score),
    }


def get_candidate_application(
    application_id: uuid.UUID,
    candidate_id: uuid.UUID,
    db: Session,
):
    """
    Fetch an application only if it belongs to the
    authenticated candidate.
    """

    application = (
        db.query(Application)
        .options(
            joinedload(Application.job),
            joinedload(Application.resume).joinedload(
                Resume.parsed_resume
            ),
            joinedload(Application.candidate_score),
            selectinload(Application.interview_sessions),
        )
        .filter(
            Application.id == application_id,
            Application.candidate_id == candidate_id,
        )
        .first()
    )

    if not application:
        raise HTTPException(
            status_code=404,
            detail="Application not found.",
        )

    return application


# ---------------------------------------------------------
# 1. CANDIDATE DASHBOARD OVERVIEW
# ---------------------------------------------------------

@router.get("/overview")
def get_dashboard_overview(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Provides the main statistics displayed on the
    candidate dashboard.
    """

    candidate = get_candidate_profile(current_user, db)

    applications = (
        db.query(Application)
        .filter(
            Application.candidate_id == candidate.id
        )
        .all()
    )

    application_statuses = [
        enum_value(application.status)
        for application in applications
    ]

    total_applications = len(applications)

    shortlisted = application_statuses.count("shortlisted")
    rejected = application_statuses.count("rejected")

    active_applications = sum(
        1 for application_status in application_statuses
        if application_status not in (
            "shortlisted",
            "rejected",
        )
    )

    sessions = (
        db.query(InterviewSession)
        .join(
            Application,
            InterviewSession.application_id == Application.id,
        )
        .filter(
            Application.candidate_id == candidate.id
        )
        .all()
    )

    interview_statuses = [
        enum_value(session.status)
        for session in sessions
    ]

    return {
        "candidate": {
            "id": str(candidate.id),
            "first_name": candidate.first_name,
            "last_name": candidate.last_name,
        },

        "applications": {
            "total": total_applications,
            "active": active_applications,
            "shortlisted": shortlisted,
            "rejected": rejected,
        },

        "interviews": {
            "total": len(sessions),
            "scheduled": interview_statuses.count("scheduled"),
            "in_progress": interview_statuses.count("in_progress"),
            "completed": interview_statuses.count("completed"),
            "cancelled": interview_statuses.count("cancelled"),
            "expired": interview_statuses.count("expired"),
        },
    }


# ---------------------------------------------------------
# 2. ALL CANDIDATE APPLICATIONS
# ---------------------------------------------------------

@router.get("/applications")
def get_candidate_applications(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    application_status: str | None = Query(
        default=None,
        alias="status",
    ),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
):
    """
    Retrieve the candidate's applications.

    Optional:
        ?status=shortlisted
        ?skip=0&limit=20
    """

    candidate = get_candidate_profile(current_user, db)

    query = (
        db.query(Application)
        .options(
            joinedload(Application.job),
            joinedload(Application.resume),
            joinedload(Application.candidate_score),
        )
        .filter(
            Application.candidate_id == candidate.id
        )
    )

    if application_status:
        valid_statuses = {
            enum_value(item)
            for item in ApplicationStatus
        }

        if application_status not in valid_statuses:
            raise HTTPException(
                status_code=400,
                detail="Invalid application status.",
            )

        query = query.filter(
            Application.status == application_status
        )

    total = query.count()

    applications = (
        query
        .order_by(Application.applied_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )

    return {
        "total": total,
        "skip": skip,
        "limit": limit,
        "applications": [
            serialize_application(application)
            for application in applications
        ],
    }


# ---------------------------------------------------------
# 3. APPLICATION TRACKING / DETAILS
# ---------------------------------------------------------

@router.get("/applications/{application_id}")
def get_application_tracking(
    application_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Detailed tracking of one candidate application.
    """

    candidate = get_candidate_profile(current_user, db)

    application = get_candidate_application(
        application_id,
        candidate.id,
        db,
    )

    sessions = (
        db.query(InterviewSession)
        .options(
            joinedload(InterviewSession.question_set)
        )
        .filter(
            InterviewSession.application_id == application.id
        )
        .order_by(InterviewSession.created_at.desc())
        .all()
    )

    interview_history = []

    for session in sessions:
        interview_history.append({
            "session_id": str(session.id),
            "question_set_id": str(session.question_set_id),
            "question_set_name": (
                session.question_set.name
                if session.question_set else None
            ),
            "status": enum_value(session.status),
            "started_at": session.started_at,
            "completed_at": session.completed_at,
            "created_at": session.created_at,
        })

    parsed_resume = (
        application.resume.parsed_resume
        if application.resume else None
    )

    return {
        "application": serialize_application(application),

        "resume_analysis": {
            "full_name": parsed_resume.full_name,
            "email": parsed_resume.email,
            "phone": parsed_resume.phone,
            "summary": parsed_resume.summary,
            "total_experience_years": (
                parsed_resume.total_experience_years
            ),
            "parsed_data": parsed_resume.parsed_data,
        } if parsed_resume else None,

        "interview_history": interview_history,
    }


# ---------------------------------------------------------
# 4. CANDIDATE INTERVIEW OVERVIEW
# ---------------------------------------------------------

@router.get("/interviews")
def get_candidate_interviews(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    interview_status: str | None = Query(
        default=None,
        alias="status",
    ),
):
    """
    Retrieve interview sessions associated with the
    candidate's applications.
    """

    candidate = get_candidate_profile(current_user, db)

    query = (
        db.query(InterviewSession)
        .join(
            Application,
            InterviewSession.application_id == Application.id,
        )
        .options(
            joinedload(InterviewSession.application).joinedload(
                Application.job
            ),
            joinedload(InterviewSession.question_set),
        )
        .filter(
            Application.candidate_id == candidate.id
        )
    )

    if interview_status:
        valid_statuses = {
            enum_value(item)
            for item in InterviewStatus
        }

        if interview_status not in valid_statuses:
            raise HTTPException(
                status_code=400,
                detail="Invalid interview status.",
            )

        query = query.filter(
            InterviewSession.status == interview_status
        )

    sessions = (
        query
        .order_by(InterviewSession.created_at.desc())
        .all()
    )

    results = []

    for session in sessions:
        application = session.application

        results.append({
            "session_id": str(session.id),
            "application_id": str(session.application_id),
            "job_title": (
                application.job.title
                if application and application.job else None
            ),
            "question_set": (
                session.question_set.name
                if session.question_set else None
            ),
            "status": enum_value(session.status),
            "started_at": session.started_at,
            "completed_at": session.completed_at,
            "created_at": session.created_at,
        })

    return {
        "total": len(results),
        "interviews": results,
    }


# ---------------------------------------------------------
# 5. CANDIDATE PERFORMANCE
# ---------------------------------------------------------

@router.get("/performance")
def get_candidate_performance(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Retrieve resume, interview, job relevance and
    overall scores for the candidate's applications.
    """

    candidate = get_candidate_profile(current_user, db)

    scored_applications = (
        db.query(Application, CandidateScore)
        .join(
            CandidateScore,
            CandidateScore.application_id == Application.id,
        )
        .options(joinedload(Application.job))
        .filter(
            Application.candidate_id == candidate.id
        )
        .order_by(Application.applied_at.desc())
        .all()
    )

    results = []

    for application, score in scored_applications:
        results.append({
            "application_id": str(application.id),
            "job_title": (
                application.job.title
                if application.job else None
            ),
            "application_status": enum_value(
                application.status
            ),
            "resume_score": score.resume_score,
            "interview_score": score.interview_score,
            "job_relevance_score": score.job_relevance_score,
            "overall_score": score.overall_score,
            "scoring_model": score.scoring_model,
            "model_version": score.model_version,
            "last_updated": score.updated_at,
        })

    valid_overall_scores = [
        item["overall_score"]
        for item in results
        if item["overall_score"] is not None
    ]

    average_overall_score = (
        round(
            sum(valid_overall_scores)
            / len(valid_overall_scores),
            2,
        )
        if valid_overall_scores else None
    )

    return {
        "total_scored_applications": len(results),
        "average_overall_score": average_overall_score,
        "performance": results,
    }


# ---------------------------------------------------------
# 6. INTERVIEW ANSWER / PROCESSING PROGRESS
# ---------------------------------------------------------

@router.get("/interview-progress")
def get_interview_progress(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Track the processing state of interview responses.

    Shows:
        - Uploaded answers
        - Processing status
        - Transcription availability
        - AI evaluation availability
    """

    candidate = get_candidate_profile(current_user, db)

    responses = (
        db.query(InterviewResponse)
        .join(
            InterviewSession,
            InterviewResponse.interview_session_id
            == InterviewSession.id,
        )
        .join(
            Application,
            InterviewSession.application_id == Application.id,
        )
        .options(
            joinedload(InterviewResponse.question),
            joinedload(InterviewResponse.transcription),
            joinedload(InterviewResponse.ai_evaluation),
            joinedload(InterviewResponse.interview_session),
        )
        .filter(
            Application.candidate_id == candidate.id
        )
        .order_by(InterviewResponse.created_at.desc())
        .all()
    )

    results = []

    for response in responses:
        transcription = response.transcription
        evaluation = response.ai_evaluation

        results.append({
            "response_id": str(response.id),
            "session_id": str(response.interview_session_id),
            "question_id": str(response.question_id),
            "question": (
                response.question.question_text
                if response.question else None
            ),
            "media_type": enum_value(response.media_type),
            "response_status": enum_value(
                response.response_status
            ),
            "duration_seconds": response.duration_seconds,
            "uploaded_at": response.created_at,

            "transcription": {
                "available": transcription is not None,
                "language": (
                    transcription.language
                    if transcription else None
                ),
                "created_at": (
                    transcription.created_at
                    if transcription else None
                ),
            },

            "evaluation": {
                "available": evaluation is not None,
                "overall_response_score": (
                    evaluation.overall_response_score
                    if evaluation else None
                ),
                "feedback": (
                    evaluation.feedback
                    if evaluation else None
                ),
                "created_at": (
                    evaluation.created_at
                    if evaluation else None
                ),
            },
        })

    total = len(results)

    return {
        "total_responses": total,
        "completed_uploads": sum(
            1 for item in results
            if item["response_status"] == "completed"
        ),
        "processing_uploads": sum(
            1 for item in results
            if item["response_status"] == "processing"
        ),
        "failed_uploads": sum(
            1 for item in results
            if item["response_status"] == "failed"
        ),
        "transcribed_responses": sum(
            1 for item in results
            if item["transcription"]["available"]
        ),
        "evaluated_responses": sum(
            1 for item in results
            if item["evaluation"]["available"]
        ),
        "responses": results,
    }


# ---------------------------------------------------------
# 7. CANDIDATE RESUME LIBRARY
# ---------------------------------------------------------

@router.get("/resumes")
def get_candidate_resumes(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    List all resumes uploaded by the candidate,
    including available parsed information.
    """

    candidate = get_candidate_profile(current_user, db)

    resumes = (
        db.query(Resume)
        .options(
            joinedload(Resume.parsed_resume)
        )
        .filter(
            Resume.candidate_id == candidate.id
        )
        .order_by(Resume.uploaded_at.desc())
        .all()
    )

    results = []

    for resume in resumes:
        parsed = resume.parsed_resume

        results.append({
            "resume_id": str(resume.id),
            "file_name": resume.file_name,
            "file_type": resume.file_type,
            "file_size": resume.file_size,
            "processing_status": enum_value(
                resume.processing_status
            ),
            "uploaded_at": resume.uploaded_at,
            "processed_at": resume.processed_at,

            "parsed_information": {
                "full_name": parsed.full_name,
                "email": parsed.email,
                "phone": parsed.phone,
                "summary": parsed.summary,
                "total_experience_years": (
                    parsed.total_experience_years
                ),
                "skills": (
                    parsed.parsed_data.get("skills", [])
                    if parsed.parsed_data else []
                ),
                "education": (
                    parsed.parsed_data.get("education", [])
                    if parsed.parsed_data else []
                ),
                "experience": (
                    parsed.parsed_data.get("experience", [])
                    if parsed.parsed_data else []
                ),
            } if parsed else None,
        })

    return {
        "total_resumes": len(results),
        "resumes": results,
    }


# ---------------------------------------------------------
# 8. CANDIDATE STATISTICS
# ---------------------------------------------------------

@router.get("/statistics")
def get_candidate_statistics(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Calculate high-level application and interview
    statistics for the candidate.
    """

    candidate = get_candidate_profile(current_user, db)

    applications = (
        db.query(Application)
        .filter(
            Application.candidate_id == candidate.id
        )
        .all()
    )

    application_status_counts = Counter(
        enum_value(application.status)
        for application in applications
    )

    sessions = (
        db.query(InterviewSession)
        .join(
            Application,
            InterviewSession.application_id == Application.id,
        )
        .filter(
            Application.candidate_id == candidate.id
        )
        .all()
    )

    interview_status_counts = Counter(
        enum_value(session.status)
        for session in sessions
    )

    total_applications = len(applications)
    total_interviews = len(sessions)

    shortlisted = application_status_counts["shortlisted"]
    completed_interviews = interview_status_counts["completed"]

    application_success_rate = (
        round(
            (shortlisted / total_applications) * 100,
            2,
        )
        if total_applications else 0
    )

    interview_completion_rate = (
        round(
            (completed_interviews / total_interviews) * 100,
            2,
        )
        if total_interviews else 0
    )

    return {
        "applications": {
            "total": total_applications,
            "status_distribution": dict(
                application_status_counts
            ),
            "shortlisted": shortlisted,
            "rejected": application_status_counts["rejected"],
            "success_rate_percentage": application_success_rate,
        },

        "interviews": {
            "total": total_interviews,
            "status_distribution": dict(
                interview_status_counts
            ),
            "completed": completed_interviews,
            "completion_rate_percentage": (
                interview_completion_rate
            ),
        },
    }

# ---------------------------------------------------------
# 4. CANDIDATE INTERVIEW OVERVIEW
# ---------------------------------------------------------

@router.get("/interviews")
def get_candidate_interviews(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    interview_status: str | None = Query(
        default=None,
        alias="status",
    ),
):
    """
    Retrieve interview sessions associated with the
    candidate's applications.
    """

    candidate = get_candidate_profile(current_user, db)

    query = (
        db.query(InterviewSession)
        .join(
            Application,
            InterviewSession.application_id == Application.id,
        )
        .options(
            joinedload(InterviewSession.application).joinedload(
                Application.job
            ),
            joinedload(InterviewSession.question_set),
        )
        .filter(
            Application.candidate_id == candidate.id
        )
    )

    if interview_status:
        valid_statuses = {
            enum_value(item)
            for item in InterviewStatus
        }

        if interview_status not in valid_statuses:
            raise HTTPException(
                status_code=400,
                detail="Invalid interview status.",
            )

        query = query.filter(
            InterviewSession.status == interview_status
        )

    sessions = (
        query
        .order_by(InterviewSession.created_at.desc())
        .all()
    )

    results = []

    for session in sessions:
        application = session.application

        results.append({
            "session_id": str(session.id),
            "application_id": str(session.application_id),
            "job_title": (
                application.job.title
                if application and application.job else None
            ),
            "question_set": (
                session.question_set.name
                if session.question_set else None
            ),
            "status": enum_value(session.status),
            "started_at": session.started_at,
            "completed_at": session.completed_at,
            "created_at": session.created_at,
        })

    return {
        "total": len(results),
        "interviews": results,
    }


# ---------------------------------------------------------
# 5. CANDIDATE PERFORMANCE
# ---------------------------------------------------------

@router.get("/performance")
def get_candidate_performance(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Retrieve resume, interview, job relevance and
    overall scores for the candidate's applications.
    """

    candidate = get_candidate_profile(current_user, db)

    scored_applications = (
        db.query(Application, CandidateScore)
        .join(
            CandidateScore,
            CandidateScore.application_id == Application.id,
        )
        .options(joinedload(Application.job))
        .filter(
            Application.candidate_id == candidate.id
        )
        .order_by(Application.applied_at.desc())
        .all()
    )

    results = []

    for application, score in scored_applications:
        results.append({
            "application_id": str(application.id),
            "job_title": (
                application.job.title
                if application.job else None
            ),
            "application_status": enum_value(
                application.status
            ),
            "resume_score": score.resume_score,
            "interview_score": score.interview_score,
            "job_relevance_score": score.job_relevance_score,
            "overall_score": score.overall_score,
            "scoring_model": score.scoring_model,
            "model_version": score.model_version,
            "last_updated": score.updated_at,
        })

    valid_overall_scores = [
        item["overall_score"]
        for item in results
        if item["overall_score"] is not None
    ]

    average_overall_score = (
        round(
            sum(valid_overall_scores)
            / len(valid_overall_scores),
            2,
        )
        if valid_overall_scores else None
    )

    return {
        "total_scored_applications": len(results),
        "average_overall_score": average_overall_score,
        "performance": results,
    }


# ---------------------------------------------------------
# 6. INTERVIEW ANSWER / PROCESSING PROGRESS
# ---------------------------------------------------------

@router.get("/interview-progress")
def get_interview_progress(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Track the processing state of interview responses.

    Shows:
        - Uploaded answers
        - Processing status
        - Transcription availability
        - AI evaluation availability
    """

    candidate = get_candidate_profile(current_user, db)

    responses = (
        db.query(InterviewResponse)
        .join(
            InterviewSession,
            InterviewResponse.interview_session_id
            == InterviewSession.id,
        )
        .join(
            Application,
            InterviewSession.application_id == Application.id,
        )
        .options(
            joinedload(InterviewResponse.question),
            joinedload(InterviewResponse.transcription),
            joinedload(InterviewResponse.ai_evaluation),
            joinedload(InterviewResponse.interview_session),
        )
        .filter(
            Application.candidate_id == candidate.id
        )
        .order_by(InterviewResponse.created_at.desc())
        .all()
    )

    results = []

    for response in responses:
        transcription = response.transcription
        evaluation = response.ai_evaluation

        results.append({
            "response_id": str(response.id),
            "session_id": str(response.interview_session_id),
            "question_id": str(response.question_id),
            "question": (
                response.question.question_text
                if response.question else None
            ),
            "media_type": enum_value(response.media_type),
            "response_status": enum_value(
                response.response_status
            ),
            "duration_seconds": response.duration_seconds,
            "uploaded_at": response.created_at,

            "transcription": {
                "available": transcription is not None,
                "language": (
                    transcription.language
                    if transcription else None
                ),
                "created_at": (
                    transcription.created_at
                    if transcription else None
                ),
            },

            "evaluation": {
                "available": evaluation is not None,
                "overall_response_score": (
                    evaluation.overall_response_score
                    if evaluation else None
                ),
                "feedback": (
                    evaluation.feedback
                    if evaluation else None
                ),
                "created_at": (
                    evaluation.created_at
                    if evaluation else None
                ),
            },
        })

    total = len(results)

    return {
        "total_responses": total,
        "completed_uploads": sum(
            1 for item in results
            if item["response_status"] == "completed"
        ),
        "processing_uploads": sum(
            1 for item in results
            if item["response_status"] == "processing"
        ),
        "failed_uploads": sum(
            1 for item in results
            if item["response_status"] == "failed"
        ),
        "transcribed_responses": sum(
            1 for item in results
            if item["transcription"]["available"]
        ),
        "evaluated_responses": sum(
            1 for item in results
            if item["evaluation"]["available"]
        ),
        "responses": results,
    }


# ---------------------------------------------------------
# 7. CANDIDATE RESUME LIBRARY
# ---------------------------------------------------------

@router.get("/resumes")
def get_candidate_resumes(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    List all resumes uploaded by the candidate,
    including available parsed information.
    """

    candidate = get_candidate_profile(current_user, db)

    resumes = (
        db.query(Resume)
        .options(
            joinedload(Resume.parsed_resume)
        )
        .filter(
            Resume.candidate_id == candidate.id
        )
        .order_by(Resume.uploaded_at.desc())
        .all()
    )

    results = []

    for resume in resumes:
        parsed = resume.parsed_resume

        results.append({
            "resume_id": str(resume.id),
            "file_name": resume.file_name,
            "file_type": resume.file_type,
            "file_size": resume.file_size,
            "processing_status": enum_value(
                resume.processing_status
            ),
            "uploaded_at": resume.uploaded_at,
            "processed_at": resume.processed_at,

            "parsed_information": {
                "full_name": parsed.full_name,
                "email": parsed.email,
                "phone": parsed.phone,
                "summary": parsed.summary,
                "total_experience_years": (
                    parsed.total_experience_years
                ),
                "skills": (
                    parsed.parsed_data.get("skills", [])
                    if parsed.parsed_data else []
                ),
                "education": (
                    parsed.parsed_data.get("education", [])
                    if parsed.parsed_data else []
                ),
                "experience": (
                    parsed.parsed_data.get("experience", [])
                    if parsed.parsed_data else []
                ),
            } if parsed else None,
        })

    return {
        "total_resumes": len(results),
        "resumes": results,
    }


# ---------------------------------------------------------
# 8. CANDIDATE STATISTICS
# ---------------------------------------------------------

@router.get("/statistics")
def get_candidate_statistics(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Calculate high-level application and interview
    statistics for the candidate.
    """

    candidate = get_candidate_profile(current_user, db)

    applications = (
        db.query(Application)
        .filter(
            Application.candidate_id == candidate.id
        )
        .all()
    )

    application_status_counts = Counter(
        enum_value(application.status)
        for application in applications
    )

    sessions = (
        db.query(InterviewSession)
        .join(
            Application,
            InterviewSession.application_id == Application.id,
        )
        .filter(
            Application.candidate_id == candidate.id
        )
        .all()
    )

    interview_status_counts = Counter(
        enum_value(session.status)
        for session in sessions
    )

    total_applications = len(applications)
    total_interviews = len(sessions)

    shortlisted = application_status_counts["shortlisted"]
    completed_interviews = interview_status_counts["completed"]

    application_success_rate = (
        round(
            (shortlisted / total_applications) * 100,
            2,
        )
        if total_applications else 0
    )

    interview_completion_rate = (
        round(
            (completed_interviews / total_interviews) * 100,
            2,
        )
        if total_interviews else 0
    )

    return {
        "applications": {
            "total": total_applications,
            "status_distribution": dict(
                application_status_counts
            ),
            "shortlisted": shortlisted,
            "rejected": application_status_counts["rejected"],
            "success_rate_percentage": application_success_rate,
        },

        "interviews": {
            "total": total_interviews,
            "status_distribution": dict(
                interview_status_counts
            ),
            "completed": completed_interviews,
            "completion_rate_percentage": (
                interview_completion_rate
            ),
        },
    }
