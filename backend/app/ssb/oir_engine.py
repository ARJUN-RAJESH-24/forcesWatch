"""
OIR Timed Test & Aptitude Engine — Drives timed tests, measures speed (seconds/question)
and accuracy separately, computes SSB OIR Rating (OIR 1 to 5), and diagnoses weak areas.
"""
from datetime import datetime, timezone
import logging
from typing import Any
import uuid

from sqlalchemy import func, select

from app.database import AsyncSessionLocal
from app.models.oir import OIRAttempt, OIRQuestion, OIRTestSession, OIRType

logger = logging.getLogger(__name__)


class OIREngine:
    async def start_session(
        self,
        telegram_chat_id: str,
        total_questions: int = 20,
        time_limit_minutes: int = 15,
    ) -> tuple[OIRTestSession, list[OIRQuestion]]:
        """Starts a timed OIR session with a balanced mix of Verbal and Non-Verbal questions."""
        async with AsyncSessionLocal() as session:
            async with session.begin():
                # Fetch questions
                half = total_questions // 2
                v_res = await session.execute(
                    select(OIRQuestion).where(OIRQuestion.oir_type == OIRType.VERBAL.value).order_by(func.random()).limit(half)
                )
                verbal_qs = list(v_res.scalars().all())

                nv_res = await session.execute(
                    select(OIRQuestion).where(OIRQuestion.oir_type == OIRType.NON_VERBAL.value).order_by(func.random()).limit(total_questions - len(verbal_qs))
                )
                non_verbal_qs = list(nv_res.scalars().all())

                selected_questions = verbal_qs + non_verbal_qs
                # Fallback if specific type count is low
                if len(selected_questions) < total_questions:
                    rem_res = await session.execute(select(OIRQuestion).order_by(func.random()).limit(total_questions))
                    selected_questions = list(rem_res.scalars().all())

                test_session = OIRTestSession(
                    telegram_chat_id=telegram_chat_id,
                    total_questions=len(selected_questions),
                    time_limit_minutes=time_limit_minutes,
                    verbal_count=len(verbal_qs),
                    non_verbal_count=len(non_verbal_qs),
                    current_question_index=0,
                    score=0,
                    is_completed=False,
                )
                session.add(test_session)
                await session.flush()

                return test_session, selected_questions

    async def get_next_question(self, session_id: uuid.UUID) -> OIRQuestion | None:
        """Fetches the next unattempted question for the active session."""
        async with AsyncSessionLocal() as session:
            sess_res = await session.execute(
                select(OIRTestSession).where(OIRTestSession.id == session_id)
            )
            test_sess = sess_res.scalar_one_or_none()
            if not test_sess or test_sess.is_completed:
                return None

            att_res = await session.execute(
                select(OIRAttempt.question_id).where(OIRAttempt.session_id == session_id)
            )
            attempted_ids = set(att_res.scalars().all())

            q_query = select(OIRQuestion)
            if attempted_ids:
                q_query = q_query.where(OIRQuestion.id.not_in(attempted_ids))
            q_res = await session.execute(q_query.order_by(func.random()).limit(1))
            return q_res.scalar_one_or_none()

    async def record_answer_and_progress(
        self,
        session_id: uuid.UUID,
        question_id: uuid.UUID,
        chosen_opt: str,
        time_taken_seconds: float,
    ) -> dict[str, Any]:
        """Records an answer submission with precise time taken in seconds."""
        chosen_opt = chosen_opt.strip().upper()

        async with AsyncSessionLocal() as session:
            async with session.begin():
                # Fetch session
                sess_res = await session.execute(
                    select(OIRTestSession).where(OIRTestSession.id == session_id)
                )
                test_sess = sess_res.scalar_one_or_none()
                if not test_sess:
                    return {"error": "Session not found"}

                # Fetch question
                q_res = await session.execute(select(OIRQuestion).where(OIRQuestion.id == question_id))
                question = q_res.scalar_one_or_none()
                if not question:
                    return {"error": "Question not found"}

                is_correct = chosen_opt == question.correct_answer.strip().upper()
                if is_correct:
                    test_sess.score += 1

                # Record individual attempt
                attempt = OIRAttempt(
                    session_id=test_sess.id,
                    question_id=question.id,
                    selected_option=chosen_opt,
                    is_correct=is_correct,
                    time_taken_seconds=time_taken_seconds,
                )
                session.add(attempt)

                test_sess.current_question_index += 1
                test_sess.total_time_seconds += int(time_taken_seconds)

                is_finished = test_sess.current_question_index >= test_sess.total_questions
                if is_finished:
                    test_sess.is_completed = True
                    test_sess.accuracy_percent = round((test_sess.score / test_sess.total_questions) * 100, 1) if test_sess.total_questions > 0 else 0.0
                    test_sess.avg_time_per_question = round(test_sess.total_time_seconds / test_sess.total_questions, 1) if test_sess.total_questions > 0 else 0.0

                return {
                    "is_correct": is_correct,
                    "correct_answer": question.correct_answer,
                    "explanation": question.explanation,
                    "is_finished": is_finished,
                    "current_score": test_sess.score,
                    "current_index": test_sess.current_question_index,
                    "total_questions": test_sess.total_questions,
                    "time_taken": round(time_taken_seconds, 1),
                }

    async def get_session_report(self, session_id: uuid.UUID) -> dict[str, Any]:
        """Computes comprehensive OIR report with SSB Rating (OIR 1 to 5) and topic diagnosis."""
        async with AsyncSessionLocal() as session:
            sess_res = await session.execute(
                select(OIRTestSession).where(OIRTestSession.id == session_id)
            )
            test_sess = sess_res.scalar_one_or_none()
            if not test_sess:
                return {}

            # Fetch attempts with question topics
            attempts_res = await session.execute(
                select(OIRAttempt, OIRQuestion)
                .join(OIRQuestion, OIRAttempt.question_id == OIRQuestion.id)
                .where(OIRAttempt.session_id == session_id)
            )
            rows = attempts_res.all()

            # Breakdown by Verbal vs Non-Verbal
            verbal_correct = sum(1 for att, q in rows if q.oir_type == OIRType.VERBAL.value and att.is_correct)
            verbal_total = sum(1 for att, q in rows if q.oir_type == OIRType.VERBAL.value)

            nv_correct = sum(1 for att, q in rows if q.oir_type == OIRType.NON_VERBAL.value and att.is_correct)
            nv_total = sum(1 for att, q in rows if q.oir_type == OIRType.NON_VERBAL.value)

            # Topic breakdown
            topic_stats: dict[str, dict] = {}
            for att, q in rows:
                t = q.topic
                if t not in topic_stats:
                    topic_stats[t] = {"total": 0, "correct": 0, "total_time": 0.0}
                topic_stats[t]["total"] += 1
                if att.is_correct:
                    topic_stats[t]["correct"] += 1
                topic_stats[t]["total_time"] += att.time_taken_seconds

            weak_areas = []
            for t, stats in topic_stats.items():
                acc = (stats["correct"] / stats["total"]) * 100 if stats["total"] > 0 else 0
                avg_time = stats["total_time"] / stats["total"] if stats["total"] > 0 else 0
                if acc < 60.0 or avg_time > 45.0:
                    weak_areas.append(t)

            accuracy = test_sess.accuracy_percent

            # Determine official SSB OIR Rating
            if accuracy >= 85.0 and test_sess.avg_time_per_question <= 35.0:
                oir_rating = "OIR 1 (Outstanding / Top Tier)"
            elif accuracy >= 75.0:
                oir_rating = "OIR 2 (Above Average / Strong Selection)"
            elif accuracy >= 65.0:
                oir_rating = "OIR 3 (Average)"
            elif accuracy >= 50.0:
                oir_rating = "OIR 4 (Below Average / Risk)"
            else:
                oir_rating = "OIR 5 (Unsatisfactory)"

            return {
                "score": test_sess.score,
                "total_questions": test_sess.total_questions,
                "accuracy": accuracy,
                "total_time_seconds": test_sess.total_time_seconds,
                "avg_time_per_question": test_sess.avg_time_per_question,
                "verbal_score": f"{verbal_correct}/{verbal_total}",
                "non_verbal_score": f"{nv_correct}/{nv_total}",
                "oir_rating": oir_rating,
                "weak_areas": weak_areas,
            }
