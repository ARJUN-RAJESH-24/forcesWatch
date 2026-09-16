"""
SSB & OIR Ingestion Pipeline — Parses mock test PDFs and psychological documents
from SSB.zip into structured OIR questions and SSB prompts with source provenance.
"""
import io
import logging
import os
import re
import sys
import zipfile
from pathlib import Path

# Ensure backend directory is in sys.path
backend_dir = Path(__file__).resolve().parent.parent.parent
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

import pymupdf
from sqlalchemy import select

from app.database import AsyncSessionLocal, engine
from app.models.base import Base
from app.models.oir import OIRDifficulty, OIRQuestion, OIRType, SSBPsychPrompt

logger = logging.getLogger(__name__)

PROJECT_ROOT_ZIP = Path(__file__).resolve().parent.parent.parent / "SSB.zip"
DOWNLOADS_ZIP = Path(r"C:\Users\ARJUN\Downloads\SSB.zip")
DEFAULT_ZIP_PATH = str(PROJECT_ROOT_ZIP if PROJECT_ROOT_ZIP.exists() else DOWNLOADS_ZIP)


def classify_oir_question(text: str) -> tuple[str, str, str]:
    """
    Classifies OIR question into (oir_type, topic, subtopic).
    """
    lower = text.lower()

    # Non-Verbal / Spatial
    if any(k in lower for k in ["pattern", "figure", "cube", "dice", "mirror image", "embedded", "paper folding", "unfolded", "dots"]):
        return OIRType.NON_VERBAL.value, "Spatial & Figure Reasoning", "Pattern Completion / Cubes"

    # Verbal topics
    if any(k in lower for k in ["brother", "sister", "mother", "father", "son", "daughter", "wife", "husband", "maternal", "paternal"]):
        return OIRType.VERBAL.value, "Blood Relations", "Family Tree Relationships"
    if any(k in lower for k in ["north", "south", "east", "west", "turns left", "turns right", "kilometres", "facing", "shadow"]):
        return OIRType.VERBAL.value, "Direction Sense", "Navigational Reasoning"
    if any(k in lower for k in ["coded as", "written as", "in a certain code", "code language"]):
        return OIRType.VERBAL.value, "Coding-Decoding", "Letter & Symbol Substitution"
    if any(k in lower for k in ["series", "next term", "comes next", "missing number", "complete the series"]):
        return OIRType.VERBAL.value, "Series Completion", "Number & Letter Series"
    if any(k in lower for k in ["related in the same way", "word-pair", "shares the same relationship"]):
        return OIRType.VERBAL.value, "Analogy", "Word & Concept Analogy"
    if any(k in lower for k in ["cannot be formed", "odd one out", "does not belong", "different from the others"]):
        return OIRType.VERBAL.value, "Classification", "Odd One Out / Word Formation"
    if any(k in lower for k in ["meaningful order", "logical order", "arrange the words", "dictionary order"]):
        return OIRType.VERBAL.value, "Logical Ordering", "Sequence Arrangement"
    if any(k in lower for k in ["equation", "interchanged", "signs", "mathematical operation", "+ means", "- means"]):
        return OIRType.VERBAL.value, "Mathematical Reasoning", "Symbolic Math Operations"

    return OIRType.VERBAL.value, "General Verbal Reasoning", "Miscellaneous"


