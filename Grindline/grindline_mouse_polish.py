"""GRINDLINE Mouse-First UI & Jones Polish Kit (Lift — P1_GEM-128 Step 1).

Drop-in helpers for `grindline3d.py` to remove terminal/CLI hotkey chrome from button faces,
keep Windows-style keyboard shortcuts silently active under the hood, add hover/disabled
reasons, drive floating `+$` / `+Joy` / `+Clout` popups, render a diegetic 40h clock dial,
and synthesize lightweight own-IP procedural WAV SFX on first boot.

Zero engine rules touched. Zero RNG calls. 100% safe for `--bot 4` Seeds 1, 2, 7 parity.
"""
import math
import os
import re
import struct
import wave


_BRACKET_KEY_RE = re.compile(
    r"\s*\[(?:[0-9]|1[0-2]|[0-9]\s*[-–..]+\s*[0-9]|[A-Za-z]|Enter|Space|Esc|Tab|Home|Del|F[1-9]|F1[0-2]|\[|\]|Enter\s*/\s*Esc|Esc\s*/\s*Tab|Esc\s*/\s*N|1\s*/\s*Enter)\]\s*",
    re.IGNORECASE,
)
_LEAD_NUM_RE = re.compile(r"^\s*(?:#\s*\d+|\d+[.):])\s+")


def clean_button_label(text):
    """Strip visible hotkey prefixes/suffixes so buttons look like a native mouse-first PC game."""
    if not text:
        return ""
    s = str(text)
    s = _LEAD_NUM_RE.sub("", s)
    s = _BRACKET_KEY_RE.sub(" ", s)
    s = re.sub(r"\s{2,}", " ", s).strip()
    s = re.sub(r"^[-·:|]+\s*", "", s)
    s = re.sub(r"\s*[-·:|]+$", "", s)
    return s.strip()


HIDDEN_SHORTCUTS = (
    ("1 - 7", "Select card in hand"),
    ("Enter", "Play selected card"),
    ("Space", "Roll commute / End week / Skip rival replay"),
    ("Esc", "Close active window or cancel selection"),
    ("Tab", "Open Stat Sheet"),
    ("S", "Open Shop (when available)"),
    ("I", "Open Insurance & Policies"),
    ("R", "Toggle What Rivals Did"),
    ("V", "Cycle Turn Speed (1x / 2x / Instant)"),
    ("M", "Toggle Miniature Board View"),
    ("Home", "Recenter camera on your standee"),
    ("F11", "Toggle Fullscreen"),
)


def format_disabled_reason(card_or_item, rem_hours=40, cash=0, extra_reason=None):
    if extra_reason:
        return clean_button_label(extra_reason)
    if not isinstance(card_or_item, dict):
        return "Unavailable right now"
    ctype = str(card_or_item.get("type", "")).lower()
    if card_or_item.get("aim") == "counter" or card_or_item.get("counter"):
        return "Reaction card — plays automatically when targeted"
    hours = int(card_or_item.get("hours", 0) or 0)
    if hours > rem_hours:
        return f"Needs {hours}h — only {rem_hours}h left this week"
    cost = int(card_or_item.get("cost", 0) or 0)
    if cost == 0 and int(card_or_item.get("cash", 0) or 0) < 0:
        cost = abs(int(card_or_item["cash"]))
    if cost > cash:
        return f"Needs ${cost:,} — short by ${cost - cash:,}"
    if ctype == "move":
        return "Play before your commute roll"
    return "Unavailable this turn"


POPUP_PALETTE = {
    "cash_pos": (34, 197, 94),
    "cash_neg": (239, 68, 68),
    "joy": (250, 204, 21),
    "clout": (56, 189, 248),
    "cred": (168, 85, 247),
    "clutter": (249, 115, 22),
    "neutral": (248, 250, 252),
}


class FloatingPopupManager:
    def __init__(self, duration=1.35, rise_dist=0.085):
        self.duration = float(duration)
        self.rise_dist = float(rise_dist)
        self.items = []

    def spawn(self, text, kind="neutral", x=0.0, y=0.0):
        rgb = POPUP_PALETTE.get(kind, POPUP_PALETTE["neutral"])
        stagger = sum(1 for it in self.items if it["age"] < 0.15) * 0.032
        self.items.append({
            "text": str(text), "rgb": rgb, "x": float(x),
            "y0": float(y) + stagger, "y": float(y) + stagger,
            "age": 0.0, "alpha": 1.0,
        })

    def spawn_deltas(self, cash=0, joy=0, clout=0, cred=0, x=0.0, y=0.0):
        if cash:
            sign = "+" if cash > 0 else "-"
            self.spawn(f"{sign}${abs(int(cash)):,}", "cash_pos" if cash > 0 else "cash_neg", x, y)
        if joy:
            self.spawn(f"{'+' if joy > 0 else ''}{int(joy)} Joy", "joy" if joy > 0 else "cash_neg", x, y)
        if clout:
            self.spawn(f"{'+' if clout > 0 else ''}{int(clout)} Clout", "clout" if clout > 0 else "cash_neg", x, y)
        if cred:
            self.spawn(f"{'+' if cred > 0 else ''}{int(cred)} Cred", "cred" if cred > 0 else "cash_neg", x, y)

    def step(self, dt):
        alive = []
        for it in self.items:
            it["age"] += float(dt)
            if it["age"] >= self.duration:
                continue
            t = it["age"] / self.duration
            ease = 1.0 - (1.0 - t) ** 2
            it["y"] = it["y0"] + self.rise_dist * ease
            it["alpha"] = 1.0 if t < 0.65 else max(0.0, 1.0 - (t - 0.65) / 0.35)
            alive.append(it)
        self.items = alive
        return self.items


