"""GRINDLINE 0.9.4 Step 2 v3 (P1_GEM-824 / P1_GEM-831): Story Keepsakes -- A story choice never pays cash.

Mends Duet-as-NetRunner's 2026-12-30 16:12 PT Linux review:
  1. Window's last page (`grindline3d.py` -> `grindline_finale_page.py`) receives `keepsakes=`
     and leaves room when nine other rows are already present.
  2. Neither Heart dilemmas nor partial-fit Story choices promise overflow cash on buttons;
     overflow tags read `(full: a keepsake)` or `(N fit, and a keepsake)`.
  3. `"Promise kept"` (`grindline_heart.py`) states what actually fit and names the keepsake.
  4. Deduplicates shelf by base `scene_id` (not `(scene_id, week)`) AND keepsake `name`,
     so each scene grants at most one keepsake and each keepsake name stands on the shelf once.
  5. Maps Sam's `pr_sam_*` promises to Sam's words (`ks_promise_sam`), maps exact matching
     scenes to Quill's entries, and removes the letter-sum pool hash fallback so any scene
     without an entry in Quill's list uses its own scene title.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

HERE_DIR = Path(__file__).resolve().parent
DATA_PATH = HERE_DIR / "data" / "grindline_keepsakes_094.json"

DEFAULT_UI = {
    "button_overflow_tag": "(full: a memento)",
    "you_page_header": "Mementos",
    "you_page_empty": "No mementos on the shelf yet.",
    "ending_page_header": "Mementos Along the Way",
    "toast_template": "On your shelf: {name} - {line}",
}

# Exact aliases from real game IDs to matching entries in Quill's grindline_keepsakes_094.json.
# Scenes with no dedicated entry in Quill's list fall back to their own scene title (never another scene's words).
REAL_ID_ALIASES: dict[str, str] = {
    "pr_sam": "ks_promise_sam",
    "pr_partner": "ks_promise_sam",
    "pr_kid": "ks_promise_robin",
    "pr_robin": "ks_promise_robin",
    "pr_friend": "ks_promise_marcus",
    "pr_marcus": "ks_promise_marcus",
    "pr_parent": "ks_promise_mom",
    "pr_mom": "ks_promise_mom",
    "pr_ruth": "ks_promise_mom",
    "pr_mentor": "ks_promise_okafor",
    "pr_okafor": "ks_promise_okafor",
    "dl_dream_or_rent": "heart_dream_or_rent",
    "dl_overtime_recital": "act4_heart_02_robin_showcase",
    "ms_02_two_more_hours": "dawnwick_free_pen",
    "ms_08_the_vote": "clock_tower_the_vote",
    "ms_09_six_oclock": "clock_tower_six_oclock",
}

_RE_REPEAT_SUFFIX = re.compile(r"_(?:m\d+|\d+)$")
_RE_METER_CASH_OVER = re.compile(
    r"(\+\d+\s+(?:Clout|Joy))\s+\((?:full:\s+\$[0-9,]+\s+instead|(\d+\s+fit),\s+and\s+\$[0-9,]+)\)"
)


def normalize_scene_id(scene_id: str) -> str:
    """Strip repeating weekly or Master-act suffixes (`pr_parent_call_6` -> `pr_parent_call`)."""
    sid = str(scene_id or "").strip()
    if not sid:
        return ""
    if sid.startswith(("pr_", "coach_")):
        return _RE_REPEAT_SUFFIX.sub("", sid)
    return sid


def load_keepsakes_pack(path: Path = DATA_PATH) -> dict[str, Any]:
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return {
        "ui_strings": dict(DEFAULT_UI),
        "category_fallbacks": {},
        "heart_promises": [],
        "heart_dilemmas": [],
        "six_oclock_and_dawnwick": [],
    }


def load_scene_titles(root: Path = HERE_DIR) -> dict[str, str]:
    """Load real scene, dilemma, and promise titles from the game's JSON files."""
    titles: dict[str, str] = {"coach": "Practice With the Team"}
    heart_path = root / "grindline_heart.json"
    if heart_path.exists():
        try:
            hdoc = json.loads(heart_path.read_text(encoding="utf-8"))
            for cast in hdoc.get("cast") or []:
                for ask in cast.get("asks") or []:
                    aid = str(ask.get("id") or "").strip()
                    anm = str(ask.get("name") or "").strip()
                    if aid and anm:
                        titles[aid] = anm
            for dl in hdoc.get("dilemmas") or []:
                did = str(dl.get("id") or "").strip()
                dnm = str(dl.get("name") or "").strip()
                if did and dnm:
                    titles[did] = dnm
        except Exception:
            pass
    for fname in ("grindline_story_main.json", "grindline_story_side.json"):
        fpath = root / fname
        if fpath.exists():
            try:
                sdoc = json.loads(fpath.read_text(encoding="utf-8"))
                for sc in sdoc.get("scenes") or []:
                    sid = str(sc.get("id") or "").strip()
                    snm = str(sc.get("name") or "").strip()
                    if sid and snm:
                        titles[sid] = snm
            except Exception:
                pass
    return titles


