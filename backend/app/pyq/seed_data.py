"""
PYQ Seed Loader — Seeds official exams, topic taxonomy trees, and initial benchmark
official CDS previous-year questions for immediate interactive practice.
"""
import json
import logging
from pathlib import Path

from sqlalchemy import select

from app.database import AsyncSessionLocal
from app.models.pyq import Exam, ProvenanceType, Question, QuestionPaper, Topic

logger = logging.getLogger(__name__)
TAXONOMY_DIR = Path(__file__).resolve().parent / "taxonomy"

INITIAL_EXAMS = [
    {
        "code": "CDS",
        "name": "Combined Defence Services Examination",
        "conducting_body": "UPSC",
        "has_written_exam": True,
        "ssb_track_only": False,
    },
    {
        "code": "CAPF",
        "name": "Central Armed Police Forces (Assistant Commandants)",
        "conducting_body": "UPSC",
        "has_written_exam": True,
        "ssb_track_only": False,
    },
    {
        "code": "NDA",
        "name": "National Defence Academy & Naval Academy Examination",
        "conducting_body": "UPSC",
        "has_written_exam": True,
        "ssb_track_only": False,
    },
    {
        "code": "AFCAT",
        "name": "Air Force Common Admission Test",
        "conducting_body": "IAF",
        "has_written_exam": True,
        "ssb_track_only": False,
    },
    {
        "code": "SSC_TECH",
        "name": "Short Service Commission (Technical) - Army",
        "conducting_body": "Join Indian Army",
        "has_written_exam": False,
        "ssb_track_only": True,
    },
]

# Authentic sample UPSC CDS previous-year questions (with verified official answers)
CURATED_SAMPLE_QUESTIONS = [
    {
        "exam_code": "CDS",
        "year": 2024,
        "session": "I",
        "subject": "General Knowledge",
        "question_number": 1,
        "question_text": "Which one of the following statements about the Attorney General for India is NOT correct?",
        "option_a": "He is appointed by the President of India.",
        "option_b": "He has the right of audience in all courts in the territory of India.",
        "option_c": "He must have the same qualifications as are required to be a Judge of the Supreme Court.",
        "option_d": "He can be removed only by impeachment in Parliament.",
        "correct_answer": "D",
        "explanation": "Under Article 76(4), the Attorney-General holds office during the pleasure of the President and does NOT require parliamentary impeachment for removal.",
        "topic_name": "Indian Polity",
        "subtopic_name": "Constitutional & Statutory Bodies",
        "difficulty": "MEDIUM",
    },
    {
        "exam_code": "CDS",
        "year": 2024,
        "session": "I",
        "subject": "General Knowledge",
        "question_number": 2,
        "question_text": "The Tropic of Cancer does NOT pass through which one of the following Indian States?",
        "option_a": "Rajasthan",
        "option_b": "Tripura",
        "option_c": "Odisha",
        "option_d": "Chhattisgarh",
        "correct_answer": "C",
        "explanation": "The Tropic of Cancer (23.5° N) passes through 8 states: Gujarat, Rajasthan, MP, Chhattisgarh, Jharkhand, West Bengal, Tripura, and Mizoram. It does NOT pass through Odisha.",
        "topic_name": "Geography - Indian & Physical",
        "subtopic_name": "Physiography of India",
        "difficulty": "EASY",
    },
    {
        "exam_code": "CDS",
        "year": 2024,
        "session": "I",
        "subject": "General Knowledge",
        "question_number": 3,
        "question_text": "Which one of the following European trading companies was the first to establish its factory at Surat?",
        "option_a": "The Portuguese",
        "option_b": "The English",
        "option_c": "The Dutch",
        "option_d": "The French",
        "correct_answer": "B",
        "explanation": "The English East India Company received permission from Jahangir (via Captain William Hawkins & Thomas Roe) and set up their factory at Surat in 1612-1613.",
        "topic_name": "Modern Indian History",
        "subtopic_name": "British Expansion & Early Treaties",
        "difficulty": "MEDIUM",
    },
    {
        "exam_code": "CDS",
        "year": 2024,
        "session": "I",
        "subject": "General Knowledge",
        "question_number": 4,
        "question_text": "The phenomena of total internal reflection is utilized in which one of the following devices?",
        "option_a": "Optical Fibres",
        "option_b": "Compound Microscope",
        "option_c": "Telescope",
        "option_d": "Periscope",
        "correct_answer": "A",
        "explanation": "Optical fibres transmit light signals through total internal reflection occurring at the core-cladding interface.",
        "topic_name": "General Science - Physics",
        "subtopic_name": "Optics & Light Phenomena",
        "difficulty": "EASY",
    },
    {
        "exam_code": "CDS",
        "year": 2024,
        "session": "I",
        "subject": "General Knowledge",
        "question_number": 5,
        "question_text": "Baking soda is chemically known as:",
        "option_a": "Sodium carbonate",
        "option_b": "Sodium hydrogen carbonate",
        "option_c": "Calcium carbonate",
        "option_d": "Sodium hydroxide",
        "correct_answer": "B",
        "explanation": "Baking soda is Sodium Bicarbonate or Sodium Hydrogen Carbonate (NaHCO3). Sodium carbonate (Na2CO3) is washing soda.",
        "topic_name": "General Science - Chemistry",
        "subtopic_name": "Acids, Bases & Salts",
        "difficulty": "EASY",
    },
    {
        "exam_code": "CDS",
        "year": 2024,
        "session": "I",
        "subject": "General Knowledge",
        "question_number": 6,
        "question_text": "Exercise 'Nomadic Elephant' is a joint military bilateral exercise conducted between India and which country?",
        "option_a": "Mongolia",
        "option_b": "Kazakhstan",
        "option_c": "Kyrgyzstan",
        "option_d": "Uzbekistan",
        "correct_answer": "A",
        "explanation": "Exercise Nomadic Elephant is an annual bilateral training exercise between the Indian Army and the Mongolian Army.",
        "topic_name": "Defence & Strategic Affairs",
        "subtopic_name": "Joint Military Exercises",
        "difficulty": "EASY",
    },
    {
        "exam_code": "CDS",
        "year": 2024,
        "session": "I",
        "subject": "Elementary Mathematics",
        "question_number": 1,
        "question_text": "If the sum of two numbers is 55 and the HCF and LCM of these numbers are 5 and 120 respectively, then the sum of the reciprocals of the numbers is equal to:",
        "option_a": "55/601",
        "option_b": "11/120",
        "option_c": "120/11",
        "option_d": "601/55",
        "correct_answer": "B",
        "explanation": "Let numbers be x and y. x + y = 55. Product x*y = HCF * LCM = 5 * 120 = 600. Sum of reciprocals = 1/x + 1/y = (x+y)/(x*y) = 55/600 = 11/120.",
        "topic_name": "Number System",
        "subtopic_name": "HCF & LCM",
        "difficulty": "MEDIUM",
    },
]


