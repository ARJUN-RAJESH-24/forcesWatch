import json
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, List, Optional

RESOURCES_FILE = Path(__file__).resolve().parent.parent / "data" / "resources" / "study_resources.json"

class ResourcesService:
    def __init__(self):
        self._data: Optional[Dict[str, Any]] = None

    def _load(self) -> Dict[str, Any]:
        if self._data is None:
            if not RESOURCES_FILE.exists():
                try:
                    from app.resources.updater import StudyResourcesUpdater
                    self._data = StudyResourcesUpdater().sync_resources(force=True)
                except Exception:
                    self._data = {
                        "books": [],
                        "youtube_channels": [],
                        "playlists": [],
                        "combos": [],
                        "gk_tips": [],
                        "workouts": [],
                        "pft_standards": {}
                    }
            else:
                with open(RESOURCES_FILE, "r", encoding="utf-8") as f:
                    self._data = json.load(f)
        return self._data

    def refresh(self, force: bool = True) -> Dict[str, Any]:
        from app.resources.updater import StudyResourcesUpdater
        self._data = StudyResourcesUpdater().sync_resources(force=force)
        return self._data

    def get_all(self) -> Dict[str, Any]:
        return self._load()

    def get_books(
        self,
        exam: Optional[str] = None,
        publisher: Optional[str] = None,
        only_pw: bool = False
    ) -> List[Dict[str, Any]]:
        books = self._load().get("books", [])
        filtered = books
        if exam and exam.upper() != "ALL":
            exam_upper = exam.upper()
            filtered = [b for b in filtered if b.get("examTarget") in (exam_upper, "ALL")]
        if only_pw:
            filtered = [b for b in filtered if b.get("is_pw") is True or "physics wallah" in (b.get("publisher") or "").lower()]
        elif publisher:
            pub_lower = publisher.lower()
            filtered = [b for b in filtered if pub_lower in (b.get("publisher") or "").lower()]
        return filtered

    def get_pw_books(self, exam: Optional[str] = None) -> List[Dict[str, Any]]:
        return self.get_books(exam=exam, only_pw=True)

    def get_youtube_channels(self, exam: Optional[str] = None, only_pw: bool = False) -> List[Dict[str, Any]]:
        channels = self._load().get("youtube_channels", [])
        filtered = channels
        if exam and exam.upper() != "ALL":
            exam_upper = exam.upper()
            filtered = [c for c in filtered if c.get("examTarget") in (exam_upper, "ALL")]
        if only_pw:
            filtered = [c for c in filtered if c.get("is_pw") is True or "defence wallah" in (c.get("title") or "").lower()]
        return filtered

    def get_playlists(self, exam: Optional[str] = None, only_pw: bool = False) -> List[Dict[str, Any]]:
        playlists = self._load().get("playlists", [])
        filtered = playlists
        if exam and exam.upper() != "ALL":
            exam_upper = exam.upper()
            filtered = [p for p in filtered if p.get("examTarget") in (exam_upper, "ALL")]
        if only_pw:
            filtered = [p for p in filtered if p.get("is_pw") is True or "defence wallah" in (p.get("channel") or "").lower()]
        return filtered

    def get_combos(self) -> List[Dict[str, Any]]:
        return self._load().get("combos", [])

    def get_daily_gk_tip(self) -> Dict[str, Any]:
        tips = self._load().get("gk_tips", [])
        if not tips:
            return {"index": 0, "tip": "Consistency and revision are key to clearing UPSC CDS and AFCAT."}
        # Pick deterministically by day of year
        day_of_year = datetime.now().timetuple().tm_yday
        idx = day_of_year % len(tips)
        return {
            "index": idx + 1,
            "total": len(tips),
            "tip": tips[idx],
            "date": datetime.now().strftime("%Y-%m-%d")
        }

    def get_today_workout(self) -> Dict[str, Any]:
        data = self._load()
        workouts = data.get("workouts", [])
        # Day index: Sunday is 0, Monday is 1, etc.
        weekday_idx = (datetime.now().weekday() + 1) % 7 # Python Monday=0, so Sunday=6+1 % 7 = 0
        workout_today = workouts[weekday_idx] if weekday_idx < len(workouts) else workouts[0]
        return {
            "today": workout_today,
            "all_days": workouts,
            "pft_standards": data.get("pft_standards", {})
        }

resources_service = ResourcesService()