def parse_mock_pdf(pdf_bytes: bytes, filename: str) -> list[dict]:
    """
    Parses a single Byju's/Gradeup mock test PDF containing 'Questions' and 'Solutions'.
    """
    try:
        doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    except Exception as e:
        logger.error(f"Failed to open PDF {filename}: {e}")
        return []

    full_text = "\n".join([page.get_text() for page in doc])

    sol_match = re.search(r"\n\s*Solutions\s*\n", full_text)
    if not sol_match:
        return []

    q_section = full_text[:sol_match.start()]
    sol_section = full_text[sol_match.end():]

    # 1. Parse Solutions: matches "<num>.\n<Letter>\nSol.<explanation>"
    sol_pattern = re.compile(
        r"(?:^|\n)\s*(\d{1,3})\.\s*\n\s*([A-D])\s*\n\s*(?:Sol\.|Sol\s*:|Explanation:)?\s*(.*?)(?=(?:\n\s*\d{1,3}\.\s*\n\s*[A-D]\s*\n)|\Z)",
        re.DOTALL | re.IGNORECASE,
    )
    sols_dict: dict[int, tuple[str, str]] = {}
    for m in sol_pattern.finditer(sol_section):
        q_num = int(m.group(1))
        ans = m.group(2).strip().upper()
        explanation = m.group(3).strip()
        # Clean extra headers
        explanation = re.sub(r"www\.byjusexamprep\.com", "", explanation).strip()
        sols_dict[q_num] = (ans, explanation)

    # 2. Parse Questions: matches "<num>.\n<stem>\nA. <optA>\nB. <optB>\nC. <optC>\nD. <optD>"
    q_pattern = re.compile(
        r"(?:^|\n)\s*(\d{1,3})\.\s*\n(.*?)\n\s*A\.\s*(.*?)\n\s*B\.\s*(.*?)\n\s*C\.\s*(.*?)\n\s*D\.\s*(.*?)(?=(?:\n\s*\d{1,3}\.\s*\n)|\Z)",
        re.DOTALL,
    )

    parsed: list[dict] = []
    for m in q_pattern.finditer(q_section):
        q_num = int(m.group(1))
        stem = m.group(2).strip()
        opt_a = m.group(3).strip()
        opt_b = m.group(4).strip()
        opt_c = m.group(5).strip()
        opt_d = m.group(6).strip()

        # Clean web headers
        stem = re.sub(r"www\.byjusexamprep\.com", "", stem).strip()
        stem = re.sub(r"Mock Test Solutions in English", "", stem).strip()

        if not stem or len(stem) < 5:
            continue

        sol_info = sols_dict.get(q_num)
        if not sol_info:
            continue

        correct_ans, explanation = sol_info
        oir_type, topic, subtopic = classify_oir_question(stem)

        parsed.append({
            "oir_type": oir_type,
            "topic": topic,
            "subtopic": subtopic,
            "difficulty": OIRDifficulty.LEVEL_2_MODERATE.value,
            "question_text": stem,
            "option_a": opt_a,
            "option_b": opt_b,
            "option_c": opt_c,
            "option_d": opt_d,
            "correct_answer": correct_ans,
            "explanation": explanation,
            "source_type": "USER_PROVIDED",
            "source_file": filename,
            "source_page": 1,
        })

    return parsed