def _build_lookup(pack: dict[str, Any]) -> tuple[dict[str, dict[str, str]], dict[str, list[dict[str, str]]], dict[str, dict[str, str]]]:
    by_id: dict[str, dict[str, str]] = {}
    pools: dict[str, list[dict[str, str]]] = {
        "promise": [],
        "heart_dilemma": [],
        "six_oclock": [],
        "dawnwick": [],
        "evening_scene": [],
    }
    for bucket in ("heart_promises", "heart_dilemmas", "six_oclock_and_dawnwick"):
        for item in pack.get(bucket) or []:
            key = str(item.get("scene_id") or item.get("id") or "")
            entry = {
                "id": key,
                "name": str(item.get("name", "A Kept Word")),
                "line": str(item.get("line", "")),
                "cast": str(item.get("cast", "")),
            }
            if key:
                by_id[key] = entry
            if bucket == "heart_promises":
                pools["promise"].append(entry)
                cast_key = str(item.get("cast", "")).strip().lower()
                if cast_key:
                    by_id[f"promise:{cast_key}"] = entry
                    short_cast = cast_key.split("(")[0].strip()
                    if short_cast:
                        by_id[f"promise:{short_cast}"] = entry
            elif bucket == "heart_dilemmas":
                pools["heart_dilemma"].append(entry)
            else:
                if "dawnwick" in key:
                    pools["dawnwick"].append(entry)
                elif "clock_tower" in key or "ten_to_six" in key:
                    pools["six_oclock"].append(entry)
                pools["evening_scene"].append(entry)
    fallbacks = dict(pack.get("category_fallbacks") or {})
    return by_id, pools, fallbacks


def keepsakes_094(doc: dict[str, Any] | None) -> bool:
    """Save-safety helper: pre-0.9.4 saves keep keepsakes_094 off unless explicitly set."""
    o = (doc or {}).get("options") or {}
    return bool(o["keepsakes_094"]) if "keepsakes_094" in o else False


