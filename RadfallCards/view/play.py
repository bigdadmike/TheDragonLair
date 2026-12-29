"""RADFALL: the Card Game - the window table (pygame). The rules live in radfall/engine.py; this only draws and asks.

    python view/play.py                 welcome, then play
    python view/play.py --hotseat       two players, one screen
    python view/play.py --shots DIR     draw the main screens to PNG files with no window, and leave
Click a card or a line on the right to choose. Point at a card to read it. F1 shows the help, L what happened since your last turn, Esc leaves (the game is kept).
"""
import json
import math
import os
import random
import re
import sys
import time
import traceback

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
SHOTS = sys.argv[sys.argv.index("--shots") + 1] if "--shots" in sys.argv else None
if SHOTS:
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
elif os.name == "nt":
    try:                                                     # the real pixels of the screen, so Windows doesn't blow the window up itself and blur it
        import ctypes
        ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass
os.environ.setdefault("SDL_VIDEO_CENTERED", "1")
import pygame

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pictures as P
import dress as D
from radfall import cards as C, engine as E, bots as B, explain as X, saves as S, story as T, coach as K, wall as WALL

W, H = 1280, 720
BG, PANEL, INK, DIM, GOLD, RED, GREEN = (24, 22, 20), (38, 35, 31), (232, 226, 210), (178, 171, 155), (226, 186, 92), (244, 140, 122), (138, 206, 128)
SOOT, BLOOD, MOSS = (46, 34, 24), (134, 28, 16), (34, 78, 30)      # ink on parchment
HURT, TYPE = (255, 150, 130), (200, 193, 178)            # on a card body: a hurt number and the type line, light enough to read (Duet, GEM-583)


def lum(c):
    """Relative luminance, as the contrast rule counts it."""
    def ch(v):
        v /= 255.0
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    return 0.2126 * ch(c[0]) + 0.7152 * ch(c[1]) + 0.0722 * ch(c[2])