# Curated high-yield SSB psychological prompts from SSB documents
CURATED_PSYCH_PROMPTS = [
    # WAT (Word Association Test - 15 seconds)
    {"module": "WAT", "prompt_text": "RESPONSIBILITY", "category": "Sense of Responsibility", "guidance": "Focus on duty and proactive initiative."},
    {"module": "WAT", "prompt_text": "DIFFICULTY", "category": "Determination", "guidance": "Frame difficulties as opportunities to overcome."},
    {"module": "WAT", "prompt_text": "LEADERSHIP", "category": "Initiative", "guidance": "Leading by example inspires the team."},
    {"module": "WAT", "prompt_text": "SACRIFICE", "category": "Courage", "guidance": "Higher national goal above personal comfort."},
    {"module": "WAT", "prompt_text": "FAILURE", "category": "Emotional Stability", "guidance": "Stepping stone to learning and refinement."},
    {"module": "WAT", "prompt_text": "ARMY", "category": "National Pride", "guidance": "Symbol of nation's integrity and strength."},
    {"module": "WAT", "prompt_text": "FEAR", "category": "Courage", "guidance": "Preparedness eliminates fear."},
    {"module": "WAT", "prompt_text": "TEAM", "category": "Cooperation", "guidance": "Synergy accomplishes impossible missions."},
    {"module": "WAT", "prompt_text": "DECISION", "category": "Decisiveness", "guidance": "Quick, calm appraisal leads to decisive action."},
    {"module": "WAT", "prompt_text": "DISCIPLINE", "category": "Integrity", "guidance": "Backbone of effective leadership and self-control."},

    # SRT (Situation Reaction Test - 30 minutes, 60 situations)
    {"module": "SRT", "prompt_text": "While travelling in a train at night, he notices smoke coming out from the adjacent compartment. He...", "category": "Quick Action & Courage", "guidance": "Pull chain, alert passengers, use fire extinguishers, assist evacuation."},
    {"module": "SRT", "prompt_text": "He was leading a college team for a trek in Himachal. One member fell and fractured his leg. Weather turned stormy. He...", "category": "Crisis Leadership", "guidance": "Administer first aid, immobilize limb, pitch emergency shelter, radio/call rescue team."},
    {"module": "SRT", "prompt_text": "He found his group members arguing fiercely during the Group Planning Exercise and consensus seemed impossible. He...", "category": "Cooperation & Persuasion", "guidance": "Calm members, synthesize valid points of both plans, present logical hybrid consensus."},
    {"module": "SRT", "prompt_text": "On the way to his SSB interview center, he saw an injured cyclist hit by a speeding vehicle. He...", "category": "Social Responsibility", "guidance": "Arrange prompt medical assistance/cab to nearby hospital, inform police/family, proceed to center."},
    {"module": "SRT", "prompt_text": "His subordinate in the project team refused to work due to personal grievance. He...", "category": "Human Relations", "guidance": "Private talk, listen to grievance empathetically, resolve bottleneck, motivate towards mission."},

    # Interview Questions
    {"module": "INTERVIEW", "prompt_text": "Why do you want to join the Indian Armed Forces instead of a lucrative private corporate tech job?", "category": "Motivation", "guidance": "Authentic service ethos, operational responsibility, leadership at young age, pride of uniform."},
    {"module": "INTERVIEW", "prompt_text": "Tell me about a time when you faced failure or severe conflict in your team and how you resolved it.", "category": "Self-Reflection & Integrity", "guidance": "Honest introspection, proactive communication, concrete corrective steps."},
    {"module": "INTERVIEW", "prompt_text": "What are your top 3 strengths and 2 weaknesses you are actively working to improve?", "category": "Self Description", "guidance": "Specific, non-cliché self-awareness with demonstrable improvement actions."},
]


async def ingest_ssb_zip(zip_path: str = DEFAULT_ZIP_PATH) -> int:
    """Ingests mock PDFs and psychological material from the provided ZIP archive."""
    if not os.path.exists(zip_path):
        logger.error(f"ZIP file not found at {zip_path}")
        return 0

    logger.info(f"Opening SSB archive: {zip_path}")
    total_extracted = 0

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    with zipfile.ZipFile(zip_path, "r") as z:
        pdf_names = [f.filename for f in z.filelist if f.filename.endswith(".pdf") and "mock_" in f.filename]
        logger.info(f"Found {len(pdf_names)} mock test PDFs in archive.")

        all_questions = []
        for name in pdf_names:
            data = z.read(name)
            basename = os.path.basename(name)
            qs = parse_mock_pdf(data, basename)
            all_questions.extend(qs)
            logger.info(f"  Extracted {len(qs)} question(s) from {basename}")

        # Insert questions into DB
        async with AsyncSessionLocal() as session:
            async with session.begin():
                for q in all_questions:
                    # Deduplicate by question text
                    stmt = select(OIRQuestion).where(OIRQuestion.question_text == q["question_text"])
                    res = await session.execute(stmt)
                    if not res.scalar_one_or_none():
                        session.add(OIRQuestion(**q))
                        total_extracted += 1

                # Seed curated psychological prompts
                for p in CURATED_PSYCH_PROMPTS:
                    p_stmt = select(SSBPsychPrompt).where(
                        SSBPsychPrompt.module == p["module"],
                        SSBPsychPrompt.prompt_text == p["prompt_text"],
                    )
                    p_res = await session.execute(p_stmt)
                    if not p_res.scalar_one_or_none():
                        session.add(SSBPsychPrompt(**p))

    logger.info(f"SSB Ingestion complete. Successfully ingested {total_extracted} new OIR questions into the bank.")
    return total_extracted


if __name__ == "__main__":
    import asyncio
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    asyncio.run(ingest_ssb_zip())