class Keepsakes094:
    """Rules0717 part registered as 'keepsakes' for GRINDLINE 0.9.4."""

    def __init__(self, r: Any) -> None:
        self.r = r
        here = Path(getattr(r, "here", None) or HERE_DIR)
        data_file = here / "data" / "grindline_keepsakes_094.json"
        self.pack = load_keepsakes_pack(data_file if data_file.exists() else DATA_PATH)
        self.ui = dict(DEFAULT_UI)
        self.ui.update(self.pack.get("ui_strings") or {})
        self.by_id, self.pools, self.fallbacks = _build_lookup(self.pack)
        self.scene_titles = load_scene_titles(here if here.exists() else HERE_DIR)

    def _enabled(self) -> bool:
        play = getattr(self.r.gp, "PLAY", None) or {}
        if "keepsakes_094" in play:
            return bool(play["keepsakes_094"])
        if "act4_093" in play and not play["act4_093"]:
            return False
        if "deck_85" in play and not play["deck_85"]:
            return False
        return True

    def start_season(self, players: list[Any], prices: Any) -> None:
        for p in players:
            if not hasattr(p, "keepsakes") or not isinstance(getattr(p, "keepsakes", None), list):
                p.keepsakes = []

    def button_tag(self, meter_full: bool) -> str:
        if not self._enabled() or not meter_full:
            return ""
        return str(self.ui.get("button_overflow_tag", "(full: a memento)"))

    def rewrite_effect_text(self, text: str) -> str:
        """Replace full/partial Joy and Clout cash promises with memento text on story/dilemma buttons."""
        if not self._enabled():
            return text
        tag = self.button_tag(True) or "(full: a memento)"
        raw = str(text or "")
        matches = list(_RE_METER_CASH_OVER.finditer(raw))
        if not matches:
            if tag and "memento" not in raw:
                return f"{raw}, {tag}" if raw else tag
            return raw
        total = len(matches)
        idx = 0

        def _repl(m: re.Match[str]) -> str:
            nonlocal idx
            idx += 1
            meter_part = m.group(1)
            fit_part = m.group(2)
            is_last = idx == total
            if fit_part:
                return f"{meter_part} ({fit_part}, and a memento)" if is_last else f"{meter_part} ({fit_part})"
            return f"{meter_part} {tag}" if is_last else f"{meter_part} (full)"

        return _RE_METER_CASH_OVER.sub(_repl, raw)

    def has_overflow(self, p: Any, eff: dict[str, Any], rl: Any = None) -> bool:
        """True if eff grants Clout or Joy that does not fit using rl.room(p, meter)."""
        if not self._enabled() or p is None or not eff:
            return False
        joy_add = int(eff.get("joy", 0) or eff.get("bonus_joy", 0) or 0)
        clout_add = int(eff.get("clout", 0) or eff.get("standing", 0) or 0)
        if joy_add <= 0 and clout_add <= 0:
            return False
        if rl is not None and hasattr(rl, "room"):
            if joy_add > 0 and joy_add > int(rl.room(p, "joy")):
                return True
            if clout_add > 0 and clout_add > int(rl.room(p, "clout")):
                return True
            return False
        # Fallback if rl is absent in isolated unit tests
        if joy_add > 0 and (int(getattr(p, "bonus_joy", 0) or 0) + joy_add) > 25:
            return True
        if clout_add > 0 and (int(getattr(p, "standing", 0) or 0) + clout_add) > 30:
            return True
        return False

    def resolve_keepsake(
        self,
        scene_id: str,
        category: str = "heart_dilemma",
        used_names: set[str] | None = None,
        title: str = "",
    ) -> dict[str, str]:
        sid = normalize_scene_id(scene_id)
        if sid in self.by_id:
            return dict(self.by_id[sid])
        for prefix, target in REAL_ID_ALIASES.items():
            if sid == prefix or sid.startswith(prefix + "_"):
                if target in self.by_id:
                    return dict(self.by_id[target])
        low_sid = sid.lower()
        if f"promise:{low_sid}" in self.by_id:
            return dict(self.by_id[f"promise:{low_sid}"])

        # Card rule (GEM-831 / Duet #5): a scene with no entry in Quill's list uses its own scene title.
        own_title = str(title or "").strip() or self.scene_titles.get(sid, "")
        if not own_title and sid:
            cleaned = re.sub(r"^(?:ms|ss)_\d+[a-z]?_|^(?:dl|pr)_", "", sid).replace("_", " ").strip()
            own_title = cleaned.title() if cleaned else sid
        if own_title:
            return {
                "id": sid or f"title_{category}",
                "name": own_title,
                "line": "",
                "cast": "",
            }

        fb = self.fallbacks.get(category) or self.fallbacks.get("heart_dilemma") or {
            "name": "A Folded Note on the Counter",
            "line": "Some afternoons are worth more than what fits on a balance sheet.",
        }
        return {
            "id": sid or f"fallback_{category}",
            "name": str(fb["name"]),
            "line": str(fb["line"]),
            "cast": "",
        }

    def grant_story_overflow(
        self,
        p: Any,
        scene_id: str,
        category: str = "heart_dilemma",
        week: int = 1,
        title: str = "",
    ) -> dict[str, Any] | None:
        """Award ONE keepsake per scene and at most ONE per keepsake name (zero cash)."""
        if not self._enabled() or p is None:
            return None
        if not hasattr(p, "keepsakes") or not isinstance(getattr(p, "keepsakes", None), list):
            p.keepsakes = []
        scene_key = normalize_scene_id(scene_id) or str(category)
        if any(existing.get("scene_key") == scene_key for existing in p.keepsakes):
            return None
        ks = self.resolve_keepsake(scene_key, category=category, title=title)
        if any(str(existing.get("name", "")) == ks["name"] for existing in p.keepsakes):
            return None
        entry = {
            "id": ks["id"],
            "scene_key": scene_key,
            "name": ks["name"],
            "line": ks["line"],
            "week": int(week),
            "category": str(category),
        }
        p.keepsakes.append(entry)
        if entry["line"]:
            tpl = str(self.ui.get("toast_template", "On your shelf: {name} - {line}"))
            msg = tpl.format(name=entry["name"], line=entry["line"])
        else:
            msg = f"On your shelf: {entry['name']}."
        if hasattr(self.r, "say") and callable(self.r.say):
            self.r.say(msg)
        return entry

    def you_page_lines(self, p: Any) -> list[str]:
        if not self._enabled():
            return []
        shelf = list(getattr(p, "keepsakes", None) or [])
        header = str(self.ui.get("you_page_header", "Mementos"))
        if not shelf:
            return [f"{header}: {self.ui.get('you_page_empty', 'No mementos on the shelf yet.')}"]
        lines = [f"{header} ({len(shelf)}):"]
        for item in shelf:
            if item.get("line"):
                lines.append(f"  - {item['name']}: {item['line']}")
            else:
                lines.append(f"  - {item['name']}")
        return lines

    def ending_page_lines(self, p: Any) -> list[str]:
        if not self._enabled():
            return []
        shelf = list(getattr(p, "keepsakes", None) or [])
        if not shelf:
            return []
        header = str(self.ui.get("ending_page_header", "Mementos Along the Way"))
        lines = [f"{header}:"]
        for item in shelf:
            if item.get("line"):
                lines.append(f"  - {item['name']} (Week {item['week']}): {item['line']}")
            else:
                lines.append(f"  - {item['name']} (Week {item['week']})")
        return lines

    def finale_summary_line(self, p: Any) -> str:
        """Compact single-line summary for grindline_finale_page.py (window last page)."""
        if not self._enabled():
            return ""
        shelf = list(getattr(p, "keepsakes", None) or [])
        if not shelf:
            return ""
        names = ", ".join(str(item["name"]) for item in shelf[:4])
        extra = f" (+{len(shelf) - 4} more)" if len(shelf) > 4 else ""
        header = str(self.ui.get("ending_page_header", "Mementos Along the Way"))
        return f"{header}: {names}{extra}."


def build(r: Any) -> Keepsakes094:
    return Keepsakes094(r)
