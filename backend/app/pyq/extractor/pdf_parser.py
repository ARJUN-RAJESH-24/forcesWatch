"""
PDF MCQ Extractor — Parses official question paper PDFs into structured questions
with isolated options (A, B, C, D) and auto-assigns taxonomy topics.
"""
import hashlib
import json
import logging
import re
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

TAXONOMY_DIR = Path(__file__).resolve().parent.parent / "taxonomy"


class PDFMCQParser:
    def __init__(self) -> None:
        self.cds_gk_taxonomy = self._load_json(TAXONOMY_DIR / "cds_gk.json")
        self.cds_maths_taxonomy = self._load_json(TAXONOMY_DIR / "cds_maths.json")

    def _load_json(self, path: Path) -> dict:
        if path.exists():
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        return {}

    def compute_sha256(self, file_bytes: bytes) -> str:
        return hashlib.sha256(file_bytes).hexdigest()

    def parse_raw_text_into_mcqs(self, text: str, exam_code: str = "CDS", subject: str = "General Knowledge") -> list[dict[str, Any]]:
        """
        Segment text into individual questions and extract (A), (B), (C), (D) options.
        Robust regex handles:
          1. Question stems starting with number e.g. "47. Which of the following..."
          2. Options with (a)/(A), (b)/(B), (c)/(C), (d)/(D)
        """
        # Split on question numbers like "1. ", "2. ", "\n12. "
        question_pattern = re.compile(r"(?:^|\n)\s*(\d{1,3})\.\s+(.*?)(?=(?:\n\s*\d{1,3}\.\s+)|\Z)", re.DOTALL)
        matches = list(question_pattern.finditer(text))

        parsed_questions: list[dict[str, Any]] = []

        for m in matches:
            q_num = int(m.group(1))
            block = m.group(2).strip()

            # Find options (a), (b), (c), (d) or (A), (B), (C), (D)
            opt_pattern = re.compile(r"\(([a-dA-D])\)\s*(.*?)(?=\([a-dA-D]\)|\Z)", re.DOTALL)
            opt_matches = list(opt_pattern.finditer(block))

            if len(opt_matches) >= 4:
                # Question stem is everything before the first option
                stem_end = opt_matches[0].start()
                question_stem = block[:stem_end].strip()

                opts = {}
                for om in opt_matches:
                    opt_letter = om.group(1).upper()
                    opts[opt_letter] = om.group(2).strip()

                topic, subtopic = self.classify_question(question_stem, exam_code, subject)

                parsed_questions.append({
                    "question_number": q_num,
                    "question_text": question_stem,
                    "option_a": opts.get("A", ""),
                    "option_b": opts.get("B", ""),
                    "option_c": opts.get("C", ""),
                    "option_d": opts.get("D", ""),
                    "topic_name": topic,
                    "subtopic_name": subtopic,
                    "difficulty": "MEDIUM",
                })

        return parsed_questions

    def classify_question(self, text: str, exam_code: str, subject: str) -> tuple[str, str]:
        """
        Classifies question into topic & subtopic based on taxonomy keywords.
        """
        lower = text.lower()

        if "math" in subject.lower():
            if any(k in lower for k in ["triangle", "circle", "angle", "polygon", "tangent", "chord"]):
                return "Geometry", "Triangles & Circles"
            if any(k in lower for k in ["sin", "cos", "tan", "theta", "degree", "elevation", "depression"]):
                return "Trigonometry", "Trigonometric Ratios & Heights"
            if any(k in lower for k in ["prime", "remainder", "divisible", "hcf", "lcm", "digit"]):
                return "Number System", "Divisibility & Factors"
            if any(k in lower for k in ["profit", "loss", "percent", "interest", "ratio", "speed", "work"]):
                return "Arithmetic", "Percentages & Profit-Loss"
            if any(k in lower for k in ["root", "equation", "quadratic", "polynomial", "x + y"]):
                return "Algebra", "Linear & Quadratic Equations"
            if any(k in lower for k in ["cylinder", "cone", "sphere", "volume", "area", "perimeter"]):
                return "Mensuration (2D & 3D)", "Surface Area & Volume"
            return "General Mathematics", "Miscellaneous"

        # General Knowledge classification
        if any(k in lower for k in ["constitution", "article", "president", "parliament", "supreme court", "fundamental right", "amendment", "governor", "lok sabha"]):
            return "Indian Polity", "Parliament & Fundamental Rights"
        if any(k in lower for k in ["gandhi", "congress", "1857", "british", "viceroy", "satyagraha", "movement", "treaty of", "east india"]):
            return "Modern Indian History", "Freedom Struggle & National Movement"
        if any(k in lower for k in ["indus", "vedic", "buddhism", "jainism", "ashoka", "maurya", "gupta", "chola", "sultanate", "mughal", "akbar"]):
            return "Ancient & Medieval History", "Civilizations & Dynasties"
        if any(k in lower for k in ["river", "tributary", "soil", "monsoon", "plateau", "himalaya", "latitude", "ocean", "tropic of cancer", "cyclone"]):
            return "Geography - Indian & Physical", "Drainage & Climatology"
        if any(k in lower for k in ["lens", "mirror", "frequency", "wavelength", "voltage", "current", "refraction", "gravity", "sound wave"]):
            return "General Science - Physics", "Optics & Electricity"
        if any(k in lower for k in ["acid", "base", "metal", "reaction", "ph value", "oxide", "alloy", "organic", "polymer", "catalyst"]):
            return "General Science - Chemistry", "Acids, Bases & Metals"
        if any(k in lower for k in ["cell", "chromosome", "enzyme", "hormone", "blood", "vitamin", "disease", "photosynthesis", "bacteria"]):
            return "General Science - Biology", "Human Physiology & Diseases"
        if any(k in lower for k in ["missile", "exercise", "drdo", "iaf", "navy", "corvette", "frigate", "submarine", "ins ", "command"]):
            return "Defence & Strategic Affairs", "Armed Forces & Defence Systems"
        if any(k in lower for k in ["gdp", "inflation", "rbi", "repo rate", "budget", "tax", "fiscal", "niti aayog"]):
            return "Indian Economy", "Monetary & Fiscal Policy"

        return "Current Affairs & Static GK", "General Knowledge"