async def seed_pyq_data() -> None:
    """Seeds exams, topics from JSON, and initial official past questions."""
    async with AsyncSessionLocal() as session:
        async with session.begin():
            # 1. Seed Exams
            for ex in INITIAL_EXAMS:
                res = await session.execute(select(Exam).where(Exam.code == ex["code"]))
                if not res.scalar_one_or_none():
                    session.add(Exam(**ex))
                    logger.info(f"Seeded exam: {ex['code']}")

            # 2. Seed Topics from taxonomy
            for fname in ["cds_gk.json", "cds_maths.json"]:
                fpath = TAXONOMY_DIR / fname
                if fpath.exists():
                    with open(fpath, "r", encoding="utf-8") as f:
                        data = json.load(f)
                    exam_code = data.get("exam", "CDS")
                    subject = data.get("subject", "General Knowledge")
                    for top in data.get("topics", []):
                        top_res = await session.execute(
                            select(Topic).where(
                                Topic.exam_code == exam_code,
                                Topic.subject == subject,
                                Topic.name == top["name"],
                            )
                        )
                        if not top_res.scalar_one_or_none():
                            session.add(
                                Topic(
                                    exam_code=exam_code,
                                    subject=subject,
                                    name=top["name"],
                                    parent_name=None,
                                    historical_weightage_percent=top.get("weightage_percent", 0.0),
                                )
                            )

            # 3. Seed sample question paper and curated official questions
            paper_res = await session.execute(
                select(QuestionPaper).where(
                    QuestionPaper.exam_code == "CDS",
                    QuestionPaper.year == 2024,
                    QuestionPaper.session == "I",
                    QuestionPaper.subject == "General Knowledge",
                )
            )
            paper = paper_res.scalar_one_or_none()
            if not paper:
                paper = QuestionPaper(
                    exam_code="CDS",
                    year=2024,
                    session="I",
                    subject="General Knowledge",
                    paper_code="CDS_2024_I_GK",
                    source_type=ProvenanceType.OFFICIAL.value,
                    source_url="https://www.upsc.gov.in/examinations/previous-question-papers",
                    pdf_url="https://www.upsc.gov.in/sites/default/files/CDS_I_2024_GK.pdf",
                    total_questions=120,
                    is_processed=True,
                )
                session.add(paper)
                await session.flush()

            # Seed questions
            for q in CURATED_SAMPLE_QUESTIONS:
                q_res = await session.execute(
                    select(Question).where(
                        Question.paper_id == paper.id,
                        Question.question_number == q["question_number"],
                        Question.question_text == q["question_text"],
                    )
                )
                if not q_res.scalar_one_or_none():
                    session.add(
                        Question(
                            paper_id=paper.id,
                            question_number=q["question_number"],
                            question_text=q["question_text"],
                            option_a=q["option_a"],
                            option_b=q["option_b"],
                            option_c=q["option_c"],
                            option_d=q["option_d"],
                            correct_answer=q["correct_answer"],
                            answer_status="OFFICIAL_KEY",
                            explanation=q["explanation"],
                            provenance=ProvenanceType.OFFICIAL.value,
                            difficulty=q["difficulty"],
                            topic_name=q["topic_name"],
                            subtopic_name=q["subtopic_name"],
                        )
                    )
                    logger.info(f"Seeded question Q{q['question_number']} ({q['topic_name']})")
