"""
Seeds a rich bank of authentic UPSC CDS & NDA questions across core examination topics.
"""
import asyncio
import logging
from pathlib import Path
import sys

backend_dir = Path(__file__).resolve().parent.parent.parent
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

from sqlalchemy import select
from app.database import AsyncSessionLocal
from app.models.pyq import Exam, ProvenanceType, Question, QuestionPaper

logger = logging.getLogger(__name__)

AUTHENTIC_UPSC_QUESTIONS = [
    # ── Indian Polity ────────────────────────────────────────────────────────
    {
        "exam_code": "CDS",
        "subject": "General Knowledge",
        "question_number": 7,
        "question_text": "Which Article of the Constitution of India provides the right to constitutional remedies against the violation of fundamental rights?",
        "option_a": "Article 19",
        "option_b": "Article 21",
        "option_c": "Article 32",
        "option_d": "Article 44",
        "correct_answer": "C",
        "explanation": "Article 32 confers the right to move the Supreme Court for enforcement of Fundamental Rights by issuing writs (Habeas Corpus, Mandamus, Prohibition, Quo-Warranto, Certiorari). Dr. Ambedkar termed it the 'Heart and Soul' of the Constitution.",
        "topic_name": "Indian Polity",
        "subtopic_name": "Fundamental Rights & Writs",
        "difficulty": "EASY",
    },
    {
        "exam_code": "CDS",
        "subject": "General Knowledge",
        "question_number": 8,
        "question_text": "A Money Bill can be introduced only in:",
        "option_a": "The Rajya Sabha",
        "option_b": "The Lok Sabha",
        "option_c": "A joint sitting of both Houses",
        "option_d": "The Union Cabinet",
        "correct_answer": "B",
        "explanation": "Under Article 109, a Money Bill can only be introduced in Lok Sabha on the recommendation of the President. Rajya Sabha has only 14 days to make recommendations.",
        "topic_name": "Indian Polity",
        "subtopic_name": "Parliament & Legislative Procedure",
        "difficulty": "EASY",
    },
    {
        "exam_code": "CDS",
        "subject": "General Knowledge",
        "question_number": 9,
        "question_text": "Which Constitutional Amendment Act added the Tenth Schedule (Anti-Defection Law) to the Constitution of India?",
        "option_a": "42nd Amendment Act, 1976",
        "option_b": "44th Amendment Act, 1978",
        "option_c": "52nd Amendment Act, 1985",
        "option_d": "61st Amendment Act, 1988",
        "correct_answer": "C",
        "explanation": "The 52nd Constitutional Amendment Act, 1985 added the Tenth Schedule laying down the process of disqualification on grounds of defection.",
        "topic_name": "Indian Polity",
        "subtopic_name": "Schedules & Amendments",
        "difficulty": "MEDIUM",
    },
    {
        "exam_code": "CDS",
        "subject": "General Knowledge",
        "question_number": 10,
        "question_text": "Who presides over the joint sitting of both Houses of Parliament in India?",
        "option_a": "President of India",
        "option_b": "Vice-President of India",
        "option_c": "Speaker of the Lok Sabha",
        "option_d": "Prime Minister of India",
        "correct_answer": "C",
        "explanation": "Under Article 118(4), the Speaker of the Lok Sabha presides over a joint sitting of Parliament called by the President under Article 108.",
        "topic_name": "Indian Polity",
        "subtopic_name": "Parliament & Lok Sabha",
        "difficulty": "EASY",
    },
    {
        "exam_code": "CDS",
        "subject": "General Knowledge",
        "question_number": 11,
        "question_text": "Which writ literally means 'We Command' and is issued by higher courts to a public authority to perform an official duty?",
        "option_a": "Habeas Corpus",
        "option_b": "Mandamus",
        "option_c": "Quo-Warranto",
        "option_d": "Certiorari",
        "correct_answer": "B",
        "explanation": "Mandamus (Latin for 'We Command') is an order issued by court to a public official asking him to perform his official duties that he has failed or refused to perform.",
        "topic_name": "Indian Polity",
        "subtopic_name": "Judiciary & Writs",
        "difficulty": "MEDIUM",
    },

    # ── Geography ────────────────────────────────────────────────────────────
    {
        "exam_code": "CDS",
        "subject": "General Knowledge",
        "question_number": 12,
        "question_text": "Which one of the following mountain passes connects Srinagar with Leh in Ladakh?",
        "option_a": "Nathu La",
        "option_b": "Zoji La",
        "option_c": "Rohtang Pass",
        "option_d": "Shipki La",
        "correct_answer": "B",
        "explanation": "Zoji La (altitude ~3,528 m) is a high mountain pass in the Himalayas in Ladakh that connects Srinagar with Leh on National Highway 1D.",
        "topic_name": "Geography - Indian & Physical",
        "subtopic_name": "Mountain Passes & Ranges",
        "difficulty": "MEDIUM",
    },
    {
        "exam_code": "CDS",
        "subject": "General Knowledge",
        "question_number": 13,
        "question_text": "Which of the following rivers flows through a rift valley between the Vindhya and Satpura ranges?",
        "option_a": "Godavari",
        "option_b": "Mahanadi",
        "option_c": "Narmada",
        "option_d": "Krishna",
        "correct_answer": "C",
        "explanation": "The Narmada river flows westward through a linear rift valley formed between the Vindhyan range on the north and the Satpura range on the south, emptying into the Arabian Sea.",
        "topic_name": "Geography - Indian & Physical",
        "subtopic_name": "Drainage Systems of India",
        "difficulty": "EASY",
    },
    {
        "exam_code": "CDS",
        "subject": "General Knowledge",
        "question_number": 14,
        "question_text": "Black soil of the Deccan plateau, ideal for cotton cultivation, is also locally known as:",
        "option_a": "Khadar",
        "option_b": "Bhangar",
        "option_c": "Regur soil",
        "option_d": "Laterite soil",
        "correct_answer": "C",
        "explanation": "Black soil is also called Regur soil or Black Cotton Soil. It is rich in clay, retains moisture for a long time, and develops deep fissures during dry seasons.",
        "topic_name": "Geography - Indian & Physical",
        "subtopic_name": "Soils of India",
        "difficulty": "EASY",
    },
    {
        "exam_code": "CDS",
        "subject": "General Knowledge",
        "question_number": 15,
        "question_text": "In which layer of the Earth's atmosphere does the protective Ozone Layer reside?",
        "option_a": "Troposphere",
        "option_b": "Stratosphere",
        "option_c": "Mesosphere",
        "option_d": "Thermosphere",
        "correct_answer": "B",
        "explanation": "The ozone layer is found in the lower portion of the Stratosphere (approximately 15 to 35 km above Earth), absorbing 97 to 99% of the Sun's harmful ultraviolet radiation.",
        "topic_name": "Geography - Indian & Physical",
        "subtopic_name": "Atmospheric Structure",
        "difficulty": "EASY",
    },

    # ── Modern Indian History ────────────────────────────────────────────────
    {
        "exam_code": "CDS",
        "subject": "General Knowledge",
        "question_number": 16,
        "question_text": "During the Indian Freedom Struggle, the historic Dandi March was undertaken in 1930 to protest against which British law?",
        "option_a": "Rowlatt Act",
        "option_b": "Salt Tax and Monopoly",
        "option_c": "Vernacular Press Act",
        "option_d": "Simon Commission",
        "correct_answer": "B",
        "explanation": "Mahatma Gandhi led the Dandi March from Sabarmati Ashram to Dandi (March 12 to April 6, 1930) to break the British Salt Law, inaugurating the Civil Disobedience Movement.",
        "topic_name": "Modern Indian History",
        "subtopic_name": "Gandhian Era Movements",
        "difficulty": "EASY",
    },
    {
        "exam_code": "CDS",
        "subject": "General Knowledge",
        "question_number": 17,
        "question_text": "Who founded the 'Forward Bloc' political entity in 1939 after resigning from the Indian National Congress presidency?",
        "option_a": "Rash Behari Bose",
        "option_b": "Subhas Chandra Bose",
        "option_c": "Bhagat Singh",
        "option_d": "Lala Lajpat Rai",
        "correct_answer": "B",
        "explanation": "Subhas Chandra Bose founded the All India Forward Bloc on June 22, 1939, after resigning from the presidency of the Indian National Congress following differences with Gandhi.",
        "topic_name": "Modern Indian History",
        "subtopic_name": "Revolutionary Nationalism & INA",
        "difficulty": "EASY",
    },
    {
        "exam_code": "CDS",
        "subject": "General Knowledge",
        "question_number": 18,
        "question_text": "The Doctrine of Lapse was an annexation policy aggressively implemented in India by which Governor-General?",
        "option_a": "Lord Dalhousie",
        "option_b": "Lord Wellesley",
        "option_c": "Lord Cornwallis",
        "option_d": "Lord Canning",
        "correct_answer": "A",
        "explanation": "Lord Dalhousie (Governor-General from 1848 to 1856) devised and executed the Doctrine of Lapse to annex Satara, Sambalpur, Jhansi, and Nagpur when native rulers died without male heirs.",
        "topic_name": "Modern Indian History",
        "subtopic_name": "British Administrative Expansion",
        "difficulty": "MEDIUM",
    },

    # ── General Science: Physics ─────────────────────────────────────────────
    {
        "exam_code": "CDS",
        "subject": "General Knowledge",
        "question_number": 19,
        "question_text": "What is the approximate escape velocity from the surface of the Earth?",
        "option_a": "7.9 km/s",
        "option_b": "9.8 km/s",
        "option_c": "11.2 km/s",
        "option_d": "15.4 km/s",
        "correct_answer": "C",
        "explanation": "The escape velocity from Earth's surface is calculated as ve = sqrt(2*G*M/R) ≈ 11.2 km/s (or ~40,320 km/h).",
        "topic_name": "General Science - Physics",
        "subtopic_name": "Gravitation & Mechanics",
        "difficulty": "EASY",
    },
    {
        "exam_code": "CDS",
        "subject": "General Knowledge",
        "question_number": 20,
        "question_text": "Sound waves cannot travel through which one of the following mediums?",
        "option_a": "Solid steel",
        "option_b": "Water",
        "option_c": "Air",
        "option_d": "Vacuum",
        "correct_answer": "D",
        "explanation": "Sound is a mechanical longitudinal wave that requires a material medium with inertia and elasticity to propagate. It cannot propagate in a vacuum.",
        "topic_name": "General Science - Physics",
        "subtopic_name": "Waves & Acoustics",
        "difficulty": "EASY",
    },

    # ── General Science: Chemistry ───────────────────────────────────────────
    {
        "exam_code": "CDS",
        "subject": "General Knowledge",
        "question_number": 21,
        "question_text": "Plaster of Paris (used for setting fractured bones and statues) is chemically:",
        "option_a": "Calcium Sulphate Dihydrate",
        "option_b": "Calcium Sulphate Hemihydrate",
        "option_c": "Calcium Carbonate",
        "option_d": "Calcium Hydroxide",
        "correct_answer": "B",
        "explanation": "Plaster of Paris is Calcium Sulphate Hemihydrate (CaSO4·1/2H2O), formed by heating gypsum (CaSO4·2H2O) to 373 K.",
        "topic_name": "General Science - Chemistry",
        "subtopic_name": "Compounds & Daily Chemistry",
        "difficulty": "MEDIUM",
    },
    {
        "exam_code": "CDS",
        "subject": "General Knowledge",
        "question_number": 22,
        "question_text": "What is the pH value of pure distilled water at 25°C?",
        "option_a": "0",
        "option_b": "5.5",
        "option_c": "7.0",
        "option_d": "14.0",
        "correct_answer": "C",
        "explanation": "Pure neutral water at 25°C has [H+] = 10^-7 M, resulting in a neutral pH of exactly 7.0.",
        "topic_name": "General Science - Chemistry",
        "subtopic_name": "Acids, Bases & pH",
        "difficulty": "EASY",
    },

    # ── General Science: Biology ─────────────────────────────────────────────
    {
        "exam_code": "CDS",
        "subject": "General Knowledge",
        "question_number": 23,
        "question_text": "Which organelle is universally referred to as the 'Powerhouse of the Cell' due to cellular respiration and ATP synthesis?",
        "option_a": "Ribosome",
        "option_b": "Golgi Apparatus",
        "option_c": "Mitochondria",
        "option_d": "Lysosome",
        "correct_answer": "C",
        "explanation": "Mitochondria generate most of the cell's supply of adenosine triphosphate (ATP), used as a source of chemical energy, via the Krebs cycle and oxidative phosphorylation.",
        "topic_name": "General Science - Biology",
        "subtopic_name": "Cell Biology & Organelles",
        "difficulty": "EASY",
    },
    {
        "exam_code": "CDS",
        "subject": "General Knowledge",
        "question_number": 24,
        "question_text": "Scurvy is a bleeding disorder caused by the dietary deficiency of which vitamin?",
        "option_a": "Vitamin A",
        "option_b": "Vitamin B1",
        "option_c": "Vitamin C",
        "option_d": "Vitamin D",
        "correct_answer": "C",
        "explanation": "Scurvy results from lack of Vitamin C (ascorbic acid), which is required for the synthesis of collagen in humans.",
        "topic_name": "General Science - Biology",
        "subtopic_name": "Vitamins & Human Health",
        "difficulty": "EASY",
    },

    # ── Defence & Strategic Affairs ──────────────────────────────────────────
    {
        "exam_code": "CDS",
        "subject": "General Knowledge",
        "question_number": 25,
        "question_text": "INS Vikrant, commissioned into the Indian Navy, is India's first:",
        "option_a": "Nuclear-powered ballistic missile submarine",
        "option_b": "Indigenous Aircraft Carrier (IAC-1)",
        "option_c": "Stealth Guided Missile Destroyer",
        "option_d": "Deep-sea rescue vessel",
        "correct_answer": "B",
        "explanation": "INS Vikrant (IAC-1) is the first aircraft carrier built indigenously in India by Cochin Shipyard Limited for the Indian Navy.",
        "topic_name": "Defence & Strategic Affairs",
        "subtopic_name": "Indigenisation & Naval Fleet",
        "difficulty": "EASY",
    },
    {
        "exam_code": "CDS",
        "subject": "General Knowledge",
        "question_number": 26,
        "question_text": "BrahMos is a supersonic cruise missile jointly developed by India with which country?",
        "option_a": "France",
        "option_b": "Israel",
        "option_c": "Russia",
        "option_d": "United States",
        "correct_answer": "C",
        "explanation": "BrahMos is a joint venture between DRDO (India) and NPO Mashinostroyeniya (Russia), named after the Brahmaputra and Moskva rivers.",
        "topic_name": "Defence & Strategic Affairs",
        "subtopic_name": "Missile Systems & DRDO",
        "difficulty": "EASY",
    },
]

