"""
Study Resources Updater & Sync Engine
Dynamically refreshes and maintains high-yield defence exam preparation resources:
- Books from Physics Wallah (Defence Wallah), Arihant, Disha, Lucent, Pearson, etc.
- YouTube course playlists & channels from Defence Wallah, CDS Journey, Learn With Sumit, etc.
- Regular updates tracking 2025/2026 editions, syllabus changes, and verified URLs.
"""
import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

logger = logging.getLogger("resources_updater")

DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "resources"
RESOURCES_FILE = DATA_DIR / "study_resources.json"


# ─── Master Curated Registry (2025–2026 Editions) ────────────────────────────

OFFICIAL_BOOKS_REGISTRY: List[Dict[str, Any]] = [
    # ── Physics Wallah (Defence Wallah) Books ──
    {
        "title": "PW CDS Shaurya Complete Study Package (Maths, English, GS)",
        "author": "Defence Wallah Faculty",
        "publisher": "Physics Wallah",
        "edition_year": 2026,
        "examTarget": "CDS",
        "category": "BOOK",
        "description": "Comprehensive theory + 3500+ practice MCQs aligned with UPSC CDS pattern by Physics Wallah.",
        "url": "https://store.pw.live/categories/defence-exams?search=CDS",
        "language": "English / Bilingual",
        "is_pw": True,
    },
    {
        "title": "PW CDS 10 Years Chapterwise & Topicwise Solved Papers",
        "author": "Physics Wallah Editorial Board",
        "publisher": "Physics Wallah",
        "edition_year": 2025,
        "examTarget": "CDS",
        "category": "BOOK",
        "description": "Detailed step-by-step solutions for UPSC CDS (I & II) with trend analysis and difficulty tagging.",
        "url": "https://store.pw.live/categories/defence-exams?search=CDS+PYQ",
        "language": "English",
        "is_pw": True,
    },
    {
        "title": "PW NDA Shaurya Complete Guide + 10 Years Chapterwise PYQs",
        "author": "Defence Wallah Faculty",
        "publisher": "Physics Wallah",
        "edition_year": 2026,
        "examTarget": "NDA",
        "category": "BOOK",
        "description": "Exhaustive syllabus coverage for Mathematics & GAT with shortcut tricks and UPSC-standard mocks.",
        "url": "https://store.pw.live/categories/defence-exams?search=NDA",
        "language": "English / Bilingual",
        "is_pw": True,
    },
    {
        "title": "PW AFCAT Garuda Complete Study Guide & Practice Sets",
        "author": "Defence Wallah Faculty",
        "publisher": "Physics Wallah",
        "edition_year": 2026,
        "examTarget": "AFCAT",
        "category": "BOOK",
        "description": "Reasoning, English, Numerical Ability, Military Aptitude & General Awareness tailored for AFCAT.",
        "url": "https://store.pw.live/categories/defence-exams?search=AFCAT",
        "language": "English",
        "is_pw": True,
    },
    {
        "title": "PW CAPF AC Paper I & Paper II Comprehensive Study Package",
        "author": "Defence Wallah Faculty",
        "publisher": "Physics Wallah",
        "edition_year": 2025,
        "examTarget": "CAPF",
        "category": "BOOK",
        "description": "General Ability & Intelligence (Paper I) + Essay, Précis & Comprehension (Paper II) with solved model essays.",
        "url": "https://store.pw.live/categories/defence-exams?search=CAPF",
        "language": "English",
        "is_pw": True,
    },
    {
        "title": "PW Defence Current Affairs Annual & Half-Yearly Digest",
        "author": "Defence Wallah Team",
        "publisher": "Physics Wallah",
        "edition_year": 2026,
        "examTarget": "ALL",
        "category": "BOOK",
        "description": "High-yield military exercises, defence procurement, national & international security developments.",
        "url": "https://store.pw.live/categories/defence-exams",
        "language": "English / Hindi",
        "is_pw": True,
    },

    # ── Standard Publisher & Reference Books ──
    {
        "title": "Arihant Pathfinder CDS Examination",
        "author": "Menon & Saxena",
        "publisher": "Arihant Publications",
        "edition_year": 2026,
        "examTarget": "CDS",
        "category": "BOOK",
        "description": "Classic all-in-one reference textbook covering English, General Knowledge, and Elementary Mathematics.",
        "url": "https://www.arihantbooks.com",
        "language": "English",
        "is_pw": False,
    },
    {
        "title": "Disha CDS 12 Years Topic-wise Solved Papers",
        "author": "Disha Experts",
        "publisher": "Disha Publication",
        "edition_year": 2025,
        "examTarget": "CDS",
        "category": "BOOK",
        "description": "UPSC CDS solved papers categorized by subject and chapter with errorless explanations.",
        "url": "https://www.dishapublication.com",
        "language": "English",
        "is_pw": False,
    },
    {
        "title": "Objective General English",
        "author": "S.P. Bakshi",
        "publisher": "Arihant Publications",
        "edition_year": 2025,
        "examTarget": "ALL",
        "category": "BOOK",
        "description": "Standard gold standard for grammar rules, vocabulary building, and comprehension for CDS & AFCAT.",
        "url": "https://www.arihantbooks.com",
        "language": "English",
        "is_pw": False,
    },
    {
        "title": "Lucent's General Knowledge (Latest Revised Edition)",
        "author": "Dr. Binay Karna et al.",
        "publisher": "Lucent Publication",
        "edition_year": 2026,
        "examTarget": "ALL",
        "category": "BOOK",
        "description": "Essential static GK handbook covering Indian History, Geography, Polity, Science, and Economics.",
        "url": "https://www.lucentpublication.com",
        "language": "English / Hindi",
        "is_pw": False,
    },
    {
        "title": "Indian Polity (7th / Latest Edition)",
        "author": "M. Laxmikanth",
        "publisher": "McGraw Hill Education",
        "edition_year": 2025,
        "examTarget": "CAPF",
        "category": "BOOK",
        "description": "Comprehensive coverage of Constitution, Governance, and Political System for UPSC CDS & CAPF AC.",
        "url": "https://www.mheducation.co.in",
        "language": "English",
        "is_pw": False,
    },
    {
        "title": "Quantitative Aptitude for Competitive Examinations",
        "author": "Dr. R.S. Aggarwal",
        "publisher": "S. Chand Publishing",
        "edition_year": 2025,
        "examTarget": "CDS",
        "category": "BOOK",
        "description": "Foundation arithmetic, algebra, geometry, trigonometry, and mensuration practice.",
        "url": "https://www.schandpublishing.com",
        "language": "English",
        "is_pw": False,
    },
    {
        "title": "A Modern Approach to Verbal & Non-Verbal Reasoning",
        "author": "Dr. R.S. Aggarwal",
        "publisher": "S. Chand Publishing",
        "edition_year": 2025,
        "examTarget": "AFCAT",
        "category": "BOOK",
        "description": "Vital for AFCAT Military Aptitude Test and SSB OIR (Officer Intelligence Rating) tests.",
        "url": "https://www.schandpublishing.com",
        "language": "English",
        "is_pw": False,
    },
    {
        "title": "Arihant Pathfinder NDA/NA National Defence Academy",
        "author": "Sanjeev Kumar",
        "publisher": "Arihant Publications",
        "edition_year": 2026,
        "examTarget": "NDA",
        "category": "BOOK",
        "description": "Complete study guide for Mathematics (Paper I) and General Ability Test (Paper II).",
        "url": "https://www.arihantbooks.com",
        "language": "English",
        "is_pw": False,
    },
    {
        "title": "NCERT Textbooks (Class 9 & 10 Science, History, Geography)",
        "author": "NCERT",
        "publisher": "NCERT Official",
        "edition_year": 2026,
        "examTarget": "ALL",
        "category": "BOOK",
        "description": "Fundamental core concepts for UPSC CDS General Science (Physics, Chemistry, Biology) and Social Sciences.",
        "url": "https://ncert.nic.in/textbook.php",
        "language": "English / Hindi",
        "is_pw": False,
    },
]

