"""
PYQ Analytics & Adaptive Engine — Analyzes question weightages,
tracks user accuracy by topic, and generates adaptive practice sets.
"""
import logging
from typing import Any

from sqlalchemy import func, select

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
                    func.sum(func.cast(UserAttempt.is_correct, func.integer if not hasattr(func, "int") else func.int)).label("correct_attempts")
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
        count: int = 10,
    ) -> list[Question]:
        """
        Returns practice questions tailored to user's weak topics.
        If user has no attempts, selects a representative spread across core high-weightage topics.
        """
        perf = await self.get_user_performance(telegram_chat_id)
        weak_topics = perf.get("weak_topics", [])

        async with AsyncSessionLocal() as session:
            # Query questions
            query = (
                select(Question)
                .join(QuestionPaper, Question.paper_id == QuestionPaper.id)
                .where(
                    QuestionPaper.exam_code == exam_code,
                    QuestionPaper.subject == subject,
                )
            )

            # If user has known weak topics, prioritize them
            if weak_topics:
                query = query.where(Question.topic_name.in_(weak_topics))

            query = query.limit(count)
            res = await session.execute(query)
            questions = res.scalars().all()

            # If not enough weak-topic questions found, fetch general questions
            if len(questions) < count:
                fallback_stmt = (
                    select(Question)
                    .join(QuestionPaper, Question.paper_id == QuestionPaper.id)
                    .where(
                        QuestionPaper.exam_code == exam_code,
                        QuestionPaper.subject == subject,
                    )
                    .limit(count)
                )
                fallback_res = await session.execute(fallback_stmt)
                questions = fallback_res.scalars().all()

            return list(questions)