def _write_wav(path, samples, sample_rate=22050):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        frames = bytearray()
        for s in samples:
            v = max(-1.0, min(1.0, float(s)))
            frames.extend(struct.pack("<h", int(v * 32767)))
        wf.writeframes(bytes(frames))


def _tone_seq(notes, sample_rate=22050, volume=0.35, wave_type="sine"):
    out = []
    for freq, dur in notes:
        n = int(sample_rate * dur)
        for i in range(n):
            t = i / sample_rate
            env = min(1.0, i / max(1, int(sample_rate * 0.008))) * ((1.0 - i / max(1, n)) ** 1.4)
            ph = 2.0 * math.pi * freq * t
            if wave_type == "square":
                raw = 0.6 if math.sin(ph) >= 0 else -0.6
            elif wave_type == "tri":
                raw = 2.0 * abs(2.0 * ((freq * t) % 1.0) - 1.0) - 1.0
            else:
                raw = math.sin(ph)
            out.append(raw * env * volume)
    return out


def ensure_sfx_bank(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    specs = {
        "sfx_ui_click.wav": _tone_seq([(880, 0.03), (1320, 0.025)], volume=0.22, wave_type="tri"),
        "sfx_card_snap.wav": _tone_seq([(260, 0.025), (620, 0.045)], volume=0.30, wave_type="tri"),
        "sfx_coin_chime.wav": _tone_seq([(987.77, 0.07), (1318.51, 0.16)], volume=0.32, wave_type="sine"),
        "sfx_promo_stamp.wav": _tone_seq([(523.25, 0.08), (659.25, 0.08), (783.99, 0.10), (1046.5, 0.22)], volume=0.34, wave_type="sine"),
        "sfx_denied_buzz.wav": _tone_seq([(155.0, 0.12), (130.0, 0.18)], volume=0.28, wave_type="square"),
        "sfx_spin_tick.wav": _tone_seq([(720.0, 0.018)], volume=0.22, wave_type="tri"),
    }
    paths = {}
    for fname, samples in specs.items():
        p = os.path.join(out_dir, fname)
        if not os.path.exists(p):
            _write_wav(p, samples)
        paths[fname[:-4]] = p
    return paths


def render_clock_dial_png(out_path, hours_used, base_hours=40, overtime_max=8, idle_rate=5, size=256):
    from PIL import Image, ImageDraw
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    pad = int(size * 0.08)
    box = [pad, pad, size - pad, size - pad]
    draw.ellipse([pad - 6, pad - 6, size - pad + 6, size - pad + 6], fill=(54, 38, 28, 255))
    draw.ellipse(box, fill=(252, 246, 232, 255), outline=(196, 154, 72, 255), width=4)
    used_clamped = max(0, min(base_hours, int(hours_used)))
    ot_used = max(0, min(overtime_max, int(hours_used) - base_hours))
    used_deg = (used_clamped / float(base_hours)) * 360.0
    if used_clamped < base_hours:
        draw.pieslice(box, start=-90 + used_deg, end=270, fill=(214, 244, 224, 255))
    if used_clamped > 0:
        draw.pieslice(box, start=-90, end=-90 + used_deg, fill=(244, 159, 68, 255))
    if ot_used > 0:
        ot_deg = (ot_used / float(overtime_max)) * 360.0
        draw.arc([pad - 4, pad - 4, size - pad + 4, size - pad + 4], start=-90, end=-90 + ot_deg, fill=(225, 62, 62, 255), width=7)
    cx = cy = size / 2.0
    r_out = (size / 2.0) - pad - 2
    r_in = r_out - 12
    for i in range(8):
        ang = math.radians(-90 + i * 45)
        draw.line(
            [(cx + r_in * math.cos(ang), cy + r_in * math.sin(ang)),
             (cx + r_out * math.cos(ang), cy + r_out * math.sin(ang))],
            fill=(74, 52, 38, 255), width=3,
        )
    hub = int(size * 0.22)
    draw.ellipse([cx - hub, cy - hub, cx + hub, cy + hub], fill=(255, 251, 242, 255), outline=(74, 52, 38, 255), width=3)
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    img.save(out_path)
    return out_path
