"""
Models package — import all models here so Alembic can discover them.
"""
from .base import Base, TimestampMixin, UUIDMixin
from .eligibility_rule import EligibilityRule, GenderEnum
from .entry import CommissionType, Entry, EntryType, GenderRestriction
from .force import Force
from .news import NewsArticle, NewsCategory
from .notification import Notification, NotificationStatus, SourceType
from .oir import OIRAttempt, OIRDifficulty, OIRQuestion, OIRTestSession, OIRType, SSBPsychPrompt
from .pyq import Exam, ProvenanceType, Question, QuestionPaper, Topic, UserAttempt
from .source import CrawlPriority, Source, SourceStatus
from .user import User
from .user_notification_status import UserNotificationStatus

__all__ = [
    "Base",
    "UUIDMixin",
    "TimestampMixin",
    "Force",
    "Source",
    "CrawlPriority",
    "SourceStatus",
    "Entry",
    "EntryType",
    "CommissionType",
    "GenderRestriction",
    "Notification",
    "NotificationStatus",
    "SourceType",
    "EligibilityRule",
    "GenderEnum",
    "User",
    "UserNotificationStatus",
    "Exam",
    "QuestionPaper",
    "Question",
    "Topic",
    "UserAttempt",
    "ProvenanceType",
    "OIRQuestion",
    "OIRTestSession",
    "OIRAttempt",
    "SSBPsychPrompt",
    "OIRType",
    "OIRDifficulty",
    "NewsArticle",
    "NewsCategory",
]