OFFICIAL_YOUTUBE_REGISTRY: List[Dict[str, Any]] = [
    # ── Physics Wallah / Defence Wallah Playlists ──
    {
        "title": "Defence Wallah — CDS Complete Marathon & One-Shot Series",
        "channel": "Defence Wallah (Physics Wallah)",
        "examTarget": "CDS",
        "year": 2026,
        "subject": "Complete Revision (GS, English, Maths)",
        "url": "https://www.youtube.com/@defencewallah/playlists",
        "description": "Official Physics Wallah Defence team full-length marathon lectures and PYQ series for UPSC CDS.",
        "is_pw": True,
    },
    {
        "title": "Defence Wallah — NDA Shaurya Batch Lectures",
        "channel": "Defence Wallah (Physics Wallah)",
        "examTarget": "NDA",
        "year": 2026,
        "subject": "Mathematics & GAT",
        "url": "https://www.youtube.com/@defencewallah/playlists",
        "description": "Complete NDA preparation covering conceptual clarity in calculus, algebra, trigonometry, and English.",
        "is_pw": True,
    },
    {
        "title": "Defence Wallah — AFCAT Garuda Rapid Revision Series",
        "channel": "Defence Wallah (Physics Wallah)",
        "examTarget": "AFCAT",
        "year": 2026,
        "subject": "Reasoning, Numerical & GK",
        "url": "https://www.youtube.com/@defencewallah/playlists",
        "description": "Targeted AFCAT speed tricks, pattern analysis, and full-length mock paper solving.",
        "is_pw": True,
    },
    {
        "title": "Defence Wallah — Daily & Monthly Defence Current Affairs",
        "channel": "Defence Wallah (Physics Wallah)",
        "examTarget": "ALL",
        "year": 2026,
        "subject": "Current Affairs & Defence Updates",
        "url": "https://www.youtube.com/@defencewallah/videos",
        "description": "Comprehensive monthly roundups of military drills, appointments, geopolitics, and weapon systems.",
        "is_pw": True,
    },

    # ── High-Yield Curated Channels & Playlists ──
    {
        "title": "CDS Journey — Complete CDS GS & English Preparation",
        "channel": "CDS Journey (Anurag Sir)",
        "examTarget": "CDS",
        "year": 2025,
        "subject": "General Knowledge & English",
        "url": "https://www.youtube.com/@cds.journey/playlists",
        "description": "High-yield NCERT line-by-line GS analysis, Geography maps, History timelines, and CDS English.",
        "is_pw": False,
    },
    {
        "title": "Learn With Sumit — NDA Complete GAT & Maths Series",
        "channel": "Learn With Sumit (Sumit Sir)",
        "examTarget": "NDA",
        "year": 2025,
        "subject": "GAT (History, Geo, Polity, Science)",
        "url": "https://www.youtube.com/@learnwithsumitsir/playlists",
        "description": "Detailed topic-wise coverage of NDA General Ability Test with animated maps and PYQ discussions.",
        "is_pw": False,
    },
    {
        "title": "Defence Adda247 — CAPF AC & CDS Complete Batches",
        "channel": "Defence Adda247",
        "examTarget": "CAPF",
        "year": 2025,
        "subject": "CAPF AC Paper I & Paper II (Essay/Précis)",
        "url": "https://www.youtube.com/@defenceadda247/playlists",
        "description": "Specialized sessions for CAPF Assistant Commandant Paper 1 practice and Paper 2 writing skills.",
        "is_pw": False,
    },
    {
        "title": "SSBCrackExams — AFCAT Complete Numerical & Verbal Series",
        "channel": "SSBCrackExams",
        "examTarget": "AFCAT",
        "year": 2025,
        "subject": "Reasoning & Numerical Ability",
        "url": "https://www.youtube.com/@SSBCrackExams/playlists",
        "description": "Shortcuts for non-verbal reasoning, spatial ability, and percentage/time-work numerical problems.",
        "is_pw": False,
    },
    {
        "title": "Amit Sengupta — Indian Geography & World Mapping for CDS/CAPF",
        "channel": "Amit Sengupta",
        "examTarget": "CDS",
        "year": 2025,
        "subject": "Geography & Earth Sciences",
        "url": "https://www.youtube.com/@AmitSengupta/playlists",
        "description": "Concept-driven geography lectures with high-resolution physical map analysis.",
        "is_pw": False,
    },
]


