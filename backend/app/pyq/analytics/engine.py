"""
PYQ Analytics & Adaptive Engine — Analyzes question weightages,
tracks user accuracy by topic, and generates adaptive practice sets.
"""
import logging
from typing import Any

from sqlalchemy import case, func, select

from app.database import AsyncSessionLocal
from app.models.pyq import Question, QuestionPaper, UserAttempt

logger = logging.getLogger(__name__)


class PYQAnalyticsEngine:
    async def get_topic_distribution(self, exam_code: str = "CDS", subject: str = "General Knowledge") -> list[dict[str, Any]]:
        """Calculates percentage share of each topic across all stored past papers."""
        async with AsyncSessionLocal() as session:
            stmt = (
                select(
                    Question.topic_name,
                    func.count(Question.id).label("count")
                )
                .join(QuestionPaper, Question.paper_id == QuestionPaper.id)
                .where(
                    QuestionPaper.exam_code == exam_code,
                    QuestionPaper.subject == subject,
                )
                .group_by(Question.topic_name)
                .order_by(func.count(Question.id).desc())
            )
            res = await session.execute(stmt)
            rows = res.all()

            total = sum(r[1] for r in rows) or 1
            return [
                {
                    "topic": r[0] or "Unclassified",
                    "question_count": r[1],
                    "percentage": round((r[1] / total) * 100, 1),
                }
                for r in rows
            ]

    async def get_user_performance(self, telegram_chat_id: str) -> dict[str, Any]:
        """Calculates user accuracy broken down by topic and identifies weak areas."""
        async with AsyncSessionLocal() as session:
            stmt = (
                select(
                    Question.topic_name,
                    func.count(UserAttempt.id).label("total_attempts"),
                    func.sum(case((UserAttempt.is_correct.is_(True), 1), else_=0)).label("correct_attempts")
                )
                .join(Question, UserAttempt.question_id == Question.id)
                .where(UserAttempt.telegram_chat_id == telegram_chat_id)
                .group_by(Question.topic_name)
            )
            res = await session.execute(stmt)
            rows = res.all()

            topic_stats = []
            for r in rows:
                topic = r[0] or "General"
                attempts = r[1]
                correct = r[2] or 0
                accuracy = round((correct / attempts) * 100, 1) if attempts > 0 else 0.0
                topic_stats.append({
                    "topic": topic,
                    "attempts": attempts,
                    "correct": correct,
                    "accuracy": accuracy,
                    "is_weak": accuracy < 60.0,
                })

            # Sort by lowest accuracy first (weakest topics)
            topic_stats.sort(key=lambda x: x["accuracy"])
            weak_topics = [t["topic"] for t in topic_stats if t["is_weak"]]

            total_attempts = sum(t["attempts"] for t in topic_stats)
            total_correct = sum(t["correct"] for t in topic_stats)
            overall_acc = round((total_correct / total_attempts) * 100, 1) if total_attempts > 0 else 0.0

            return {
                "total_attempts": total_attempts,
                "overall_accuracy": overall_acc,
                "topic_breakdown": topic_stats,
                "weak_topics": weak_topics,
            }

    async def get_adaptive_questions(
        self,
        telegram_chat_id: str,
        exam_code: str = "CDS",
        subject: str = "General Knowledge",
        count: int = 1,
    ) -> list[Question]:
        """
        Returns practice questions tailored to user's weak topics and not yet attempted.
        Randomizes order and cycles through questions without repetition.
        """
        perf = await self.get_user_performance(telegram_chat_id)
        weak_topics = perf.get("weak_topics", [])

        async with AsyncSessionLocal() as session:
            # 1. Fetch attempted question IDs for this user
            att_stmt = select(UserAttempt.question_id).where(UserAttempt.telegram_chat_id == telegram_chat_id)
            att_res = await session.execute(att_stmt)
            attempted_ids = set(att_res.scalars().all())

            questions = []
            # 2. Try weak topics first (if user has any)
            if weak_topics:
                weak_q = (
                    select(Question)
                    .join(QuestionPaper, Question.paper_id == QuestionPaper.id)
                    .where(
                        QuestionPaper.exam_code == exam_code,
                        Question.topic_name.in_(weak_topics),
                    )
                )
                if attempted_ids:
                    weak_q = weak_q.where(Question.id.not_in(attempted_ids))
                weak_res = await session.execute(weak_q.order_by(func.random()).limit(count))
                questions = list(weak_res.scalars().all())

            # 3. Fetch unattempted questions from the target exam & subject
            if len(questions) < count:
                rem_needed = count - len(questions)
                q_stmt = (
                    select(Question)
                    .join(QuestionPaper, Question.paper_id == QuestionPaper.id)
                    .where(QuestionPaper.exam_code == exam_code)
                )
                if subject:
                    q_stmt = q_stmt.where(QuestionPaper.subject == subject)
                if attempted_ids:
                    q_stmt = q_stmt.where(Question.id.not_in(attempted_ids))
                q_res = await session.execute(q_stmt.order_by(func.random()).limit(rem_needed))
                questions.extend(q_res.scalars().all())

            # 4. If all target questions were attempted, recycle randomly
            if len(questions) < count:
                rem_needed = count - len(questions)
                cycling_stmt = (
                    select(Question)
                    .join(QuestionPaper, Question.paper_id == QuestionPaper.id)
                    .where(QuestionPaper.exam_code == exam_code)
                )
                if subject:
                    cycling_stmt = cycling_stmt.where(QuestionPaper.subject == subject)
                cycling_res = await session.execute(cycling_stmt.order_by(func.random()).limit(rem_needed))
                questions.extend(cycling_res.scalars().all())

            # 5. Global fallback across any question in bank
            if not questions:
                global_stmt = select(Question).order_by(func.random()).limit(count)
                global_res = await session.execute(global_stmt)
                questions = list(global_res.scalars().all())

            return questions