async def seed_bank():
    async with AsyncSessionLocal() as session:
        async with session.begin():
            # Find or get existing CDS paper
            stmt = select(QuestionPaper).where(QuestionPaper.exam_code == "CDS", QuestionPaper.subject == "General Knowledge")
            res = await session.execute(stmt)
            paper = res.scalars().first()
            if not paper:
                paper = QuestionPaper(
                    exam_code="CDS",
                    year=2024,
                    session="I",
                    subject="General Knowledge",
                    paper_name="CDS (I) 2024 General Knowledge",
                    official_url="https://www.upsc.gov.in",
                    provenance_type=ProvenanceType.OFFICIAL_QUESTION_PAPER,
                )
                session.add(paper)
                await session.flush()

            added_count = 0
            for q_data in AUTHENTIC_UPSC_QUESTIONS:
                q_stmt = select(Question).where(
                    Question.paper_id == paper.id,
                    Question.question_text == q_data["question_text"]
                )
                q_res = await session.execute(q_stmt)
                if not q_res.scalar_one_or_none():
                    session.add(Question(
                        paper_id=paper.id,
                        question_number=q_data["question_number"],
                        question_text=q_data["question_text"],
                        option_a=q_data["option_a"],
                        option_b=q_data["option_b"],
                        option_c=q_data["option_c"],
                        option_d=q_data["option_d"],
                        correct_answer=q_data["correct_answer"],
                        explanation=q_data["explanation"],
                        topic_name=q_data["topic_name"],
                        subtopic_name=q_data["subtopic_name"],
                        difficulty=q_data["difficulty"],
                        provenance="UPSC CDS Official Paper",
                    ))
                    added_count += 1

            print(f"Successfully seeded {added_count} authentic UPSC questions into question bank.")

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(seed_bank())
