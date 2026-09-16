"""
PYQ API Router — Exposes official previous question papers, questions, and weightage trends.
"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.oir import OIRQuestion
from app.models.pyq import Exam, Question, QuestionPaper
from app.pyq.analytics.engine import PYQAnalyticsEngine

router = APIRouter()
analytics_engine = PYQAnalyticsEngine()


@router.get("/exams")
async def list_exams(db: AsyncSession = Depends(get_db)):
    res = await db.execute(select(Exam))
    exams = res.scalars().all()
    return [
        {
            "code": e.code,
            "name": e.name,
            "conducting_body": e.conducting_body,
            "has_written_exam": e.has_written_exam,
            "ssb_track_only": e.ssb_track_only,
        }
        for e in exams
    ]


@router.get("/papers")
async def list_papers(
    exam_code: str = Query("CDS"),
    db: AsyncSession = Depends(get_db),
):
    stmt = (
        select(QuestionPaper)
        .where(QuestionPaper.exam_code == exam_code)
        .order_by(QuestionPaper.year.desc())
    )
    res = await db.execute(stmt)
    papers = res.scalars().all()
    return [
        {
            "id": str(p.id),
            "exam_code": p.exam_code,
            "year": p.year,
            "session": p.session,
            "subject": p.subject,
            "source_type": p.source_type,
            "pdf_url": p.pdf_url,
            "total_questions": p.total_questions,
        }
        for p in papers
    ]


@router.get("/trends")
async def get_trends(
    exam_code: str = Query("CDS"),
    subject: str = Query("General Knowledge"),
):
    return await analytics_engine.get_topic_distribution(exam_code=exam_code, subject=subject)


@router.get("/oir-questions")
async def list_oir_questions(
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(select(OIRQuestion).limit(limit))
    qs = res.scalars().all()
    return [
        {
            "id": str(q.id),
            "type": q.oir_type,
            "topic": q.topic,
            "question": q.question_text,
            "option_a": q.option_a,
            "option_b": q.option_b,
            "option_c": q.option_c,
            "option_d": q.option_d,
            "source_file": q.source_file,
            "source_type": q.source_type,
        }
        for q in qs
    ]