def contrast(a, b):
    la, lb = lum(a), lum(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def body_of(col, k, cap=0.045):
    """A card or tile body in its faction's colour, never so light that cream words on it fall under about 7 to 1."""
    c = tuple(int(v * k) for v in col)
    while lum(c) > cap and max(c) > 8:
        c = tuple(int(v * 0.94) for v in c)
    return c


class Sheet:
    """The 1280x720 table, held at the window's own size: everything is asked for in table units and drawn sharp at k times that (0.4.21: a small window blown up made the small words blurred)."""

    def __init__(self, k=1.0):
        self.k = k
        self.surf = pygame.Surface((max(1, round(W * k)), max(1, round(H * k))))

    def at(self, rect):
        x, y, w, h = rect
        x0, y0 = round(x * self.k), round(y * self.k)
        return pygame.Rect(x0, y0, round((x + w) * self.k) - x0, round((y + h) * self.k) - y0)

    def fill(self, col):
        self.surf.fill(col)

    def blit(self, im, pos):
        self.surf.blit(im, (round(pos[0] * self.k), round(pos[1] * self.k)))

    def veil(self, rect, rgba):
        r = self.at(rect)
        v = pygame.Surface(r.size, pygame.SRCALPHA)
        v.fill(rgba)
        self.surf.blit(v, r)

    def get_at(self, pos):
        return self.surf.get_at((min(self.surf.get_width() - 1, int(pos[0] * self.k)), min(self.surf.get_height() - 1, int(pos[1] * self.k))))

    def get_clip(self):
        c = self.surf.get_clip()
        return c if self.k == 1 else pygame.Rect(round(c.x / self.k), round(c.y / self.k), round(c.w / self.k), round(c.h / self.k))

    def set_clip(self, rect):
        self.surf.set_clip(None if rect is None else self.at(rect))


def box(sheet, col, rect, width=0, border_radius=0):
    pygame.draw.rect(sheet.surf, col, sheet.at(rect), max(1, round(width * sheet.k)) if width else 0, border_radius=round(border_radius * sheet.k))


def rule(sheet, col, a, b):
    k = sheet.k
    pygame.draw.line(sheet.surf, col, (round(a[0] * k), round(a[1] * k)), (round(b[0] * k), round(b[1] * k)), max(1, round(k)))


NUMBER_KEYS = {k: i % 9 + 1 for i, k in enumerate([pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4, pygame.K_5, pygame.K_6, pygame.K_7, pygame.K_8, pygame.K_9,
                                                  pygame.K_KP1, pygame.K_KP2, pygame.K_KP3, pygame.K_KP4, pygame.K_KP5, pygame.K_KP6, pygame.K_KP7, pygame.K_KP8, pygame.K_KP9])}


def first_size():
    """The largest 16 to 9 window that leaves room for its own title bar and the taskbar."""
    try:
        dw, dh = pygame.display.get_desktop_sizes()[0]
    except Exception:
        return W, H
    k = min((dw - 40) / W, (dh - 110) / H)
    return (int(W * k), int(H * k)) if k > 0.5 else (W, H)


FONTS = (("xs", 16), ("s", 19), ("m", 23), ("l", 32), ("xl", 56))
DIFF = [("story", "Story-heavy", "35 Life, one free mulligan, and a rival that takes it easy."),
        ("thick", "In the thick of it", "30 Life. The rival plans its fights."),
        ("master", "Master", "25 Life, and a rival that saves up to cancel your cards.")]
WALL_HEADS = {"thick": "In the thick"}                       # over a narrow column
HELP = ["Your turn: play one Site, cast what you can pay for, Fight once, then End the turn.",
        "Sites pay costs. A cost like 2 + Water is two of anything and one Water. Whoever went second may play two Sites on their third turn.",
        "Your Citadel (the middle row) holds your Chief, Lieutenant, Warden, two Relics, Kit, Rig, Banners and Icon. Cast them like cards from your hand. Relics go down in your Main step only.",
        "A Chief who falls goes back to your Citadel, and costs 2 more each time. Anyone else is gone for good.",
        "Relics are free once, need the Chief, Lieutenant or Warden to carry them, and are lost for good if they leave play.",
        "The Stockpile opens on turn 5, and only while your Chief is in play. Stockpile cards cost Keys, not Sites. Opening a Stockpile card is not casting it.",
        "You lose at 0 Life, at 10 Rads (they build up in you; the Heat that The Changed pay with is safe), at 15 combat damage from one Chief, or drawing from an empty deck.",
        "The Citadel Stands: Chief (who has dealt 3 damage), Lieutenant, Warden, Icon, both Relics, Gate and Well, 20 Life, under 5 Rads, for a full round.",
        "The Last Push: from round 15 your survivors and Rigs strike for 1 more on your own turn, from round 17 for 2 more, from round 19 for 3 more, and so on.",
        "Wrong card, wrong blocker, or Fight too soon? Take it back while nothing has happened yet. Gear that keeps Rads off takes 1 away each time, but not from a price you chose to pay.",
        "A survivor is Road-weary the turn it arrives and cannot attack. Spent cards are drawn dim. A Rig fights, or blocks, once you put it to work.",
        "Point at any card to read it: what its words mean, why it isn't lit, and what is changing its cost or its numbers.",
        "An Icon can be attacked. When you Fight, say who goes for it. It has to fall in that one turn, and it strikes back at one of them.",
        "One survivor can block each attacker. Then both may use Tactics and abilities, the attacker first, until both pass. The lines there say who would fall.",
        "Two of the same keyword: only the bigger number counts.",
        "The rival's turn plays a step at a time: Space skips to the end of it, P changes the pace, L lists what happened since your last turn.",
        "F is Fight, A picks everybody for it, E ends the turn, Enter presses what is lit. Without a mouse: the arrows move a green light, Enter or Space takes it, and 1 to 9 take a line by its number. F11 is full screen, M stops the movement. A click closes this."]
WINS = {   # how a game can end: (for the winner, for the loser)
    "Last One Standing": ("No Life left for {l}. The last one standing: {w}.", "{w} took the last of {l}'s Life."),
    "The Reckoning": ("{w}'s Chief settled it in person: 15 damage in fights.", "{w}'s Chief settled it in person: 15 damage in fights."),
    "Glow Out": ("{l} took one Rad too many.", "That makes ten Rads for {l}."),
    "Starved": ("{l} had to draw, and there was nothing left to draw.", "{l} had to draw, and there was nothing left to draw."),
    "The Citadel Stands": ("Every piece in its place for a full round, and nobody could knock one down. {w}'s Citadel stands.", "{w}'s Citadel stood for a full round, with every piece in its place."),
    "The Ledger Closes": ("{l} owed more than anyone can pay.", "{l} owed more than anyone can pay."),
    "The Road Goes On": ("Five Miles on the road, one fight at a time. {w} is gone over the hill.", "{w} got through five turns running, and is gone over the hill."),
    "Seed the Green Vault": ("Five Seeds, and {w} is still standing. Something green comes up through the ash.", "{w} kept five Seeds safe, and something green comes up through the ash."),
    "sixty turns": ("Sixty turns, and the wasteland calls it on Life.", "Sixty turns, and the wasteland calls it on Life.")}

def faction_colour(name, table):
    if name in table.get("colours", {}):
        return tuple(table["colours"][name])
    named = table.get("faction_colour_names", {}).get(name)
    if named in table.get("colour_names", {}):
        return tuple(table["colour_names"][named])
    r = random.Random(name)
    return (90 + r.randrange(120), 90 + r.randrange(120), 90 + r.randrange(120))


def keys_words(card):
    k = card["cost"].get("keys", 1)
    return "%d Key%s" % (k, "" if k == 1 else "s")


def seat_names(a, b):
    """Seats are called by their faction, so the log reads 'Hollow plays Terrace'."""
    return (a, b) if a != b else (a + " One", b + " Two")


def short_name(card):
    """Who it is, without the title: "Garrick Salt", "Orrin", "Cantor Nell"."""
    return card["name"].split(",")[0].split(" of ")[0]


PLAYS = {"Weirborn": "grow, heal and stand behind walls.", "Raiders": "hit fast, ride Rigs, take what you can.", "The Sealed": "hold the door and charge a toll at it.",
         "Collectors": "lend, collect and use everything twice.", "The Changed": "make the other side glow. Ten Rads and they are out.",
         "The Lens": "save up Shards, look ahead, cast big things for nothing.", "The Rusted": "jam their Gear and Rigs until nothing works.",
         "The Choir": "say it once, and it happens again next turn."}
PAIR_PLAYS = {"Collectors & Raiders": "ride in, take their Gear, and ride off with it.", "Collectors & The Changed": "lend them something. It glows.",
              "Collectors & The Sealed": "everything has a price, and a form to fill in.", "Collectors & Weirborn": "plenty of Gear, cheap, and a drink with every sale.",
              "Raiders & The Changed": "very fast, very bright, and gone by morning.", "Raiders & The Sealed": "a raid with the right papers.",
              "Raiders & Weirborn": "bring the water, whoever is in the way.", "The Changed & The Sealed": "locked up together, and making the best of it.",
              "The Changed & Weirborn": "let it grow, and don't ask what it is.", "The Sealed & Weirborn": "a wall with a garden behind it."}


class App:
    def __init__(self):
        pygame.init()
        try:
            with open(os.path.join(ROOT, "VERSION.txt"), encoding="utf-8") as f:
                self.version = f.read().strip()
        except OSError:
            self.version = ""
        pygame.display.set_caption(("RADFALL: the Card Game " + self.version).strip())     # one version string, in the title too
        # Duet (0.4.7 check): pygame's own SCALED only grows by whole numbers, so a resized window showed black bars or was cut off.
        # The table is laid out in 1280x720 and drawn at whatever size the window is; the mouse is mapped back.
        self.full = False
        self.size0 = (W, H) if SHOTS else first_size()       # as large as the screen has room for: at 1280 across, the small words were hard to read (PC-Ops, on Windows)
        self.win = pygame.display.set_mode(self.size0, 0 if SHOTS else pygame.RESIZABLE)
        self.screen, self.ink, self.big = Sheet(), {}, {}
        ico = os.path.join(ROOT, "radfall_cards.png")
        if os.path.exists(ico):
            try:
                pygame.display.set_icon(pygame.image.load(ico))
            except Exception:
                pass
        self.f = {n: pygame.font.Font(None, s) for n, s in FONTS}       # what the layout is measured with
        self.cards = C.load_cards()
        self.fac = C.derive_factions(self.cards)
        self.trouble = []          # saved decks that would not load, a sentence each
        self.decks = C.load_decks(self.cards, self.fac, self.trouble)
        self.pairs = C.load_pairs(self.cards, self.trouble)      # two factions working together (0.4.25)
        self.side = {"you": False, "rival": False}               # the welcome shows the pairs for this seat, not the single factions
        tp = os.path.join(C.DATA, "table.json")
        self.table = json.load(open(tp, encoding="utf-8")) if os.path.exists(tp) else {}
        self.table["faction_colour_names"] = {f: v.get("colour") for f, v in self.fac.items()}
        self.g = None
        self.stage = "welcome"
        self.pick = {"diff": None, "dice": None, "you": None, "rival": None}
        self.hot = "--hotseat" in sys.argv
        self.telling = False       # the welcome is set to the story, not to one game
        self.story = None          # the story whose pages are open
        self.in_story = False      # the game on the table is a chapter of it
        self.fresh = False         # a new story was asked for while another is kept: say so once
        self.page_at = 0           # when this page first showed: a double click must not turn two
        self.zones = []           # (rect, action)
        self.lit_new = self.what_said = False
        self.key_at = None           # the keyboard's place: (which question, action). None until an arrow, Tab or a number is used
        self.rows_at = []         # the table's list in order, seen or scrolled away: (action, top, height, card, perm)
        self.hover = None
        self.hover_perm = self.hover_spot = None
        self.multi = set()
        self.curtain = None
        self.viewer = 0
        self.help = False
        self.tip = None            # why the card just clicked does nothing
        self.told_once = (None, 0)     # the turn whose player has been told what is left to do
        self.block_marks = []          # the blocks answered in this fight, each a place to go back to
        self.wall, self.fresh = None, []      # what you've won, while its page is open; and the marks the last game earned
        self.stayed = None             # the question who attacks, when it was answered with nobody
        self.tips, self.tip_now = None, None      # the tips of a first game: which have been given, and the one on the table now (0.4.26)
        self.page = {}             # which page of decks the welcome shows, for each side
        self.sub = None            # the Gear whose Equip targets are open, a list of option numbers for one card, or ("sure", option)
        self.oscroll = 0           # scroll of the list on the right
        self.lscroll = 0           # scroll of the log
        self.rscroll, self.rrow, self.rseen = {}, {}, {}   # a long row of cards scrolls: offset, its area, and what it last jumped to
        self.ask_quit = False
        self.recap = False         # the "since your last turn" page
        self.since = {}            # seat -> where the log stood when that seat last ended its turn
        self.acting = False        # the rival is playing its turn a step at a time
        self.next_at = 0
        self.step = []             # the log lines of its last step
        self.lit = set()           # the cards that step touched
        self.quick = False         # the rival's whole turn at once
        self.still = bool(SHOTS)   # M: nothing on the table moves
        self.known, self.arrive, self.ghosts, self.floats, self.stood, self.life_at = None, {}, [], [], {}, {}
        self.look = False          # the game is over and the player is looking at the table
        self.note = ""             # a line for the welcome
        self.waiting = None if SHOTS else S.peek()       # a game left unfinished
        self.told = None if SHOTS else T.Story.kept(self.cards, self.fac, self.decks)      # and a story
        self.clock = pygame.time.Clock()

    # ---------- drawing helpers ----------
    def fit(self):
        """(scale, left, top) that fits the 1280x720 table into the window as it is now, keeping its shape."""
        ww, wh = self.win.get_size()
        k = min(ww / W, wh / H) if ww and wh else 1.0
        return k, (ww - W * k) / 2, (wh - H * k) / 2

    def to_table(self, pos):
        k, ox, oy = self.fit()
        return int((pos[0] - ox) / k), int((pos[1] - oy) / k)

    def mpos(self):
        return self.to_table(pygame.mouse.get_pos())

    def refit(self, k=None):
        """Draw at the size the window has now. k: only for a picture larger than the window."""
        k = k or self.fit()[0]
        if abs(k - self.screen.k) > 1e-6:
            self.screen, self.ink = Sheet(k), {}
            self.big = {n: pygame.font.Font(None, max(6, int(s * k))) for n, s in FONTS} if k != 1 else {}

    def present(self):
        k, ox, oy = self.fit()
        if ox or oy:
            self.win.fill((0, 0, 0))
        self.win.blit(self.screen.surf, (int(ox), int(oy)))
        pygame.display.flip()

    def words(self, s, font, col):
        """A line of text at the size it is drawn, kept: a table is mostly the same words from one frame to the next."""
        key = (s, font, tuple(col))
        im = self.ink.get(key)
        if im is None:
            if len(self.ink) > 3000:
                self.ink = {}
            im = self.big.get(font, self.f[font]).render(s, True, col)
            most = round(self.f[font].size(s)[0] * self.screen.k) + 1
            if im.get_width() > most:                        # never wider than the room the layout gave it
                im = pygame.transform.smoothscale(im, (most, im.get_height()))
            self.ink[key] = im
        return im

    def text(self, s, pos, font="s", col=INK, maxw=None):
        f = self.f[font]
        if maxw:
            if f.size(s)[0] > maxw:                          # a cut word says so
                while s and f.size(s + "..")[0] > maxw:
                    s = s[:-1]
                s = s.rstrip(" ,") + ".."
        self.screen.blit(self.words(s, font, col), pos)

    def name_lines(self, name, w):
        """A card name on a small card: break at spaces and after hyphens, so "Corrode-Spanner" is not cut (Duet 7)."""
        f, out, line = self.f["xs"], [], ""
        for tok in re.findall(r"[^ -]+-?| ", name):
            if tok == " ":
                line += " " if line else ""
                continue
            if f.size((line + tok).strip())[0] <= w or not line.strip():
                line += tok
            else:
                out.append(line.strip())
                line = tok
        if line.strip():
            out.append(line.strip())
        return out

    def wrap(self, s, font, w):
        f, out = self.f[font], []
        for para in s.split("\n"):
            line = ""
            for word in para.split(" "):
                t = (line + " " + word).strip()
                if f.size(t)[0] <= w:
                    line = t
                else:
                    if line:
                        out.append(line)
                    line = word
            out.append(line)
        return out

    def button(self, rect, label, action, on=False, font="s", sub=None):
        r = pygame.Rect(rect)
        hot = r.collidepoint(self.mpos()) if not SHOTS else False
        steel = D.bar(*self.screen.at(r).size, 0.95 if hot else 0.62)
        box(self.screen, (70, 62, 48) if on else (58, 53, 46) if hot else PANEL, r, border_radius=5)
        if steel is not None and not on:
            self.screen.blit(steel, r.topleft)
        box(self.screen, GOLD if on else (90, 84, 72), r, 1, border_radius=5)
        self.text(label, (r.x + 8, r.y + (5 if sub else (r.h - self.f[font].get_height()) // 2)), font, INK, r.w - 14)
        if sub:
            self.text(sub, (r.x + 8, r.y + 8 + self.f[font].get_height()), "s", DIM, r.w - 14)      # NetRunner, 0.4.21: at "xs" it was very small
        self.zones.append((r, action))

    def colour_of(self, card):
        fs = card.get("factions") or self.gives(card)
        return faction_colour(fs[0], self.table) if fs else ((150, 120, 190) if card.get("vault") else (128, 122, 110))

    def fids(self, card):
        return [self.fac.get(f, {}).get("group") for f in (card.get("factions") or self.gives(card))[:2]]

    @staticmethod
    def gives(card):
        """The one faction a plain Site makes for: it wears that colour, so a hand of Sites can be told apart."""
        return card["makes"] if card.get("kind") == "Site" and not card.get("factions") and len(card.get("makes") or []) == 1 else []

    def plate(self, rect, s, ink, dim=False, font="m"):
        """A dented tin plate with a number stamped in it."""
        r = pygame.Rect(rect)
        box(self.screen, (13, 13, 14), r.inflate(2, 2), border_radius=4)
        im = D.bar(*self.screen.at(r).size)
        if im is not None:
            self.screen.blit(im, r.topleft)
        else:
            box(self.screen, PANEL, r, border_radius=3)
        box(self.screen, (70, 68, 64) if dim else (124, 118, 106), r, 1, border_radius=3)
        self.text(s, (r.centerx - self.f[font].size(s)[0] / 2, r.y + (r.h - (15 if font == "m" else 21)) / 2), font, ink)

    def small_card(self, rect, card, perm=None, action=None, glow=None, hover=None, note=None, spot=None, dearer=0, drawn=None):
        r = pygame.Rect(rect)
        if perm is not None:
            self.standee(drawn or r, card, perm, glow)
        else:
            self.tin_card(r, card, glow, note, dearer)
        if action is not None:
            self.zones.append((r, action))
        self.zones.append((r, ("hover", card if hover is None else hover, perm, spot)))

    def tin_card(self, r, card, glow, note, dearer):
        """A card not in play: iron frame, name, picture, and its price on the parchment."""
        k, rail = self.screen.k, 5 if r.h >= 120 else 3
        col, ids, at = self.colour_of(card), self.fids(card), self.screen.at(r)
        body = body_of(col, 0.42)
        box(self.screen, body, r, border_radius=5)
        iron = D.frame(ids, at.w, at.h, max(2, round(rail * k)), card.get("vault"))
        if iron is not None:
            self.screen.surf.blit(iron, at)
        inner = r.inflate(-2 * rail, -2 * rail)
        box(self.screen, body, inner)
        lines, room = self.name_lines(card["name"], inner.w - 3), 3 if r.h >= 80 else 2
        if len(lines) > room:                                # a name cut short says so
            lines = lines[:room]
            lines[-1] = lines[-1].rstrip(" ,-") + ".."
        low = 30 if r.h >= 120 else 15                       # the parchment: the kind and the price, or the price alone
        top = inner.y + 2 + 13 * len(lines)
        pic = pygame.Rect(inner.x, top + 1, inner.w, inner.bottom - low - top - 1)
        if r.h >= 80:
            self.picture(card, pic)
            rule(self.screen, (12, 12, 13), pic.topleft, (pic.right - 1, pic.y))
        else:
            self.picture(card, (inner.x, inner.y, inner.w, inner.h - low), (tuple(int(v * 0.6) for v in body), 0.2))
        for i, l in enumerate(lines):
            self.text(l, (inner.x + 2, inner.y + 2 + i * 13), "xs", INK, inner.w - 3)
        sheet = pygame.Rect(inner.x, inner.bottom - low, inner.w, low)
        at = self.screen.at(sheet)
        im = D.parchment(ids, at.w, at.h)
        if im is not None:
            self.screen.surf.blit(im, at)
        else:
            box(self.screen, (214, 198, 164), sheet)
        rule(self.screen, (12, 12, 13), sheet.topleft, (sheet.right - 1, sheet.y))
        stats = "%s/%s" % (card["power"], card["toughness"]) if "power" in card else ""
        sw = self.f["m"].size(stats)[0] + 8 if stats else 0
        cost = note or self.cost_words(card)
        if not cost and card["kind"] == "Site":
            made = "/".join(self.fac[f]["resource"] for f in card.get("makes") or []) or "anything"
            cost = "makes " + made if self.f["xs"].size("makes " + made)[0] <= sheet.w - 6 else made
        more = "%s%d now" % ("+" if dearer > 0 else "-", abs(dearer)) if dearer else ""      # what it costs today, on the card itself (0.4.24 by hand: a Legend lost for a Tactic that cost 2 more)
        if low == 30:
            kind = card["type"] if self.f["xs"].size(card["type"])[0] <= sheet.w - 6 else card["kind"]
            self.text(more or kind, (sheet.x + 3, sheet.y + 3), "xs", (BLOOD if dearer > 0 else MOSS) if more else SOOT, sheet.w - 6)
            self.text(cost, (sheet.x + 3, sheet.y + 16), "xs", SOOT, sheet.w - 6 - sw)
        else:
            self.text(cost + ("  " + more if more else ""), (sheet.x + 3, sheet.y + 2), "xs", BLOOD if dearer > 0 else SOOT, sheet.w - 5 - (sw if r.h < 80 else 0))
        if stats:
            self.plate((inner.right - sw, inner.bottom - 17 if low == 30 or r.h < 80 else inner.bottom - low - 17, sw, 17), stats, INK)
        if glow:
            box(self.screen, glow, r.inflate(4, 4), 3, border_radius=6)

    def standee(self, r, card, perm, glow):
        """Something in play: a cut-out on its base if it can fight, a tin plate lying on the glass if it can't."""
        g, k = self.g, self.screen.k
        spent, col, ids = perm.tapped and not perm.attacking, self.colour_of(card), self.fids(card)
        stands = g.is_surv(perm) or card["kind"] == "Rig"
        body = body_of(col, 0.28, 0.018) if spent else body_of(col, 0.42)      # a spent card stays plainly darker than a ready one, on a pale faction too
        ink = DIM if spent else INK
        lines = self.name_lines(card["name"], r.w - 8)
        tags, fight = [], []
        short = lambda nm: nm.split(",")[0]
        if perm.attacking:
            bl = [short(x.name) for x in g.board if x.blocking == perm.uid]
            fight = ["ATTACKS"] + (["by " + ", ".join(bl)] if bl else [short(g.perm(perm.at).name)] if perm.at is not None and g.perm(perm.at) is not None else [])
        elif perm.blocking is not None and g.perm(perm.blocking) is not None:
            fight = ["BLOCKS", short(g.perm(perm.blocking).name)]
        if perm.slot:
            tags.append({"lieutenant": "Lieut."}.get(perm.slot) or E.SLOT_NAME[perm.slot].replace("the ", ""))
        if spent:
            tags.append("spent")
        elif g.weary(perm):
            tags.append("weary" if perm.slot else "Road-weary")
        if g.pending is not None and g.pending["kind"] == "attackers" and perm.ctrl != g.pending["pid"] and g.is_surv(perm) and not perm.tapped:
            tags = ["can block"]                             # alone, so the narrow card has room for it
        if perm.rust:
            tags.append("SEIZED" if g.seized(perm) else "Rust %d" % perm.rust)
        if not tags and not g.is_surv(perm):
            tags = [card["kind"]]
        fight += (["Mile %d of 5" % perm.miles] if perm.miles else []) + (["holds %d" % len(perm.holds)] if perm.holds else [])
        gear = [(("SEIZED " if g.seized(x) else "Rust %d " % x.rust) if x.rust else "") + x.name for x in g.board if x.att == perm.uid]   # Duet: the word first, where it is not cut off
        if len(lines) > 3:                                   # a name cut short says so
            lines = lines[:3]
            lines[-1] = lines[-1].rstrip(" ,-") + ".."
        high = 5 + 13 * (len(lines) + (1 if tags else 0))    # the base, with its words
        foot = pygame.Rect(r.x, r.bottom - high, r.w, high)
        pic = pygame.Rect(r.x + 3, r.y, r.w - 6, r.h - high + 2) if stands else pygame.Rect(r.x, r.y, r.w, r.h - high + 1)
        at = self.screen.at(pic)
        if stands:
            key = (P.name_of(card), at.w, at.h, spent)
            fs = (card.get("factions") or self.gives(card))[:2]
            im = D.keep(("arch",) + key, lambda: D.arch(self.worn(card, fs, at.w, at.h, spent), (150, 144, 130) if spent else (232, 224, 204), max(2, round(1.5 * k))))
            self.screen.surf.blit(im, at)
        else:
            iron = D.frame(ids, at.w, at.h, max(2, round(3 * k)), card.get("vault"), spent)
            if iron is not None:
                self.screen.surf.blit(iron, at)
            hole = pic.inflate(-6, -6)
            at = self.screen.at(hole)
            self.screen.surf.blit(self.worn(card, (card.get("factions") or self.gives(card))[:2], at.w, at.h, spent), at)
        box(self.screen, (12, 12, 13), foot, border_radius=5)
        box(self.screen, body, foot.inflate(-2, -2), border_radius=5)
        lit = tuple(int(v * (0.45 if spent else 0.85)) for v in col)
        box(self.screen, lit, (foot.x + 1, foot.y, foot.w - 2, 2), border_radius=1)
        for i, l in enumerate(lines):
            self.text(l, (r.x + 4, foot.y + 4 + i * 13), "xs", ink, r.w - 6)
        if tags:
            self.text(" ".join(tags), (r.x + 4, foot.bottom - 14), "xs", DIM if spent else TYPE, r.w - 6)
        y = foot.y - 2
        if "power" in card and stands:
            p, t = g.stats(perm)                             # a Rig nobody works shows what it would fight with
            for s, left, hue in ((str(p), True, ink), (str(t - perm.damage), False, HURT if perm.damage else ink)):
                w = max(20, self.f["m"].size(s)[0] + 8)
                self.plate((r.x if left else r.right - w, foot.y - 14, w, 17), s, hue, spent)
            y -= 14
        notes = [(l, GOLD) for l in fight] + ([("+ " + ", ".join(gear), GREEN)] if gear else [])
        for l, hue in reversed(notes):                       # its own lines, over the picture: "ATTACKING Li" was cut, and blocks showed only in the log
            y -= 13
            if y < r.y - 1:
                break
            box(self.screen, (16, 15, 14), (r.x + 2, y, r.w - 4, 13))
            self.text(l, (r.x + 4, y + 1), "xs", hue, r.w - 7)
        if glow:
            box(self.screen, glow, r.inflate(3, 3), 3, border_radius=6)

    def backs(self, q, y):
        """The hand you can't see, as so many card backs at the right end of its row. Returns the room they take."""
        n = len(self.g.p[q].hand)
        if not n or D.load("back_main.jpg") is None:
            return 0
        step = 13 if n <= 10 else 130 / n
        x = 948 - 18 - step * (n - 1)
        for i in range(n):
            at = self.screen.at((x + i * step, y - 1, 18, 27))
            self.screen.surf.blit(D.back("main", at.w, at.h), at)
            box(self.screen, (12, 12, 13), (x + i * step, y - 1, 18, 27), 1, border_radius=2)
        return 948 - x + 10

    def worn(self, card, fs, w, h, spent):
        """The card's picture w by h pixels, gone grey and dark if it is spent."""
        cols = [faction_colour(f, self.table) for f in fs] or [self.colour_of(card)]
        im = P.cut(card, cols, [self.fac.get(f, {}).get("group") for f in fs], w, h)
        if spent:
            def grey():
                q = pygame.transform.grayscale(im)
                q.set_alpha(130)
                v = im.copy()
                v.blit(q, (0, 0))
                v.fill((112, 112, 112), special_flags=pygame.BLEND_RGB_MULT)
                return v
            return D.keep(("spent", P.name_of(card), w, h), grey)
        return im

    def short_cost(self, card):
        c = card["cost"]
        bits = (["X"] if c.get("x") else []) + ([str(c.get("generic"))] if c.get("generic") else []) + ["%s%s" % ("%d " % n if n > 1 else "", self.fac.get(f, {}).get("resource", f)) for f, n in c.get("pips", {}).items()]
        return " + ".join(bits) if bits else ("free" if card["kind"] != "Site" else "")

    def cost_words(self, card):
        return keys_words(card) if card.get("vault") else self.short_cost(card)

    def table_notes(self, card, perm=None, spot=None):
        """Everything the table can say about this card now: [(line, colour)]. spot: (where, slot) for a card not in play yet."""
        g, out = self.g, []
        if g is None:
            return [(l, GREEN) for l in X.keyword_notes(card)]
        me = self.viewer
        if perm is not None and perm in g.board:
            if g.is_surv(perm) or perm.kind == "Rig":
                p, t = g.stats(perm)
                if g.is_surv(perm):
                    out.append(("On the table: %d strike, %d guard%s" % (p, t, (", %d damage" % perm.damage) if perm.damage else ""), GOLD))
                else:                                        # Duet: a Rig under Rust Flats read its printed Muscle
                    out.append(("Nobody works it now: %d/%d, Muscle %d today" % (p, t, g.crew_need(perm)), GOLD))
                out += [("  " + l, INK) for l in X.stat_notes(g, perm)]
            if g.weary(perm):
                out.append(("Road-weary: it arrived this turn.", INK))
            for q in [q for q in g.board if q.att == perm.uid]:
                if g.seized(q):                              # Duet: a Seized Gear gives nothing, and the card must say so
                    out.append(("Carries %s: SEIZED, it gives nothing (%d Rust)" % (q.name, q.rust), HURT))
                elif q.rust or not any(q.name in l for l, _ in out):
                    out.append(("Carries %s: %s%s" % (q.name, q.card.get("show", "").split("\n")[0], (" (%d Rust)" % q.rust) if q.rust else ""), INK))
            out += [(l, INK) for l in X.perm_notes(g, perm)]
            if perm.rust:
                out.append(("%d Rust%s" % (perm.rust, ", Seized: it does nothing until a Rust is scrubbed off" if g.seized(perm) else ": %d more to use" % perm.rust), HURT))
        elif spot is not None:
            why = X.why_not(g, me, card, *spot)
            if why:
                out.append(("Not now: " + why, HURT))
            if spot[1] in ("relic1", "relic2"):              # Duet: the reader showed the printed cost, and only the list said it was free
                out.append(("Free from your Citadel, once. Your Chief, Lieutenant and Warden can carry one Relic each. Lost for good if it leaves play.", GOLD))
            out += [(l, GOLD) for l in X.cost_notes(g, me, card, spot[1])]
            if not why:
                out += [(l, HURT if "could be cancelled" in l else GOLD) for l in X.toll_notes(g, me, card, spot[1])]
        extra = []
        if perm is not None:
            extra = [k for k in g.keywords(perm) if k not in card.get("keywords", [])]
        return out + [(l, GREEN) for l in X.keyword_notes(card, extra)]

    def reader(self, card, y, perm=None, spot=None, h=186, pic=True):
        """The card you point at, laid along the middle of the table so it covers neither side's cards (Duet, 0.4.13 check)."""
        x, w = 8, 944
        r = pygame.Rect(x, y, w, h)
        col = self.colour_of(card)
        self.iron(r, card, 7)
        yy = y + 11
        for l in self.wrap(card["name"], "m", 250)[:2]:
            self.text(l, (x + 14, yy), "m")
            yy += 20
        self.text("%s   %s" % (card["type"], self.cost_words(card)), (x + 14, yy + 1), "s", GOLD, 250)
        yy += 20
        self.text("/".join(card.get("factions", [])) or ("Stockpile" if card.get("vault") else "No faction"), (x + 14, yy), "xs", TYPE)
        yy += 18
        plain = not card.get("show", card.get("text", "")).strip()      # a card with no rules on it: its story stands on the parchment, and not on an empty sheet (0.4.28)
        rules = card.get("flavor", "") if plain else card.get("show", card.get("text", ""))
        size, step, lines = "s", 17, self.wrap(rules, "s", 316)
        if len(lines) > 9:
            size, step, lines = "xs", 13, self.wrap(rules, "xs", 316)
        elif len(lines) <= 3 and h > 150:                    # two short lines on a wide sheet are written larger, with the story under them (Dexter, 0.4.28)
            size, step, lines = "m", 21, self.wrap(rules, "m", 316)
        below = self.wrap(card["flavor"], "s", 316) if card.get("flavor") and not plain else []
        below = below if below and not C.unsupported_bits(card) and 13 + step * len(lines) + 14 + 17 * len(below) < h - 10 else []
        if card.get("flavor") and not plain and not below:
            room = (y + h - 10 - yy - (26 if "power" in card else 0)) // 13
            fl = self.wrap(card["flavor"], "xs", 250)
            for l in (fl if len(fl) <= room else []):
                self.text(l, (x + 14, yy), "xs", TYPE)
                yy += 13
        if "power" in card:
            t = "%s/%s" % (card["power"], card["toughness"])
            self.text(t, (x + 14, y + h - 30), "l")
            self.text("strike / guard, as printed", (x + 20 + self.f["l"].size(t)[0], y + h - 23), "xs", TYPE)
        # its words, on the parchment
        self.leaf((x + 268, y + 7, 334, h - 14), card)
        yy = y + 13
        for l in lines[:12]:
            self.text(l, (x + 276, yy), size, (84, 62, 40) if plain else SOOT)
            yy += step
        for k, l in enumerate(below):
            self.text(l, (x + 276, y + h - 13 - 17 * (len(below) - k)), "s", (84, 62, 40))
        un = C.unsupported_bits(card) if card.get("effects") is not None and card.get("id") != "token" else []
        if un:
            yy += 3
            for l in self.wrap("The table does not carry out yet: " + C.shown(C.table_words("; ".join(un))), "xs", 316):
                if yy < y + h - 14:
                    self.text(l, (x + 276, yy), "xs", BLOOD)
                    yy += 13
        # what the table says about it
        yy = y + 12
        for line, ink in self.table_notes(card, perm, spot):
            for l in self.wrap(line, "xs", 322):
                if yy < y + h - 19:
                    self.text(l, (x + 610, yy), "xs", ink)
                    yy += 13
        if pic and y + h - 9 - yy > 84:                              # room under the notes: the picture, unless it hangs over the log already (0.4.28)
            top = yy + (8 if yy > y + 12 else -4)
            self.picture(card, (x + 610, top, w - 621, y + h - 9 - top))

    def iron(self, r, card, rail):
        """A card's plate and its iron, at any size."""
        r = pygame.Rect(r)
        col, at = self.colour_of(card), self.screen.at(r)
        im = D.frame(self.fids(card), at.w, at.h, max(2, round(rail * self.screen.k)), card.get("vault"))
        box(self.screen, (12, 12, 13), r.inflate(4, 4), border_radius=5)
        if im is None:
            box(self.screen, body_of(col, 0.3), r, border_radius=8)
            box(self.screen, col, r, 2, border_radius=8)
        else:
            self.screen.surf.blit(im, at)
            box(self.screen, body_of(col, 0.3), r.inflate(-2 * rail, -2 * rail))

    def leaf(self, rect, card):
        """A sheet of parchment, for dark ink."""
        at = self.screen.at(rect)
        im = D.parchment(self.fids(card), at.w, at.h)
        if im is None:
            box(self.screen, (214, 198, 164), rect)
        else:
            self.screen.surf.blit(im, at)
        box(self.screen, (12, 12, 13), rect, 1)

    def big_card(self, card, x, y, notes=False):
        """The whole card: name and price on the plate, the picture, and its words in ink on the parchment."""
        w, h, rail = 300, 380, 10
        r = pygame.Rect(x, y, w, h)
        self.iron(r, card, rail)
        x0, w0 = x + rail + 6, w - 2 * rail - 12
        yy = y + rail + 3
        for l in self.wrap(card["name"], "m", w0)[:2]:
            self.text(l, (x0, yy), "m")
            yy += 20
        self.text("%s   %s" % (card["type"], self.cost_words(card)), (x0, yy), "s", GOLD, w0)
        yy += 20
        words = self.wrap(card.get("show", card.get("text", "")), "s", w0)[:11]
        room = h - rail - (yy - y) - 17 * len(words) - 128   # what the words, the notes and the flavour leave
        if room >= 60:
            ph = min(room, 170)
            self.picture(card, (x + rail, yy, w - 2 * rail, ph))
            yy += ph
        self.leaf((x + rail, yy, w - 2 * rail, y + h - rail - yy), card)
        yy += 7
        for l in words:
            self.text(l, (x0, yy), "s", SOOT)
            yy += 17
        un = C.unsupported_bits(card) if card.get("effects") is not None and card.get("id") != "token" else []
        if un:
            yy += 4
            for l in self.wrap("The table does not carry out yet: " + C.shown(C.table_words("; ".join(un))), "xs", w0)[:4]:
                self.text(l, (x0, yy), "xs", BLOOD)
                yy += 13
        if notes:                                            # the deck builder: what the words mean, under the text
            yy += 4
            for line in X.keyword_notes(card):
                for l in self.wrap(line, "xs", w0)[:3]:
                    if yy < y + h - 56:
                        self.text(l, (x0, yy), "xs", MOSS)
                        yy += 13
        if card.get("flavor"):
            fl = self.wrap(card["flavor"], "xs", w0)[:4]
            fy = y + h - 38 - 13 * len(fl)
            for l in fl if yy < fy else []:
                self.text(l, (x0, fy), "xs", (84, 62, 40))
                fy += 13
        self.text("/".join(card.get("factions", [])) or ("Stockpile" if card.get("vault") else ""), (x0, y + h - rail - 18), "xs", SOOT)
        if "power" in card:
            t = "%s/%s" % (card["power"], card["toughness"])
            pw = self.f["l"].size(t)[0] + 14
            self.plate((x + w - rail - pw - 3, y + h - rail - 28, pw, 25), t, INK, font="l")

    def picture(self, card, rect, behind=None):
        """The card's picture in rect, table units. behind: the body colour, when words go over it: then only a dark hint of it shows."""
        fs = (card.get("factions") or self.gives(card))[:2]
        r = self.screen.at(rect)
        cols = [faction_colour(f, self.table) for f in fs] or [self.colour_of(card)]
        ids = [self.fac.get(f, {}).get("group") for f in fs]
        self.screen.surf.blit(P.cut(card, cols, ids, r.w, r.h, behind), r)

    def framed(self, card, rect):
        """A picture hung in its faction's iron, the iron outside the rect."""
        rect = pygame.Rect(rect)
        self.iron(rect.inflate(18, 18), card, 9)
        self.picture(card, rect)

    # ---------- screens ----------
    # ---------- the keyboard (0.4.23: Oracle's ruling after PC-Ops ran 0.4.22 on Windows, where the welcome took no keys) ----------
    def place(self):
        """What the keyboard's light belongs to: when this changes, the light goes out."""
        if self.ask_quit:
            return "leave"
        if self.stage == "story":
            return "story", self.story.s["page"], len(self.story.s["log"]), self.story.s["drawn"], self.story.page()["title"]
        if self.stage == "table" and self.g is not None:
            return "table", self.curtain, self.g.over is not None and bool(self.g.over), self.look, len(self.g.answers), str(self.sub), id(self.g)
        return self.stage

    def lit_action(self):
        return self.key_at[1] if self.key_at is not None and self.key_at[0] == self.place() else None

    def stops(self):
        """Every button the keyboard can stand on, in order, with where it is (None: scrolled out of sight)."""
        seen, out = [], []
        asked = self.stage == "table" and self.rows_at and not self.ask_quit and self.curtain is None
        for a in ([q[0] for q in self.rows_at] if asked else []) + [a for r, a in self.zones]:
            if a[0] in ("hover", "noop", "rscroll") or a in seen or (self.ask_quit and a[0] not in ("quit_yes", "quit_no")):
                continue
            seen.append(a)
            rs = [r for r, b in self.zones if b == a]
            r = next((q for q in reversed(rs) if q.x >= 960), rs[-1]) if asked and rs else rs[0] if rs else None
            out.append((a, r))
        return out

    def key_move(self, key):
        """Arrows and Tab move a light, a number takes that choice, Enter or Space takes the lit one. True if the key did something here."""
        if self.help or self.recap:
            if key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                self.help = self.recap = False
                return True
            return False
        if self.stage == "table" and self.acting and not self.ask_quit:
            return False
        table = self.stage == "table" and self.rows_at and self.curtain is None and not self.ask_quit
        stops, lit = self.stops(), self.lit_action()
        at = next((i for i, (a, r) in enumerate(stops) if a == lit), None)
        if key == pygame.K_SPACE or (key in (pygame.K_RETURN, pygame.K_KP_ENTER) and not (table and self.g.pending and self.g.pending["multi"])):
            if at is None:
                if self.stage == "welcome" and key != pygame.K_SPACE and not self.ready_to_deal() and not self.ask_quit:
                    first = self.next_picks()
                    if first:
                        self.key_at = (self.place(), first[0])
                        return True
                if table and key != pygame.K_SPACE and stops and self.g.pending and self.g.pending["kind"] in ("yesno", "mulligan"):
                    self.key_at = (self.place(), stops[0][0])        # the same before the first card (0.4.28). Not in a Main step or at a block: an Enter too many would play a card or let somebody by
                    return True
                if self.stage == "story" and key != pygame.K_SPACE and len(self.story.page()["opts"]) > 1:
                    self.key_at = (self.place(), stops[0][0])        # Enter on a page with a choice lights the first, and takes nothing yet
                    return True
                return False
            keep = table and self.g.pending and self.g.pending["multi"]
            self.click(lit)
            if keep and self.stage == "table":
                self.key_at = (self.place(), lit)
            self.next_line()
            return True
        n = NUMBER_KEYS.get(key)
        if n:
            some = self.next_picks() if self.stage == "welcome" and not self.ask_quit else [q[0] for q in self.rows_at] if table else \
                [a for a, r in stops if a[0] in ("turn", "quit_yes", "quit_no")]
            if len(some) > 9 and (self.stage == "story" or (table and self.g.pending and self.g.pending["kind"] == "die")):
                return False                                 # a d20: is 1 a one, or the start of a 14? The arrows say it plainly
            if n <= len(some):
                self.click(some[n - 1])
                self.next_line()
                return True
            return False
        if not stops or self.stage == "builder" and key != pygame.K_TAB:
            return False
        if key == pygame.K_TAB:
            step = -1 if pygame.key.get_mods() & pygame.KMOD_SHIFT else 1
            new = 0 if at is None else (at + step) % len(stops)
        elif key in (pygame.K_UP, pygame.K_DOWN, pygame.K_LEFT, pygame.K_RIGHT):
            back = key in (pygame.K_UP, pygame.K_LEFT)
            if at is None:
                new = 0
            elif table:
                die = self.g.pending is not None and self.g.pending["kind"] == "die" and len(self.rows_at) > 6
                new = at + (-1 if back else 1) * (4 if die and key in (pygame.K_UP, pygame.K_DOWN) else 1)
                answers = sum(q[0][0] != "noop" for q in self.rows_at)       # a line that can't be taken is no place to stand, and Help is no answer (NetRunner, 0.4.23)
                new = max(0, min(answers - 1, new))
            else:
                new = self.beside(stops, at, key)
        else:
            return False
        self.key_at, self.lit_new = (self.place(), stops[new][0]), True
        return True

    def next_line(self):
        """On the welcome the light goes on to the next open line; with none left it goes out, and Enter deals."""
        if self.stage == "welcome" and not self.help:
            self.draw()
            row = self.next_picks()
            self.key_at = (self.place(), row[0]) if row else None

    def next_picks(self):
        """The welcome's choices for the first line still open."""
        p = self.pick
        rows = [[a for r, a in self.zones if a[:2] == ("pick", w)] for w in ("diff", "dice")] + [[a for r, a in self.zones if a[0] == "what"]] + \
               [[a for r, a in self.zones if a[:2] == ("pick", w)] for w in ("you", "rival")]
        done = [p["diff"], p["dice"], self.what_said, p["you"], p["rival"] or (self.telling and p["you"])]
        return next((row for row, d in zip(rows, done) if row and not d), [])

    @staticmethod
    def beside(stops, at, key):
        """The nearest button that way."""
        r = stops[at][1]
        best = None
        for i, (a, q) in enumerate(stops):
            if q is None or i == at:
                continue
            dx, dy = q.centerx - r.centerx, q.centery - r.centery
            if key in (pygame.K_LEFT, pygame.K_RIGHT):
                along, off = (dx if key == pygame.K_RIGHT else -dx), abs(dy)
                clear = q.left >= r.right - 4 if key == pygame.K_RIGHT else q.right <= r.left + 4
            else:
                along, off = (dy if key == pygame.K_DOWN else -dy), max(0, max(q.left - r.right, r.left - q.right)) + abs(dx) // 20
                clear = q.top >= r.bottom - 4 if key == pygame.K_DOWN else q.bottom <= r.top + 4
            if clear and (best is None or along + off * 3 < best[0]):
                best = (along + off * 3, i)
        return best[1] if best else at

    def draw_lit(self):
        """The keyboard's light round its button, and the lit line's card to read, as if you pointed at it."""
        self.lit_new = False
        a = self.lit_action()
        if a is None:
            return
        r = next((r for b, r in self.stops() if b == a), None)
        if r is not None:
            box(self.screen, GREEN, r.inflate(4, 4), 3, border_radius=6)

    # ---------- movement (0.4.27): what changed since the last picture, shown as it happens. It only looks at the game, and nothing waits for it ----------
    STEP_FORWARD = 7

    def busy(self):
        now = pygame.time.get_ticks()
        return any(now < a[-1] for a in self.arrive.values()) or bool(self.ghosts) or bool(self.floats)

    def notice(self):
        """Compare the table with the one drawn last: who came, who went, who was hurt, whose Life changed."""
        g = self.g
        if self.still or self.stage != "table" or g is None or self.curtain is not None:
            self.known, self.arrive, self.ghosts, self.floats, self.stood = None, {}, [], [], {}
            return
        now = pygame.time.get_ticks()
        board = {x.uid: x for x in g.board if x.kind != "Site"}
        state = {u: (x.damage, x.ctrl, x.att is None and x.kind != "Token", x.attacking, x.tapped) for u, x in board.items()}
        life = [(p.life, p.rads) for p in g.p]
        was = self.known
        if was is None or was["g"] is not g or was["n"] > len(g.log):      # a new table, or a card taken back: nothing to act out
            self.arrive, self.ghosts, self.floats, self.stood = {}, [], [], {}
        else:
            said = " ".join(g.log[was["n"]:])
            for u, x in board.items():
                if state[u][2] and (u not in was["state"] or not was["state"][u][2]):
                    self.arrive[u] = [None, now, now + (460 if x.kind == "Rig" else 280)]
                    continue
                if u not in was["state"] or u not in self.stood:
                    continue
                old = was["state"][u]
                if (old[3] and not x.attacking) or (x.tapped and not old[4] and not x.attacking and any(x.name in l for l in g.log[was["n"]:] if " attack with " in l or " attacks with " in l)):
                    self.arrive[u] = ["lunge", now, now + 420]       # the blow itself: a fight nobody was asked about was over before it was seen
                if state[u][0] > old[0]:
                    self.floats.append(["-%d" % (state[u][0] - was["state"][u][0]), HURT, u, now, now + 1000])
                    self.arrive.setdefault(u, ["shake", now, now + 240])
            for u, old in was["state"].items():
                if u not in board and old[2] and u in self.stood and not (self.help or self.recap or self.ask_quit):
                    r = self.stood[u]
                    at = self.screen.at(r).clip(self.screen.surf.get_rect())
                    if at.w > 8 and at.h > 8:
                        fell = was["names"][u] + " dies" in said
                        self.ghosts.append([self.screen.surf.subsurface(at).copy(), r, fell, now, now + (520 if fell else 300)])
            for q in (0, 1):
                gap = life[q][0] - was["life"][q][0]
                if gap and q in self.life_at:
                    x, y = self.life_at[q]
                    self.floats.append(["%+d" % gap, GREEN if gap > 0 else HURT, (x + 22, y + 26), now, now + 1300])
                rads = life[q][1] - was["life"][q][1]
                if rads and q in self.life_at:
                    x, y = self.life_at[q]
                    self.floats.append(["%+d Rad%s" % (rads, "" if abs(rads) == 1 else "s"), HURT if rads > 0 else GREEN, (x + 100, y + 26), now, now + 1300])
        self.known = {"g": g, "n": len(g.log), "state": state, "life": life, "names": {u: x.name for u, x in board.items()}}
        self.arrive = {u: a for u, a in self.arrive.items() if now < a[2] and u in board}
        self.ghosts = [a for a in self.ghosts if now < a[4]]
        self.floats = [a for a in self.floats if now < a[4]]

    def moved(self, x, r, mine):
        """Where a standee is drawn just now; r is where it belongs. An attacker stands a step forward."""
        r = pygame.Rect(r)
        if x.attacking:
            r = r.move(0, -self.STEP_FORWARD + 2 if mine else self.STEP_FORWARD)
        self.stood[x.uid] = r
        a = self.arrive.get(x.uid)
        if a is None or self.still:
            return r
        t = (pygame.time.get_ticks() - a[1]) / max(1, a[2] - a[1])
        if a[0] == "shake":
            return r.move(round(4 * (1 - t) * (1 if int(t * 8) % 2 else -1)), 0)
        if a[0] == "lunge":
            return r.move(0, round((-46 if mine else 46) * math.sin(math.pi * min(1, max(0, t))) ** 2))
        q = (1 - min(1, max(0, t))) ** 3                     # quick, then slow
        if x.kind == "Rig":                                  # rolls in along its row
            return r.move(round(-(r.x + r.w) * q), 0)
        return r.move(0, round((150 if mine else -120) * q))

    def draw_ghosts(self):
        """Who has just fallen, going over; and the numbers that rise off a blow."""
        now, k = pygame.time.get_ticks(), self.screen.k
        for im, r, fell, t0, t1 in self.ghosts:
            t = min(1, (now - t0) / (t1 - t0))
            pic = pygame.transform.rotate(im, -82 * t * t) if fell else im.copy()
            pic.set_colorkey((0, 0, 0))
            pic.set_alpha(int(255 * (1 - t ** 1.5)))
            foot = (r.x + r.w * 0.75, r.bottom)
            pos = (foot[0] * k - pic.get_width() * (0.75 - 0.55 * t), foot[1] * k - pic.get_height()) if fell else (r.x * k, (r.y - 16 * t) * k)
            self.screen.surf.blit(pic, (round(pos[0]), round(pos[1])))

    def draw_floats(self):
        now = pygame.time.get_ticks()
        for s, col, at, t0, t1 in self.floats:
            t = min(1, (now - t0) / (t1 - t0))
            if isinstance(at, int):                          # off the one who was hit, wherever they stand now
                if at not in self.stood:
                    continue
                at = (self.stood[at].centerx, self.stood[at].y + 34)
            x, y = at
            w = self.f["l"].size(s)[0]
            at = (x - w / 2, y - 6 + (10 * t if y < 60 or 372 < y < 420 else -16 * t))
            for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2), (2, 2)):
                self.text(s, (at[0] + dx, at[1] + dy), "l", (12, 12, 13))
            self.text(s, at, "l", col)

    def draw(self):
        self.notice()
        self.zones, self.rows_at = [], []
        if not SHOTS:
            self.refit()
        self.screen.fill(BG)
        behind = {"welcome": ("vista_gate", 62), "story": ("vista_spire", 40), "builder": ("vista_spire", 26), "wall": ("vista_gate", 30)}.get(self.stage) or (("vista_gate", 40) if self.curtain is not None else None)
        if self.stage == "story":                            # 0.4.28 by hand: every chapter had the same valley behind it
            at = D.PLACES.get(self.story.where())
            behind = (at[0], 60, True, at[1]) if at else behind
        if behind:
            im = D.vista(behind[0], *self.screen.surf.get_size(), *behind[1:])
            if im is not None:
                self.screen.blit(im, (0, 0))
        if self.stage == "welcome":
            self.draw_welcome()
        elif self.stage == "builder":
            self.draw_builder()
        elif self.stage == "story":
            self.draw_story()
        elif self.stage == "wall":
            self.draw_wall()
        elif self.curtain is not None:
            who = self.g.p[self.curtain]                     # 0.4.23 by hand: the page was bare, and its line stood off the middle
            chief = self.cards.get(who.deckinfo["citadel"].get("chief"))
            if chief is not None:
                self.framed(chief, (W // 2 - 200, 90, 400, 300))
            line = "Pass the screen to %s." % who.name
            self.text(line, (W // 2 - self.f["l"].size(line)[0] // 2, 420), "l", GOLD)
            self.button((W // 2 - 150, 470, 300, 44), "I am %s. Show me." % who.name, ("uncurtain",), font="m")
        else:
            self.draw_table()
        if self.ask_quit:
            box(self.screen, (16, 15, 14), (390, 250, 500, 150), border_radius=8)
            box(self.screen, GOLD, (390, 250, 500, 150), 1, border_radius=8)
            self.text("Leave the table?", (420, 262), "l", GOLD)
            self.text(("Your game is kept. The welcome has a Go on button for it." if not self.in_story else "The story keeps this game. The welcome has a Go on button for it.") if self.kept else "This game could not be saved: the folder can't be written.", (420, 298), "s", INK if self.kept else HURT, 460)
            self.button((420, 335, 210, 40), "Leave the table", ("quit_yes",), font="m")
            self.button((650, 335, 210, 40), "Keep playing (Esc)", ("quit_no",), on=True, font="m")
        if not self.help and not self.recap:
            self.draw_lit()
        if self.help:
            box(self.screen, (16, 15, 14), (60, 90, 1160, 500), border_radius=8)
            box(self.screen, GOLD, (60, 90, 1160, 500), 1, border_radius=8)
            self.text("How to play, in three minutes", (90, 106), "l", GOLD)
            paras = [self.wrap(C.shown(h), "s", 1110) for h in HELP]      # the card file's own words (Refrain for Echo). Wrapped: on another PC's letters one line ran over (Gandor, 0.4.20)
            yy = 150
            gap = min(31, (590 - 10 - yy - 17 * sum(len(q) - 1 for q in paras)) // len(paras))
            for q in paras:
                for i, l in enumerate(q):
                    self.text(l, (90, yy + i * 17), "s", INK, 1120)
                yy += gap + 17 * (len(q) - 1)
        elif self.recap and self.g is not None and self.stage == "table" and self.curtain is None:
            self.draw_recap()
        self.present()

    def draw_recap(self):
        g = self.g
        box(self.screen, (16, 15, 14), (60, 40, 1160, 640), border_radius=8)
        box(self.screen, GOLD, (60, 40, 1160, 640), 1, border_radius=8)
        self.text("Since your last turn", (90, 54), "l", GOLD)
        lines = []
        for l in g.log[self.since.get(self.viewer, 0):]:
            if l:
                lines += [(w, l.startswith("---")) for w in self.wrap(l, "s", 540)]
        room = 2 * 32
        if len(lines) > room:
            lines = [("(the start of it is in the log on the right)", False)] + lines[-(room - 1):]
        for i, (l, head) in enumerate(lines or [("Nothing yet.", False)]):
            self.text(l, (90 + (i // 32) * 565, 92 + (i % 32) * 17), "s", GOLD if head else INK)
        self.text("Click, or press L, to close.", (90, 656), "s", DIM)

    def draw_end(self):
        """Who won, how, and the last turn (GEM-584)."""
        g, w = self.g, self.g.over
        page = pygame.Rect(8, 6, 944, 708)
        won = g.p[w["winner"]].deckinfo if w["winner"] is not None else {}
        at = D.PLACES.get(self.fac.get((won.get("factions") or [won.get("faction")])[0], {}).get("group"), ("vista_gate", 0))      # 0.4.28: it ends in the winner's country
        back = D.vista(at[0], *self.screen.at(page).size, 48, True, at[1])
        box(self.screen, (16, 15, 14), page)
        if back is not None:
            self.screen.blit(back, page.topleft)
        box(self.screen, GOLD, page, 2, border_radius=8)
        way = w["why"].split(":")[0]
        if w["winner"] is None:
            title, words = "Nobody wins", w["why"].rstrip(".") + "."
        else:
            win, lose = g.p[w["winner"]], g.p[1 - w["winner"]]
            mine = win.human and not self.hot
            title = "You win" if mine else C.many("%s wins" % win.name)
            words = WINS.get(way, (w["why"] + ".",) * 2)[0 if win.human else 1].format(w=win.name, l=lose.name)
        self.text(title, (36, 24), "xl", GOLD)
        self.text(C.shown(way[:1].upper() + way[1:]), (36, 76), "l", INK)
        self.draw_fresh(926, 34)
        yy = 112
        for l in self.wrap(C.shown(words), "m", 890):
            self.text(l, (36, yy), "m", INK)
            yy += 22
        yy += 8
        if way == "The Citadel Stands":                      # the slow, proud win: show what stood
            x = 36
            stood = [(slot, next((q for q in g.board if q.slot == slot and q.owner == w["winner"]), None)) for slot in E.SLOTS + ["gate", "well"]]
            stood = [(slot, q) for slot, q in stood if q is not None]
            wide = min(82, 912 // max(1, len(stood)) - 4)    # 0.4.26 by hand: with eleven down, the last one stood outside the page
            for slot, q in stood:
                self.small_card((x, yy, wide, 96), q.card, None, None, GOLD, note=E.SLOT_NAME[slot].replace("the ", ""))
                x += wide + 4
            yy += 108
        cols = (36, 250, 330, 410, 520, 620, 730)
        for x, head in zip(cols, ("Round %d" % g.round_no(), "Life", "Rads", "Reckoning", "Survivors", "Hand", "Deck")):
            self.text(head, (x, yy), "s", GOLD)
        for i, pl in enumerate(g.p):
            for x, v in zip(cols, (pl.name, max(0, pl.life), "%d of 10" % pl.rads, "%d of 15" % pl.reck, len(g.survivors(i)), len(pl.hand), len(pl.deck))):
                self.text(str(v), (x, yy + 22 + 20 * i), "s", INK)
        yy += 76
        self.text("How it ended", (36, yy), "m", GOLD)
        yy += 26
        chief = self.cards.get(g.p[w["winner"]].deckinfo["citadel"].get("chief")) if w["winner"] is not None else None
        if chief is not None:                                # who won, in person
            self.framed(chief, (640, yy, 292, 219))
            self.text(chief["name"], (634, yy + 234), "s", INK, 292)
        heads = [i for i, l in enumerate(g.log) if l.startswith("---")] or [0]
        at = heads[-1] if len(g.log) - heads[-1] > 3 or len(heads) < 2 else heads[-2]      # a turn that ended at once: the one before it, too
        last = []
        for l in g.log[at:]:
            if l:
                last += self.wrap(l, "s", 890 if chief is None else 590)
        after = self.wrap("%s: %s" % (K.VOICE, K.after(g)), "s", 590) if self.tips is not None else []
        room = (640 - yy - 18 * len(after)) // 18
        for i, l in enumerate(after):
            self.text(l, (36, 646 - 18 * (len(after) - i)), "s", GREEN)
        for l in (["..."] + last[-(room - 1):] if len(last) > room else last):
            self.text(l, (36, yy), "s", INK)
            yy += 18
        if self.in_story:
            self.button((36, 660, 280, 40), "Go on with the story (Enter)", ("story_on",), on=True, font="m")
            self.button((336, 660, 220, 40), "Look at the table", ("look",), font="m")
            return
        self.button((36, 660, 280, 40), "Deal again, same Citadels", ("redeal",), on=True, font="m")
        self.button((336, 660, 220, 40), "Look at the table", ("look",), font="m")
        self.button((576, 660, 240, 40), "Back to the welcome", ("again",), font="m")

    def ready_to_deal(self):
        """Is "Deal the cards" on the welcome and lit?"""
        return bool(self.pick["you"] and (self.pick["rival"] or self.telling))

    @staticmethod
    def quiet(d):
        """The option Enter takes when a question can be let go by: "Nothing", "Let it happen". None for a block, where letting it by can end the game,
        and none where it would lose the card you're casting (0.4.23, by hand: I pressed Enter at a Toll and my own card was gone)."""
        if d["multi"] or d["kind"] in ("block", "toll", "ransom"):
            return None
        return next((i for i, o in enumerate(d["options"]) if o.get("tag") == "pass"), None)

    def deck(self, key):
        """A deck by its key, a single faction's or a pair's."""
        return self.decks[key] if key in self.decks else self.pairs[key]

    def deck_keys(self, pairs):
        """The decks the welcome lists: the ones of a single faction, or the pairs; your own of that sort come with them."""
        two = lambda d: len(d.get("factions") or ()) == 2
        return sorted([k for k in self.decks if two(self.decks[k]) == pairs] + (list(self.pairs) if pairs else []), key=lambda k: (k.startswith("my-"), k) if pairs else k)

    def stripe(self, d, r):
        """The coloured edge that says whose it is: two colours for a pair."""
        fs = (d.get("factions") or [d["faction"]])[:2]
        x, y, w, h = r
        for i, f in enumerate(fs):
            box(self.screen, faction_colour(f, self.table), (x, y + i * (h // len(fs)), w, h // len(fs)))

    def draw_welcome(self):
        logo = D.logo(round(58 * self.screen.k))
        if logo is None:
            self.text("RADFALL", (70, 40), "xl", GOLD)
        else:
            self.screen.blit(logo, (68, 36))
        self.text("the Card Game", (328, 62), "l")
        self.text("Welcome in. Pull up a crate. Sixty cards, one Citadel, and a wasteland that glows a little more each year.", (70, 112), "m", DIM)
        p = self.pick
        self.text("1. How do you want it?", (70, 160), "m", GOLD)
        for i, (k, name, blurb) in enumerate(DIFF):
            self.button((70 + i * 385, 188, 370, 54), name, ("pick", "diff", k), on=p["diff"] == k, font="m", sub=blurb)
        if p["diff"]:
            self.text("2. Who rolls the dice?", (70, 262), "m", GOLD)
            self.button((70, 290, 270, 54), "I roll my own", ("pick", "dice", "own"), on=p["dice"] == "own", font="m", sub="Tell the game what they show.")
            self.button((350, 290, 200, 54), "The game rolls them", ("pick", "dice", "game"), on=p["dice"] == "game", font="m", sub="Quick and fair.")
            self.text("3. What are you here for?", (600, 262), "m", GOLD)
            for i, (what, name, blurb) in enumerate((("story", "The story", "Seven Chiefs, one road."), ("one", "One game", "You and the rival."), ("two", "Two players", "Turns at this screen."))):
                self.button((600 + i * 205, 290, 195, 54), name, ("what", what), on=what == ("two" if self.hot else "story" if self.telling else "one"), font="m", sub=blurb)
        if p["dice"]:
            for row, (slot, title) in enumerate((("you", "4. Pick your Citadel"), ("rival", "5. And %s" % ("player two's" if self.hot else "the rival's")))):
                if slot == "rival" and (not p["you"] or self.telling):
                    break
                y = 364 + row * 138
                self.text(title, (70, y), "m", GOLD)
                if self.pairs and not self.telling:          # one faction, or two that work together
                    for i, (pair, name) in enumerate(((False, "One faction"), (True, "Two together"))):
                        self.button((330 + i * 130, y - 4, 122, 26), name, ("side", slot, pair), on=self.side[slot] == pair, font="s")
                keys = self.deck_keys(self.side[slot] and not self.telling)
                more = len(keys) > 15                        # your own builds add up: fifteen places, and the last one turns the page
                if more:
                    pages = (len(keys) + 13) // 14
                    at = self.page.get(slot, 0) % pages
                    keys = keys[at * 14:at * 14 + 14]
                rows = 3 if more or len(keys) > (10 if self.side[slot] else 12) else 2
                cols = len(keys) if len(keys) <= 5 else 5 if rows == 3 else (len(keys) + 1) // 2
                bw, bh, step = (1140 - (cols - 1) * 10) // cols, 32 if rows == 3 else 46, 35 if rows == 3 else 52
                for i, k in enumerate(keys):
                    d = self.deck(k)
                    two = len(d.get("factions") or ()) == 2
                    x, yy = 70 + (i % cols) * (bw + 10), y + 26 + (i // cols) * step
                    chief = self.cards[d["citadel"]["chief"]]
                    mine = k.startswith("my-")
                    if rows == 3:
                        self.button((x, yy, bw, bh), ("Yours: " if mine else "") + C.deck_name(d), ("pick", slot, k), on=p[slot] == k, font="s" if self.f["s"].size("Yours: " * mine + C.deck_name(d))[0] < bw - 18 else "xs")
                    else:
                        self.button((x, yy, bw, bh), C.deck_name(d), ("pick", slot, k), on=p[slot] == k, font="s" if two else "m",
                                    sub=("Yours: " if mine else "" if two else "Chief: ") + short_name(chief))
                        if not two:
                            self.picture(chief, (x + bw - 58, yy + 2, 56, 42))
                    self.stripe(d, (x, yy, 5, bh))
                if more:
                    self.button((70 + 4 * (bw + 10), y + 26 + 2 * step, bw, bh), "More (%d of %d)" % (at + 1, pages), ("more", slot), font="s")
        if self.telling and p["dice"]:
            book = T.load()
            self.text(book["title"], (70, 502), "l", GOLD)
            y = 536
            for l in self.wrap(book["intro"][0], "m", 1140):
                self.text(l, (70, y), "m", INK)
                y += 22
        if self.ready_to_deal():
            self.button((W - 310, H - 58, 240, 46), "Begin the story (Enter)" if self.telling else "Deal the cards (Enter)", ("start",), on=True, font="m")
        over = next((a[2] for r, a in self.zones if a[0] == "pick" and r.collidepoint(self.mpos())), None) if not SHOTS else None
        look = over or p.get("rival") or p.get("you")            # 0.4.16 (Dexter): how a Citadel plays, before you pick it
        name = C.deck_name(self.deck(look)) if look in self.decks or look in self.pairs else ""
        if name in PLAYS or name in PAIR_PLAYS:
            self.text("%s: %s" % (name, PLAYS.get(name) or PAIR_PLAYS[name]), (70, H - 88), "m", INK, 900)
        self.button((70, H - 44, 140, 34), "How to play (F1)", ("help",), font="s")
        self.button((220, H - 44, 200, 34), "Build your own deck", ("builder",), font="s")
        self.button((430, H - 44, 210, 34), "New here? Your first game", ("first",), on=not p["diff"] and self.waiting is None, font="s")
        self.button((650, H - 44, 100, 34), "The wall", ("wall",), font="s")
        self.button((760, H - 44, 130, 34), "The Arena table", ("other_table",), font="s")
        d = self.waiting
        if d is not None:
            who = "%s v %s" % tuple(d["names"])
            self.button((800, 34, 410, 62), "Go on: " + who, ("resume",), on=True, font="m",
                        sub="Round %s, Life %s to %s%s. Kept where you left it." % (d.get("round", "?"), d["life"][0], d["life"][1], ", two players" if all(d["humans"]) else ""))
            if p["you"] and p["rival"] and not self.telling:
                self.text("Dealing a new game replaces the one you left.", (W - 420, H - 78), "s", GOLD)
        if self.told is not None:
            self.button((504, 34, 286, 62), "Go on with the story" if self.told.s["page"] not in ("end", "after") else "The story, told", ("story_go",), on=True, font="m", sub=self.told.short())
            if self.telling and self.told.s["page"] not in ("end", "after"):
                self.text("Beginning again replaces the story you left.", (W - 420, H - 78), "s", GOLD)
        y = 134
        for l in ([self.note] if self.note else []) + self.trouble:
            for q in self.wrap(l, "xs", 1140)[:1]:
                self.text(q, (70, y), "xs", HURT)
                y += 13

    def draw_fresh(self, x, y):
        """The marks just earned, ending at x."""
        if self.fresh:
            self.right("New on the wall: " + ", ".join(self.fresh[:2]) + (" and %d more" % (len(self.fresh) - 2) if len(self.fresh) > 2 else ""), x, y, "m", GREEN)

    def right(self, s, x, y, font, ink):
        """Words that end at x."""
        self.text(s, (x - self.f[font].size(s)[0], y), font, ink)

    # ---------- the wall (0.4.33) ----------
    def draw_wall(self):
        """What you've won: chalk for every game as each of the eight, and a mark for each thing worth telling."""
        d, b = self.wall or WALL.load(), WALL.book()
        got = WALL.marks(d)
        self.text(b["title"], (70, 30), "xl", GOLD)
        self.text(b["text"], (70, 84), "m", DIM)
        self.right("%d of %d marks" % (sum(m["got"] for m in got), len(got)), W - 70, 46, "m", GOLD)
        t, x0 = WALL.tally(d), 70
        for x, (k, name, blurb) in zip((246, 364, 482), DIFF):
            self.text(WALL_HEADS.get(k, name), (x0 + x - 70, 126), "s", GOLD)
        mine = {self.decks[k]["faction"]: self.decks[k] for k in sorted(self.decks) if len(self.decks[k].get("factions") or ()) < 2 and not k.startswith("my-")}
        for i, (f, deck) in enumerate(sorted(mine.items())):
            y = 148 + i * 58
            box(self.screen, PANEL, (x0, y, 526, 52), border_radius=4)
            self.stripe(deck, (x0, y, 5, 52))
            self.picture(self.cards[deck["citadel"]["chief"]], (x0 + 9, y + 5, 56, 42))
            self.text(C.deck_name(deck), (x0 + 74, y + 17), "s", INK, 88)
            for x, (k, name, blurb) in zip((246, 364, 482), DIFF):
                self.chalk(t.get(f, {}).get(k, 0), x0 + x - 70, y + 12)
        if not d["games"] and not d["stories"]:
            self.text(b["empty"], (70, 620), "m", DIM)
        for i, m in enumerate(got):
            x, y = 616 + (i % 2) * 302, 126 + (i // 2) * 58
            box(self.screen, (62, 52, 30) if m["got"] else PANEL, (x, y, 292, 56), border_radius=4)
            box(self.screen, GOLD if m["got"] else (74, 69, 60), (x, y, 292, 56), 1, border_radius=4)
            self.text(m["name"], (x + 8, y + 3), "m" if self.f["m"].size(m["name"])[0] < 230 else "s", GOLD if m["got"] else INK)
            if m["of"] > 1:
                self.right("%d of %d" % (m["have"], m["of"]), x + 284, y + 5, "s", GOLD if m["got"] else DIM)
            for j, l in enumerate(self.wrap(m["done"] if m["got"] else m["how"], "s", 278)[:2]):
                self.text(l, (x + 8, y + 22 + 16 * j), "s", INK if m["got"] else DIM)
        self.button((70, H - 44, 190, 34), "Back (Esc)", ("again",), on=True, font="s")

    def chalk(self, n, x, y):
        """n as chalk marks, five to a bundle; from sixteen on, a number."""
        if n > 15:
            self.text(str(n), (x, y + 4), "l", INK)
            return
        for i in range(n):
            q, j = divmod(i, 5)
            at = x + q * 30
            lean = (i * 7 + q) % 3 - 1                       # no two strokes quite alike
            a, z = ((at - 3, y + 23), (at + 22, y + 5)) if j == 4 else ((at + j * 6 + lean, y + 2 + i * 5 % 3), (at + j * 6, y + 26 - i * 3 % 3))
            pygame.draw.line(self.screen.surf, INK, self.screen.at((*a, 1, 1)).topleft, self.screen.at((*z, 1, 1)).topleft, max(2, round(2 * self.screen.k)))

    # ---------- the story (0.4.23) ----------
    def draw_story(self):
        """One page of the story: words on the left, a picture on the right, and what you can do under the words."""
        p = self.story.page()
        self.text(p["kicker"], (70, 30), "m", DIM)
        self.text(p["title"], (70, 52), "xl", GOLD, 1140)
        if not p.get("note"):
            self.draw_fresh(W - 70, 30)
        else:
            self.text(p["note"], (W - 70 - self.f["m"].size(p["note"])[0], 30), "m", GOLD)
        y = 104
        if p.get("place"):
            self.text(p["place"], (70, y), "m", DIM)
        y += 30
        if self.lost:
            p["paras"] = [self.lost] + p["paras"]
        cards, opts = [self.cards[i] for i in p["cards"]], p["opts"]
        wide = 700 if (p.get("pic") or len(cards) == 1) else 1140
        one = [self.wrap(q, "m", wide) for q in p["paras"]]
        long = sum(len(q) * 23 + 11 for q in one) > H - 64 - y - 64 * len(opts) + (0 if len(opts) <= 5 else 64 * len(opts) - 86)      # more to say than there is room for: smaller letters, never cut (0.4.31: the ending had half a page to spare and small letters)
        font, step = ("s", 18) if long else ("m", 23)
        for q in p["paras"]:
            for l in self.wrap(q, font, wide):
                self.text(l, (70, y), font, INK)
                y += step
            y += 11 if not long else 7
        for cid, words in p.get("rows", []):                 # what became of everybody
            self.picture(self.cards[cid], (70, y, 72, 54))
            box(self.screen, self.colour_of(self.cards[cid]), (70, y, 72, 54), 1)
            for i, l in enumerate(self.wrap(words, "m", 1050)[:2]):
                self.text(l, (160, y + 5 + i * 22), "m", INK)
            y += 60
        if p.get("more"):
            y += 6 if p.get("rows") else 0
            for l in self.wrap(p["more"], "m", wide):
                self.text(l, (70, y), "m", GOLD if p.get("rows") else GREEN)
                y += 23
            y += 8
        if p.get("pic"):
            c = self.cards[p["pic"]]
            self.framed(c, (810, 110, 400, 300))
            self.text(c["name"], (804, 424), "s", DIM, 400)
        self.draw_company()
        if len(cards) == 1:                                  # what comes out for this one?
            self.big_card(cards[0], 910, 104, notes=True)
            half = (len(opts) + 1) // 2
            step = min(46, (670 - y) // half)                # a deck of many ones ran into the bottom row (0.4.32)
            for i, o in enumerate(opts):
                r = pygame.Rect(70 + 400 * (i // half), y + (i % half) * step, 390, step - 6)
                self.button(r, o["label"], ("turn", i), font="m")
                if o.get("card"):
                    cost = self.cost_words(self.cards[o["card"]])
                    self.text(cost, (r.right - 10 - self.f["s"].size(cost)[0], r.y + 13), "s", DIM)
                    self.zones.append((r, ("hover", self.cards[o["card"]])))
            if self.hover is not None and SHOTS is None:
                self.big_card(self.hover, 910, 104, notes=True)
                self.text("Point away to see the new one again.", (910, 490), "s", DIM)
        elif cards:
            x0, gap = (70, 320) if len(cards) < 4 else (28, 308)
            for i, c in enumerate(cards):
                self.big_card(c, x0 + gap * i, y + 4, notes=True)
                self.zones.append((pygame.Rect(x0 + gap * i, y + 4, 300, 380), ("turn", i)))     # the card itself is a button too
                self.button((x0 + gap * i, y + 392, 300, 42), "Take this one", ("turn", i), on=True, font="m")
            self.button((x0, y + 446, 300, 40), opts[-1]["label"], ("turn", len(opts) - 1), font="m")
        elif p.get("form"):                                  # six answers, two to a row, and the d6 under them
            for i, o in enumerate(opts[:6]):
                self.button((70 + (i % 2) * 575, 446 + (i // 2) * 60, 565, 54 if o["sub"] else 42), "%d. %s" % (i + 1, o["label"]), ("turn", i), font="m", sub=o["sub"] or None)
            for i, o in enumerate(opts[6:]):
                self.button((70, 628, 565, 40), o["label"], ("turn", 6 + i), on=True, font="m")
        elif p.get("dice"):
            for i, o in enumerate(opts):
                self.button((70 + (i % 10) * 62, y + 6 + (i // 10) * 56, 54, 48), o["label"], ("turn", i), font="l")
        else:
            y = max(y + 6, min(300, H - 88 - 64 * len(opts))) if len(opts) > 1 else y + 6
            for i, o in enumerate(opts):
                r = (70, y, 700, 56 if o.get("sub") else 42)
                if o.get("off"):                             # there, and why it can't be taken
                    box(self.screen, (90, 84, 72), r, 1, border_radius=5)
                    self.text(o["label"], (78, y + 5), "m", DIM)
                    self.text(o["sub"], (78, y + 31), "s", DIM)
                else:
                    self.button(r, "%s%s" % (o["label"], " (Enter)" if len(opts) == 1 else ""), ("turn", i), on=len(opts) == 1, font="m", sub=o.get("sub") or None)
                    if o.get("pic") and SHOTS is None and (self.lit_action() == ("turn", i) or self.lit_action() is None and pygame.Rect(r).collidepoint(self.mpos())):      # point at somebody, or put the keyboard's light on them, and there they are (0.4.33)
                        c = self.cards[o["pic"]]
                        self.framed(c, (810, 110, 400, 300))
                        box(self.screen, BG, (804, 424, 420, 20))
                        self.text(c["name"], (804, 424), "s", GOLD, 400)
                y += r[3] + 8
        self.button((70, H - 44, 190, 34), "Leave it here (Esc)", ("again",), font="s")
        self.button((270, H - 44, 160, 34), "The story so far", ("story_log",), font="s")
        self.button((440, H - 44, 140, 34), "How to play (F1)", ("help",), font="s")
        if not self.kept:
            self.text("The story could not be saved: the folder can't be written.", (600, H - 36), "s", HURT)
        if self.recap:
            self.draw_story_log()

    def draw_company(self):
        """The Chiefs of this road, small, under the picture: who came with you, who you passed, who is still to come."""
        s = self.story.s
        if s["page"] in ("card", "swap", "intro", "form", "end", "after"):
            return
        for i, f in enumerate(s["order"]):
            c = self.story.chief(f)
            r = (810 + (i % 7) * 58, 452, 52, 39)
            how = s["met"].get(f, {}).get("how")
            self.picture(c, r, None if how == "share" or i == s["at"] else (BG, 0.25))
            box(self.screen, GREEN if how == "share" else GOLD if i == s["at"] else (90, 84, 72), r, 2 if how == "share" or i == s["at"] else 1)
            self.text("beside" if f == s.get("beside") and s["at"] == len(s["order"]) - 1 else {"share": "with you", "toll": "beaten", "round": "passed"}.get(how, ""), (810 + (i % 7) * 58, 494), "xs", GREEN if how == "share" else DIM)

    def draw_story_log(self):
        box(self.screen, (16, 15, 14), (60, 40, 1160, 640), border_radius=8)
        box(self.screen, GOLD, (60, 40, 1160, 640), 1, border_radius=8)
        self.text("The story so far", (90, 54), "l", GOLD)
        log = self.story.s["log"]
        you = len(self.story.form_lines()) if self.story.s["page"] != "form" else 0
        first = [w for l in log[:you] for w in self.wrap(l, "m", 640)]      # who you are stays on top, however long the road gets
        lines = [w for l in log[you:] for w in self.wrap(l, "m", 640)] if log else ["You've only just loaded the carts."]
        for i, l in enumerate(first + lines[-(24 - len(first)):]):
            self.text(l, (90, 96 + i * 23), "m", INK)
        y = 54
        for n, a in enumerate(self.story.known()):           # what the Chief has learned, and what it does
            if not n:
                self.text("What you've learned", (770, y), "l", GOLD)
                y += 42
            self.text(a["name"], (770, y), "m", GOLD)
            for w in self.wrap(a["does"], "m", 430):
                y += 23
                self.text(w, (770, y), "m", INK)
            y += 34
        self.text("Click, or press Esc, to close.", (90, 656), "s", DIM)

    def begin_story(self):
        p = self.pick
        seed = int(sys.argv[sys.argv.index("--seed") + 1]) if "--seed" in sys.argv else int.from_bytes(os.urandom(3), "big")
        S.clear("story_table")
        self.story = T.Story(self.cards, self.fac, self.decks).begin(p["you"], p["diff"], p["dice"], seed)
        self.open_page()

    def open_page(self):
        """The story's page is on the screen, and on the disk."""
        self.stage, self.g, self.in_story, self.hot, self.recap = "story", None, False, False, False
        self.tips, self.lost = None, ""
        self.page_at = pygame.time.get_ticks()
        self.told = self.story
        self.kept = SHOTS is not None or self.story.save()
        self.fresh = WALL.note_story(self.story) if SHOTS is None and self.story.s["page"] in ("end", "after") else []

    def go_on_with_story(self):
        """From the welcome: the page it was left on, or the game in the middle of a chapter."""
        self.story = self.told
        self.telling, self.tips = True, None
        d, lost = S.peek("story_table"), ""
        if d is not None and self.story.s["page"] == "ready" and (d.get("view") or {}).get("chapter") == [self.story.s["seed"], self.story.s["at"], self.story.s["tries"]]:
            g, why = S.rebuild(d, self.cards, self.fac)
            if g is not None:
                self.g, self.in_story, self.hot = g, True, False
                x = d.get("view") or {}
                self.quick, self.curtain = bool(x.get("quick")), None
                self.sit_down(0)
                self.since = {int(k): v for k, v in (x.get("since") or {}).items()}
                return
            lost = T.LOST
        self.open_page()
        self.lost = lost                                     # it used to be dealt again without a word (0.4.33)

    lost = ""
    PAGE_GUARD_MS = 350                                      # how long a new page is deaf: the second half of a double click must not turn it

    def turn_page(self, i):
        if pygame.time.get_ticks() - self.page_at < self.PAGE_GUARD_MS:
            return
        st = self.story
        what = st.choose(i)
        if what == "deal":
            d = st.deal()
            fa, fb = C.deck_name(d["you"]), C.deck_name(d["rival"])
            self.curtain, self.hot, self.in_story = None, False, True
            self.pick.update(you=st.s["key"], rival=d["rival_key"])
            self.g = E.Game(d["you"], d["rival"], names=seat_names(fa, fb), humans=(True, False), seed=d["seed"], difficulty=d["difficulty"], dice=d["dice"],
                            cards=self.cards, factions=self.fac, terms=d["terms"])
            self.sit_down()
        elif what == "home":
            self.stage = "welcome"
        else:
            self.open_page()

    def story_result(self):
        """The chapter's game is over: back to the page that says what came of it."""
        g = self.g
        self.story.finished(g.over["winner"] == 0, g.round_no())
        S.clear("story_table")
        self.look = False
        self.open_page()

    # ---------- the deck builder ----------
    SLOT_KIND = {"chief": "Legend", "lieutenant": "Legend", "warden": "Legend", "relic1": "Gear", "relic2": "Gear", "kit": "Gear Outpost", "rig": "Rig",
                 "banner1": "Outpost", "banner2": "Outpost", "icon": "Icon", "gate": "Site", "well": "Site"}
    TABS = ["All", "Survivor", "Legend", "Icon", "Gear", "Rig", "Outpost", "Tactic", "Plan", "Site"]

    def open_builder(self, faction=None, partner=None):
        facs = sorted(self.fac)
        if faction is None and self.pick.get("you"):
            d = self.deck(self.pick["you"])
            faction, partner = d["faction"], next((f for f in d.get("factions") or [] if f != d["faction"]), None)
        faction = C.fac_name(faction or facs[0])
        two = sorted([faction, partner]) if partner in C.partners(self.cards, faction) else [faction]
        mine = self.decks.get(C.my_key(self.fac, {"factions": two})) or self.starter(two) or C.build_deck(faction, self.cards, self.fac)
        self.b = {"faction": faction, "partner": partner if len(two) == 2 else None, "factions": two, "deck": self.sheet(mine, two), "tab": "All", "scroll": 0, "slot": None, "note": ""}
        self.stage = "builder"

    @staticmethod
    def sheet(d, two):
        """A copy of a deck for the builder to change."""
        deck = json.loads(json.dumps({k: v for k, v in d.items() if k in ("citadel", "gate", "well", "vault_chosen", "main")}))
        deck["vault_chosen"] = (list(deck.get("vault_chosen") or []) + [None, None])[:2]
        return dict(deck, faction=two[0], factions=list(two))

    def starter(self, two):
        """The ready-made deck of this faction, or of this pair."""
        return next((d for k, d in list(self.decks.items()) + list(self.pairs.items()) if not k.startswith("my-") and sorted(d.get("factions") or [d["faction"]]) == sorted(two)), None)

    def slot_card(self, slot):
        """What lies in this place of the deck: a Citadel slot, the Gate, the Well, or one of the two Stockpile cards you choose."""
        d = self.b["deck"]
        return d["vault_chosen"][int(slot[-1]) - 1] if slot in ("vault1", "vault2") else d.get(slot) if slot in ("gate", "well") else d["citadel"].get(slot)

    def builder_pool(self):
        b = self.b
        two = set(b["factions"])
        if b["slot"] in ("vault1", "vault2"):                # the two you choose; three more are rolled when the game starts
            pool = [c for c in self.cards.values() if c["vault"] and not c.get("blank") and (not c["factions"] or set(c["factions"]) & two)]
            return sorted(pool, key=lambda c: (c["cost"].get("keys", 1), c["name"]))
        pool = [c for c in self.cards.values() if not c["vault"] and set(c["factions"]) <= two
                and (c["kind"] != "Site" or two & set(c.get("makes", [])) or c.get("any"))]
        want = self.SLOT_KIND.get(b["slot"]) if b["slot"] else (None if b["tab"] == "All" else b["tab"])
        if want:
            pool = [c for c in pool if c["type"] in want.split()]
        order = {t: i for i, t in enumerate(self.TABS)}
        return sorted(pool, key=lambda c: (order.get(c["type"], 99), len(c["factions"]) < 2, C.mv(c), c["name"]))      # the pair's own cards first

    def builder_problems(self):
        d = self.b["deck"]
        out = C.check_deck(d, self.cards)
        empty = [E.SLOT_NAME[s] for s in E.SLOTS if not d["citadel"].get(s)]
        if None in d["vault_chosen"] or len(set(d["vault_chosen"])) < 2:
            out.append("Choose two different Stockpile cards.")
        if empty:
            out.append("Empty Citadel slots: " + ", ".join(sorted(set(empty))) + ".")
        if not d.get("gate") or not d.get("well"):
            out.append("The Ground needs a Gate and a Well.")
        sites = sum(1 for i in d["main"] if self.cards[i]["kind"] == "Site")
        if sites < 14:
            out.append("Only %d Sites in the main deck. About 18 plays well." % sites)
        return out

    def draw_builder(self):
        b = self.b
        d = b["deck"]
        self.text("Build a deck", (16, 8), "l", GOLD)
        x = 190
        for f in sorted(self.fac):
            w = self.f["s"].size(f)[0] + 18
            self.button((x, 10, w, 26), f, ("b_faction", f), on=f in b["factions"])
            box(self.screen, faction_colour(f, self.table), (x, 10, 4, 26))
            x += w + 5
        x = 16
        for t in self.TABS:
            w = self.f["xs"].size(t)[0] + 14
            self.button((x, 44, w, 22), t, ("b_tab", t), on=(b["tab"] == t and not b["slot"]), font="xs")
            x += w + 4
        mates, top, rows = C.partners(self.cards, b["faction"]), 72, 27
        if mates:                                            # five of the eight have pair cards, and somebody to work with
            top, rows, x = 98, 26, 16
            for f, name in [(None, "%s alone" % b["faction"])] + [(f, "with " + f) for f in mates]:
                w = self.f["xs"].size(name)[0] + 14
                self.button((x, 71, w, 22), name, ("b_partner", f), on=f == b["partner"], font="xs")
                x += w + 4

        pool = self.builder_pool()
        b["scroll"] = max(0, min(b["scroll"], max(0, len(pool) - rows)))
        used = set(d["citadel"].values()) | {d.get("gate"), d.get("well")} | set(d["vault_chosen"])
        for i, c in enumerate(pool[b["scroll"]:b["scroll"] + rows]):
            y = top + i * 23
            r = pygame.Rect(16, y, 600, 21)
            n = d["main"].count(c["id"])
            box(self.screen, (52, 48, 40) if n or c["id"] in used else PANEL, r, border_radius=3)
            if len(c["factions"]) == 2:
                self.stripe(c, (16, y, 4, 21))
            else:
                box(self.screen, self.colour_of(c), (16, y, 4, 21))
            self.text(c["name"], (26, y + 3), "s", INK, 250)
            self.text(c["type"].replace("Stockpile-", ""), (284, y + 4), "xs", DIM)
            self.text(self.cost_words(c), (356, y + 4), "xs", GOLD, 130)
            if "power" in c:
                self.text("%s/%s" % (c["power"], c["toughness"]), (494, y + 3), "s")
            self.text(("chosen" if c["id"] in d["vault_chosen"] else "in the Citadel" if c["id"] in used and c["kind"] != "Site" else "Ground" if c["id"] in used else "x%d" % n if n else ""), (536, y + 4), "xs", GREEN)
            self.zones.append((r, ("b_card", c["id"])))
            self.zones.append((r, ("hover", c)))
        if b["slot"]:
            self.text("Choosing %s: click a %s in the list. Click the slot again to stop." % (self.slot_name(b["slot"]), self.SLOT_KIND.get(b["slot"], "card").replace(" ", " or an ")),
                      (16, top + rows * 23 + 2), "xs", GREEN)
        else:
            self.text("%d cards. Wheel or arrow keys scroll. Click adds to the main deck." % len(pool), (16, top + rows * 23 + 2), "xs", DIM)
        # right: citadel, ground, main
        self.text("Citadel (weight %d of 32)" % sum(C.mv(self.cards[i]) for i in d["citadel"].values() if i), (640, 44), "s", GOLD)
        for i, slot in enumerate(E.SLOTS + ["gate", "well", "vault1", "vault2"]):
            cid = self.slot_card(slot)
            x, y = 640 + (i % 2) * 318, 64 + (i // 2) * 25
            lab = "%s: %s" % (self.slot_name(slot).replace("the ", "").title() if slot in ("gate", "well") else self.slot_name(slot), self.cards[cid]["name"] if cid else "(empty)")
            self.button((x, y, 312, 23), lab, ("b_slot", slot), on=b["slot"] == slot, font="xs")
            if cid:
                self.zones.append((pygame.Rect(x, y, 312, 23), ("hover", self.cards[cid])))
        self.text("Main deck: %d of 50. Click a line to take one out." % len(d["main"]), (640, 245), "s", GOLD)
        seen, i = [], 0
        for cid in d["main"]:
            if cid not in seen:
                seen.append(cid)
        seen.sort(key=lambda cid: (self.cards[cid]["kind"] == "Site", C.mv(self.cards[cid]), self.cards[cid]["name"]))
        cols = max(2, (len(seen) + 16) // 17)                # a deck of single cards has more lines than two columns hold
        cw = (630 - 6 * (cols - 1)) // cols
        for i, cid in enumerate(seen):
            x, y = 640 + (i // 17) * (cw + 6), 264 + (i % 17) * 19
            r = pygame.Rect(x, y, cw, 18)
            box(self.screen, PANEL, r, border_radius=3)
            self.text("%d  %s" % (d["main"].count(cid), self.cards[cid]["name"]), (x + 6, y + 2), "xs", INK, cw - 12)
            self.zones.append((r, ("b_out", cid)))
            self.zones.append((r, ("hover", self.cards[cid])))
        probs = self.builder_problems()
        y = 594
        if not probs:
            self.text("This deck is legal.", (640, y), "s", GREEN)
        for l in probs[:4]:
            self.text(l, (640, y), "xs", RED, 630)
            y += 15
        if b["note"]:
            self.text(b["note"], (640, 652), "xs", HURT if b["note"].startswith("Not saved") else GREEN, 630)
        self.button((640, 676, 180, 34), "Start from the starter", ("b_reset",), font="s")
        self.button((830, 676, 150, 34), "Fill with Sites", ("b_fill",), font="s")
        self.button((990, 676, 130, 34), "Save this deck", ("b_save",), on=not probs, font="s")
        self.button((1130, 676, 134, 34), "Back", ("b_back",), font="s")
        if self.hover is not None:
            self.big_card(self.hover, 640 if (self.mpos()[0] if not SHOTS else 700) < 624 else 312, 150, notes=True)      # never over the row you point at (GEM-583)

    @staticmethod
    def slot_name(slot):
        return "Stockpile card" if slot in ("vault1", "vault2") else E.SLOT_NAME[slot]

    def builder_click(self, a):
        b = self.b
        d = b["deck"]
        b["note"] = ""
        if a[0] == "b_faction":
            self.open_builder(a[1])
        elif a[0] == "b_partner":
            self.open_builder(b["faction"], a[1])
        elif a[0] == "b_tab":
            b["tab"], b["slot"], b["scroll"] = a[1], None, 0
        elif a[0] == "b_slot":
            b["slot"], b["scroll"] = (None if b["slot"] == a[1] else a[1]), 0
        elif a[0] == "b_card":
            c = self.cards[a[1]]
            if b["slot"] in ("vault1", "vault2"):
                at = int(b["slot"][-1]) - 1
                if d["vault_chosen"][1 - at] == c["id"]:
                    b["note"] = "%s is your other Stockpile card already." % c["name"]
                else:
                    d["vault_chosen"][at], b["slot"] = c["id"], None
            elif b["slot"]:
                if c["type"] in self.SLOT_KIND[b["slot"]].split():
                    for s2 in E.SLOTS:                      # a card sits in one slot only
                        if d["citadel"].get(s2) == c["id"]:
                            d["citadel"][s2] = None
                    if b["slot"] in ("gate", "well"):
                        d[b["slot"]] = c["id"]
                    else:
                        d["citadel"][b["slot"]] = c["id"]
                        d["main"] = [i for i in d["main"] if i != c["id"]]
                    b["slot"] = None
            elif c["id"] in d["citadel"].values():
                b["note"] = "%s is in the Citadel already." % c["name"]
            elif c["type"] in ("Legend", "Icon") and False:
                pass
            elif len(d["main"]) >= 50:
                b["note"] = "The main deck is full. Take a card out first."
            elif d["main"].count(c["id"]) >= 2 and c["rarity"] != "B":
                b["note"] = "Two copies is the limit."
            else:
                d["main"].append(c["id"])
        elif a[0] == "b_out":
            d["main"].remove(a[1])
        elif a[0] == "b_reset":
            starter = self.starter(b["factions"])
            if starter:
                b["deck"] = self.sheet(starter, b["factions"])
                b["slot"] = None
                b["note"] = "The starter is loaded here. Your saved deck is untouched until you save over it."
        elif a[0] == "b_fill":
            basics = [self.fac[f]["basic"] for f in b["factions"]]
            while len(d["main"]) < 50:                       # a pair takes turns, whichever has fewer
                d["main"].append(min(basics, key=d["main"].count))
        elif a[0] == "b_save":
            probs = self.builder_problems()
            if probs:
                b["note"] = "Not saved: fix the lines in red first."
            else:
                key = C.my_key(self.fac, d)
                out = dict(d, key=key, name="%s, your build" % C.deck_name(d), built_by="the deck builder")
                path = os.path.join(C.DATA, "decks", "my_%s.json" % key[3:])
                try:                                         # beside it first, then swapped in; the one before is kept as .bak (GEM-580)
                    S.write_json(path, out, keep=path + ".bak")
                except OSError as err:
                    b["note"] = "Not saved: this folder can't be written (%s)." % (err.strerror or err)
                    return
                self.decks[key] = out
                b["note"] = "Saved. It is on the welcome as %s (yours)%s." % (C.deck_name(d), ", under Two together" if b["partner"] else "")
        elif a[0] == "b_back":
            self.stage = "welcome"

    def draw_table(self):
        g = self.g
        d = g.pending
        me = self.viewer
        foe = 1 - me
        opts = d["options"] if d and g.p[d["pid"]].human else []
        by_uid, by_card = {}, {}
        for i, o in enumerate(opts):
            if o.get("uid") is not None and o.get("tag") not in ("equip",):
                by_uid.setdefault(o["uid"], []).append(i)
            if o.get("card") is not None and o["value"] is not None and o.get("tag") in ("cast", "site", "discard", "take"):
                by_card.setdefault((o["value"][1], o["value"][2]) if o.get("tag") in ("cast", "site") else ("pick", o["value"]), []).append(i)
        by_uid = {k: (v[0] if len(v) == 1 else tuple(v)) for k, v in by_uid.items()}
        by_card = {k: (v[0] if len(v) == 1 else tuple(v)) for k, v in by_card.items()}
        carry = {o["gear"] for o in opts if o.get("tag") == "equip"}         # 0.4.16 by hand: a click on Gear that can be given to somebody asks to whom
        asked_about = opts[0].get("attacker" if d["kind"] == "block" else "icon") if opts and d["kind"] in ("block", "at_icon") else None

        def act(i):
            if i is None:
                return None
            return ("opt", i) if isinstance(i, int) else ("sub", list(i))       # a card with more than one choice opens them on the right

        ground = D.ground(*self.screen.at((0, 0, 956, H)).size, g.act(g.round_no()), self.colour_of({"factions": g.p[me].deckinfo.get("factions") or [g.p[me].deckinfo["faction"]]}), self.colour_of({"factions": g.p[foe].deckinfo.get("factions") or [g.p[foe].deckinfo["faction"]]}))
        if ground is not None:
            self.screen.blit(ground, (0, 0))
        # player bars
        for q, y in ((foe, 6), (me, 372)):
            pl = g.p[q]
            box(self.screen, PANEL, (8, y, 944, 26), border_radius=4)
            steel = D.bar(*self.screen.at((8, y, 944, 26)).size)
            if steel is not None:
                self.screen.blit(steel, (8, y))
                box(self.screen, (12, 12, 13), (8, y, 944, 26), 1)
            self.stripe(pl.deckinfo, (8, y, 6, 26))
            turn = "  <- to play" if g.turn == q and not g.over else ""      # nobody is "to play" once the game is over
            who = ("you" if q == me else "the rival") if not self.hot else ("player one" if q == 0 else "player two")
            who = "%s (%s)%s" % (pl.name, who, turn)
            wide = self.f["m"].size(who)[0] > 272             # a pair's name is a long one
            self.text(who, (22, y + (6 if wide else 4)), "s" if wide else "m", GOLD if g.turn == q else INK, 272)
            stats = "Life %d   Rads %d/10   Keys %d   Reckoning %d/15   Debt %d   Hand %d   Deck %d" % (pl.life, pl.rads, pl.keys, pl.reck, pl.debt, len(pl.hand), len(pl.deck))
            tail = ("   Shards %d" % pl.shards) if pl.shards else ""
            if pl.echoes:
                tail += "   %s: %s" % (C.shown("Echo"), ", ".join(ec["card"]["name"] for ec in pl.echoes))
            stand = self.stand_word(pl)
            head = "CITADEL %s   " % stand if stand else ""
            if self.f["s"].size(head + stats + tail)[0] > 646:           # Duet BUG-2: the waiting Echoes must never fall off the bar
                stats = "Life %d  Rads %d/10  Keys %d  Reck %d/15%s  Hand %d  Deck %d" % (
                    pl.life, pl.rads, pl.keys, pl.reck, ("  Debt %d" % pl.debt) if pl.debt else "", len(pl.hand), len(pl.deck))
                tail = tail.replace("   ", "  ")
            if self.f["s"].size(head + stats + tail)[0] > 646:
                head = stand + "  " if stand else ""
            if self.f["s"].size(head + stats + tail)[0] > 646 and pl.echoes:      # long names: the part before the comma will do
                tail = (("  Shards %d" % pl.shards) if pl.shards else "") + "  %s: %s" % (
                    C.shown("Echo"), ", ".join(ec["card"]["name"].split(",")[0] for ec in pl.echoes))
            if self.f["s"].size(head + stats + tail)[0] > 646:
                stats = stats.replace("  Deck %d" % len(pl.deck), "")
            stats = head + stats + tail
            self.text(stats, (300, y + 5), "s", RED if pl.life <= 10 or pl.rads >= 7 else INK, 646)
            self.life_at[q] = (300 + self.f["s"].size(head)[0], y)
        # boards
        for q, y0 in ((foe, 38), (me, 404)):
            sites = [x for x in g.mine(q) if x.kind == "Site"]
            scrap = sum(1 for x in g.mine(q) if x.token and x.name == "Scrap")
            x = 12
            count = "Sites %d, %d ready%s" % (len(sites), sum(1 for s in sites if not s.tapped), ("   Scrap tokens %d" % scrap) if scrap else "")
            room = 930 - self.f["xs"].size(count)[0] - 14            # the count is always shown, however many Sites there are
            sw = 64 if len(sites) * 67 <= room else max(10, room // max(1, len(sites)) - 3)
            if q != me or self.hot:
                room -= self.backs(q, y0)
                sw = 64 if len(sites) * 67 <= room else max(10, room // max(1, len(sites)) - 3)
            for s in sites:
                r = pygame.Rect(x, y0, sw, 24)
                col = faction_colour(s.card["makes"][0], self.table) if s.card.get("makes") else (128, 122, 110)
                box(self.screen, body_of(col, 0.25, 0.012) if s.tapped else body_of(col, 0.6), r, border_radius=3)
                if sw >= 40:
                    lab = "/".join(self.fac[f]["resource"] for f in s.card.get("makes", [])) or "any"
                    if self.f["xs"].size(lab)[0] > sw - 6:
                        lab = "/".join(self.fac[f]["resource"][:3] for f in s.card.get("makes", []))
                    self.text(lab, (x + 4, y0 + 5), "xs", DIM if s.tapped else INK, sw - 6)
                self.zones.append((r, ("hover", s.card)))
                x += sw + 3
            self.text(count, (x + 6, y0 + 5), "xs", DIM)
            rows = [x for x in g.mine(q) if x.kind not in ("Site", "Token") and x.att is None]
            yb = y0 + 30
            # Duet GEM-349 (0.4.3): a long row ran under the panel. Cards never go thinner than 62; past that the row scrolls.
            n = len(rows)
            cw = 92 if n <= 9 else max(62, 930 // n - 3)
            fits = 930 // (cw + 3)
            x0 = 12
            if n > fits:
                fits = (930 - 2 * 47) // (cw + 3)
                off = self.rscroll[q] = max(0, min(self.rscroll.get(q, 0), n - fits))
                want = [i for i, c in enumerate(rows) if c.uid == asked_about]
                if want and not (off <= want[0] < off + fits) and self.rseen.get(q) != (asked_about, g.turn_no):
                    off = self.rscroll[q] = max(0, min(want[0], n - fits))      # bring the attacker you are asked about into view, once
                self.rseen[q] = (asked_about, g.turn_no)
                for side, hidden, bx in ((-1, rows[:off], 12), (1, rows[off + fits:], 12 + 47 + fits * (cw + 3))):
                    r = pygame.Rect(bx, yb, 44, 108)
                    hot = any(by_uid.get(c.uid) is not None for c in hidden)
                    box(self.screen, PANEL, r, border_radius=4)
                    box(self.screen, GREEN if hot else (GOLD if hidden else DIM), r, 1, border_radius=4)
                    self.text("<" if side < 0 else ">", (bx + 16, yb + 30), "l", INK if hidden else DIM)
                    self.text("+%d" % len(hidden) if hidden else "", (bx + 12, yb + 70), "s", GREEN if hot else DIM, 40)
                    if hidden:
                        self.zones.append((r, ("rscroll", q, side * max(1, fits - 1))))
                self.rrow[q] = pygame.Rect(12, yb, 930, 108)
                rows, x0 = rows[off:off + fits], 12 + 47
            else:
                self.rscroll[q] = 0
                self.rrow.pop(q, None)
            for i, x in enumerate(rows):
                r = (x0 + i * (cw + 3), yb, cw, 108)
                oi = by_uid.get(x.uid)
                glow = GREEN if x.uid in carry else None
                if oi is not None:
                    glow = GOLD if (d["multi"] and oi in self.multi) else GREEN
                if x.uid == asked_about:
                    glow = RED                               # the attacker you are being asked about
                if self.acting and x.uid in self.lit:
                    glow = GOLD                              # what the rival's last step touched
                self.small_card(r, x.card, x, act(oi) if oi is not None else ("sub", x.uid) if x.uid in carry else None, glow, drawn=self.moved(x, r, q == me))
        self.draw_ghosts()
        # middle strip: citadel, ground, vault of the viewer
        pl = g.p[me]
        y = 186
        self.text("Your Citadel", (12, y), "xs", DIM)
        self.citadel_line(me, 12 + self.f["xs"].size("Your Citadel")[0] + 14, y)
        self.side_line(foe, 948, y)                          # what a card has left standing over the rival's side, under it
        x = 12
        for slot, st in pl.cit.items():
            if st["state"] != "zone" or (slot == "icon" and pl.icon_cast):
                continue
            oi = by_card.get(("citadel", slot))
            note = "free (Relic)" if slot in ("relic1", "relic2") else ("Toll +%d" % pl.toll) if (slot == "chief" and pl.toll) else None
            self.small_card((x, y + 14, 74, 84), g.cards[st["id"]], None, act(oi), GREEN if oi is not None else None, note=note, spot=("citadel", slot))
            x += 77
        for slot in ("gate", "well"):
            if pl.ground.get(slot):
                oi = by_card.get(("ground", slot))
                self.small_card((x, y + 14, 74, 84), g.cards[pl.ground[slot]], None, act(oi), GREEN if oi is not None else None, note="the " + slot.title(), spot=("ground", slot))
                x += 77
        y = 288
        chief = g.chief(me) is not None
        shut = g.stockpile_shut(me)
        self.text("Your Stockpile (%s)" % (shut or "open"), (12, y), "xs", HURT if shut and g.round_no() >= 5 and any(not v["used"] for v in pl.vault) else DIM, 300)
        cx = 600
        self.text("Rival's Citadel, and Stockpile in purple (hover):", (cx, y), "xs", DIM)
        cy, cx0 = y + 13, cx
        names = [(g.cards[st["id"]], PANEL, DIM) for slot, st in g.p[foe].cit.items() if st["state"] == "zone" and not (slot == "icon" and g.p[foe].icon_cast)]
        names += [(g.cards[v["id"]], (60, 46, 74), INK) for v in g.p[foe].vault if not v["used"]]     # 0.4.16 (Dexter): it was only ever in the log of turn 1
        size = lambda c, cap: min(cap, self.f["xs"].size(c["name"].split(",")[0])[0] + 10)
        for cap in range(170, 60, -5):                       # fifteen names in five rows: a sixth lay over your own bar
            row, at = 1, 0
            for c, _b, _i in names:
                if at + size(c, cap) > 350:
                    row, at = row + 1, 0
                at += size(c, cap) + 4
            if row <= 5:
                break
        for c, back, ink in names:
            w = size(c, cap)
            if cx + w > 950:
                cx, cy = cx0, cy + 14
            r = pygame.Rect(cx, cy, w, 13)
            box(self.screen, back, r, border_radius=3)
            self.text(c["name"].split(",")[0], (cx + 4, cy), "xs", ink, w - 6)
            self.zones.append((r, ("hover", c, None)))
            cx += w + 4
        x = 12
        for i, v in enumerate(pl.vault):
            if v["used"]:
                continue
            oi = by_card.get(("vault", i))
            self.small_card((x, y + 14, 110, 64), g.cards[v["id"]], None, act(oi), GREEN if oi is not None else None, spot=("vault", None), note="%s, shut" % keys_words(g.cards[v["id"]]) if shut else None)
            x += 113
        # hand
        y = 548
        self.text("Your hand", (12, y), "xs", DIM)
        self.side_line(me, 72, y)
        bx = 664 if self.hot else 516                        # no rival to pace with two players at the table
        for lab, a, bw in (("Help (F1)", ("help",), 82), ("Since your last turn (L)", ("recap",), 152), ("Rival's pace: %s (P)" % ("quick" if self.quick else "steady"), ("pace",), 144)):
            if a[0] == "pace" and self.hot:
                continue
            self.button((bx, 543, bw, 18), lab, a, font="xs")
            bx += bw + 4
        self.button((bx, 543, 952 - bx, 18), "Leave", ("leave",), font="xs")
        if d and d["kind"] == "yesno" and d["pid"] == me and opts and not pl.hand:      # the Stockpile, rolled in front of you (the rules book, section 2b)
            for i, c in enumerate(d.get("show", [])):
                r = pygame.Rect(12 + i * 152, 434, 144, 210)
                self.small_card(r, c, hover=c)
                turn = 0 if self.still else 1 - (pygame.time.get_ticks() - getattr(self, "_ask_at", 0) - 260 * i) / 260
                if turn > 0:                                 # face down until its turn comes
                    at = self.screen.at(r)
                    im = D.back("vault", at.w, at.h)
                    if im is not None:
                        self.screen.surf.blit(im, at)
        n = len(pl.hand)
        cw = 100 if n <= 9 else max(60, 930 // n - 3)
        first = {}
        for i, cid in enumerate(pl.hand):
            first.setdefault(cid, i)
        for i, cid in enumerate(pl.hand):
            oi = by_card.get(("hand", first[cid]))
            if d and d["kind"] in ("discard",) and opts:
                oi = by_card.get(("pick", i))
            self.small_card((12 + i * (cw + 3), y + 14, cw, 150), g.cards[cid], None, act(oi), GREEN if oi is not None else None, spot=("hand", None), dearer=0 if g.cards[cid].get("vault") else sum(k for k, _ in g.cost_parts(me, g.cards[cid])))
        # right panel: prompt, options, log
        side = self.screen.at((958, 4, 318, 712))
        iron = D.frame([], side.w, side.h, max(2, round(5 * self.screen.k)))
        if iron is not None:
            self.screen.surf.blit(iron, side)
        box(self.screen, PANEL, (963, 9, 308, 702))
        yy = 14
        if g.over:
            self.text("The game is over", (970, yy), "m", GOLD)
            self.button((970, yy + 30, 294, 36), "The end page", ("look",), font="m")
            self.button((970, yy + 72, 294, 36), *(("Go on with the story", ("story_on",)) if self.in_story else ("Back to the welcome", ("again",))), font="m")
            yy += 120
        elif opts:
            words = d["prompt"].replace("%s, your" % g.p[d["pid"]].name, "Your")
            if d["kind"] == "mulligan" and words.startswith("Your hand: "):
                words = "Your first seven cards. Keep them?" if len(g.p[d["pid"]].hand) == 7 else "Your first %d cards. Keep them?" % len(g.p[d["pid"]].hand)      # they lie on the table: no need to read them out
            for l in self.wrap(words, "m", 296)[:4]:      # the long name of a pair was measured, and "Your Main step" broke in two
                self.text(l, (970, yy), "m", GOLD)
                yy += 21
            yy = self.draw_tip(yy)
            if self.tip and self.tip[0] == len(g.log) and d is self.tip[1]:   # why the card just clicked does nothing
                for q in self.wrap(self.tip[2], "s", 294):
                    self.text(q, (970, yy), "s", GREEN)
                    yy += 17
            gone = K.stopped(g, me) if d["kind"] == "main" and d["pid"] == me else None
            if gone and not (self.tip_now and self.tips and self.tips[-1] == "stopped" and self.tip_now[1]):      # 0.4.26 by hand: my Orbital Mirror was jammed, and only the small log said so
                for q in self.wrap("They stopped %s: it did nothing, and it's spent." % gone, "s", 294):
                    self.text(q, (970, yy), "s", HURT)
                    yy += 17
                yy += 3
            clocks = X.clock_notes(g, me) if d["pid"] == me else []       # the end is in sight: said where you look for what to do
            for l, bad in clocks if d["kind"] == "main" else [c for c in clocks if not c[0].startswith("To stop it")]:
                for q in self.wrap(l, "s", 294):
                    self.text(q, (970, yy), "s", HURT if bad else GREEN)
                    yy += 17
                yy += 3
            for l in self.fight_lines(d):
                for q in self.wrap(l, "xs", 294):
                    self.text(q, (970, yy), "xs", INK)
                    yy += 13
            yy += 4
            pinned = [(i, o) for i, o in enumerate(opts) if o.get("tag") in ("end", "fight")] if d["kind"] == "main" else []
            rows = []                                       # (label, action, on, card, perm)
            if isinstance(self.sub, tuple) and self.sub[1] < len(opts):      # it would do nothing: ask before it is spent (Dexter, 0.4.15 by hand)
                o = opts[self.sub[1]]
                pm = g.perm(o["uid"]) if o.get("uid") is not None else None
                who = pm.name.split(",")[0] if pm else "it"
                bad = X.ends_you(g, d["pid"], o)
                if bad:                                      # 0.4.25, by hand: a Glow 4 at 6 Rads was offered, and even advised, with no word that it loses the game
                    who = o["card"]["name"].split(",")[0]
                    rows = [(l, None, False, o["card"], None) for l in self.wrap(bad, "s", 284)] + [("Don't cast %s" % who, ("sub", None), False, None, None),
                            ("Cast %s and lose" % who, ("sure", self.sub[1]), False, None, None)]
                else:
                    rows = [("You hold nothing it would work on.", None, False, pm.card if pm else None, pm), ("Keep %s ready" % who, ("sub", None), False, None, None),
                            ("Use %s anyway" % who, ("sure", self.sub[1]), False, None, None)]
            elif isinstance(self.sub, list):
                rows = [(opts[i]["label"], ("opt", i), False, opts[i].get("card"), None) for i in self.sub if i < len(opts)] + [("Back", ("sub", None), False, None, None)]
            elif self.sub is not None:
                gear = g.perm(self.sub)
                rows = [("Onto " + g.describe(g.perm(o["uid"])), ("opt", i), False, None, g.perm(o["uid"])) for i, o in enumerate(opts)
                        if o.get("tag") == "equip" and o.get("gear") == self.sub and g.perm(o["uid"])]
                warn = next((o["label"].split("): ", 1)[1] for o in opts if o.get("tag") == "equip" and o.get("gear") == self.sub and "): " in o["label"]), None)
                if warn:                                     # moving it would drop a hurt survivor (0.4.15 by hand)
                    rows.insert(0, (warn + "!", None, False, None, None))
                rows = [("Equip %s onto:" % (gear.name if gear else "it"), None, False, gear.card if gear else None, None)] + rows + [("Back", ("sub", None), False, None, None)]
            else:
                seen = set()
                for i, o in sorted(enumerate(opts), key=lambda q: q[1].get("tag") not in ("own", "stand")):      # once a game: on top, or it slides out of sight (0.4.32 by hand)
                    if (i, o) in pinned:
                        continue
                    if o.get("tag") == "equip":
                        if o["gear"] not in seen:
                            seen.add(o["gear"])
                            gear = g.perm(o["gear"])
                            n = sum(1 for q in opts if q.get("tag") == "equip" and q.get("gear") == o["gear"])
                            rows.append(("Equip %s (%d to choose from)" % (gear.name, n), ("sub", o["gear"]), False, gear.card, gear))
                        continue
                    pm = g.perm(o["uid"]) if o.get("uid") is not None else None
                    lab = o["label"].replace("(1 Rads", "(1 Rad")      # said right here and not in the engine: a kept game compares the engine's own words
                    if d["kind"] == "block" and g.perm(o["attacker"]) is not None:
                        a = g.perm(o["attacker"])
                        if pm is not None:                   # who would fall; the Gear it carries is on its card
                            lab = "%s %s %d/%d: %s" % ("Block with" if lab.startswith("Block") else "Add", pm.name.split(",")[0], g.stats(pm)[0], g.stats(pm)[1] - pm.damage, X.block_words(g, a, pm))
                        elif lab.startswith("Nobody"):
                            lab += ": you take %d" % g.stats(a)[0] if a.at is None or g.perm(a.at) is None else ": %s takes %d" % (g.perm(a.at).name.split(",")[0], g.stats(a)[0])
                    lab += X.relic_words(g, d["pid"], o)
                    if d["kind"] == "search":
                        lab += X.in_the_deck(o["card"], self.cost_words(o["card"]))
                    if o.get("tag") == "x" and d["kind"] == "x":
                        lab += ": " + X.x_words(g, d["pid"], o["value"])
                    if i == self.quiet(d):
                        lab += " (Enter)"
                    rows.append((lab, ("opt", i), d["multi"] and i in self.multi, o.get("card") or (pm.card if pm else None), pm))
                shown = [c for c in d.get("show", []) if not any(o.get("card") is c for o in opts)]
                if shown:
                    rows.append(("Hover to read:", None, False, None, None))
                    rows += [("  " + c["name"], ("noop",), False, c, None) for c in shown]
            plan = []
            if d["kind"] == "attackers":                     # what this fight could do, before it is sent (GEM-584)
                for l in X.attack_notes(g, d["pid"], [opts[i]["value"] for i in sorted(self.multi)]):
                    plan += self.wrap(l, "xs", 294)
            elif d["kind"] == "at_icon":
                for l in X.icon_notes(g, d["pid"], [opts[i]["value"] for i in sorted(self.multi)]):
                    plan += self.wrap(l, "xs", 294)
            back = self.can_go_back() if not d["multi"] else None      # a button of its own under the list: among many targets it slid out of sight (0.4.21)
            bottom = 430 - (34 if pinned else 0) - (34 if back else 0) - (36 if d["multi"] else 0) - 13 * len(plan)
            heights = [26 if self.f["s"].size(r[0])[0] <= 286 else 8 + 17 * min(4, len(self.wrap(r[0], "s", 286))) for r in rows]      # a long line is shown whole
            total = sum(h + 2 for h in heights)
            self.oscroll = max(0, min(self.oscroll, max(0, total - (bottom - yy))))
            self.opt_area = pygame.Rect(960, yy, 314, bottom - yy)
            clip = self.screen.get_clip()
            self.screen.set_clip(self.opt_area)
            if d["kind"] == "die" and len(rows) > 6:             # 0.4.16 (Dexter): a d20 is a grid, so 14 to 20 need no scrolling
                for k, (label, action, on, card, pm) in enumerate(rows):
                    self.button((968 + (k % 4) * 75, yy + (k // 4) * 50, 71, 44), label, action, font="m")
                    self.rows_at.append((action, None, 0, None, None))
                rows, heights, total = [], [], 0
            top = 0
            for (label, action, on, card, pm), h in zip(rows, heights):
                if action is not None:
                    self.rows_at.append((action, top, h, card, pm))
                top += h + 2
            if self.lit_new:                                     # the keyboard went to a line out of sight: bring it in
                at = next((q for q in self.rows_at if q[0] == self.lit_action()), None)
                if at is not None and at[1] is not None:
                    self.oscroll = max(0, min(max(at[1] + at[2] - (bottom - yy), min(self.oscroll, at[1])), max(0, total - (bottom - yy))))
            y0 = yy - self.oscroll
            for (label, action, on, card, pm), h in zip(rows, heights):
                if y0 + h > yy and y0 < bottom:
                    r = pygame.Rect(968, y0, 298, h)
                    vis = r.clip(self.opt_area)
                    if action is None:
                        self.text(label, (970, y0 + 5), "s", GOLD, 294)
                    else:
                        hot = vis.collidepoint(self.mpos()) if not SHOTS else False
                        box(self.screen, (70, 62, 48) if on else (58, 53, 46) if hot else (46, 42, 37), r, border_radius=5)
                        box(self.screen, GOLD if on else (90, 84, 72), r, 1, border_radius=5)
                        for k, l in enumerate(self.wrap(label, "s", 286)[:4]):
                            self.text(l, (r.x + 7, r.y + 5 + k * 17), "s", INK, 288)
                        if vis.h > 8:
                            self.zones.append((vis, action))
                    if card is not None and vis.h > 8:
                        self.zones.append((vis, ("hover", card, pm)))
                y0 += h + 2
            self.screen.set_clip(clip)
            if total > bottom - yy:
                bar = max(20, (bottom - yy) * (bottom - yy) // total)
                box(self.screen, GOLD, (1268, yy + (bottom - yy - bar) * self.oscroll // max(1, total - (bottom - yy)), 4, bar), border_radius=2)
            yy = bottom + 2
            for l in plan:
                self.text(l, (970, yy), "xs", GOLD)
                yy += 13
            if d["multi"]:
                words = ("Send them (Enter)", "Nobody attacks (Enter)") if d["kind"] == "attackers" else ("At the Icon (Enter)", "Nobody at it (Enter)") if d["kind"] == "at_icon" else ("Bottom these (Enter)", "Keep them all on top (Enter)")
                way = d["kind"] in ("attackers", "at_icon") and self.can_go_back()
                every = d["kind"] in ("attackers", "at_icon") and len(d["options"]) > 2       # 0.4.27: fourteen presses for a last stand was thirteen too many
                self.rows_at.append((("confirm",), None, 0, None, None))
                if every:
                    self.rows_at.append((("every",), None, 0, None, None))
                if way:
                    self.rows_at.append((("back",), None, 0, None, None))
                w = 298 - (80 if way else 0) - (76 if every else 0)
                word = words[0] if self.multi else words[1]
                self.button((968, yy, w, 30), word.replace(" (Enter)", "") if way and every else word, ("confirm",), on=True, font="s" if way or every else "m")
                if every:
                    self.button((968 + w + 6, yy, 70, 30), "None (A)" if len(self.multi) == len(d["options"]) else "All (A)", ("every",), font="s")
                if way:
                    self.button((1192, yy, 74, 30), "Go back", ("back",), font="s")
                yy += 36
            if pinned:
                w = (298 - 6 * (len(pinned) - 1)) // len(pinned)
                for k, (i, o) in enumerate(pinned):
                    self.rows_at.append((("opt", i), None, 0, None, None))
                    self.button((968 + k * (w + 6), yy, w, 30), "Fight (F)" if o["tag"] == "fight" else "End the turn (E)", ("opt", i), on=True, font="s")
                yy += 34
            if back:
                self.rows_at.append((("back",), None, 0, None, None))
                self.button((968, yy, 298, 30), back, ("back",), font="s")
                yy += 34
        elif self.acting:
            self.text(C.many("%s is playing" % g.p[g.turn if not g.p[g.turn].human else foe].name), (970, yy), "m", GOLD, 296)
            yy += 28
            for l in self.step[-14:]:
                for q in self.wrap(l, "s", 294):
                    if yy < 350:
                        self.text(q, (970, yy), "s", INK)
                        yy += 17
            self.button((968, 360, 298, 34), "Skip ahead (Space)", ("skip",), on=True, font="m")
            yy = 400
        else:
            self.text("Waiting on the other seat.", (970, yy), "m", DIM)
        ly = max(yy + 8, 440)
        rule(self.screen, (90, 84, 72), (968, ly), (1266, ly))
        lines = []
        for l in g.log[-400:]:
            lines += self.wrap(l, "xs", 296) if l else [""]
        # the picture of the card you point at lies under the newest lines of the log; while the rival plays, the log has the room to itself
        mx = self.mpos()[0] if not SHOTS else 500
        shown = self.hover is not None and mx < 955 and not self.acting and not (g.over and not self.look)
        maxl = ((484 if shown else 706) - ly) // 13
        self.lscroll = max(0, min(self.lscroll, max(0, len(lines) - maxl)))
        if self.lscroll:
            lines = lines[:len(lines) - self.lscroll]
        self.log_area = pygame.Rect(960, ly, 314, 714 - ly)
        for i, l in enumerate(lines[-maxl:]):
            self.text(l, (970, ly + 5 + i * 13), "xs", GOLD if l.startswith("---") else INK)
        if g.pending is not None and g.p[g.pending["pid"]].human and self.curtain is None and not SHOTS and self.deaf_now():
            self.screen.veil((960, 6, 314, 708), (0, 0, 0, 110))     # Duet: the short deaf moment gave no sign; the whole panel dims while it lasts
        self.draw_floats()
        if g.over and self.floats:
            self.page_at = pygame.time.get_ticks()           # the last blow is seen first; then the end page, and it is new then
        # the card you point at
        if g.over and not self.look and not self.floats:
            self.draw_end()
        elif self.hover is not None:
            my = self.mpos()[1] if not SHOTS else 600
            low = mx < 950 and 184 <= my < 372
            self.reader(self.hover, 374 if low else 186, self.hover_perm, self.hover_spot, 168 if low else 186, not shown)      # pointing at the middle strip: below it, else on it
            if shown:
                self.picture(self.hover, (965, 484, 304, 228))
                box(self.screen, self.colour_of(self.hover), (965, 484, 304, 228), 2)

    def citadel_line(self, me, x, y):
        """What The Citadel Stands still wants, once most of it is there (0.4.26 by hand: every piece was down, and nothing said that Wenna still had to hit for 3)."""
        want = X.citadel_missing(self.g, me)
        if self.g.over or not want or len(want) > 4 or any("lost for good" in w for w in want):
            return
        self.text("The Citadel Stands still wants: " + ", ".join(want), (x, y), "xs", GOLD if len(want) < 3 else DIM, 640 if X.side_notes(self.g, self.viewer, 1 - me) else 940 - x)

    def side_line(self, q, x, y):
        """Resources that wait, a top card that lies open, the weather: in small letters. From x to the right for you, ending at x for the rival."""
        got = X.side_notes(self.g, self.viewer, q)
        wide = lambda l: self.f["xs"].size(l)[0] + 14
        room = (504 if not self.hot else 652) - x if q == self.viewer else 840
        while got and sum(wide(l) for l, _ in got) > room and len(got) > 1:
            got = got[:-1]
        if q != self.viewer:
            x = max(100, x - sum(wide(l) for l, _ in got))
        for l, c in got:
            self.text(l, (x, y), "xs", GOLD, room)
            if c is not None:
                self.zones.append((pygame.Rect(x, y, min(room, wide(l) - 14), 13), ("hover", c, None)))
            x += wide(l)

    def fight_lines(self, d):
        """What stands to happen, under a question asked in the middle of a fight."""
        g = self.g
        if d["kind"] == "block":
            return X.block_notes(g, d["pid"])
        if d["kind"] == "debt":
            return X.debt_notes(g, d["pid"])
        if d["kind"] == "respond" and g.phase == "fight":
            if g.blocks_set or g.turn == d["pid"]:           # 0.4.16: the defender is asked too, and sees the same lines
                return X.blows(g)
            return X.block_notes(g, d["pid"])
        return []

    # ---------- doing ----------
    def start(self, seed=None, tips=None):
        self.tips, self.tip_now = tips, None
        self.curtain = None                              # Duet, GEM-580: a "Pass the screen" page left over from a two-player game
        self.in_story = False
        if self.telling:
            return self.begin_story()
        p = self.pick
        you, rival = self.deck(p["you"]), self.deck(p["rival"])
        names = seat_names(C.deck_name(you), C.deck_name(rival))
        if seed is None:
            seed = int(sys.argv[sys.argv.index("--seed") + 1]) if "--seed" in sys.argv else int.from_bytes(os.urandom(3), "big")
        self.g = E.Game(you, rival, names=names, humans=(True, self.hot), seed=seed, difficulty=p["diff"], dice=p["dice"],
                        cards=self.cards, factions=self.fac)
        self.sit_down()

    def sit_down(self, viewer=0):
        """A game is on the table: a new one, or one picked up again."""
        self.stage, self.viewer = "table", viewer
        self.multi, self.since, self.step, self.lit = set(), {}, [], set()
        self.sub, self.oscroll, self.lscroll = None, 0, 0
        self.look = self.recap = self.acting = False
        if not self.in_story:
            self.waiting = None
        self.note = ""
        self.run_bots()

    def resume(self):
        d = self.waiting
        g, why = S.rebuild(d, self.cards, self.fac)
        if g is None:
            self.note = why
            self.waiting = None
            return
        self.g, self.hot, self.in_story, self.telling = g, all(p.human for p in g.p), False, False
        x = d.get("view") or {}
        self.pick = {"diff": g.difficulty, "dice": g.dice, "you": x.get("you"), "rival": x.get("rival")}
        self.quick = bool(x.get("quick"))
        self.tips, self.tip_now = (list(x["tips"]) if isinstance(x.get("tips"), list) else None), None
        self.curtain = None
        self.sit_down(x.get("viewer", 0))
        self.since = {int(k): v for k, v in (x.get("since") or {}).items()}
        if g.pending is not None and g.pending["kind"] == "attackers" and g.p[g.pending["pid"]].human and g.answers:
            was = S.back_to(g, len(g.answers) - 1, self.cards, self.fac)      # left with Fight pressed: the way back is still there (0.4.26 by hand)
            if was.pending is not None and was.pending["kind"] == "main" and was.pending["pid"] == g.pending["pid"]:
                self.mark = (g, len(g.answers) - 1, g.pending["pid"], self.unseen(was, g.pending["pid"]))
        if self.hot and g.pending is not None:
            self.curtain = g.pending["pid"]                  # whoever sits down first may not be whose cards these are

    kept = True

    def keep(self):
        """After every answer: the game as it stands goes to the disk. A finished one is taken off it."""
        g = self.g
        if SHOTS or g is None:
            return
        name = "story_table" if self.in_story else "table"   # a chapter's game and a game of its own are kept side by side
        if g.over and not self.in_story:
            S.clear()
            self.kept = True
        else:                                                # a chapter that is over stays until its page is turned: leaving at the end page must not lose the win
            view = {"you": self.pick.get("you"), "rival": self.pick.get("rival"), "quick": self.quick, "viewer": self.viewer, "since": self.since}
            if self.tips is not None:
                view["tips"] = self.tips
            if self.in_story:
                view["chapter"] = [self.story.s["seed"], self.story.s["at"], self.story.s["tries"]]
            self.kept = S.save(g, {"view": view}, name)

    STEP_MS = 650                                            # the rival's turn: this long between steps, and a little more for a long line

    def run_bots(self):
        """The rival's answers: all at once, or handed to tick() a step at a time."""
        g = self.g
        self.multi = set()
        if g.pending is not None and not g.p[g.pending["pid"]].human and not self.quick and not SHOTS:
            if not self.acting:
                self.acting, self.step, self.lit = True, [], set()
                self.next_at = pygame.time.get_ticks() + 250
            self.keep()
            return
        while g.pending is not None and not g.p[g.pending["pid"]].human:
            g.answer(B.choose(g))
        self.bots_done()

    def bots_done(self):
        g = self.g
        self.acting, self.lit = False, set()
        if g.over:
            self.fresh = [] if SHOTS else WALL.note_game(g, "story" if self.tips is not None else self.pick.get("diff"), self.story.s["at"] if self.in_story and self.story is not None else None)
            self.page_at = pygame.time.get_ticks()           # the end page is new: an Enter meant for the last question must not turn it unread
        if g.pending is not None and self.hot and g.pending["pid"] != self.viewer:
            self.curtain = g.pending["pid"]
        self.multi = set()
        self.keep()

    def tick(self):
        """One step of the rival's turn, when its moment has come. It waits while a page is open."""
        g = self.g
        if not self.acting or g is None or self.ask_quit or self.help or self.recap or pygame.time.get_ticks() < self.next_at:
            return
        was = len(g.log)
        before = {x.uid: (x.tapped, x.att, x.rust, x.damage, x.ctrl) for x in g.board}
        while g.pending is not None and not g.p[g.pending["pid"]].human:
            g.answer(B.choose(g))
            if any(g.log[was:]):
                break
        self.step = (self.step + [l for l in g.log[was:] if l])[-14:]
        said = " ".join(g.log[was:])
        self.lit = {x.uid for x in g.board if x.kind != "Site" and (x.uid not in before or (before[x.uid] != (x.tapped, x.att, x.rust, x.damage, x.ctrl) and x.name in said))}
        self.next_at = pygame.time.get_ticks() + self.STEP_MS + min(900, 6 * len(said))
        if g.pending is None or g.p[g.pending["pid"]].human:
            self.bots_done()
        else:
            self.keep()

    def skip(self):
        g = self.g
        while self.acting and g.pending is not None and not g.p[g.pending["pid"]].human:
            g.answer(B.choose(g))
        self.bots_done()

    END_GUARD_MS = 900                                       # how long End the turn is deaf after your new turn appears
    ASK_GUARD_MS = 450                                       # how long every answer button is deaf after the question changes

    def note_ask(self):
        """Called as the table is drawn: remember when this question first showed."""
        g = self.g
        if g is None or g.pending is None:
            return
        d = g.pending
        key = (g.turn_no, d["pid"], d["kind"], d["prompt"], tuple(o["label"] for o in d["options"]))
        if getattr(self, "_ask_key", None) != key:
            self._ask_key, self._ask_at = key, pygame.time.get_ticks()

    def too_soon_to_answer(self):
        """Duet GEM-349 round three: the second half of a double click must not answer the next question
        (Fight then Nobody attacks; Send them then End the turn)."""
        self.note_ask()
        return self.deaf_now()

    FIGHT_GUARD_MS = 900                                     # Fight and Send them: the next button sits in the same place, so wait longer

    def deaf_now(self):
        """True while a click on an answer would be ignored. The list is drawn dimmed for exactly this long."""
        if not self.ASK_GUARD_MS:
            return False
        now = pygame.time.get_ticks()                        # deaf after the question changed, and after any answer of yours
        return (now - getattr(self, "_ask_at", -10 ** 9) < self.ASK_GUARD_MS
                or now - getattr(self, "_answered_at", -10 ** 9) < getattr(self, "_answer_guard", self.ASK_GUARD_MS))

    def note_turn(self):
        """Called as the table is drawn: remember when this seat's turn first showed."""
        g = self.g
        if g is None or g.pending is None:
            return
        key = (g.turn_no, g.pending["pid"])
        if g.pending["kind"] == "main" and g.p[g.pending["pid"]].human and getattr(self, "_turn_key", None) != key:
            self._turn_key, self._turn_at = key, pygame.time.get_ticks()

    def unseen(self, g, pid):
        """What would have changed if anything had been shown or thrown since: the dice, both decks, the other hand."""
        return hash(g.rng.getstate()), [len(p.deck) for p in g.p], [len(p.discard) for p in g.p], len(g.p[1 - pid].hand)

    def coach_line(self):
        """The tip for this question, or None. One a question, and each of them once a game."""
        g = self.g
        if self.tips is None or g is None or g.pending is None or not g.p[g.pending["pid"]].human or self.sub is not None:
            return None
        at = (id(g), len(g.answers))
        if self.tip_now is None or self.tip_now[0] != at:
            t = K.tip(g, g.pending["pid"], self.tips)
            self.tip_now = (at, t[1] if t else None)
            if t:
                self.tips.append(t[0])
        return self.tip_now[1]

    def draw_tip(self, yy):
        words = self.coach_line()
        if not words:
            return yy
        lines = self.wrap(words, "s", 280)
        h = 24 + 17 * len(lines)
        box(self.screen, (50, 56, 42), (966, yy + 2, 302, h), border_radius=4)
        box(self.screen, GREEN, (966, yy + 2, 3, h))
        self.text(K.VOICE, (976, yy + 5), "xs", GREEN)
        self.button((1180, yy + 4, 84, 16), "No more tips", ("tips_off",), font="xs")
        for i, l in enumerate(lines):
            self.text(l, (976, yy + 21 + 17 * i), "s", INK)
        return yy + h + 6

    def first_game(self):
        """One press: a friendly deal with a short tip the first time each thing comes up (0.4.26)."""
        f = K.FIRST
        self.hot = self.telling = False
        self.side = {"you": False, "rival": False}
        self.pick.update(diff=f["diff"], dice=f["dice"], you=f["you"], rival=f["rival"])
        self.start(seed=None if "--seed" in sys.argv else random.choice(K.SEEDS), tips=[])

    def can_go_back(self):
        """The words for taking the last step back, or None. Only while nothing has happened yet: Fight pressed and nobody sent,
        or a card played and its target not named. The other side hasn't been asked, and no card or die has been seen (Dexter, 0.4.19 by hand)."""
        g = self.g
        if self.last_block() is not None:
            return "Back to your last block"
        if self.nobody_went() is not None:
            return "Back to who attacks"
        m = getattr(self, "mark", None)
        if g is None or g.pending is None or not m or m[0] is not g or m[2] != g.pending["pid"] or self.unseen(g, m[2]) != m[3]:
            return None
        if g.pending["kind"] == "attackers" and len(g.answers) == m[1] + 1:
            return "Back to your Main step"
        if g.pending["kind"] == "at_icon":                   # they have been picked, and nobody over there has been asked yet
            return "Back to your Main step"
        if g.pending["kind"] == "x" and len(g.answers) == m[1] + 1:      # 0.4.25: Overload asked for X, and there was no way back
            return "Take the card back"
        return "Take the card back" if g.naming else None

    @staticmethod
    def stand_word(pl):
        """What the bar says of a Citadel. One that was Standing and has lost a piece since is broken (0.4.31 by hand: I'd just burned a Relic,
        the log said it was no longer complete, and the bar went on saying it stood)."""
        if pl.complete:
            return "STANDING" if pl.standing else "COMPLETE"
        return "BROKEN" if pl.standing else ""

    def last_block(self):
        """The block you answered just before this question, while it can still be chosen again, or None. Only if nobody has been asked in between
        and nothing has been drawn or thrown (0.4.31 by hand: one wrong press lost me Ledger Moss, and there was no way back)."""
        g = self.g
        if g is None or g.pending is None or g.pending["kind"] not in ("block", "respond") or not self.block_marks:
            return None
        was, n, pid, seen = self.block_marks[-1]
        return n if was is g and pid == g.pending["pid"] and len(g.answers) == n + 1 and self.unseen(g, pid) == seen else None

    def nobody_went(self):
        """Where "who attacks?" was answered with nobody just before this question, or None. Nothing has happened since: the other side
        wasn't asked and no card has been seen (0.4.33 by hand: I pressed it with nobody picked, and a fight I'd have won was over)."""
        g, m = self.g, self.stayed
        return m[1] if g is not None and m and m[0] is g and g.pending is not None and g.pending["kind"] == "main" and g.pending["pid"] == m[2] and len(g.answers) == m[1] + 1 and self.unseen(g, m[2]) == m[3] else None

    def go_back(self):
        if not self.can_go_back():
            return
        g, n = self.g, self.last_block()
        if n is None:
            n = self.nobody_went()
            n, self.stayed = self.mark[1] if n is None else n, None
        else:
            self.block_marks.pop()
        self.g, self.mark = S.back_to(g, n, self.cards, self.fac), None
        self.block_marks = [(self.g,) + m[1:] for m in self.block_marks if m[0] is g]
        self._answered_at, self._answer_guard = pygame.time.get_ticks(), self.ASK_GUARD_MS
        self.sub, self.oscroll, self.lscroll, self.multi, self.tip = None, 0, 0, set(), None
        self.keep()

    def forgot(self, g):
        """The first press of End with a Site still to play, or nothing cast: say so in the list and wait for a second press."""
        now, turn = pygame.time.get_ticks(), (id(g), g.turn_no)
        if self.told_once[0] == turn:
            return now - self.told_once[1] < self.ASK_GUARD_MS        # the second half of a double click is not a second thought
        words = X.left_undone(g, g.pending["pid"])
        if not words:
            return False
        self.told_once = (turn, now)
        self.tip = (len(g.log), g.pending, words + " Press End once more to end the turn.")
        return True

    def too_soon_to_end(self, i):
        g = self.g
        d = g.pending
        if d["kind"] != "main" or i >= len(d["options"]) or d["options"][i].get("tag") != "end":
            return False
        self.note_turn()
        return pygame.time.get_ticks() - getattr(self, "_turn_at", -10 ** 9) < self.END_GUARD_MS

    def click(self, action):
        g = self.g
        self.zones = []                                      # drawn again before the next click is read: two in one frame can't act on an old picture
        if self.help or action[0] == "help":
            self.help = not self.help
        elif self.recap or action[0] == "recap":
            self.recap = not self.recap
        elif action[0].startswith("b_"):
            self.builder_click(action)
        elif action[0] == "leave":
            if g is not None and g.over:
                self.stage, self.g, self.in_story = "welcome", None, False
            else:
                self.ask_quit = True
        elif action[0] == "pace":
            self.quick = not self.quick
            if self.quick and self.acting:
                self.skip()
        elif action[0] == "skip" and self.acting:
            self.skip()
        elif action[0] == "look":
            self.look = not self.look
        elif action[0] == "redeal":
            self.start()
        elif action[0] == "resume" and self.waiting is not None:
            self.resume()
        elif action[0] == "wall":
            self.wall, self.stage = WALL.load(), "wall"
        elif action[0] == "other_table":
            self.switch = True
        elif action[0] == "builder":
            self.open_builder()
        elif action[0] == "pick":
            self.pick[action[1]] = action[2]
        elif action[0] == "hot":
            self.hot = not self.hot
        elif action[0] == "side":
            self.side[action[1]] = action[2]
            if self.pick[action[1]] not in self.deck_keys(action[2]):
                self.pick[action[1]] = None                  # what was picked is no longer in the list
        elif action[0] == "what":
            self.hot, self.telling, self.what_said = action[1] == "two", action[1] == "story", True
            if self.telling and self.pick["you"] not in self.deck_keys(False):
                self.pick["you"] = None                      # the story is walked with one faction
        elif action[0] == "turn" and self.stage == "story":
            self.turn_page(action[1])
        elif action[0] == "story_on" and self.in_story and g is not None and g.over:
            if pygame.time.get_ticks() - self.page_at >= 2 * self.PAGE_GUARD_MS:
                self.story_result()
        elif action[0] == "story_go" and self.told is not None:
            self.go_on_with_story()
        elif action[0] == "story_log":
            self.recap = True
        elif action[0] == "start":
            self.start()
        elif action[0] == "uncurtain":
            self.viewer, self.curtain = self.curtain, None
        elif action[0] == "again":
            self.stage, self.g, self.in_story = "welcome", None, False
        elif action[0] == "first":
            self.first_game()
        elif action[0] == "tips_off":
            self.tips = None
        elif action[0] == "more":
            self.page[action[1]] = self.page.get(action[1], 0) + 1
        elif action[0] == "sub":
            self.sub, self.oscroll = action[1], 0
        elif action[0] == "rscroll":
            self.rscroll[action[1]] = max(0, self.rscroll.get(action[1], 0) + action[2])
        elif action[0] == "quit_yes":
            self.keep()
            self.ask_quit, self.stage, self.g, self.acting, self.in_story = False, "welcome", None, False, False
            self.waiting = S.peek()
        elif action[0] == "back" and g and g.pending:
            if not self.too_soon_to_answer():
                self.go_back()
        elif action[0] == "every" and g and g.pending and g.pending["kind"] in ("attackers", "at_icon"):
            self.multi = set() if len(self.multi) == len(g.pending["options"]) else set(range(len(g.pending["options"])))
        elif action[0] == "quit_no":
            self.ask_quit = False
        elif action[0] in ("opt", "sure", "confirm") and g and g.pending and self.too_soon_to_answer():
            pass
        elif action[0] in ("opt", "sure") and g and g.pending:
            if g.pending["multi"]:
                self.multi ^= {action[1]}
            elif action[0] == "opt" and action[1] < len(g.pending["options"]) and ("(you hold nothing" in g.pending["options"][action[1]]["label"]
                                                                                  or X.ends_you(g, g.pending["pid"], g.pending["options"][action[1]])):
                self.sub, self.oscroll = ("sure", action[1]), 0
            elif self.too_soon_to_end(action[1]):
                pass                                         # Duet GEM-349: a double click on End must not play the next turn away
            elif action[1] < len(g.pending["options"]) and g.pending["options"][action[1]].get("tag") == "end" and self.forgot(g):
                pass                                         # 0.4.24: said once a turn, and the next press ends it
            else:
                if action[1] >= len(g.pending["options"]):
                    return
                tag = g.pending["options"][action[1]].get("tag")
                if tag == "end":
                    self.since[g.pending["pid"]] = len(g.log)
                if g.pending["kind"] in ("main", "respond"):     # where "Take the card back" would go back to: the question the card was played from (NetRunner, 0.4.20: from Main it took the whole fight back, blocks seen)
                    self.mark = (g, len(g.answers), g.pending["pid"], self.unseen(g, g.pending["pid"]))
                if g.pending["kind"] == "block":
                    self.block_marks = [m for m in self.block_marks if m[0] is g and m[1] < len(g.answers)] + [(g, len(g.answers), g.pending["pid"], self.unseen(g, g.pending["pid"]))]
                g.answer(action[1])
                self._answered_at = pygame.time.get_ticks()
                self._answer_guard = self.FIGHT_GUARD_MS if tag == "fight" else self.ASK_GUARD_MS
                self.sub, self.oscroll, self.lscroll = None, 0, 0
                self.run_bots()
        elif action[0] == "confirm" and g and g.pending and g.pending["multi"]:
            was = g.pending["kind"]
            self.stayed = (g, len(g.answers), g.pending["pid"], self.unseen(g, g.pending["pid"])) if was == "attackers" and not self.multi else None
            g.answer(sorted(self.multi))
            self._answered_at = pygame.time.get_ticks()
            self._answer_guard = self.FIGHT_GUARD_MS if was == "attackers" else self.ASK_GUARD_MS
            self.sub, self.oscroll, self.lscroll = None, 0, 0
            self.run_bots()

    def resolve(self, pos):
        """What a click at pos does: the topmost thing drawn there. None if nothing."""
        for r, a in reversed(self.zones):                    # what was drawn last is on top, and is clicked first
            if a[0] != "hover" and r.collidepoint(pos):
                if self.ask_quit and a[0] not in ("quit_yes", "quit_no"):
                    continue
                return a
        return None

    def press(self, pos):
        """A click at a place on the table."""
        if self.help or self.recap:                          # a page is open: a click anywhere closes it
            self.help = self.recap = False
            self.zones = []
            return
        hit = self.resolve(pos)
        if hit is not None:
            self.click(hit)
        elif self.g is not None and self.g.pending is not None and not self.ask_quit and self.curtain is None:
            pm = next((a[2] for r, a in reversed(self.zones) if a[0] == "hover" and r.collidepoint(pos) and len(a) > 2 and a[2] is not None), None)
            words = X.why_still(self.g, self.g.pending["pid"], pm) if pm is not None and self.g.p[self.g.pending["pid"]].human else ""
            self.tip = (len(self.g.log), self.g.pending, words) if words else None

    switch = False                                           # the player asked for the other table

    def loop(self):
        while not self.switch:
            for ev in pygame.event.get():
                if ev.type == pygame.QUIT:
                    if self.stage == "table" and self.g is not None and not self.g.over and not self.ask_quit and not self.kept:
                        self.ask_quit = True                 # the window's X asks when the game could not be kept
                        continue
                    self.keep()
                    return
                if ev.type == pygame.MOUSEWHEEL and self.stage == "builder":
                    self.b["scroll"] -= ev.y * 3
                if ev.type == pygame.KEYDOWN and self.stage == "builder" and ev.key in (pygame.K_DOWN, pygame.K_UP, pygame.K_PAGEDOWN, pygame.K_PAGEUP):
                    self.b["scroll"] += {pygame.K_DOWN: 1, pygame.K_UP: -1, pygame.K_PAGEDOWN: 20, pygame.K_PAGEUP: -20}[ev.key]
                if ev.type == pygame.KEYDOWN:
                    if ev.key == pygame.K_F11:
                        try:
                            self.full = not self.full
                            self.win = pygame.display.set_mode((0, 0), pygame.FULLSCREEN) if self.full else pygame.display.set_mode(self.size0, pygame.RESIZABLE)
                        except pygame.error:
                            self.full = False
                            self.win = pygame.display.set_mode(self.size0, pygame.RESIZABLE)
                    if self.key_move(ev.key):
                        continue
                    if self.stage == "table" and self.g is not None and not self.help and not self.ask_quit:
                        if ev.key == pygame.K_l and self.curtain is None:
                            self.recap = not self.recap
                        elif ev.key == pygame.K_p:
                            self.click(("pace",))
                        elif ev.key == pygame.K_a:
                            self.click(("every",))
                        elif ev.key == pygame.K_m:
                            self.still = not self.still
                        elif ev.key == pygame.K_SPACE and self.acting and not self.recap:
                            self.click(("skip",))
                    if ev.key == pygame.K_F1:
                        self.help = not self.help
                    elif ev.key == pygame.K_ESCAPE:
                        if self.help or self.recap:
                            self.help = self.recap = False
                        elif self.ask_quit:
                            self.ask_quit = False
                        elif self.stage == "table" and self.sub is not None:
                            self.sub = None                  # an open list closes first; only then does Esc mean the game
                        elif self.stage == "table" and self.g is not None and not self.g.over:
                            self.ask_quit = True             # a slip of the key must not throw the game away
                        elif self.stage in ("table", "builder", "story", "wall"):
                            self.stage, self.g, self.in_story = "welcome", None, False
                        else:
                            return
                    if self.stage == "welcome" and ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER) and not self.help and self.ready_to_deal():
                        self.click(("start",))               # GEM-698: the lit button is what Enter presses
                        continue
                    if self.stage == "story" and ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER) and not self.help and not self.recap and len(self.story.page()["opts"]) == 1:
                        self.click(("turn", 0))
                        continue
                    if self.in_story and self.g is not None and self.g.over and not self.look and not self.help and ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                        self.click(("story_on",))
                        continue
                if ev.type == pygame.MOUSEWHEEL and self.stage == "table":
                    pos = self.mpos()
                    row = next((q for q, r in self.rrow.items() if r.collidepoint(pos)), None)
                    if row is not None:
                        self.rscroll[row] = max(0, self.rscroll.get(row, 0) - ev.y)
                    elif getattr(self, "log_area", None) and self.log_area.collidepoint(pos):
                        self.lscroll += ev.y * 3
                    elif pos[0] >= 960:
                        self.oscroll -= ev.y * 30
                if ev.type == pygame.KEYDOWN and self.stage == "table" and self.g is not None and self.g.pending is not None and not self.help and not self.ask_quit and not self.recap \
                        and self.curtain is None and self.g.p[self.g.pending["pid"]].human:
                    d = self.g.pending
                    tag = {pygame.K_e: "end", pygame.K_f: "fight"}.get(ev.key)
                    if tag and d["kind"] == "main":
                        i = next((i for i, o in enumerate(d["options"]) if o.get("tag") == tag), None)
                        if i is not None:
                            self.click(("opt", i))
                    elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER) and d["multi"]:
                        self.click(("confirm",))
                    elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER) and self.quiet(d) is not None and not isinstance(self.sub, (tuple, list)):
                        self.click(("opt", self.quiet(d)))
                    elif ev.key == pygame.K_PAGEUP:
                        self.lscroll += 10
                    elif ev.key == pygame.K_PAGEDOWN:
                        self.lscroll -= 10
                if ev.type == pygame.MOUSEMOTION and ev.rel != (0, 0) or ev.type == pygame.MOUSEBUTTONDOWN:
                    self.key_at = None                          # the mouse took over
                if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                    self.press(self.to_table(ev.pos))
            self.tick()
            self.hover = self.hover_perm = self.hover_spot = None
            pos = self.mpos()
            for r, a in self.zones:
                if a[0] == "hover" and r.collidepoint(pos):
                    self.hover, self.hover_perm, self.hover_spot = a[1], (a[2] if len(a) > 2 else None), (a[3] if len(a) > 3 else None)
            at = next((q for q in self.rows_at if q[0] == self.lit_action()), None) if self.key_at is not None else None
            if at is not None and at[3] is not None:         # the lit line's card is there to read
                self.hover, self.hover_perm, self.hover_spot = at[3], at[4], None
            self.note_ask()
            self.note_turn()
            self.draw()
            self.clock.tick(60 if self.busy() else 30)


def shots(app, out):
    """Every kind of screen, drawn with no window."""
    os.makedirs(out, exist_ok=True)
    n = [0]

    def snap(name):
        app.draw()
        n[0] += 1
        pygame.image.save(app.screen.surf, os.path.join(out, "%02d_%s.jpg" % (n[0], name)))

    snap("welcome")
    app.open_builder("Glass")
    snap("builder_glass")
    app.builder_click(("b_slot", "chief"))
    snap("builder_choose_chief")
    legends = [c for c in app.builder_pool()]
    app.builder_click(("b_card", legends[-1]["id"]))
    app.builder_click(("b_out", app.b["deck"]["main"][0]))
    app.builder_click(("b_fill",))
    app.hover = app.cards[app.b["deck"]["citadel"]["chief"]]
    snap("builder_edited")
    app.hover = None
    app.stage = "welcome"
    keys = sorted(k for k in app.decks if not k.startswith("my-"))
    app.pick.update(diff="thick", dice="game")
    snap("welcome_dice")
    app.pick.update(you=keys[1 % len(keys)], rival=keys[3 % len(keys)])
    snap("welcome_citadels")
    app.waiting = {"names": ["The Lens", "Weirborn"], "round": 6, "life": [22, 17], "humans": [True, False]}
    snap("welcome_go_on")
    app.waiting = None
    seen = set()

    def play(you, rival, seed, want):
        """Bots play it; the first sight of each kind of question in `want` is drawn."""
        app.pick.update(you=you, rival=rival)
        fa, fb = C.deck_name(app.deck(you)), C.deck_name(app.deck(rival))
        g = app.g = E.Game(app.decks[you], app.decks[rival], names=seat_names(fa, fb), humans=(True, False), seed=seed, cards=app.cards, factions=app.fac)
        app.sit_down()
        while g.pending is not None and not (want and want <= seen):        # drawn all it was for: the rest of the game is only waiting (0.4.33)
            d = g.pending
            pick = B.choose(g)
            if g.p[d["pid"]].human:
                key = d["kind"] if d["kind"] != "main" else "main_r%d" % g.round_no()
                if d["kind"] == "main" and "the_rival_is_about_to_win" in want and g.p[1].standing and g.stands(1):
                    key = "the_rival_is_about_to_win"
                if d["kind"] == "main" and "before_the_turn_ends" in want and X.left_undone(g, d["pid"]).startswith("You can still play") and g.round_no() > 4:
                    key = "before_the_turn_ends"
                    app.tip = (len(g.log), d, X.left_undone(g, d["pid"]) + " Press End once more to end the turn.")
                if d["kind"] == "respond" and g.blocks_set and any(x.blocking is not None for x in g.board):
                    key = "blocks_are_set" if g.turn == d["pid"] else "blocks_are_set_you_defend"
                big = d["kind"] not in ("attackers", "block") or len([x for x in g.board if x.kind != "Site"]) > 12
                if key in want and key not in seen and big and (d["kind"] != "attackers" or pick):
                    seen.add(key)
                    if d["kind"] == "main" and g.p[0].hand:
                        dull = [c for c in g.p[0].hand if X.why_not(g, 0, app.cards[c])] or g.p[0].hand
                        app.hover, app.hover_spot = app.cards[dull[-1]], ("hand", None)
                    elif d["kind"] == "block":
                        app.hover_perm = max(g.survivors(0), key=lambda x: len(g.stat_parts(x)), default=None)
                        app.hover = app.hover_perm.card if app.hover_perm else None
                    if d["kind"] == "attackers":
                        app.multi = set(pick)
                    snap(key)
                    app.hover = app.hover_perm = app.hover_spot = None
                    app.multi = set()
                    if key == "main_r7":
                        app.since = {0: max([i for i, l in enumerate(g.log) if l.startswith("---")][-3:-1] or [0])}
                        app.recap = True
                        snap("since_your_last_turn")
                        app.recap, app.ask_quit = False, True
                        snap("leave")
                        app.ask_quit = False
                g.answer(pick)
            elif "rival_step" in want and "rival_step" not in seen and g.round_no() >= 5 and g.phase == "main":
                seen.add("rival_step")
                app.acting, app.step, was = True, [], len(g.log)
                before = {x.uid for x in g.board}
                while g.pending is not None and not g.p[g.pending["pid"]].human and len(app.step) < 3:
                    g.answer(B.choose(g))
                    app.step = [l for l in g.log[was:] if l]
                app.lit = {x.uid for x in g.board if x.uid not in before and x.kind != "Site"}
                snap("rival_step")
                app.acting = False
            else:
                g.answer(pick)
        return g

    B.PEEK_HOME = False                                      # the bots no longer look at a hand for nothing (0.4.31): here they do, for the picture
    play(keys[1], keys[3], 2026, {"yesno", "mulligan", "discard", "main_r1", "main_r4", "look", "target", "attackers", "respond"})
    B.PEEK_HOME = True
    play(keys[5], keys[7 % len(keys)], 11, {"block", "blocks_are_set", "main_r7", "rival_step", "attackers", "scrounge", "dig"})
    play(keys[0], keys[2], 12, {"block", "blocks_are_set", "counter", "main_r7", "rival_step"})
    for seed in range(20, 60):                               # the defender's own question after blocks (0.4.16)
        if "blocks_are_set_you_defend" not in seen:
            play(keys[2], keys[5], seed, {"blocks_are_set_you_defend"})
    push = next(k for k in keys if app.decks[k]["faction"] == "Weirborn"), next(k for k in keys if app.decks[k]["faction"] == "The Choir")
    for seed in range(300, 340):                             # a game long enough for The Last Push (0.4.17)
        if "main_r15" not in seen:
            play(push[0], push[1], seed, {"main_r15"})
    play(push[1], push[0], 7, {"before_the_turn_ends"})      # said once, before a turn ends with a Site still to play (0.4.24)
    for seed in range(1, 60):                                # a Citadel that wins next turn, and what stops it (0.4.24)
        if "the_rival_is_about_to_win" not in seen:
            play("glow", "glass", seed, {"the_rival_is_about_to_win"})
    ends = set()
    for seed in range(40, 90):                               # an end page for two ways to win
        a, b = keys[seed % len(keys)], keys[(seed * 3 + 1) % len(keys)]
        if a == b:
            continue
        way = play(a, b, seed, set()).over["why"].split(":")[0]
        if way in ("The Citadel Stands", "Last One Standing") and way not in ends:
            ends.add(way)
            snap("end_" + way.lower().replace(" ", "_"))
        if len(ends) == 2:
            break
    app.look = True
    snap("end_the_table")
    app.look, app.g = False, None
    story_shots(app, snap)
    app.help = True
    snap("help")
    app.help = False
    pair_shots(app, snap)
    first_shots(app, snap)
    icon_shots(app, snap)
    wall_shots(app, snap)
    print("%d screens drawn to %s" % (n[0], out))


def first_shots(app, snap):
    """Your first game: three of its tips, what the Citadel still wants, a card they stopped, and the last word (0.4.26)."""
    app.first_game()
    want, seen = {"site": "first_game_a_site", "attackers": "first_game_who_attacks", "citadel": "first_game_the_slow_way_to_win", "stopped": "they_stopped_your_card"}, set()
    for seed in K.SEEDS + tuple(range(100, 130)):
        app.start(seed=seed, tips=[])
        g = app.g
        while g.pending is not None:
            app.coach_line()
            if app.tips and app.tips[-1] in want and app.tips[-1] not in seen and app.coach_line():
                seen.add(app.tips[-1])
                snap(want[app.tips[-1]])
            g.answer(B.choose(g))
        if "end" not in seen and g.over["winner"] == 0 and "Citadel Stands" in g.over["why"]:
            seen.add("end")
            snap("first_game_won")
        if len(seen) == 5:
            break
    app.tips, app.g, app.stage = None, None, "welcome"


def pair_shots(app, snap):
    """Two factions together, your own Stockpile cards, and the two questions of 0.4.25."""
    if len(app.pairs) < 2:
        return
    app.stage, app.telling, app.pick, app.side = "welcome", False, dict(app.pick, diff="thick", dice="game", you=None, rival=None), {"you": True, "rival": True}
    a, b = sorted(app.pairs)[0], sorted(app.pairs)[-1]
    app.pick.update(you=a, rival=b)
    snap("welcome_two_together")
    app.click(("builder",))
    snap("builder_two_together")
    app.click(("b_slot", "vault1"))
    snap("builder_choose_stockpile")
    app.click(("b_back",))
    want = [c["id"] for c in app.cards.values() if c["name"] in ("Overload", "Glow Leviathan")]
    d, got = app.deck("glow"), set()
    out = sorted({c for c in d["main"] if app.cards[c]["kind"] != "Site"})[:8]
    d = dict(d, main=[want[i % 2] if c in out else c for i, c in enumerate(d["main"])])
    for seed in range(1, 60):
        g = app.g = E.Game(d, app.deck(b), names=("The Changed", C.deck_name(app.deck(b))), humans=(True, False), seed=seed, cards=app.cards, factions=app.fac)
        app.sit_down()
        while g.pending is not None and len(got) < 2:
            o = g.pending["options"]
            if g.pending["pid"] == 0 and g.pending["kind"] == "main":
                i = next((i for i, q in enumerate(o) if q.get("tag") == "cast" and q["card"]["name"] == "Glow Leviathan"), None)
                if i is not None and "ends" not in got:
                    app.sub, was, g.p[0].rads = ("sure", i), g.p[0].rads, 6      # Rads for the picture's sake: as many as make it true
                    while not X.ends_you(g, 0, o[i]):
                        g.p[0].rads += 1
                    snap("a_card_that_would_lose_you_the_game")
                    app.sub, g.p[0].rads = None, was
                    got.add("ends")
                i = next((i for i, q in enumerate(o) if q["label"].startswith("Cast Overload")), None)
                if i is not None and "x" not in got and g.round_no() >= 5 and len(g.survivors(1)) >= 3:
                    g.answer(i)
                    if g.pending is not None and g.pending["kind"] == "x":
                        snap("how_much_is_x")
                        got.add("x")
                    continue
            g.answer(B.choose(g))
        if len(got) == 2:
            break
    lens = next((k for k in app.decks if app.decks[k]["faction"] == "The Lens" and not k.startswith("my-")), None)
    for seed in (1, 16) + tuple(range(2, 60)) if lens else ():      # the deals that show it first, and the rest in case they stop
        g = app.g = E.Game(app.deck(b), app.deck(lens), names=(C.deck_name(app.deck(b)), "The Lens"), humans=(True, False), seed=seed, cards=app.cards, factions=app.fac)
        app.sit_down()
        while g.pending is not None and len(got) < 4:
            d, pick = g.pending, B.choose(g)
            if d["pid"] == 0 and d["kind"] == "main" and "shut" not in got and g.round_no() >= 6 and g.stockpile_shut(0) and any(not v["used"] for v in g.p[0].vault):
                snap("your_stockpile_is_shut")
                got.add("shut")
            if d["pid"] == 0 and d["kind"] == "attackers" and pick and "shots" not in got and any("could fall to that" in l for l in X.attack_notes(g, 0, [d["options"][i]["uid"] for i in pick])):
                app.multi = set(pick)
                snap("what_can_hit_before_blocks")
                app.multi = set()
                got.add("shots")
            g.answer(pick)
        if len(got) == 4:
            break
    app.g, app.side = None, {"you": False, "rival": False}


def icon_shots(app, snap):
    """Going for an Icon, and somebody coming for yours (0.4.29)."""
    keys, got = sorted(k for k in app.decks if not k.startswith("my-")), set()
    app.tips, app.tip_now = None, None
    for seed in (901, 904, 913) + tuple(range(900, 960)):
        a, b = keys[seed % len(keys)], keys[(seed * 3 + 1) % len(keys)]
        if a == b or len(got) == 4:
            continue
        g = app.g = E.Game(app.decks[a], app.decks[b], names=seat_names(C.deck_name(app.decks[a]), C.deck_name(app.decks[b])), humans=(True, False), seed=seed, cards=app.cards, factions=app.fac)
        app.sit_down()
        while g.pending is not None:
            d = g.pending
            pick = B.choose(g)
            if d["pid"] == 0:
                key = {"at_icon": "who_goes_for_the_icon", "icon_hits": "your_icon_strikes_back"}.get(d["kind"])
                at = [x for x in g.board if x.attacking and x.at is not None and x.ctrl == 1]
                if d["kind"] == "block" and at and g.perm(d["options"][0]["attacker"]).at is not None:
                    key = "they_come_for_your_icon"
                if d["kind"] == "respond" and at and g.blocks_set:
                    key = "what_your_icon_takes"
                if key and key not in got and (d["kind"] != "at_icon" or len(d["options"]) > 3):
                    got.add(key)
                    app.multi = set(range(len(d["options"]) // 2 + 1)) if d["multi"] else set()
                    snap(key)
                    app.multi = set()
            g.answer(pick)
    app.g = None


def wall_shots(app, snap):
    """What you've won: some of it, made up for the picture (0.4.33)."""
    line = lambda i, me, how, **k: dict({"id": str(i), "me": [me], "won": True, "way": "Last One Standing", "life": 12, "round": 9, "set": how, "own": False}, **k)
    games = [line("%s%d" % (m, i), m, how) for m, how, n in (("Weirborn", "story", 4), ("Weirborn", "thick", 7), ("Raiders", "thick", 3), ("The Lens", "master", 1), ("The Choir", "story", 2)) for i in range(n)]
    app.wall = {"format": 1, "games": games + [line("x", "Raiders", "thick", round=6, way="The Citadel Stands")], "stories": [{"id": "a", "me": "hollow", "end": "open", "friends": 6, "chair": True}]}
    app.stage = "wall"
    snap("the_wall")
    app.stage, app.wall = "welcome", None


def story_shots(app, snap):
    """One page of each kind from the story."""
    app.stage, app.pick, app.told, app.telling = "welcome", dict(app.pick, diff="thick", dice="own", you="glass", rival=None), None, True
    snap("story_welcome")
    st = app.story = T.Story(app.cards, app.fac, app.decks).begin("glass", "thick", "own", 7)
    app.stage, seen = "story", set()
    for _ in range(120):
        p = st.page()
        k = st.s["page"]
        if k not in seen and k != "said":
            seen.add(k)
            snap("story_" + k)
        i = {"won": 0, "errand": next((i for i, o in enumerate(p["opts"]) if o["label"].startswith("Go") or "roll" in o["sub"].lower().split()[:1]), 0), "road": 1 if "errand" not in seen else 0, "lost": 0, "roll": 14}.get(k, 0)
        what = st.choose(i)
        if what == "deal":
            st.finished("lost" in seen or st.s["at"] != 1, 9)
        elif what == "home":
            break
    st.s["page"] = "road"
    st.s["at"] = 6
    app.recap = True
    snap("story_so_far")
    app.recap = False
    st = app.story = T.Story(app.cards, app.fac, app.decks).begin("hollow", "thick", "game", 7)      # two peoples, one deck (0.4.28)
    st.s.update(order=["road", "ring"] + [f for f in st.s["order"] if f not in ("road", "ring")], at=2, page="road", met={"road": {"how": "share", "turns": 7}, "ring": {"how": "share", "turns": 11}}, skills=["orders", "locks"])
    snap("story_road_with_friends")
    st.choose(len(st.page()["opts"]) - 1)
    snap("story_join")
    st.choose(0)
    snap("story_joined")
    app.stage = "welcome"


CRASH = os.path.join(ROOT, "crash.txt")


def stopped(app):
    """The game hit an error: say so where the player will see it, and leave the details in a file (GEM-580)."""
    g = getattr(app, "g", None)
    lines = ["RADFALL the Card Game %s stopped, %s" % (getattr(app, "version", "?"), time.strftime("%Y-%m-%d %H:%M:%S")),
             "Python %s, pygame %s" % (sys.version.split()[0], pygame.version.ver)]
    if g is not None:
        lines += ["Game: %s v %s, seed %s, %s, dice %s, %d answers" % (g.p[0].name, g.p[1].name, g.seed, g.difficulty, g.dice, len(g.answers)),
                  "Answers: %s" % json.dumps(g.answers), "Last lines of the log:"] + ["  " + l for l in g.log[-12:]]
    lines += ["", traceback.format_exc()]
    where = CRASH
    try:
        with open(where, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
    except OSError:
        where = None
    kept = "Your game was kept up to your last choice: start again and press Go on." if S.peek() else "No game was waiting to be kept."
    words = "The game stopped with an error. It is ours, not yours.\n\n%s\n\n%s" % (
        kept, ("What went wrong is written in:\n" + where) if where else "The details could not be written to the game's folder.")
    print("\n" + words + "\n")
    print(lines[-1])
    try:
        pygame.display.message_box("RADFALL: the Card Game", words, message_type="error", buttons=("OK",))
    except Exception:
        pass                                             # an older pygame has no message box; the console and the file have it


def main():
    # The old table opens unless the Arena table is asked for (Doc, Dec 28 2026): --arena (or --table2), which is what
    # Play-RadfallCards-Arena.cmd does. Each table has a button for the other.
    arena = ("--arena" in sys.argv or "--table2" in sys.argv) and "--classic" not in sys.argv
    while True:
        if arena:
            import table2
            out = table2.main()
        else:
            out = old_table()
        if out != "switch":
            return out
        arena = not arena


def old_table():
    app = App()
    if SHOTS:
        shots(app, SHOTS)
        return 0
    try:
        app.loop()
    except Exception:
        stopped(app)
        pygame.quit()
        return 3                                             # Play-RadfallCards.cmd: the window did open, so don't switch to the text table
    pygame.quit()
    return "switch" if app.switch else 0


if __name__ == "__main__":
    sys.exit(main())