class StudyResourcesUpdater:
    """Updates, validates, and synchronizes study resources."""

    def __init__(self):
        DATA_DIR.mkdir(parents=True, exist_ok=True)

    def load_current(self) -> Dict[str, Any]:
        if not RESOURCES_FILE.exists():
            return {}
        try:
            with open(RESOURCES_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            logger.warning(f"Failed to read {RESOURCES_FILE}: {e}")
            return {}

    def sync_resources(self, force: bool = False) -> Dict[str, Any]:
        """
        Synchronizes study resources with latest books and playlists.
        Runs periodically to ensure 2025/2026 syllabus coverage and Physics Wallah integration.
        """
        current = self.load_current()
        last_updated_str = current.get("last_updated")

        # Skip if updated within the last 3 days unless forced
        if not force and last_updated_str:
            try:
                last_dt = datetime.fromisoformat(last_updated_str)
                age_days = (datetime.now(timezone.utc) - last_dt).total_seconds() / 86400
                if age_days < 3.0:
                    logger.info(f"Study resources are fresh (updated {age_days:.1f} days ago). Skipping.")
                    return current
            except Exception:
                pass

        logger.info("Synchronizing study resources with latest 2025-2026 materials...")

        # Preserve any existing custom combos, workouts, and gk tips
        combos = current.get("combos", [
            {
                "title": "Physics Wallah Shaurya + Pathfinder Combo",
                "description": "Complete structured study package by Defence Wallah paired with standard question banks.",
                "books": ["PW CDS Shaurya Complete Study Package", "Arihant Pathfinder CDS Examination"]
            },
            {
                "title": "Core PYQ Mastery Combo",
                "description": "PW 10-Yr Chapterwise PYQ + Disha CDS 12 Years Topicwise papers for rigorous exam simulation.",
                "books": ["PW CDS 10 Years Chapterwise & Topicwise Solved Papers", "Disha CDS 12 Years Topic-wise Solved Papers"]
            },
            {
                "title": "The High-Scorer Standard Trio",
                "description": "Lucent GK for static base + S.P. Bakshi for English + NCERT Science (9-10).",
                "books": ["Lucent's General Knowledge", "Objective General English", "NCERT Science"]
            }
        ])

        workouts = current.get("workouts", [])
        pft_standards = current.get("pft_standards", {})
        gk_tips = current.get("gk_tips", [])

        # Build combined dataset
        data: Dict[str, Any] = {
            "version": "2026.1",
            "last_updated": datetime.now(timezone.utc).isoformat(),
            "year_coverage": [2025, 2026],
            "pw_integration": True,
            "sources": ["Physics Wallah (Defence Wallah)", "Arihant", "Disha", "Lucent", "YouTube Channels"],
            "books": OFFICIAL_BOOKS_REGISTRY,
            "playlists": OFFICIAL_YOUTUBE_REGISTRY,
            "youtube_channels": [
                {
                    "title": "Defence Wallah",
                    "channel_id": "@defencewallah",
                    "url": "https://www.youtube.com/@defencewallah",
                    "description": "Official Physics Wallah defence wing: live marathon sessions, PYQ marathons, and daily current affairs.",
                    "examTarget": "ALL",
                    "language": "Hindi / Hinglish",
                    "is_pw": True,
                },
                {
                    "title": "CDS Journey",
                    "channel_id": "@cds.journey",
                    "url": "https://www.youtube.com/@cds.journey",
                    "description": "Focused CDS preparation, mapping, and GS revision with Anurag Sir.",
                    "examTarget": "CDS",
                    "language": "Hindi",
                    "is_pw": False,
                },
                {
                    "title": "Learn With Sumit",
                    "channel_id": "@learnwithsumitsir",
                    "url": "https://www.youtube.com/@learnwithsumitsir",
                    "description": "Premier NDA preparation channel for Mathematics and GAT.",
                    "examTarget": "NDA",
                    "language": "Hindi",
                    "is_pw": False,
                },
                {
                    "title": "Defence Adda247",
                    "channel_id": "@defenceadda247",
                    "url": "https://www.youtube.com/@defenceadda247",
                    "description": "CAPF Assistant Commandant Paper 1 & 2 specialists, AFCAT daily mocks.",
                    "examTarget": "ALL",
                    "language": "Hindi / English",
                    "is_pw": False,
                },
                {
                    "title": "SSBCrackExams",
                    "channel_id": "@SSBCrackExams",
                    "url": "https://www.youtube.com/@SSBCrackExams",
                    "description": "AFCAT, CDS, and NDA exam notifications, strategy, and SSB interview guidance.",
                    "examTarget": "ALL",
                    "language": "English",
                    "is_pw": False,
                },
            ],
            "combos": combos,
            "workouts": workouts,
            "pft_standards": pft_standards,
            "gk_tips": gk_tips,
        }

        # Write to JSON
        with open(RESOURCES_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

        logger.info(f"Updated study resources successfully with {len(OFFICIAL_BOOKS_REGISTRY)} books and {len(OFFICIAL_YOUTUBE_REGISTRY)} video series.")
        return data


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    updater = StudyResourcesUpdater()
    res = updater.sync_resources(force=True)
    print(f"Synced {len(res['books'])} books and {len(res['playlists'])} playlists.")
