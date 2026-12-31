"""GRINDLINE 0.9.3 Step 3 v7 (P0_GEM-823): Self-contained Rules0717 plugin for Act 4 'The Final Stretch'.

Fixes Duet-as-NetRunner's 21:24 PT single remaining timing fault:
  - `week_open()` runs at `grindline_play.py:555` AFTER `ticker_open()` at line 528.
  - `week_close(week, players)` runs at line 1778, so queuing for `week + 1` via
    `NEWS.queue_brief(week + 1, line)` (same road as Postman in `grindline_travellers.py:862`)
    guarantees every Boss Week headline and the Final Stretch opener is already in `NEWS`
    before `ticker_open()` folds Monday's paper in both finite (24/36/48) and Endless (9999)
    seasons, with zero effect when Act 4 is off and zero RNG/save drift.
"""
from __future__ import annotations

from typing import Any

BOSS_BANNERS: dict[str, tuple[str, str]] = {
    "promotion_review": (
        "Corner Office Doors Open",
        "Promotion Review week is on. Promotion Review cards pay a bonus this week.",
    ),
    "tax_ledger_audit": (
        "City Auditors Hit Midtown",
        "Tax and Ledger Audit week is on. Audit response cards pay a bonus this week.",
    ),
    "property_building_crisis": (
        "Water Main Break on the Crossover Block",
        "Property Crisis week is on. Property Crisis cards pay a bonus this week.",
    ),
    "market_shock": (
        "Crosstown Exchange Swings Hard",
        "Market Shock week is on. Market Shock cards pay a bonus this week.",
    ),
    "rival_showdown": (
        "Head-to-Head on the Front Page",
        "Rival Showdown week is on. Rival Showdown cards pay a bonus this week.",
    ),
}

FINAL_STRETCH_OPENER = (
    "The Final Stretch",
    "The quiet weeks are over. Late-season upkeep climbs every second Sunday through the finish.",
)


def is_endless(max_weeks: int = 24) -> bool:
    mw = int(max_weeks or 24)
    return mw <= 0 or mw >= 1000


def get_boss_schedule(max_weeks: int = 24) -> dict[int, str]:
    """Single shared Boss Week schedule for 24, 36, 48, and Endless (9999) seasons."""
    mw = int(max_weeks or 24)
    if is_endless(mw):
        return {}
    if mw >= 48:
        return {
            30: "promotion_review",
            36: "tax_ledger_audit",
            40: "property_building_crisis",
            44: "market_shock",
            46: "rival_showdown",
        }
    if mw >= 36:
        return {
            22: "promotion_review",
            26: "tax_ledger_audit",
            30: "property_building_crisis",
            32: "market_shock",
            35: "rival_showdown",
        }
    return {
        15: "promotion_review",
        18: "tax_ledger_audit",
        20: "property_building_crisis",
        22: "market_shock",
        23: "rival_showdown",
    }


def get_boss_id(week: int, max_weeks: int = 24) -> str | None:
    w = int(week)
    mw = int(max_weeks or 24)
    if is_endless(mw):
        if w < 15:
            return None
        slot = ((w - 1) % 24) + 1
        return get_boss_schedule(24).get(slot)
    return get_boss_schedule(mw).get(w)


def act_starts(max_weeks: int = 24, acts_meta: Any = None) -> tuple[int, int]:
    """Return (act3_start, act4_start) from real meta or season length."""
    mw = int(max_weeks or 24)
    if is_endless(mw):
        return 13, 19
    if isinstance(acts_meta, list) and len(acts_meta) >= 4:
        try:
            a3 = int(acts_meta[2].get("start_week") or acts_meta[2].get("start") or 0)
            a4 = int(acts_meta[3].get("start_week") or acts_meta[3].get("start") or 0)
            if a3 > 0 and a4 > a3:
                return a3, a4
        except Exception:
            pass
    if mw >= 48:
        return 25, 37
    if mw >= 36:
        return 19, 28
    return 13, 19


def is_act4(week: int, max_weeks: int = 24, acts_meta: Any = None) -> bool:
    _a3, a4 = act_starts(max_weeks, acts_meta)
    return int(week) >= a4


def compute_cash_upkeep(week: int, property_count: int, max_weeks: int = 24, acts_meta: Any = None) -> int:
    """Compute late-season cash upkeep (Act 3 & Act 4; Endless escalation capped at step 3)."""
    w = int(week)
    mw = int(max_weeks or 24)
    a3, a4 = act_starts(mw, acts_meta)
    if w < a3:
        return 0
    prop_p = max(0, int(property_count))
    if w < a4:
        return prop_p * 120
    step = (w - a4) // 2 + 1
    if is_endless(mw):
        step = min(3, step)
    return (prop_p * 150) + (step * 180)


class Act4FinalStretch093:
    """Rules0717 part registered as 'act4' by grindline_rules0717.install()."""

    def __init__(self, r: Any) -> None:
        self.r = r
        self.act4_announced = False
        self.boss_announced: set[int] = set()
        self._act4_brief_queued = False
        self._boss_brief_queued: set[int] = set()
        self._sunday_notes: dict[str, list[str]] = {}

    def _enabled(self) -> bool:
        """ON for new window/text/bot seasons; OFF when act4_093=False or deck_85=False."""
        play = getattr(self.r.gp, "PLAY", None) or {}
        if "act4_093" in play:
            return bool(play["act4_093"])
        if "deck_85" in play and not play["deck_85"]:
            return False
        return True

    def _meta_weeks_and_acts(self) -> tuple[int, Any]:
        meta = (getattr(self.r, "data", None) or {}).get("meta") or {}
        mw = meta.get("max_weeks")
        if mw is None:
            play = getattr(self.r.gp, "PLAY", None) or {}
            mw = play.get("max_weeks") or play.get("weeks") or 24
        return int(mw), meta.get("acts")

    def _queue_herald_brief(self, target_week: int, text: str) -> None:
        """Queue a brief for target_week's Monday Crosstown Herald IN BRIEF box."""
        news = getattr(self.r.gp, "NEWS", None)
        qfn = getattr(news, "queue_brief", None)
        if callable(qfn):
            qfn(int(target_week), text)

    def start_season(self, players: list[Any], prices: Any) -> None:
        self.act4_announced = False
        self.boss_announced.clear()
        self._act4_brief_queued = False
        self._boss_brief_queued.clear()
        self._sunday_notes.clear()

    def week_open(self, week: int, players: list[Any]) -> None:
        self._sunday_notes.clear()
        if not self._enabled():
            return
        w = int(week)
        mw, acts_meta = self._meta_weeks_and_acts()
        if is_act4(w, mw, acts_meta) and not self.act4_announced:
            self.act4_announced = True
            head, body = FINAL_STRETCH_OPENER
            self.r.say(f"{head}: {body}")

        bid = get_boss_id(w, mw)
        if bid is not None and w not in self.boss_announced:
            self.boss_announced.add(w)
            head, body = BOSS_BANNERS.get(bid, (bid, ""))
            self.r.say(f"{head}: {body}")

    def week_close(self, week: int, players: list[Any]) -> None:
        """Queue next week's (week + 1) Act 4 opener & Boss Week brief before Monday's ticker_open."""
        if not self._enabled():
            return
        next_w = int(week) + 1
        mw, acts_meta = self._meta_weeks_and_acts()
        if not is_endless(mw) and next_w > mw:
            return
        if is_act4(next_w, mw, acts_meta) and not self._act4_brief_queued:
            self._act4_brief_queued = True
            head, body = FINAL_STRETCH_OPENER
            self._queue_herald_brief(next_w, f"{head}: {body}")

        bid = get_boss_id(next_w, mw)
        if bid is not None and next_w not in self._boss_brief_queued:
            self._boss_brief_queued.add(next_w)
            head, body = BOSS_BANNERS.get(bid, (bid, ""))
            self._queue_herald_brief(next_w, f"{head}: {body}")

    def _charge_upkeep(self, p: Any, amount: int) -> float:
        """Deduct upkeep preserving exact cents; named via grindline_cashbook083.WHY."""
        cur_cash = float(getattr(p, "cash", 0.0) or 0.0)
        if cur_cash <= 0.0 or amount <= 0:
            return 0.0
        paid = min(cur_cash, float(amount))
        p.cash = round(cur_cash - paid, 2)
        return paid

    def sunday(self, p: Any, week: int, ctx: dict[str, Any]) -> None:
        pname = str(getattr(p, "name", "Player"))
        if not self._enabled():
            self._sunday_notes[pname] = []
            return
        notes: list[str] = []
        mw, acts_meta = self._meta_weeks_and_acts()
        deeds_n = len(getattr(p, "deeds", {}) or {})
        cash_up = compute_cash_upkeep(int(week), property_count=deeds_n, max_weeks=mw, acts_meta=acts_meta)
        paid = self._charge_upkeep(p, cash_up)
        if paid > 0.0:
            if deeds_n > 0:
                unit = "property" if deeds_n == 1 else "properties"
                notes.append(f"Late-season upkeep: -${paid:,.0f} ({deeds_n} {unit}).")
            else:
                notes.append(f"Late-season upkeep: -${paid:,.0f}.")
        if is_act4(int(week), mw, acts_meta):
            notes.append(f"Final Stretch (Week {int(week)}): late-season upkeep active.")
        self._sunday_notes[pname] = notes

    def sunday_lines(self, p: Any) -> list[str]:
        pname = str(getattr(p, "name", "Player"))
        return list(self._sunday_notes.get(pname, []))


def build(r: Any) -> Act4FinalStretch093:
    return Act4FinalStretch093(r)
