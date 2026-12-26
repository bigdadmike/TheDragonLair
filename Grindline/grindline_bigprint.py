"""GRINDLINE windows in large print, Dexter (Design), 2026-12-22, for 0.7.18; part 3 (v6) for 0.8.0.

One file over the old windows. The game asks exactly the same questions with the same keys; only the picture changes.
  paint(menu, pics, ...)   draws a whole window with Pillow and says where the buttons are. No game needed: test it alone.
  install(globals())       last of the window layers. The old window is still built first, because it sets which keys work;
                           then its pieces go and the painted one is put in its place. If anything here fails, the old window stays.
Windows covered: see KIND. All sizes are pixels on a 1920 x 1080 screen; no word is smaller than SMALLEST
(only a wall of nine or more cards, and the words beside a character, may go to 18)."""
import os
import re

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
INK, PAPER, CARD = (42, 32, 48), (255, 250, 236), (255, 254, 248)
GOOD, BAD, MUTED, BROWN = (14, 104, 82), (176, 28, 68), (92, 84, 96), (138, 86, 10)
GOLD, GREEN, CREAM, GREY, LINE = (224, 172, 60), (150, 224, 188), (252, 236, 200), (222, 220, 224), (206, 180, 134)
W, HIGH = 1640, 912
H = HIGH
SMALLEST = 26
# what each window is: tiles (cards with pictures), choice (a story and its answers), people, notice
KIND = {"notice_r2": "notice", "notice_0716": "notice", "square_bumped_notice": "notice",
        "heart_dilemma": "choice", "desk_career": "choice", "career_offer": "choice", "heart_bring_one": "choice", "deck_target": "choice",
        "square_bump": "choice", "deck_react": "choice", "deck_move": "choice", "shortcut_choice": "choice", "deck_retire_plain": "choice",
        "traveller_crowd": "choice", "property_visit": "choice", "welcome_difficulty": "choice", "cc_step_offer": "choice", "cc_receipt": "choice",
        "deck_pack": "tiles", "role_draft": "tiles", "role_retire": "tiles", "deck_replay": "tiles", "cc_step_path": "tiles", "cc_step_rares": "tiles",
        "cc_step_gear": "tiles", "heart_intake_dream": "tiles", "cc_step_character": "tiles", "heart_rename_confirm": "people",
        "square_land": "choice", "traveller_meet": "choice", "city_event": "notice",
        "shop_visit": "shop", "news_counter_shop": "shop", "desk_gear": "shop", "commute_roll": "roll", "cc_name": "name", "heart_rename_input": "name",
        "week_closed": "week", "title_screen": "title", "desk_shop": "tiles", "desk_k401": "k401", "k401_out": "choice", "desk_auto": "choice", "desk_stocks": "exchange", "desk_qty": "choice",
        "favor_offer": "choice", "deck_barnaby": "choice", "desk_nightmarket": "shop", "nm_barnaby": "shop", "nm_repair": "choice", "nm_swap": "choice", "deck_change_path": "choice",
        "desk_home": "home", "desk_insurance": "insure", "desk_home_life": "life", "market_hub": "market",
        "title_mode": "start", "title_expansions": "start", "shop_haggle_pick": "choice",
        "property_lot": "lot", "project_pick": "projects", "desk_projects": "choice", "project_done": "choice", "favor_result": "choice", "keepsake_choice": "choice",
        "deck_retire": "wall", "deck_barnaby_card": "wall", "deck_barnaby_rare": "shop", "deck_space": "wall", "shop_warranty": "choice",
        "end_year": "choice", "property_list": "choice", "festival": "choice", "festival_swap": "choice",
        # 0.8.0: what a skill, a feat or the once-a-week ability asks, and the family stop
        "family_stop": "choice", "welcome_players": "choice", "table_rivals": "choice", "skill_nudge": "choice", "skill_two_outcomes": "choice", "skill_friendly_face": "choice", "skill_pull_strings": "choice",
        "skill_flash_hustle": "choice"}
# Part 3, for 0.8.0: the Market itself, Move House, insurance, pets and memberships. PART_3_ON = False keeps the old ones.
PART_3 = ("desk_home", "desk_insurance", "desk_home_life", "market_hub", "property_lot", "project_pick", "desk_projects", "project_done", "favor_result",
          "keepsake_choice", "deck_retire", "deck_barnaby_card", "deck_barnaby_rare", "deck_space", "shop_warranty", "shop_haggle_pick")
PART_3_ON = True
# Part 2, for 0.7.18. To keep these in the old look: PART_2_ON = False. The front page has a switch of its own.
PART_2 = ("shop_visit", "news_counter_shop", "desk_gear", "commute_roll", "cc_name", "heart_rename_input", "week_closed", "property_visit",
          "desk_shop", "desk_k401", "k401_out", "desk_auto", "desk_stocks", "desk_qty", "favor_offer", "deck_barnaby", "deck_change_path")
PART_2_ON = True
FRONT_PAGE_ON = True
VERB = {"deck_pack": "Keep this card", "role_draft": "Keep this card", "role_retire": "Let This One Go", "deck_replay": "Copy this card",
        "cc_step_rares": "Take this card", "heart_intake_dream": "This is my dream"}
NAME = {"Tanner": "standee_tanner", "Sloane": "standee_sloane", "Devon": "standee_devon"}
# a painting for each story, from the promise and card paintings we already have
STORY = {"dl_promotion_move": "pr_parent_move", "dl_cosign": "pr_friend_pitch", "dl_rival_drowning": "i_client", "dl_overtime_recital": "pr_kid_recital",
         "dl_mom_fall": "pr_parent_doctor", "dl_layoff_list": "r_restructure", "dl_dream_or_rent": "overdue_bill", "dl_credit": "i_take_credit",
         "dl_sam_job": "pr_sam_talk", "dl_honest_reference": "pr_mentor_report", "dl_found_wallet": "c_receipt_shoebox", "dl_last_shift": "r_sabbatical",
         # Six O'Clock and the side stories: the nearest painting there is, and none where none fits (Crystal paints their own)
         "ms_01_hundred_years": ("artw", "season_standard_36"), "ms_06_the_bell_room": ("artw", "season_standard_36"), "ms_09_six_oclock": ("artw", "season_standard_36"),
         "ms_04_what_did_you_do_with_it": "pr_sam_dinner", "ms_05_page_nine": "pr_parent_call",
         "ms_07_one_night_in_a_storm": "pr_mentor_coffee", "ms_08_the_vote": ("standee", "standee_sloane"), "ss_02_the_late_clerk": ("square", "square_02"),
         "ss_03_tanner_sits_down": ("standee", "standee_tanner"), "ss_04_sloanes_good_reasons": ("standee", "standee_sloane"), "ss_05_the_recipe": "pr_parent_recipes",
         "ss_06_pottery_night": "pr_sam_show"}
PEOPLE = ("pr_sam_dinner", "pr_kid_saturday", "pr_friend_game", "pr_parent_call", "pr_mentor_coffee")
_F = {}
WHO = {}            # character name: figure, filled when the characters are shown


# ------------------------------------------------------------------------------------------------ words
def F(px, w="Bold"):
    k = (int(round(px)), w)
    if k not in _F:
        _F[k] = ImageFont.truetype(os.path.join(HERE, "fonts", "Nunito-%s.ttf" % w), k[0])
    return _F[k]


def clean(s):
    s = str(s or "").replace("!", ".").replace(" .", ".")
    s = re.sub(r"(\d)h\b", lambda m: m.group(1) + (" hour" if m.group(1) == "1" else " hours"), s)
    s = re.sub(r"(?<!\d)1(\d) hour\b", r"1\1 hours", s)
    s = s.replace("overtime h", "overtime hours").replace("overtime hoursours", "overtime hours")
    s = s.replace("->", "to").replace("  ", " ")
    return s.strip(" \u00b7")


NUM = re.compile(r"([+\-\u2212]\$?[\d,]+(?:\.\d+)?%?(?:/\w+)?)")
WORSE = re.compile(r"^\s*(Burnout|Hangry|clutter|Overdue|debt)", re.I)      # more of these is bad
COSTS = re.compile(r"^\s*(a week|weekly (food|upkeep)|off|study tuition)", re.I)         # less of these is good


def tint(num, after):
    up = num[0] == "+"
    if WORSE.match(after):
        up = not up
    elif not up and COSTS.match(after):
        up = True
    return GOOD if up else BAD


def tints(text):
    """The color of every number, judged on the whole sentence: a line break must not hide what the number is about."""
    return [None if m.start() > 0 and (text[m.start() - 1].isalnum() or text[m.start() - 1] == "/") else tint(m.group(0), text[m.end():])
            for m in NUM.finditer(text)]


def runs(line, col, colors):
    out, last = [], 0
    for m in NUM.finditer(line):
        c = colors.pop(0) if colors else None                     # "ten-4" and "+/-1" keep the ink
        out += [(line[last:m.start()], col), (m.group(0), c or col)]
        last = m.end()
    return [r for r in out + [(line[last:], col)] if r[0]]


def wrap(d, t, f, w):
    out = []
    for para in str(t).split("\n"):
        cur = ""
        for x in para.split():
            n = (cur + " " + x).strip()
            if cur and d.textlength(n, font=f) > w:
                out.append(cur)
                cur = x
            else:
                cur = n
        out.append(cur)
    return out


def fit(d, t, w, h, hi, lo=SMALLEST, wt="SemiBold", lead=1.2):
    """The largest size at which every word fits the box. A box too small says so in OVER, it never cuts."""
    for px in range(int(hi), int(lo) - 1, -2):
        f = F(px, wt)
        ls = wrap(d, t, f, w)
        if len(ls) * px * lead <= h + 1 and all(d.textlength(l, font=f) <= w + 1 for l in ls):
            return f, ls, px * lead
    OVER.append((str(t)[:50], int(w), int(h)))
    return f, ls, px * lead


OVER = []


SIZES, MEASURE = {}, [False]      # words with the same tag on one page all take the size of the tightest box


def write(d, x, y, t, w, h, hi, lo=SMALLEST, wt="SemiBold", col=INK, center=False, middle=False, color=True, tag=None):
    if not t:
        return y
    if tag and not MEASURE[0]:
        hi = SIZES.get(tag, hi)
    f, ls, lh = fit(d, t, w, h, hi, lo, wt)
    if tag and MEASURE[0]:
        SIZES[tag] = min(SIZES.get(tag, 999), f.size)
    if middle:
        y += max(0, (h - len(ls) * lh) / 2)
    tc = tints(" ".join(ls)) if color else []
    for l in ls:
        lx = x + (w - d.textlength(l, font=f)) / 2 if center else x
        for s, c in (runs(l, col, tc) if color else [(l, col)]):
            d.text((lx, y), s, font=f, fill=c)
            lx += d.textlength(s, font=f)
        y += lh
    return y


def two(o):
    """(name, what it does) from the option, in the game's own words."""
    if "\n" in str(o.get("effect") or ""):
        return clean(o.get("label")), ", ".join(clean(x) for x in str(o["effect"]).split("\n"))
    lb, bl, ef = clean(o.get("label")), str(o.get("button_label") or ""), clean(o.get("effect"))
    bl = re.sub(r"\s*\[[^\]]*\]", "", bl)
    for cut in (" \u00b7 ", "  \u00b7  ", ": "):
        if cut in bl:
            a, b = bl.split(cut, 1)
            return clean(a), clean(b)
    if o.get("card_id") or o.get("ambition_id") or not bl:
        return lb, ef
    return clean(bl), ""


# ------------------------------------------------------------------------------------------------ shapes
def panel(w, h):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, h - 1], 34, fill=(74, 50, 40))
    d.rounded_rectangle([5, 5, w - 6, h - 6], 30, fill=GOLD)
    d.rounded_rectangle([10, 10, w - 11, h - 11], 26, fill=(74, 50, 40))
    d.rounded_rectangle([14, 14, w - 15, h - 15], 23, fill=PAPER)
    return im, d


def button(d, box, fill, r=26, line=INK, wide=3):
    x0, y0, x1, y1 = box
    d.rounded_rectangle([x0, y0 + 6, x1, y1 + 6], r, fill=tuple(int(c * .72) for c in fill))
    d.rounded_rectangle(box, r, fill=fill, outline=line, width=wide)


def picture(im, pic, box, r=18, fill=(246, 236, 214)):
    """A painting cut to fill the box, or a standing figure set inside it."""
    if MEASURE[0]:
        return
    x0, y0, x1, y1 = [int(v) for v in box]
    w, h = x1 - x0, y1 - y0
    m = Image.new("L", (w * 2, h * 2), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, w * 2 - 1, h * 2 - 1], r * 2, fill=255)
    m = m.resize((w, h), Image.LANCZOS)
    tile = Image.new("RGB", (w, h), fill)
    if pic is not None:
        if pic.mode == "RGBA" and pic.getextrema()[3][0] < 40:              # a figure on nothing
            p = pic.crop(pic.getchannel("A").point(lambda a: 255 if a > 40 else 0).getbbox() or (0, 0) + pic.size)
            k = min((w - 16) / p.width, (h - 12) / p.height)
            p = p.resize((max(1, int(p.width * k)), max(1, int(p.height * k))), Image.LANCZOS)
            tile.paste(p, ((w - p.width) // 2, h - p.height - 4), p)
        else:
            p = pic.convert("RGB")
            k = max(w / p.width, h / p.height)
            p = p.resize((int(p.width * k) + 1, int(p.height * k) + 1), Image.LANCZOS)
            tile.paste(p, ((w - p.width) // 2, (h - p.height) // 2))
    im.paste(tile, (x0, y0), m)
    ImageDraw.Draw(im).rounded_rectangle([x0, y0, x1 - 1, y1 - 1], r, outline=INK, width=3)


def head(d, title, cash, w):
    cw = 0
    if cash:
        f = F(36)
        cw = d.textlength(cash, font=f) + 30
        d.text((w - 58 - d.textlength(cash, font=f), 46), cash, font=f, fill=BROWN)
    return write(d, 58, 34, title, w - 116 - cw, 64, 50, 34, "ExtraBold", color=False) + 8


def story(menu):
    """The window's text. A square tells what it looks like, then what it did, one line for each thing."""
    if menu.get("id") == "square_land":
        return "\n".join(clean(x) for x in [menu.get("flavor")] + list(menu.get("result_lines") or []) if x)
    if menu.get("id") == "favor_offer":                                        # the price and the prize, before you say yes
        return "\n".join(clean(x) for x in [menu.get("subtitle")] + list(menu.get("body_lines") or []) if x)
    if menu.get("id") == "k401_out" and menu.get("fee"):
        return "%s\n$%s in it, $%s fee, $%s for you." % (clean(menu.get("subtitle")), format(menu["all"], ","), format(menu["fee"], ","), format(menu["get"], ","))
    if menu.get("id") == "desk_auto" and menu.get("line"):
        return clean(menu.get("subtitle")) + "\n" + clean(menu["line"])
    if menu.get("id") in ("desk_projects", "project_done", "favor_result", "keepsake_choice"):
        ls = [menu.get("story"), menu.get("subtitle")] if menu.get("worked") or menu.get("story") else [menu.get("subtitle")]
        return "\n".join(re.sub(r"(\d of \d) steps done$", r"\1 steps done.", clean(x)) for x in ls + list(menu.get("body_lines") or []) if x)
    return re.sub(r"\s*Cash: \$[\d,]+\.?", "", clean(menu.get("subtitle")))


def groups(menu):
    o = list(menu.get("options") or [])
    last = [x for x in o if str(x.get("key", "")) == "" or x.get("category") in ("leave", "action") or menu.get("id") == "cc_receipt"]
    return [x for x in o if x not in last], last


# ------------------------------------------------------------------------------------------------ the windows
def footer(d, last, w, h, hits, lone=False):
    """The quiet way out, or the one button."""
    n = len(last)
    if not n:
        return h - 40
    y1 = h - 46
    bw = min(560, (w - 160) // n)
    for i, o in enumerate(last):
        a, b = two(o)
        t = a + (". " + b[:1].upper() + b[1:] if b and o.get("category") == "action" else "")
        x0 = w / 2 - (bw * n + 30 * (n - 1)) / 2 + i * (bw + 30)
        box = (x0, y1 - 82, x0 + bw, y1)
        shut = bool(o.get("disabled"))                                 # "Haggle" still looked alive after the week's one haggle
        button(d, box, GREY if shut else GREEN if lone and i == 0 else CREAM, 30, line=(150, 144, 156) if shut else INK)
        write(d, x0 + 20, y1 - 80, clean(o.get("disabled_reason")) or t if shut else t, bw - 40, 78, 36, 26, "Bold", MUTED if shut else INK, center=True, middle=True, color=not shut)
        hits.append((box, str(o.get("key", "")), bool(o.get("disabled")), o.get("disabled_reason") or "", 30))
    return y1 - 82 - 24


def w_choice(menu, pics, cash):
    hits, picks, last = [], *groups(menu)
    pic = pics.get("*")
    probe = ImageDraw.Draw(Image.new("RGB", (8, 8)))
    tall = 116 + 26 + len(wrap(probe, story(menu), F(38, "SemiBold"), W - 116 - (476 if pic is not None else 0))) * 46
    tall += len(picks) * 186 + (152 if last else 40)
    H = int(max(760 if pic is not None else 560, min(HIGH, tall)))         # the window is as tall as what it says
    im, d = panel(W, H)
    y = head(d, clean(menu.get("title")), cash, W)
    x0 = 58
    bottom = footer(d, last, W, H, hits, lone=not picks)
    if pic is not None:
        ph = min(bottom - y, 440 if abs(pic.width - pic.height) < 4 else 640)      # a square stays a square
        picture(im, pic, (58, y + 6, 58 + 440, y + 6 + ph))
        x0 = 58 + 440 + 36
    w = W - 58 - x0
    sub = story(menu)
    n = len(picks)
    room = bottom - y
    need = len(wrap(d, sub, F(38, "SemiBold"), w)) * 46 + 50                    # 0.8.0: the story keeps its size; the buttons give way (Page Nine, four choices)
    rows = max(88 if n > 6 else 96, min(170, (room - 150) / max(1, n), (room - need) / max(1, n) - 16))
    y = write(d, x0, y + 4, sub, w, max(96 if n > 4 else 60, room - n * (rows + 16) - 14), 38 if n else 46, wt="SemiBold") + 18
    rows = min(170, (bottom - y) / max(1, n) - 16)
    for i, o in enumerate(picks):
        dis = bool(o.get("disabled"))
        a, b = two(o)
        if dis and o.get("disabled_reason"):
            b = clean(o["disabled_reason"])
            b = b[:1].upper() + b[1:]
        box = (x0, y, x0 + w, y + rows)
        button(d, box, GREY if dis else CARD, 24, line=(150, 144, 156) if dis else INK)
        tx = x0 + 34
        face = pics.get(str(o.get("key", "")))
        if face is not None:
            picture(im, face, (x0 + 14, y + 10, x0 + 14 + rows - 20, y + rows - 10), 16)
            tx = x0 + rows + 22
        tw = x0 + w - 30 - tx
        col = MUTED if dis else INK
        if b and rows < 104:                                                   # many choices: the name on the left, what it does on the right
            b = b[:1].upper() + b[1:]
            write(d, tx, y + 4, a, tw * .55, rows - 10, 40, 26, "ExtraBold", col, middle=True, color=False)
            write(d, tx + tw * .57, y + 4, b, tw * .43, rows - 10, 34, 24, col=col, middle=True, color=not dis)
        elif b:
            b = b[:1].upper() + b[1:]
            f, ls, lh = fit(d, b, tw, rows - 68, 36 if MEASURE[0] else SIZES.get("text", 36))
            th = 50 + len(ls) * lh
            ty = y + (rows - th) / 2 - 2
            write(d, tx, ty, a, tw, 52, 42, 28, "ExtraBold", col, color=False, tag="name")
            write(d, tx, ty + 52, b, tw, rows - 68, 36, col=col, color=not dis, tag="text")
        else:
            write(d, tx, y + 6, a, tw, rows - 14, 42, 28, "ExtraBold", col, middle=True, color=not dis)
        hits.append((box, str(o.get("key", "")), dis, o.get("disabled_reason") or "", 24))
        y += rows + 16
    return im, hits


def w_tiles(menu, pics, cash):
    im, d = panel(W, H)
    hits, picks, last = [], *groups(menu)
    mid = str(menu.get("id"))
    y = head(d, clean(menu.get("title")), cash, W)
    y = write(d, 58, y - 2, story(menu), W - 116, 84, 34, wt="SemiBold") + 14
    bottom = footer(d, last, W, H, hits)
    n = max(1, len(picks))
    cols = n if n <= 4 else 3 if n in (5, 6) else 5 if mid == "cc_step_character" and n > 8 else 4      # you pick a character by the look
    new = menu.get("new_card")
    side = 400 if new and n <= 6 else 0
    if new and not side:                                       # a wall of cards: the new one is a band across the top
        d.rounded_rectangle([58, y, W - 58, y + 58], 18, fill=(226, 246, 234), outline=GOOD, width=4)
        write(d, 80, y + 4, "Your new card: %s. %s" % (clean(new.get("name")), clean(new.get("effect"))), W - 160, 50, 32, 22, "Bold", middle=True)
        y += 74
    rows = (n + cols - 1) // cols
    gap = 24 if rows < 3 else 12
    tw = min(560, (W - 116 - side - gap * (cols - 1)) / cols)
    th = min(640, (bottom - y - gap * (rows - 1)) / rows)
    left = side + W / 2 - side / 2 - (tw * cols + gap * (cols - 1)) / 2
    if side:                                                   # the card you are making room for
        bx = (58, y, 58 + side - 34, y + min(620, bottom - y))
        d.rounded_rectangle(bx, 24, fill=(226, 246, 234), outline=GOOD, width=5)
        write(d, 74, y + 10, "Your new card", side - 66, 46, 34, 26, "ExtraBold", GOOD, center=True, color=False)
        np_ = pics.get("new")
        ny = y + 62
        if np_ is not None:
            picture(im, np_, (74, ny, bx[2] - 16, ny + 230))
            ny += 240
        ny = write(d, 74, ny, clean(new.get("name")), side - 66, 84, 36, 26, "ExtraBold", center=True, color=False) + 4
        write(d, 74, ny, clean(new.get("effect")), side - 66, bx[3] - 12 - ny, 32, center=True)
    for i, o in enumerate(picks):
        dis = bool(o.get("disabled"))
        x, ty = left + (i % cols) * (tw + gap), y + (i // cols) * (th + gap)
        if i // cols == rows - 1 and n % cols:
            x += (cols - n % cols) * (tw + gap) / 2
        box = (x, ty, x + tw, ty + th)
        button(d, box, GREY if dis else CARD, 24, line=(150, 144, 156) if dis else INK)
        a, b = (clean(o.get("label")), clean(o.get("effect"))) if o.get("card_id") or o.get("ambition_id") or mid == "role_retire" else two(o)
        a = re.sub(r"\s*\((common|uncommon|rare|role)\)$", "", a)
        if mid == "desk_shop":
            a, b = clean(o.get("label")) + "\n" + clean(o.get("cost")), clean(o.get("effect"))
            b = b[:1].upper() + b[1:]
        if dis and o.get("disabled_reason"):
            b = clean(o["disabled_reason"])
        pic = pics.get(str(o.get("key", ""))) if rows < 3 else None         # three rows of cards: words only
        hours = re.match(r"^(\d+) hours?\b[.,]?\s*", b) if pic is not None and (o.get("card_id") or mid == "role_retire") else None
        if hours is None and re.match(r"^\d+h$", str(o.get("cost") or "")):       # a job card keeps its hours apart from its words
            t = "%s. %s" % (clean(o["cost"]), b)
            hours = re.match(r"^(\d+) hours?\b[.,]?\s*", t) if pic is not None else None
            if not re.match(r"^\d+ hour", b):
                b = t
            elif hours:
                hours = None
        if hours:
            b = b[hours.end():]
            b = b[:1].upper() + b[1:]
        verb = VERB.get(mid)
        if cols == 5:                                          # nine characters: the figure on top, the name, one line about them
            if pic is not None:
                picture(im, pic, (x + 12, ty + 10, x + tw - 12, ty + th * .57), fill=tuple(o.get("base_rgb") or (246, 236, 214)))
            iy = write(d, x + 12, ty + th * .57 + 4, a, tw - 24, 58, 28, 20, "ExtraBold", center=True, color=False, tag="name") + 2
            write(d, x + 14, iy, b, tw - 28, ty + th - 8 - iy, 24, 18, center=True, tag="text")
        elif rows == 1:
            ph = min(300, th * .46, tw * .62)
            if pic is None:                                    # no painting here: the words take the room
                ph = 10
            else:
                picture(im, pic, (x + 14, ty + 14, x + tw - 14, ty + 14 + ph))
            iy = ty + 14 + ph + 10
            iy = write(d, x + 22, iy, a, tw - 44, 84, 36, 28, "ExtraBold", center=True, color=False, tag="name") + 6
            end = ty + th - (92 if verb else 16)
            write(d, x + 22, iy, b, tw - 44, end - iy, 38 if n <= 3 else 34, center=True, tag="text")
            if verb and not dis:
                vb = (x + 24, ty + th - 80, x + tw - 24, ty + th - 18)
                button(d, vb, GREEN, 26)
                write(d, x + 30, vb[1], verb, tw - 60, 60, 32, 24, "ExtraBold", center=True, middle=True, color=False)
        else:
            pw = tw * (.28 if side else .38 if tw > 420 or pic.mode == "RGB" else .42 if o.get("standee") else .30) if pic is not None else 0
            if pic is not None:
                ph = min(th - 28, pw * (1.9 if pic.mode == "RGB" or o.get("standee") else .72 if mid == "desk_shop" else 1.1))
                picture(im, pic, (x + 14, ty + 14, x + 14 + pw, ty + 14 + ph), fill=tuple(o.get("base_rgb") or (246, 236, 214)))
            small = SMALLEST if rows == 2 and not o.get("standee") else 18
            if pic is not None and pic.mode == "RGBA" and not o.get("standee"):       # a thing: its name beside it, the words under both
                write(d, x + pw + 28, ty + 14, a, tw - pw - 40, pw * (.72 if mid == "desk_shop" else 1.1), 36, 24, "ExtraBold", middle=True, color=False, tag="name")
                iy = ty + 24 + pw * (.72 if mid == "desk_shop" else 1.1)
                write(d, x + 18, iy, b, tw - 34, ty + th - 12 - iy, 32, small, tag="text")
            else:
                tx = x + pw + (30 if pic is not None else 24)
                ww = x + tw - 14 - tx
                iy = write(d, tx, ty + 12, a, ww, 76, 32, 22 if o.get("standee") else 24, "ExtraBold", color=False, tag="name") + 4
                write(d, tx, iy, b, ww, ty + th - 14 - iy, 30, small, tag="text")
        if hours:
            r = 36 if rows == 1 else 30
            cx, cy = x + 20 + r, ty + 20 + r
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=PAPER, outline=INK, width=4)
            write(d, cx - r, cy - r, hours.group(1) + "h", 2 * r, 2 * r, r * .92, 20, "ExtraBold", center=True, middle=True, color=False)
        hits.append((box, str(o.get("key", "")), dis, o.get("disabled_reason") or "", 24))
    return im, hits


def w_start(menu, pics, cash):
    """The first pages of a new game (NetRunner: Michael sees those first): season length, and what to add to it."""
    im, d = panel(W, H)
    hits, o_ = [], list(menu.get("options") or [])
    last = [x for x in o_ if str(x.get("key", "")) in ("go", "")]
    picks = [x for x in o_ if x not in last]
    y = head(d, clean(menu.get("title")), cash, W)
    y = write(d, 58, y - 2, story(menu), W - 116, 84, 34) + 16
    bottom = footer(d, [dict(x, effect="", button_label="") for x in last], W, H, hits, lone=len(last) > 1)
    n = max(1, len(picks))
    cols = 1 if n == 1 else 2 if n <= 4 else 3
    rows, gap = (n + cols - 1) // cols, 24
    tw, th = (W - 116 - gap * (cols - 1)) / cols, min(470, (bottom - y - gap * (-(-n // cols) - 1)) / rows)
    y += (bottom - y - th * rows - gap * (rows - 1)) / 2
    for i, o in enumerate(picks):
        x, ty = 58 + (i % cols) * (tw + gap), y + (i // cols) * (th + gap)
        on = bool(o.get("checked")) if o.get("toggle") else bool(o.get("primary"))
        box = (x, ty, x + tw, ty + th)
        button(d, box, (226, 246, 234) if on else CARD, 24, line=GOOD if on else INK)
        pic, pw = pics.get(str(o.get("key", ""))), 0
        if pic is not None:
            pw = tw * .36
            ph = min(th - 32, pw * pic.height / pic.width)
            picture(im, pic, (x + 16, ty + (th - ph) / 2, x + 16 + pw, ty + (th + ph) / 2))
        tx = x + pw + 40
        ww = x + tw - 22 - tx
        iy = write(d, tx, ty + 16, re.sub(r"^\[[x ]?\]\s*", "", str(o.get("label"))), ww, 50, 38, 26, "ExtraBold", color=False, tag="name") + 2
        if o.get("toggle"):                                                # a box to tick, big enough to see
            d.rounded_rectangle([tx, iy + 2, tx + 34, iy + 36], 8, fill=PAPER, outline=INK, width=4)
            if on:
                d.line([(tx + 7, iy + 19), (tx + 15, iy + 28), (tx + 28, iy + 9)], fill=GOOD, width=6, joint="curve")
            iy = write(d, tx + 46, iy, "In this game" if on else "Tap to add it", ww - 46, 40, 28, 24, "Bold", GOOD if on else BROWN, color=False) + 6
        else:
            iy = write(d, tx, iy, clean(o.get("cost")) + (" \u00b7 the usual game" if on and o.get("key") == "standard_36" else " \u00b7 your last one" if on else ""), ww, 40, 28, 22, "Bold", BROWN, color=False) + 4
        t = clean(o.get("effect"))
        more = clean(o.get("detail"))
        if more and more != t:
            t += " " + re.sub(r"\s*\[\w\]", "", more)
        write(d, tx, iy, t, ww, ty + th - 16 - iy, 30, 22, tag="text")
        hits.append((box, str(o.get("key", "")), bool(o.get("disabled")), o.get("disabled_reason") or "", 24))
    return im, hits


def money_of(o):
    m = re.search(r"\$[\d,]+", str(o.get("cost") or ""))
    return m.group(0) if m else clean(o.get("cost"))


def w_shop(menu, pics, cash):
    """What is on the shelf: a picture, what it does, and one or two prices."""
    im, d = panel(W, H)
    hits, picks, last = [], *groups(menu)
    items = []
    for o in picks:
        i = o.get("item_id") or o.get("key")
        row = next((x for x in items if x[0] == i), None)
        if row is None:
            row = (i, [])
            items.append(row)
        row[1].append(o)
    y = head(d, clean(menu.get("title")), cash, W)
    sub = re.sub(r"\s*Cash: \$[\d,]+\.?", "", clean(menu.get("subtitle")))
    if not sub and any(o.get("category") == "bargain" for o in picks):
        sub = "A bargain is half price, but 1 in 6 has a flaw."
    news = " ".join(clean(x) for x in menu.get("news") or [])          # the roll you made, the wheel, what you bought: said here, or said nowhere
    if news:
        y = write(d, 58, y - 2, news, W - 116, 84, 34, 26, "ExtraBold", tag="news") + 12
    else:
        y = write(d, 58, y - 2, sub, W - 116, 84, 34) + 12
    bottom = footer(d, last, W, H, hits)
    n = max(1, len(items))
    cols = n if n <= 5 else 3 if n == 6 else 4
    rows, gap = (n + cols - 1) // cols, 20
    tw = min(500, (W - 116 - gap * (cols - 1)) / cols)
    th = min(620 if pics or rows > 1 else 400, (bottom - y - gap * (rows - 1)) / rows)
    left = W / 2 - (tw * cols + gap * (cols - 1)) / 2
    for i, (_id, os_) in enumerate(items):
        x, ty = left + (i % cols) * (tw + gap), y + (i // cols) * (th + gap)
        o = os_[0]
        dis = all(q.get("disabled") for q in os_)
        d.rounded_rectangle([x, ty, x + tw, ty + th], 24, fill=GREY if dis else CARD, outline=(150, 144, 156) if dis else INK, width=3)
        name = re.sub(r"^(Buy|Bargain) ", "", clean(o.get("label")))
        does = clean(o.get("words") or o.get("effect"))
        why = clean(next((q.get("disabled_reason") for q in os_ if q.get("disabled") and q.get("disabled_reason")), "")) if dis else ""
        pic = pics.get(str(o.get("key", "")))
        bh = 60
        by = ty + th - 14 - bh
        if rows == 1:
            ph = 200 if pic is not None else 0
            if pic is not None:
                picture(im, pic, (x + 14, ty + 14, x + tw - 14, ty + 14 + ph))
            iy = write(d, x + 18, ty + ph + 22, name, tw - 36, 80, 36, 26, "ExtraBold", MUTED if dis else INK, center=True, color=False, tag="name") + 4
            end = by - 10
            if why:
                end -= 44
            write(d, x + 18, iy, does, tw - 36, end - iy, 32, 24, center=True, col=MUTED if dis else INK, color=not dis, tag="text")
            if why:
                write(d, x + 18, end, why, tw - 36, 42, 32, 24, "Bold", BAD, center=True, color=False)
        else:
            pw = 104 if pic is not None else 0
            if pic is not None:
                picture(im, pic, (x + 12, ty + 12, x + 12 + pw, ty + 12 + pw))
            tx = x + pw + 26
            iy = write(d, tx, ty + 10, name, x + tw - 14 - tx, 72, 30, 22, "ExtraBold", MUTED if dis else INK, color=False, tag="name") + 2
            write(d, tx, iy, why or does, x + tw - 14 - tx, by - 6 - iy, 28, 22, col=BAD if why else INK, color=not dis, tag="text")
        bw = (tw - 28 - 12 * (len(os_) - 1)) / len(os_)
        for j, q in enumerate(os_):
            bx = x + 14 + j * (bw + 12)
            box = (bx, by, bx + bw, by + bh)
            cheap = q.get("category") == "bargain" or str(q.get("label")).startswith("Bargain")
            button(d, box, GREY if q.get("disabled") else CREAM if cheap else GREEN, 24, line=(150, 144, 156) if q.get("disabled") else INK)
            write(d, bx + 6, by, ("Sold" if q.get("disabled") and not money_of(q) else q.get("do")) or ("Bargain " if cheap else "Buy ") + money_of(q), bw - 12, bh, 32, 22, "ExtraBold", MUTED if q.get("disabled") else INK, center=True, middle=True, color=False)
            hits.append((box, str(q.get("key", "")), bool(q.get("disabled")), q.get("disabled_reason") or "", 24))
    return im, hits


def die(d, x, y, s, n):
    d.rounded_rectangle([x, y + 7, x + s, y + s + 7], s * .2, fill=(178, 158, 120))
    d.rounded_rectangle([x, y, x + s, y + s], s * .2, fill=CARD, outline=INK, width=4)
    at = {1: (4,), 2: (0, 8), 3: (0, 4, 8), 4: (0, 2, 6, 8), 5: (0, 2, 4, 6, 8), 6: (0, 2, 3, 5, 6, 8)}[n]
    for i in at:
        cx, cy, q = x + s * (.25 + .25 * (i % 3)), y + s * (.25 + .25 * (i // 3)), s * .085
        d.ellipse([cx - q, cy - q, cx + q, cy + q], fill=INK)


def w_roll(menu, pics, cash):
    """Your commute: one big die to press, or six when the dice are yours."""
    own = menu.get("mode") == "own"
    sub = str(menu.get("subtitle") or "")
    w, h = 1240, 620
    im, d = panel(w, h)
    y = head(d, clean(menu.get("title")), cash, w)
    y = write(d, 58, y - 2, "\n".join(clean(x) for x in sub.split("\n") if x), w - 116, 150, 36) + 20
    hits = []
    if own:
        s, gap = 150, 32
        x = w / 2 - (6 * s + 5 * gap) / 2
        for n in range(1, 7):
            die(d, x, y + 40, s, n)
            hits.append(((x, y + 40, x + s, y + 40 + s), str(n), False, "", 30))
            x += s + gap
        write(d, 58, y + 250, "Roll your own die, then press what you got.", w - 116, 50, 36, center=True, color=False)
    else:
        coin = pics.get("*")
        s = int(min(250, h - 160 - y))
        if coin is not None:
            c = coin.convert("RGBA").resize((s, s), Image.LANCZOS)
            im.paste(c, (int(w / 2 - s / 2), int(y)), c)
        else:
            die(d, w / 2 - s * .4, y + s * .1, s * .8, 5)
        box = (w / 2 - 260, h - 132, w / 2 + 260, h - 46)
        button(d, box, GREEN, 30)
        write(d, box[0] + 16, box[1], "Roll the die", 488, 84, 40, 28, "ExtraBold", center=True, middle=True, color=False)
        hits = [((w / 2 - s / 2, y, w / 2 + s / 2, min(y + s, h - 140)), "", False, "", 30), (box, "", False, "", 30)]
    return im, hits


NAME_BOX = (170, 214, 1070, 324)


def w_name(menu, pics, cash):
    """A name to type. The game writes the letters itself, in NAME_BOX."""
    w, h = 1240, 520
    im, d = panel(w, h)
    y = head(d, clean(menu.get("title")), "", w)
    write(d, 58, y - 2, clean(menu.get("subtitle")), w - 116, 92, 36, color=False)
    d.rounded_rectangle(NAME_BOX, 22, fill=(255, 255, 255), outline=INK, width=4)
    o = (menu.get("options") or [{"key": "", "button_label": "Keep it"}])[0]
    hits, x = [], 170
    for t, key, fill in (("Save this name", "__TEXT__", GREEN), (two(o)[0], str(o.get("key", "")), CREAM)):
        box = (x, h - 140, x + 435, h - 54)
        button(d, box, fill, 30)
        write(d, x + 14, box[1], t, 407, 84, 36, 24, "ExtraBold", center=True, middle=True, color=False)
        hits.append((box, key, False, "", 30))
        x += 465
    return im, hits


def w_week(menu, pics, cash):
    """Week closed: Roz on the left, the week's numbers on the right, one row each."""
    try:                                                        # 0.8.2: the Herald's Sunday page, where its painted paper is here
        import grindline_weekpage082 as sunday
        import sys as _sys
        got = sunday.page(menu, _sys.modules[__name__])
        if got is not None:
            return got
    except Exception as exc:
        print("[weekpage082]", repr(exc))
    im, d = panel(W, H)
    y = head(d, clean(menu.get("title")), "", W) + 4
    lw = 560
    d.rounded_rectangle([58, y, 58 + lw, H - 164], 24, fill=(250, 238, 208), outline=LINE, width=3)
    write(d, 84, y + 16, "Roz Tuttle, the Herald", lw - 52, 46, 34, 26, "ExtraBold", BROWN, color=False)
    write(d, 84, y + 70, clean(menu.get("roz")), lw - 52, H - 164 - y - 86, 36, 24, color=False)
    x, rows = 58 + lw + 30, [r for r in menu.get("rows") or [] if r]
    rw = W - 58 - x
    full = H - 164 - y
    size = 34
    while size > 24:                                            # one size for the whole table
        need = [max(1, len(wrap(d, b, F(size, "SemiBold"), rw - 40 - 246))) * size * 1.18 + 14 for a, b in rows]
        if sum(need) <= full:
            break
        size -= 2
    add = min(16, max(0, (full - sum(need)) / max(1, len(rows))))
    for i, ((a, b), nh) in enumerate(zip(rows, need)):
        nh += add
        d.rounded_rectangle([x, y, x + rw, y + nh - 4], 12, fill=CARD if i % 2 == 0 else (250, 243, 226))
        write(d, x + 18, y + (add + 8) / 2, a, 236, nh, size, 22, "ExtraBold", BROWN, color=False)
        write(d, x + 256, y + (add + 8) / 2, b, rw - 40 - 246, nh + 6, size, 22)
        y += nh
    hits = []
    for t, key, x0, bw, fill in (("My stats", "stats", 58, 400, CREAM), (clean(menu.get("next") or "Go on"), "go", W - 58 - 760, 760, GREEN)):
        box = (x0, H - 132, x0 + bw, H - 46)
        button(d, box, fill, 30)
        write(d, x0 + 14, box[1], t, bw - 28, 84, 38, 26, "ExtraBold", center=True, middle=True, color=False)
        hits.append((box, key, False, "", 30))
    return im, hits


def w_title(menu, pics, cash):
    """The front page: the town in the morning, the name of the game, and what you can do."""
    w, h = 1920, 1080
    im = Image.new("RGBA", (w, h), (250, 232, 206, 255))
    pic = pics.get("*")
    if pic is not None and not MEASURE[0]:
        k = max(w / pic.width, h / pic.height)
        p = pic.convert("RGB").resize((int(pic.width * k) + 1, int(pic.height * k) + 1), Image.LANCZOS)
        im.paste(p, ((w - p.width) // 2, (h - p.height) // 2))
        veil = Image.new("RGBA", (w, h), (255, 250, 236, 0))           # a light veil on the left, so the words stand clear
        vd = ImageDraw.Draw(veil)
        for x in range(0, 1000, 4):
            vd.rectangle([x, 0, x + 4, h], fill=(255, 250, 236, int(225 * min(1, max(0, (1000 - x) / 340)))))
        im = Image.alpha_composite(im, veil)
    d = ImageDraw.Draw(im)
    x0, bw = 90, 640
    f = F(min(150, 150 * 700 / max(1, d.textlength(clean(menu.get("title")), font=F(150, "ExtraBold")))), "ExtraBold")
    d.text((x0 - 6, 56), clean(menu.get("title")), font=f, fill=INK, stroke_width=10, stroke_fill=PAPER)
    y = write(d, x0, 230, clean(menu.get("subtitle")), 700, 110, 38, color=False) + 26
    hits = []
    order = list(menu.get("options") or [])
    new = next((o for o in order if o.get("key") == "new"), None)
    go = next((o for o in order if o.get("key") == "continue"), None)
    for o in order:                                                                  # Shakespeare: "Week 14 of 24", never "Wk 14/24"
        if o.get("button_label"):
            o["button_label"] = re.sub(r"\bWk (\d+)/(\d+)", r"Week \1 of \2", str(o["button_label"]))
    first = go if go is not None and not go.get("disabled") else new
    big = [o for o in (go, new) if o is not None] if first is go else [o for o in (new, go) if o is not None]
    for o in big:
        dis = bool(o.get("disabled"))
        box = (x0, y, x0 + bw, y + 104)
        button(d, box, GREY if dis else GREEN if o is first else CREAM, 34, line=(150, 144, 156) if dis else INK)
        a, b = clean(o.get("button_label") or o.get("label")), ""
        if dis:
            b = clean(str(o.get("disabled_reason") or "").split(":")[0])
        elif " (" in a:
            a, b = a[:-1].split(" (", 1)
        elif " \u00b7 " in a or ": " in a:
            a, b = re.split(r" \u00b7 |: ", a, maxsplit=1)
        b = re.sub(r"\bWk (\d+)/(\d+)", r"Week \1 of \2", b)
        b = b.replace("Classic Short Season \u00b7 ", "")                       # the usual length needs no words; the line can be larger
        if b:
            write(d, x0 + 24, y + 8, a, bw - 48, 50, 42, 30, "ExtraBold", MUTED if dis else INK, center=True, color=False)
            write(d, x0 + 24, y + 58, b, bw - 48, 38, 30, 20, "Bold", MUTED if dis else INK, center=True, color=False)
        else:
            write(d, x0 + 24, y, a, bw - 48, 102, 46, 30, "ExtraBold", center=True, middle=True, color=False)
        hits.append((box, str(o.get("key")), dis, o.get("disabled_reason") or "", 34))
        y += 128
    rest = [o for o in order if o not in big]
    for i, o in enumerate(rest):
        cx = x0 + (i % 2) * (bw / 2 + 10)
        cy = y + 6 + (i // 2) * 98
        box = (cx, cy, cx + bw / 2 - 10, cy + 78)
        button(d, box, CREAM, 28)
        write(d, cx + 14, cy, clean(o.get("button_label") or o.get("label")), bw / 2 - 38, 76, 34, 24, "ExtraBold", center=True, middle=True, color=False)
        hits.append((box, str(o.get("key")), bool(o.get("disabled")), o.get("disabled_reason") or "", 28))
    return im, hits


def w_k401(menu, pics, cash):
    """Your 401k: what is in it, where it grows, and the way to take it out."""
    im, d = panel(W, H)
    hits = []
    y = head(d, clean(menu.get("title")), cash, W)
    y = write(d, 58, y - 2, clean(menu.get("subtitle")), W - 116, 88, 36) + 14
    top = y
    d.rounded_rectangle([58, y, W - 58, y + 206], 24, fill=CARD, outline=LINE, width=3)
    write(d, 84, y + 22, "In your 401k", 330, 44, 34, 26, "Bold", BROWN, center=True, color=False)
    write(d, 84, y + 70, "${:,}".format(int(menu.get("value") or 0)), 330, 110, 92, 40, "ExtraBold", GOOD, center=True, color=False)
    if menu.get("value"):
        grew = int(menu.get("grew") or 0)
        a = "You put in ${:,}. Your boss added ${:,}.".format(int(menu["you_total"]), int(menu["boss_total"]))
        write(d, 460, y + 18, a, W - 58 - 480, 50, 36, 26, color=False)
        write(d, 460, y + 68, "The market %s $%s." % ("added" if grew >= 0 else "took", format(abs(grew), ",")), W - 58 - 480, 50, 36, 26, "ExtraBold", GOOD if grew >= 0 else BAD, color=False)
        if menu.get("line"):
            write(d, 460, y + 118, "Last Sunday: " + clean(menu["line"]), W - 58 - 480, 80, 30, 22, col=MUTED, color=False)
    else:
        write(d, 460, y, "It starts with your next shift. You don't have to do anything.", W - 58 - 480, 206, 40, 28, middle=True, color=False)
    y += 222
    y = write(d, 58, y, "Where should it grow? Change it any week, for no hours and no money.", W - 116, 46, 34, 26, "Bold", center=True, color=False) + 10
    lv = [o for o in menu["options"] if o.get("category") == "level"]
    n, gap = max(1, len(lv)), 24
    tw = (W - 116 - gap * (n - 1)) / n
    bottom = H - 152
    for i, o in enumerate(lv):
        x, here = 58 + i * (tw + gap), bool(o.get("here"))
        box = (x, y, x + tw, bottom)
        button(d, box, (255, 232, 160) if here else CARD, 24)
        iy = write(d, x + 20, y + 10, clean(o["label"]), tw - 40, 52, 40, 28, "ExtraBold", center=True, color=False)
        end = bottom - 78
        iy = write(d, x + 20, iy, clean(o.get("what")), tw - 40, end - iy - 60, 32, 24, center=True, color=False, tag="text")
        write(d, x + 20, end - 56, clean(o.get("goes_into")), tw - 40, 54, 26, 20, col=MUTED, center=True, color=False, tag="mix")
        vb = (x + 60, bottom - 74, x + tw - 60, bottom - 14)
        if here:
            write(d, vb[0], vb[1], "You are here", vb[2] - vb[0], 58, 32, 24, "ExtraBold", BROWN, center=True, middle=True, color=False)
        else:
            button(d, vb, GREEN, 26)
            write(d, vb[0], vb[1], "Pick " + clean(o["label"]), vb[2] - vb[0], 58, 32, 24, "ExtraBold", center=True, middle=True, color=False)
        hits.append((box, str(o["key"]), bool(o.get("disabled")), o.get("disabled_reason") or "", 24))
    out = next((o for o in menu["options"] if o.get("category") == "out"), None)
    end = next((o for o in menu["options"] if not o.get("key")), {"key": "", "button_label": "Close"})
    if out is not None:
        dis = bool(out.get("disabled"))
        box = (58, H - 128, 58 + 860, H - 46)
        button(d, box, GREY if dis else CREAM, 30, line=(150, 144, 156) if dis else INK)
        write(d, 78, H - 128, "Nothing to take out yet" if dis else clean(out.get("button_label")), 820, 80, 36, 24, "Bold", MUTED if dis else INK, center=True, middle=True, color=False)
        hits.append((box, str(out["key"]), dis, out.get("disabled_reason") or "", 30))
    box = (W - 58 - 520, H - 128, W - 58, H - 46)
    button(d, box, GREEN, 30)
    write(d, box[0] + 16, box[1], clean(end.get("button_label") or "Close"), 488, 80, 38, 26, "ExtraBold", center=True, middle=True, color=False)
    hits.append((box, "", False, "", 30))
    return im, hits


MOODS = {1: "Red week: most prices fell", 2: "A weak week: most prices slipped", 3: "A weak week: most prices slipped", 10: "A good week: most prices rose",
         11: "A good week: most prices rose", 12: "Boom week: prices jumped"}


NAMES = ("Monday", "Midtown", "Southside", "Northgate", "Harborline", "Crosstown Station", "Crosstown", "Canal", "Herald", "Sloane Mercer", "BeanCo", "CloudBox",
         "MediLoop", "CrossCoin", "PM", "Roz", "Tanner", "Devon", "Reply All", "Labor Board", "Tax Board")


def told(headline):
    """A headline in capitals, told in a sentence: only the first letter and the names stay large."""
    s = re.sub(r"(^|[.!?;:] )('?)([a-z])", lambda m: m.group(1) + m.group(2) + (m.group(3).upper() if m.group(1)[:1] not in (";", ":") else m.group(3)), headline.lower())
    for n in NAMES:
        s = re.sub(r"\b%s\b" % re.escape(n.lower()), n, s, flags=re.I)
    return s


def w_exchange(menu, pics, cash):
    """The Exchange: one row for each company, or for each fund. What it costs, why it moved, what you own."""
    w, h = 1760, 930
    im, d = panel(w, h)
    funds, hits = menu.get("tab") == "funds", []
    y = head(d, clean(menu.get("title")), cash, w)
    write(d, 58, y - 4, "%s. Your shares are worth $%s. %s" % (MOODS.get(menu.get("swing"), "A quiet week"), format(int(menu.get("worth") or 0), ","), clean(menu.get("took") or "")), 1040, 46, 34, 24, color=False)
    y -= 8
    for k, t, x, on in (("#stocks", "8 companies", w - 58 - 580, not funds), ("#funds", "4 funds", w - 58 - 280, funds)):
        box = (x, y, x + 280, y + 54)
        button(d, box, (255, 226, 150) if on else CREAM, 20)
        write(d, x + 10, y, t, 260, 52, 32, 24, "ExtraBold" if on else "Bold", center=True, middle=True, color=False)
        if not on:
            hits.append((box, k, False, "", 20))
    XP, XO, XB, XS = 1010, 1190, 1400, 1556
    for t, x, bw in (("Price", XP, 160), ("You own", XO, 180)) if funds else ():
        write(d, x, y + 62, t, bw, 40, 28, 22, "Bold", BROWN, center=True, color=False)
    y += 106 if funds else 68
    rows = {}
    for o in menu.get("options") or []:
        if o.get("ticker") and bool(o.get("fund")) == funds:
            rows.setdefault(o["ticker"], {})[o["category"]] = o
    bottom = h - 128 - 46
    rh = min(150, (bottom - y) / max(1, len(rows) if funds else (len(rows) + 1) // 2))
    y0 = y
    for i, (tk, q) in enumerate(rows.items()):
        b, sell = q["buy"], q["sell"]
        if not funds:                                                          # eight companies: cards, two across, so the news can be read
            x, y = 58 + (i % 2) * 828, y0 + (i // 2) * rh
            d.rounded_rectangle([x, y, x + 816, y + rh - 10], 16, fill=CARD, outline=GOLD if b.get("own") else LINE, width=3 if b.get("own") else 2)
            d.rounded_rectangle([x + 12, y + 12, x + 112, y + 56], 12, fill=(66, 58, 84))
            write(d, x + 14, y + 11, tk, 96, 44, 30, 22, "ExtraBold", CREAM, center=True, middle=True, color=False)
            ch = int(b.get("change") or 0)
            write(d, x + 4, y + 58, "$%s" % format(int(b["price"]), ","), 116, 40, 36, 24, "ExtraBold", center=True, color=False)
            write(d, x + 4, y + 96, "up $%d" % ch if ch > 0 else "down $%d" % -ch if ch < 0 else "the same", 116, 32, 26, 21, "Bold", GOOD if ch > 0 else BAD if ch < 0 else MUTED, center=True, color=False)
            write(d, x + 128, y + 8, clean(b.get("name")), 530, 42, 32, 24, "ExtraBold", color=False)
            why = clean(b.get("news_line"))
            if sum(c.isupper() for c in why) > len(why) * .5:                  # a headline shouts; here it is told
                why = told(why)
            write(d, x + 128, y + 46, why, 530, 58, 25, 21, col=MUTED, color=False)
            own = "You own %s, worth $%s" % (b["own"], format(int(b["worth"]), ",")) if b.get("own") else "You own none"
            write(d, x + 128, y + 102, own + (" \u00b7 pays $%s" % b["pays"] if b.get("pays") else ""), 530, 32, 25, 21, "Bold" if b.get("own") else "SemiBold", color=False)
            for o, t, yy in ((b, "Buy", y + 12), (sell, "Sell", y + 72)):
                dis = bool(o.get("disabled"))
                box = (x + 670, yy, x + 802, yy + 50)
                button(d, box, GREY if dis else GREEN if t == "Buy" else CREAM, 20, line=(150, 144, 156) if dis else INK)
                write(d, x + 676, yy, t, 120, 48, 32, 24, "ExtraBold", MUTED if dis else INK, center=True, middle=True, color=False)
                hits.append((box, str(o["key"]), dis, o.get("disabled_reason") or "", 20))
            continue
        d.rounded_rectangle([58, y, w - 58, y + rh - 6], 16, fill=CARD if i % 2 == 0 else (250, 243, 226), outline=GOLD if b.get("own") else LINE, width=3 if b.get("own") else 2)
        d.rounded_rectangle([72, y + 9, 72 + 112, y + rh - 15], 14, fill=(66, 58, 84))
        write(d, 74, y + 8, tk, 108, rh - 22, 30, 22, "ExtraBold", CREAM, center=True, middle=True, color=False)
        name = clean(b.get("name"))
        write(d, 204, y + 5, name, XP - 214, 38, 30, 24, "ExtraBold", color=False)
        why = clean(b.get("what")) + ("" if str(b.get("made_of")) in str(b.get("what")) else " Inside: " + clean(b.get("made_of")))
        write(d, 204, y + 40, why, XP - 214, rh - 48, 26, 18, col=MUTED, color=False)
        ch = int(b.get("change") or 0)
        mid = y + rh / 2 - 36
        write(d, XP, mid, "$%s" % format(int(b["price"]), ","), 160, 40, 36, 24, "ExtraBold", center=True, color=False)
        write(d, XP, mid + 38, "up $%d" % ch if ch > 0 else "down $%d" % -ch if ch < 0 else "the same", 160, 30, 24, 18, "Bold", GOOD if ch > 0 else BAD if ch < 0 else MUTED, center=True, color=False)
        if b.get("own"):
            write(d, XO, mid, str(b["own"]), 180, 40, 36, 24, "ExtraBold", center=True, color=False)
            write(d, XO, mid + 38, "worth $%s" % format(int(b["worth"]), ","), 180, 30, 24, 18, "Bold", center=True, color=False)
        else:
            write(d, XO, y, "none", 180, rh - 8, 26, 20, col=MUTED, center=True, middle=True, color=False)
        for o, t, x in ((b, "Buy", XB), (sell, "Sell", XS)):
            dis = bool(o.get("disabled"))
            box = (x, y + rh / 2 - 31, x + 138, y + rh / 2 + 21)
            button(d, box, GREY if dis else GREEN if t == "Buy" else CREAM, 20, line=(150, 144, 156) if dis else INK)
            write(d, x + 6, box[1], t, 126, 50, 32, 24, "ExtraBold", MUTED if dis else INK, center=True, middle=True, color=False)
            hits.append((box, str(o["key"]), dis, o.get("disabled_reason") or "", 20))
        y += rh
    note = "A fund holds many things at once, so one bad week at one company hurts less." if funds else '"Pays" is cash for each share every 4th Sunday.'
    lean = "" if funds else clean(menu.get("lean"))                          # Market Sense: which companies lean which way
    if lean:
        d.rounded_rectangle([58, h - 178, w - 58, h - 134], 14, fill=(222, 240, 250), outline=LINE, width=2)
    write(d, 70, h - 172, "Market Sense. " + lean if lean else note + " " + clean(menu.get("fee_words")), w - 140, 36, 26, 20, "Bold" if lean else "SemiBold", col=INK if lean else BROWN, center=True, color=False)
    a = next((o for o in menu["options"] if o.get("key") == "a"), None)
    for o, t, x in ((a, clean((a or {}).get("button_label")), 58), ({"key": ""}, "Leave the exchange", w - 58 - 600)):
        if o is None:
            continue
        box = (x, h - 126, x + 600, h - 46)
        button(d, box, CREAM, 30)
        write(d, x + 14, box[1], t, 572, 78, 36, 24, "ExtraBold", center=True, middle=True, color=False)
        hits.append((box, str(o["key"]), False, "", 30))
    return im, hits


def w_market(menu, pics, cash):
    """The Market: every place you can go, a picture, its name, what it is for and how it stands with you now."""
    w, h = 1760, 930
    im, d = panel(w, h)
    hits, tiles = [], menu["tiles"]
    y = head(d, "The Market", cash, w)
    y = write(d, 58, y - 4, "Nothing here ends your turn. Look as long as you like.", w - 116, 46, 34, 26, color=False) + 10
    bottom = footer(d, [{"key": "close", "button_label": "Close"}], w, h, hits)
    n = len(tiles)
    cols = n if n <= 4 else 3 if n in (5, 6, 9) else 4
    rows, gap = (n + cols - 1) // cols, 16
    tw, th = (w - 116 - gap * (cols - 1)) / cols, min(300, (bottom - y - gap * (rows - 1)) / rows)
    for i, t in enumerate(tiles):
        row = i // cols
        x = 58 + (i % cols) * (tw + gap) + ((cols * rows - n) * (tw + gap) / 2 if row == rows - 1 else 0)
        ty = y + row * (th + gap)
        shut = t["closed"]
        box = (x, ty, x + tw, ty + th)
        button(d, box, GREY if shut else CARD, 24, line=(150, 144, 156) if shut else INK)
        ps = min(150, th - 78 if rows > 2 else th - 100)
        if pics.get(t["key"]) is not None and not MEASURE[0]:
            q = pics[t["key"]].convert("RGBA").resize((int(ps), int(ps)), Image.LANCZOS)
            im.paste(q, (int(x + 14), int(ty + 14)), q)
        tx = x + 14 + ps + 16
        write(d, tx, ty + 12, t["name"], x + tw - 14 - tx, 50, 38, 28, "ExtraBold", MUTED if shut else INK, color=False, tag="name")
        write(d, tx, ty + 62, t["blurb"], x + tw - 14 - tx, ps - 50, 30, 22, col=MUTED if shut else INK, color=False, tag="text")
        say = clean(t["line"])
        write(d, x + 18, ty + ps + 16, say[:1].upper() + say[1:], tw - 36, th - ps - 22, 30, 22, "Bold", BAD if shut else GOOD, middle=True, color=False, tag="line")
        hits.append((box, t["key"], shut, say, 24))
    return im, hits


def w_home(menu, pics, cash):
    """Move House: each home with its painting, what it costs and what it does for you. The Loft has two buttons."""
    w, h = 1760, 930
    im, d = panel(w, h)
    hits, picks, last = [], *groups(menu)
    own = next((o for o in picks if o.get("key") == "bl"), None)
    homes = [o for o in picks if o is not own]
    y = head(d, clean(menu.get("title")), cash, w)
    y = write(d, 58, y - 4, story(menu), w - 116, 80, 34, 26, color=False) + 12
    bottom = footer(d, [dict(q, button_label=re.sub(r"/mo\b", " a month", str(q.get("button_label")))) for q in last], w, h, hits)
    n, gap = max(1, len(homes)), 18
    tw, th = (w - 116 - gap * (n - 1)) / n, bottom - y
    for i, o in enumerate(homes):
        x = 58 + i * (tw + gap)
        why = clean(o.get("disabled_reason")) if o.get("disabled") else ""
        mine = why.startswith(("You already", "You own"))
        d.rounded_rectangle([x, y, x + tw, y + th], 24, fill=(226, 246, 234) if mine else CARD, outline=GOOD if mine else INK, width=5 if mine else 3)
        iy = y + 14
        pic = pics.get(str(o["key"]))
        if pic is not None:
            ph = (tw - 28) * .56
            picture(im, pic, (x + 14, iy, x + tw - 14, iy + ph))
            iy += ph + 8
        iy = write(d, x + 14, iy, clean(o.get("label")), tw - 28, 46, 36, 26, "ExtraBold", center=True, color=False, tag="name")
        rent = "No rent, it is yours" if why == "You own it" else clean(o.get("cost")).replace("a month", "every 4 weeks")
        iy = write(d, x + 14, iy, rent, tw - 28, 40, 32, 24, "Bold", BROWN, center=True, color=False, tag="rent") + 4
        two_ = own is not None and o is homes[-1]
        by = y + th - 14 - 62
        end = by - (74 if two_ else 0) - 8
        does = re.sub(r"\+0 Joy, saves 0 ?h(ours)? a week", "No extra Joy, and no hours saved", clean(o.get("effect")))
        does = re.sub(r"saves (\d+)h a week", r"saves \1 hours a week", does)
        ty = write(d, x + 18, iy, does + ".", tw - 36, 116, 30, 23, "Bold", center=True, tag="does") + 4
        if end - ty > 60:                                          # a line about the place, where there is room for it
            write(d, x + 18, ty, re.sub(r"(\d+)h\b", r"\1 hours", clean(o.get("flavor"))), tw - 36, end - ty, 26, 20, col=MUTED, center=True, color=False, tag="flavor")
        bt = [(o, "You live here" if why.startswith("You already") else "It is yours" if mine else why.replace("cover the move.", "move in") or "Move in", by)]
        if two_:
            need = clean(own.get("disabled_reason"))
            bt.append((own, need + " to buy it" if own.get("disabled") else "Buy it, %s" % clean(own.get("cost")), by - 74))
        for q, t, yy in bt:
            dis = bool(q.get("disabled"))
            box = (x + 14, yy, x + tw - 14, yy + 62)
            button(d, box, GREY if dis else GREEN if q is o else (255, 226, 150), 24, line=(150, 144, 156) if dis else INK)
            write(d, x + 22, yy, t, tw - 44, 60, 32, 22, "ExtraBold", MUTED if dis else INK, center=True, middle=True, color=False)
            hits.append((box if two_ else (x, y, x + tw, y + th), str(q["key"]), dis, q.get("disabled_reason") or "", 24))
    return im, hits


def w_insure(menu, pics, cash):
    """The insurance desk: three policies, what each one covers, and two ways to pay for it."""
    w, h = 1760, 930
    im, d = panel(w, h)
    hits, (picks, last), pols = [], groups(menu), {}
    for o in picks:
        pols.setdefault(o.get("policy"), []).append(o)
    y = head(d, clean(menu.get("title")), cash, w)
    y = write(d, 58, y - 4, story(menu), w - 116, 124, 34, 26, color=False) + 14
    bottom = footer(d, last, w, h, hits)
    n, gap = max(1, len(pols)), 22
    tw, th = (w - 116 - gap * (n - 1)) / n, bottom - y
    for i, os_ in enumerate(pols.values()):
        o, x = os_[0], 58 + i * ((w - 116 - gap * (n - 1)) / n + gap)
        mine = o.get("category") in ("cancel", "plan_off")
        d.rounded_rectangle([x, y, x + tw, y + th], 24, fill=(226, 246, 234) if mine else CARD, outline=GOOD if mine else INK, width=5 if mine else 3)
        name = re.sub(r"^Cancel | (Standard|Cut-Rate)$", "", clean(o.get("label")))
        name = name[:1].upper() + name[1:]
        iy = write(d, x + 18, y + 16, name, tw - 36, 54, 42, 30, "ExtraBold", center=True, color=False, tag="name") + 6
        bh = 92
        have = re.search(r"you have ([\w-]+) \((\$[\d,]+)", str(o.get("button_label") or ""))
        end = y + th - 14 - 2 * bh - 14 - 12
        does = re.sub(r"\s*Standard costs .*$", "", clean(o.get("effect")))        # the two buttons say what it costs
        write(d, x + 26, iy, does, tw - 52, end - iy, 42, 24, center=True, middle=True, color=False, tag="text")
        if mine:
            write(d, x + 18, end + 12, "You have %s, %s a week" % (have.group(1), have.group(2)) if have else "You have it", tw - 36, bh, 36, 26, "ExtraBold", GOOD, center=True, middle=True, color=False)
        for j, q in enumerate(os_):
            yy = y + th - 14 - bh if mine else end + 12 + j * (bh + 14)
            box = (x + 14, yy, x + tw - 14, yy + bh)
            std = q.get("tier") == "standard"
            button(d, box, CREAM if mine or not std else GREEN, 24)
            if mine:
                write(d, x + 22, yy, "Cancel it", tw - 44, bh - 2, 36, 26, "ExtraBold", center=True, middle=True, color=False)
            else:
                cost = clean(q.get("cost")).replace("/wk", " a week")
                every = re.search(r" every (\d+) weeks$", cost)              # The Everything Plan: paid with the big bills, and no fee
                write(d, x + 22, yy + 4, ("Standard, " if std else "Cut-Rate, " if not every else "Take it, ") + re.sub(r" every \d+ weeks$", "", cost), tw - 44, 46, 34, 26, "ExtraBold", center=True, color=False)
                write(d, x + 22, yy + 48, "Always pays" if std else every.group(0).strip().capitalize() if every else "1 in 6 is denied, $35 fee", tw - 44, 38, 28, 22, "Bold", center=True, color=False)
            hits.append((box, str(q["key"]), False, "", 24))
    return im, hits


def w_life(menu, pics, cash):
    """Home Life: two pets and four memberships, three across. What each one costs is said before what it does."""
    w, h = 1760, 930
    im, d = panel(w, h)
    hits, picks, last = [], *groups(menu)
    y = head(d, clean(menu.get("title")), cash, w)
    y = write(d, 58, y - 4, story(menu), w - 116, 80, 34, 26, color=False) + 12
    bottom = footer(d, last, w, h, hits)
    n = max(1, len(picks))
    cols = min(3, n)
    rows, gap = (n + cols - 1) // cols, 18
    tw, th = (w - 116 - gap * (cols - 1)) / cols, min(330, (bottom - y - gap * (rows - 1)) / rows)
    for i, o in enumerate(picks):
        x, ty = 58 + (i % cols) * (tw + gap), y + (i // cols) * (th + gap)
        dis, mine = bool(o.get("disabled")), bool(o.get("yours"))
        d.rounded_rectangle([x, ty, x + tw, ty + th], 24, fill=(226, 246, 234) if mine else GREY if dis else CARD, outline=GOOD if mine else INK, width=5 if mine else 3)
        name = re.sub(r"^(Cancel|Join|Adopt) ", "", clean(o.get("label")))
        iy = write(d, x + 18, ty + 12, name[:1].upper() + name[1:], tw - 36, 48, 38, 28, "ExtraBold", center=True, color=False, tag="name")
        iy = write(d, x + 18, iy, clean(o.get("cost")), tw - 36, 40, 32, 24, "Bold", BROWN, center=True, color=False, tag="rent") + 2
        by = ty + th - 14 - 58
        does = clean(o.get("effect"))
        write(d, x + 18, iy, does, tw - 36, by - 6 - iy, 30, 21, center=True, tag="text")
        box = (x + 14, by, x + tw - 14, by + 58)
        verb = clean(o.get("disabled_reason")) if dis else "You have it. Cancel" if mine else "Bring one home" if o.get("pet") else "Join"
        button(d, box, GREY if dis else CREAM if mine else GREEN, 24, line=(150, 144, 156) if dis else INK)
        write(d, x + 22, by, verb, tw - 44, 56, 32, 22, "ExtraBold", MUTED if dis else INK, center=True, middle=True, color=False)
        hits.append((box, str(o["key"]), dis, o.get("disabled_reason") or "", 24))
    return im, hits


def w_lot(menu, pics, cash):
    """A lot beside the road: what stands on it now, what it can become, and what each of the three pays and costs."""
    w, h = 1640, 912
    im, d = panel(w, h)
    hits, picks, last = [], *groups(menu)
    y = head(d, clean(menu.get("title")) + (", " + clean(menu.get("district")) if menu.get("district") else ""), cash, w)
    y = write(d, 58, y - 4, story(menu), w - 116, 92, 36, 26, color=True) + 8
    bottom = footer(d, last, w, h, hits, lone=not picks)
    n = len(picks)
    if n:                                                      # what you can do, one row of buttons
        gap = 18
        bw, bh = (w - 116 - gap * (n - 1)) / n, 92
        for i, o in enumerate(picks):
            dis = bool(o.get("disabled"))
            a = re.sub(r"\s*\((\$[\d,]+)\)$", r", \1", clean(o.get("label")))
            a = re.sub(r"^Sell .* to Bank", "Sell it to the bank", a)
            a = re.sub(r"\s*\((.*)\)$", r". \1", a)
            if dis and o.get("disabled_reason"):
                a = clean(re.split(r"[,.(]", str(o.get("label")))[0]) + ": " + clean(o["disabled_reason"])
            x = 58 + i * (bw + gap)
            box = (x, bottom - bh, x + bw, bottom)
            button(d, box, GREY if dis else GREEN if i == 0 else CREAM, 26, line=(150, 144, 156) if dis else INK)
            write(d, x + 16, box[1], a, bw - 32, bh - 2, 38, 22, "ExtraBold", MUTED if dis else INK, center=True, middle=True, color=False)
            hits.append((box, str(o["key"]), dis, o.get("disabled_reason") or "", 26))
        bottom -= bh + 18
    if menu.get("sunday_bill_after"):
        say = "With this lot your bill every Sunday is about $%s." if menu.get("mode") == "buy" else "Your lots cost you about $%s every Sunday."
        write(d, 58, bottom - 40, say % format(int(menu["sunday_bill_after"]), ","), w - 116, 40, 30, 24, "Bold", BROWN, center=True, color=False)
        bottom -= 48
    lv = list(menu.get("levels") or [])[:3]
    gap = 20
    tw, th = (w - 116 - gap * (len(lv) - 1)) / max(1, len(lv)), min(430, bottom - y)
    for i, q in enumerate(lv):
        x, now = 58 + i * (tw + gap), bool(q.get("current"))
        d.rounded_rectangle([x, y, x + tw, y + th], 24, fill=(226, 246, 234) if now and menu.get("owner_is_you") else CARD, outline=GOOD if now else INK, width=5 if now else 3)
        ph = max(90, th - 206)
        art = pics.get("l%d" % i) or pics.get("road")                  # the building, else the district's postcard
        if art is not None:
            picture(im, art, (x + 14, y + 14, x + tw - 14, y + 14 + ph))
        iy = write(d, x + 14, y + ph + 18, clean(q.get("name")) + (", now" if now else ""), tw - 28, 48, 34, 24, "ExtraBold", GOOD if now else INK, center=True, color=False, tag="name")
        for t, v, c in (("Others pay you", q.get("rent"), INK), ("Tenants, every Sunday", q.get("income"), GOOD if q.get("income") else MUTED), ("Upkeep, every Sunday", -int(q.get("upkeep") or 0), BAD)):
            v = int(v or 0)
            write(d, x + 22, iy, t, tw - 150, 40, 28, 22, "SemiBold", color=False, tag="row")
            f = F(32, "ExtraBold")
            v = ("-$%s" % format(-v, ",")) if v < 0 else "$%s" % format(v, ",")
            d.text((x + tw - 22 - d.textlength(v, font=f), iy - 2), v, font=f, fill=c)
            iy += 42
    return im, hits


def w_projects(menu, pics, cash):
    """Four projects to choose from: the painting, where it is at home, and what you keep."""
    w, h = 1760, 930
    im, d = panel(w, h)
    hits, picks, last = [], *groups(menu)
    y = head(d, clean(menu.get("title")), cash, w)
    y = write(d, 58, y - 4, story(menu), w - 116, 88, 34, 26) + 12
    bottom = footer(d, last, w, h, hits)
    n, gap = max(1, len(picks)), 18
    tw, th = (w - 116 - gap * (n - 1)) / n, bottom - y
    for i, o in enumerate(picks):
        x, dis = 58 + i * (tw + gap), bool(o.get("disabled"))
        d.rounded_rectangle([x, y, x + tw, y + th], 24, fill=GREY if dis else CARD, outline=GOOD if o.get("here") else INK, width=5 if o.get("here") else 3)
        iy = y + 14
        if pics.get(str(o["key"])) is not None:
            picture(im, pics[str(o["key"])], (x + 14, iy, x + tw - 14, iy + 190))
            iy += 198
        iy = write(d, x + 14, iy, clean(o.get("label")), tw - 28, 46, 34, 24, "ExtraBold", center=True, color=False, tag="name")
        iy = write(d, x + 14, iy, "You are in %s: free" % o["home"] if o.get("here") else "At home in %s" % clean(o.get("home")), tw - 28, 38, 28, 22, "Bold", GOOD if o.get("here") else BROWN, center=True, color=False, tag="home") + 4
        by = y + th - 14 - 58
        words = "You get %s, and a card to keep.\n%s: %s" % (clean(o.get("bonus")), clean(o.get("reward")), clean(o.get("reward_text")))
        write(d, x + 18, iy, words, tw - 36, by - 8 - iy, 30, 21, center=True, tag="text")
        box = (x + 14, by, x + tw - 14, by + 58)
        button(d, box, GREY if dis else GREEN, 24, line=(150, 144, 156) if dis else INK)
        write(d, x + 22, by, clean(o.get("disabled_reason")) or "Closed" if dis else "Start this one", tw - 44, 56, 32, 22, "ExtraBold", MUTED if dis else INK, center=True, middle=True, color=False)
        hits.append(((x, y, x + tw, y + th), str(o["key"]), dis, o.get("disabled_reason") or "", 24))
    return im, hits


def w_wall(menu, pics, cash):
    """Every card you could let go of, name and words, on one page. A deck can hold forty."""
    w, h = 1760, 930
    im, d = panel(w, h)
    hits, picks, last = [], *groups(menu)
    left = int(menu.get("left") or 0)
    y = head(d, clean(menu.get("title")), cash, w)
    y = write(d, 58, y - 4, story(menu) + (" You may retire %d more." % left if left > 1 else ""), w - 116, 46, 34, 26, color=False) + 10
    bottom = footer(d, last, w, h, hits) if last else h - 40
    n = max(1, len(picks))
    cols = next((c for c in (3, 4, 5, 6) if n <= c * (3 if c == 3 else 5 if c == 4 else 7)), 6)
    rows, gap = -(-n // cols), 10
    tw, th = (w - 116 - gap * (cols - 1)) / cols, min(170, (bottom - y - gap * (rows - 1)) / rows)
    for i, o in enumerate(picks):
        x, ty = 58 + (i % cols) * (tw + gap), y + (i // cols) * (th + gap)
        box = (x, ty, x + tw, ty + th)
        dis, say = bool(o.get("disabled")), clean(o.get("words") or (o.get("effect") if o.get("space_idx") is not None else ""))
        button(d, box, GREY if dis else CARD, 16, wide=2)
        a = clean(o.get("label"))
        if say:
            iy = write(d, x + 12, ty + 4, a, tw - 24, 34, 28, 20, "ExtraBold", color=False, tag="name")
            write(d, x + 12, iy, say, tw - 24, ty + th - 5 - iy, 25, 17, color=False)
        else:
            write(d, x + 12, ty + 2, a, tw - 24, th - 6, 32, 22, "ExtraBold", center=True, middle=True, color=False, tag="name")
        hits.append((box, str(o["key"]), dis, o.get("disabled_reason") or "", 16))
    return im, hits


def w_people(menu, pics, cash):
    """Your People: five faces. Keep is the big answer, renaming is the small one."""
    im, d = panel(W, H)
    hits = []
    y = head(d, clean(menu.get("title")), cash, W)
    y = write(d, 58, y - 2, clean(menu.get("subtitle")), W - 116, 84, 34) + 14
    lines = [clean(x) for x in menu.get("body_lines") or []]
    n, gap = max(1, len(lines)), 20
    tw = (W - 116 - gap * (n - 1)) / n
    bottom = H - 46 - 82 - 24
    for i, l in enumerate(lines):
        x = 58 + i * (tw + gap)
        d.rounded_rectangle([x, y, x + tw, bottom], 24, fill=CARD, outline=LINE, width=3)
        picture(im, pics.get("p%d" % i), (x + 12, y + 12, x + tw - 12, y + 12 + 214))
        who, _, rest = l.partition(", ")
        rel, _, want = rest.partition(". ")
        iy = write(d, x + 16, y + 236, who, tw - 32, 50, 38, 26, "ExtraBold", center=True, color=False)
        iy = write(d, x + 16, iy, rel, tw - 32, 44, 30, 26, "Bold", BROWN, center=True, color=False) + 6
        write(d, x + 16, iy, want, tw - 32, bottom - iy - 12, 30, center=True, color=False, tag="text")
    opts = sorted(menu.get("options") or [], key=lambda o: str(o.get("key", "")) != "")
    x = W / 2 - (620 + 30 + 360) / 2
    for o, bw, fill in zip(opts, (620, 360), (GREEN, CREAM)):
        box = (x, H - 46 - 82, x + bw, H - 46)
        button(d, box, fill, 30)
        write(d, x + 20, H - 126, two(o)[0], bw - 40, 78, 38 if bw > 400 else 32, 26, "ExtraBold", center=True, middle=True, color=False)
        hits.append((box, str(o.get("key", "")), False, "", 30))
        x += bw + 30
    return im, hits


ROLL = re.compile(r"You rolled (\d+) and added (\d+)\.(?: You needed (\d+)\.)?\s*")


def d20(d, cx, cy, r, n, good):
    import math
    p = [(cx + r * math.sin(math.radians(a)), cy - r * math.cos(math.radians(a))) for a in range(0, 360, 60)]
    d.polygon(p, fill=(255, 226, 140) if good else (240, 206, 212), outline=INK)
    d.line(p + [p[0], p[1]], fill=INK, width=6, joint="curve")
    q = [(cx + r * .80 * math.sin(math.radians(a)), cy - r * .80 * math.cos(math.radians(a))) for a in (0, 120, 240)]
    d.line(q + [q[0], q[1]], fill=(150, 118, 60), width=3)
    f = F(r * .74, "ExtraBold")
    w = d.textlength(str(n), font=f)
    d.text((cx - w / 2, cy - r * .50), str(n), font=f, fill=INK, stroke_width=5, stroke_fill=(255, 226, 140) if good else (240, 206, 212))


def w_promo(menu, pics, cash):
    """The promotion, 0.7.18: the job in the largest type there is, one line about it, and what changed."""
    pr, pic = menu["promo"], pics.get("*")
    w, h = 1420, 800
    im, d = panel(w, h)
    d.rounded_rectangle([30, 26, w - 30, h - 34], 26, outline=GOLD, width=5)
    x0 = 70
    if pic is not None:
        picture(im, pic, (66, 62, 66 + 470, h - 72), 24)
        x0 = 580
    ww = w - 74 - x0
    y = write(d, x0, 66, clean(menu.get("title")), ww, 64, 46, 34, "ExtraBold", BROWN, color=False) + 4
    y = write(d, x0, y, pr["job"], ww, 210, 92, 52, "ExtraBold", GOOD, color=False) + 2
    y = write(d, x0, y, "Tier %d of 6" % pr["tier"], ww, 44, 32, 28, "Bold", MUTED, color=False) + 16
    y = write(d, x0, y, pr["line"], ww, 190, 38, 28, "SemiBold", color=False) + 18
    rows = [x for x in (pr["pay"], pr["card"]) if x]
    for t in rows:
        d.ellipse([x0 + 4, y + 14, x0 + 20, y + 30], fill=GOOD)
        y = write(d, x0 + 36, y, clean(t), ww - 36, 84, 34, 26, "Bold", color=False) + 8
    box = (x0 + ww / 2 - 230, h - 160, x0 + ww / 2 + 230, h - 74)
    write(d, x0, y + 4, clean(pr["roll"]), ww, box[1] - y - 14, 26, 20, "SemiBold", MUTED, color=False)
    o = (menu.get("options") or [{}])[0]
    button(d, box, GREEN, 30)
    write(d, box[0] + 16, box[1], two(o)[0] or "Continue", 428, 84, 38, 26, "ExtraBold", center=True, middle=True, color=False)
    return im, [(box, "", False, "", 30)]


def w_notice(menu, pics, cash):
    """One message, one button. A roll shows its die, what was added, and what it made."""
    if menu.get("promo"):
        return w_promo(menu, pics, cash)
    text, title = clean(menu.get("subtitle")), clean(menu.get("title"))
    if menu.get("story_lines"):                                                     # r2: On the Brink lists what could stop it
        text = "\n".join(clean(x) for x in menu["story_lines"])
    m = ROLL.search(text)
    if m:
        text = (text[:m.start()] + text[m.end():]).strip()
    probe = ImageDraw.Draw(Image.new("RGB", (8, 8)))
    w = 1180
    pic = pics.get("*")
    big = clean(menu.get("big"))
    tw = w - 128 - (300 if pic is not None else 0)
    ls = wrap(probe, text, F(36, "SemiBold"), tw) if text else []
    h = int(min(840, max(360 if pic is None else 470, 34 + 78 + (196 if m else 0) + (96 if big else 0) + len(ls) * 44 + 150)))
    im, d = panel(w, h)
    y = head(d, title, "", w) + 4
    if m:
        roll, add, need = int(m.group(1)), int(m.group(2)), m.group(3)
        good = roll + add >= int(need) if need else True
        x = 64 + 80
        d20(d, x, y + 88, 82, roll, good)
        x += 110
        for t, f, col in (("+ %d" % add, F(56, "ExtraBold"), INK), ("= %d" % (roll + add), F(72, "ExtraBold"), GOOD if good else BAD)):
            d.text((x, y + 88 - f.size * .68), t, font=f, fill=col)
            x += d.textlength(t, font=f) + 34
        if need:
            t = "needed %s" % need
            f = F(38, "Bold")
            bw = d.textlength(t, font=f) + 44
            d.rounded_rectangle([x, y + 54, x + bw, y + 122], 30, fill=CREAM, outline=LINE, width=3)
            d.text((x + 22, y + 62), t, font=f, fill=INK)
        y += 190
    if pic is not None:
        picture(im, pic, (w - 58 - 280, y, w - 58, h - 160))
    y = write(d, 64, y, text, tw, h - 150 - y - (84 if big else 0), 36)
    write(d, 64, y + 14, big, tw, h - 150 - y - 14, 54, 30, "ExtraBold")
    o = (menu.get("options") or [{}])[0]
    box = (w / 2 - 230, h - 126, w / 2 + 230, h - 44)
    button(d, box, GREEN, 30)
    write(d, box[0] + 16, box[1], two(o)[0] or "Continue", 428, 80, 38, 26, "ExtraBold", center=True, middle=True, color=False)
    return im, [(box, str(o.get("key", "")), False, "", 30)]


def _whose_week(g):
    """"Sam: " in front of a Sunday page, when more than one person reads one."""
    P = g["gp"].PLAY
    return f"{str(P['me'].name).split()[0]}: " if P.get("table") is not None and P.get("me") is not None else ""


def paint(menu, pics=None, cash=""):
    """(picture, [(box, key, disabled, reason, corner), ...]) or None when this window is not one of ours."""
    fn = {"notice": w_notice, "choice": w_choice, "tiles": w_tiles, "people": w_people,
          "shop": w_shop, "roll": w_roll, "name": w_name, "week": w_week, "title": w_title, "k401": w_k401, "exchange": w_exchange, "market": w_market, "home": w_home, "insure": w_insure, "life": w_life, "lot": w_lot, "projects": w_projects, "wall": w_wall, "start": w_start}.get(KIND.get(str(menu.get("id") or "")))
    if fn is None or (menu.get("id") in PART_2 and not PART_2_ON) or (menu.get("id") in PART_3 and not PART_3_ON) or (menu.get("id") == "title_screen" and not FRONT_PAGE_ON) or menu.get("plain_roll") or (len(groups(menu)[0]) > 16 and KIND.get(menu.get("id")) not in ("exchange", "wall")) or menu.get("mode") == "stretch":
        return None
    SIZES.clear()
    MEASURE[0] = True                                          # first a dry run, to learn the sizes
    try:
        fn(menu, pics or {}, cash)
    finally:
        MEASURE[0] = False
    OVER.clear()
    return fn(menu, pics or {}, cash)


# ------------------------------------------------------------------------------------------------ which picture goes where
def wanted(menu):
    """{place: (kind, name)}; place is an option's key, "*" for the window's own picture, p0..p4 for your people."""
    mid, out = str(menu.get("id") or ""), {}
    if mid == "heart_dilemma":
        s = STORY.get(menu.get("dilemma_id"), "")
        out["*"] = s if isinstance(s, tuple) else ("card", s)
    elif mid in ("desk_career", "career_offer"):
        out["*"] = ("art", "clerk_career")
    elif mid == "heart_rename_confirm":
        for i, n in enumerate(PEOPLE):
            out["p%d" % i] = ("card", n)
    elif mid == "cc_receipt":
        m = re.search(r"Character: ([^.]+)\.", str(menu.get("subtitle")))
        out["*"] = ("standee", WHO.get(m.group(1), "") if m else "")
    elif mid == "square_land" and menu.get("square_idx") is not None:
        out["*"] = ("square", "square_%02d" % int(menu["square_idx"]))
    elif mid in ("traveller_crowd", "traveller_meet"):
        out["*"] = ("standee", str(menu.get("art") or "")[:-4])
    elif mid == "notice_r2" and menu.get("promo"):
        out["*"] = ("card", "p_%s_%d" % (menu["promo"]["career"], max(1, min(4, menu["promo"]["tier"] - 1))))
    elif mid == "notice_r2" and str(menu.get("title")) in ("Reply All", "It Blew Over", "It Stuck"):
        out["*"] = ("card", "i_replyall")
    if menu.get("new_card"):
        out["new"] = ("card", str(menu["new_card"].get("id") or ""))
    if mid == "commute_roll":
        out["*"] = ("art", "roll_dice")
    elif mid == "property_lot":
        for i in range(3):
            out["l%d" % i] = ("lot", "bld_%s_%d" % (str(menu.get("district") or "").lower(), i))
        out["road"] = ("lot", "prop_card_%s" % str(menu.get("district") or "").lower())
    elif mid == "property_list":
        rows = menu.get("rows") or []
        out["*"] = ("lot", "prop_card_%s" % str((rows[0] if rows else {}).get("district") or "northgate").lower())
    elif mid in ("desk_projects", "project_done", "favor_result"):
        a = str((menu.get("project") or {}).get("art") or menu.get("art") or "")
        if a:
            out["*"] = ("file", os.path.basename(a)[:-4])
    elif mid == "title_screen":
        out["*"] = ("loading", "loading_01_morning_commute")
    for o in menu.get("options") or []:
        k = str(o.get("key", ""))
        if not k:
            continue
        if mid == "title_mode":
            out[k] = ("artp", "season_" + k)
            continue
        if mid == "title_expansions":
            s = (k + " " + str(o.get("label") or "")).lower()
            if "season" in s:
                out[k] = ("exp_seasons", "expansion_seasons")
            elif "family" in s or "night" in s:
                out[k] = ("artp", "family_table" if "family" in s else "expansion_nightmarket")
            continue
        if mid == "project_pick":
            if o.get("art"):
                out[k] = ("file", os.path.basename(str(o["art"]))[:-4])
            continue
        if mid == "desk_home":
            if k != "bl" and k[:1] == "m":
                out[k] = ("home", k[1:])
            continue
        if mid == "desk_shop":
            out[k] = ("shopfront", {"g": "store_gear_big_buys", "h": "icon_move_house"}.get(k, "store_" + re.sub(r"[^a-z]+", "_", str(o.get("shop") or o.get("label") or "").lower()).strip("_").replace("the_", "")))
            continue
        if o.get("item_id") and mid in ("shop_visit", "news_counter_shop", "desk_gear"):
            out[k] = ("card", ("gear_" if mid == "desk_gear" else "") + str(o["item_id"]))
            continue
        if mid == "desk_nightmarket" and o.get("art"):                          # 0.8.2: the stall's own picture
            out[k] = ("exp_nightmarket", os.path.basename(str(o["art"]))[:-4])
            continue
        if o.get("card_id"):
            out[k] = ("card", o["card_id"])
        elif o.get("ambition_id"):
            out[k] = ("card", o["ambition_id"])
        elif o.get("path_id"):
            out[k] = ("card", "p_%s_1" % o["path_id"])
        elif o.get("standee"):
            out[k] = ("standee", str(o["standee"])[:-4])
            WHO[str(o.get("label"))] = str(o["standee"])[:-4]
        elif o.get("gear_id"):
            out[k] = ("start", str(o.get("art") or "")[:-4])
        elif mid in ("deck_target", "square_bump", "deck_react"):
            who = next((n for n in NAME if n in str(o.get("label"))), None)
            if who:
                out[k] = ("standee", NAME[who])
        elif mid == "property_visit" and o.get("art"):
            out[k] = ("standee", os.path.basename(str(o["art"]))[:-4])
        elif mid == "role_retire":
            out[k] = ("role", clean(o.get("label")))
    if mid in ("festival", "notice_r2") and menu.get("picture"):                               # 0.8.3: the fair, or the season
        out = {"*": ("exp_seasons", str(menu["picture"]))}
    if mid in ("square_bump", "deck_react"):
        who = next((n for n in NAME if n in str(menu.get("title")) + str(menu.get("subtitle"))), None)
        if who:
            out = {"*": ("standee", NAME[who])}
    return out


CROP = {"cards_banner_v3": (.10, .235, .90, .76), "cards_base_v2": (.10, .235, .90, .76), "cards_role": (.10, .235, .90, .76), "exp_nightmarket": (.10, .215, .90, .90)}


def find(kind, name, dirs=None):
    if not name:
        return None
    for base in dirs or [HERE]:
        for sub in {"card": ("cards_banner_v3", "cards_base_v2", "cards_role"), "standee": ("standees",), "start": ("char_creation",), "square": (os.path.join("board_kawaii", "squares"),), "loading": ("loading",),
                    "shopfront": ("074", "ui_076"),
                    "file": ("ui_0715",), "exp_nightmarket": ("exp_nightmarket",), "exp_seasons": ("exp_seasons",), "lot": (os.path.join("board_kawaii", "property"),)}.get(kind, ()):
            p = os.path.join(base, "art", sub, name + ".png")
            if os.path.isfile(p):
                im = Image.open(p)
                if sub in CROP:
                    c = CROP[sub]
                    im = im.convert("RGB").crop((int(im.width * c[0]), int(im.height * c[1]), int(im.width * c[2]), int(im.height * c[3])))
                else:
                    im = im.convert("RGB" if kind == "loading" else "RGBA")
                    if kind != "loading":
                        im.thumbnail((700, 900), Image.LANCZOS)
                return im
    return None


# ------------------------------------------------------------------------------------------------ in the game
_ST = {"pic": {}, "roles": None}


def _cat(g, name):
    """A card with no painting yet: its drawn cat on its kind's colour."""
    try:
        import grindline_fullart080 as F
        for v in (g["gp"].DECK.D or {}).values():
            for c in v if isinstance(v, list) else ():
                if isinstance(c, dict) and name and (str(c.get("id")) == name or clean(str(c.get("name") or "")) == name):
                    return F.cat_picture(c)
        return F.cat_picture({"id": "", "name": str(name), "type": "perk"})
    except Exception as exc:
        print("[bigprint] cat:", repr(exc))
        return None


def _pictures(g, menu):
    out = {}
    for place, (kind, name) in wanted(menu).items():
        if kind == "home":                                          # drawn new each time: your own home shows what you own
            try:
                a7, me = g["_ART0717"], g["gp"].PLAY.get("me")
                hs = (g["gp"].PLAY.get("data") or {}).get("housing") or a7._g("DATA")["housing"]
                here = me is not None and int(name) == int(getattr(me, "housing_idx", 0) or 0)
                q = a7.home_pil(a7.HOME_ROOM.get(hs[int(name)]["id"], "home_studio"), a7.furniture_for(me) if here else [])
                if q is not None:
                    paper = Image.new("RGBA", q.size, (252, 245, 228, 255))
                    paper.alpha_composite(q.convert("RGBA"))
                    out[place] = paper.convert("RGB")
            except Exception as exc:
                print("[bigprint] home:", repr(exc))
            continue
        if (kind, name) not in _ST["pic"]:
            im = None
            if kind == "role":
                if _ST["roles"] is None:
                    _ST["roles"] = {}
                    try:
                        import json
                        def dig(x):
                            if isinstance(x, dict):
                                if x.get("id") and x.get("name"):
                                    _ST["roles"].setdefault(clean(x["name"]), x["id"])
                                for v in x.values():
                                    dig(v)
                            elif isinstance(x, list):
                                for v in x:
                                    dig(v)
                        for fn in sorted(os.listdir(HERE)):
                            if fn.startswith("grindline") and "role" in fn and fn.endswith(".json"):
                                dig(json.load(open(os.path.join(HERE, fn), encoding="utf-8")))
                    except Exception as exc:
                        print("[bigprint] roles:", repr(exc))
                im = find("card", _ST["roles"].get(name), g.get("SEARCH_DIRS"))
            elif kind in ("artp", "artw"):
                try:
                    im = g["_ART0717"].pil(name)
                    if kind == "artw" and im.mode == "RGBA":                    # a wide view cut to the tall frame, not set at its foot
                        bg = Image.new("RGB", im.size, (246, 236, 214))
                        bg.paste(im, (0, 0), im)
                        im = bg.crop((int(im.width * .08), int(im.height * .08), int(im.width * .92), int(im.height * .92)))
                except Exception:
                    im = None
            elif kind == "art":
                try:
                    im = Image.open(g["_ART0717"].art_path(name)).convert("RGBA")
                except Exception:
                    im = None
            else:
                im = find(kind, name, g.get("SEARCH_DIRS"))
            if im is None and kind in ("card", "role") and menu.get("id") in ("deck_pack", "role_draft", "role_retire", "deck_replay"):
                im = _cat(g, name)                                  # GEM-716: no card stands there with an empty middle
            _ST["pic"][(kind, name)] = im
        if _ST["pic"][(kind, name)] is not None:
            out[place] = _ST["pic"][(kind, name)]
    return out


def _tip(mid, key, menu, dis, why):
    """0.8.2: the words for the note on this button."""
    try:
        import grindline_tips082 as tips
        o = next((q for q in list(menu.get("options") or []) + list(menu.get("tiles") or []) if str(q.get("key")) == str(key)), None)
        return tips.for_menu(mid, key, o, bool(dis), why)
    except Exception:
        return None


def install(g):
    import sys
    orig = g.get("open_structured_menu_ui")
    if orig is None or getattr(orig, "_bigprint", False):
        return False
    if "--old-windows" in sys.argv or os.environ.get("GRINDLINE_OLD_WINDOWS"):       # the one switch: everything as in 0.7.17
        print("[bigprint] off: the old windows are drawn")
        return False
    from ursina import Button, Entity, Func, Texture, color

    def _menu(menu, say_lines=None, prompt=""):
        menu = menu or {}
        mid = str(menu.get("id") or "")
        if mid == "welcome_players" and sum(not o.get("disabled") for o in menu.get("options") or []) == 1:
            g["LATEST_STATE"]["modal_meta"] = {"id": mid, "tok_map": {}}        # one answer is no question
            return g["answer_modal"](next(str(o["key"]) for o in menu["options"] if not o.get("disabled")))
        u4 = g.get("_UI074")                                                   # the same two fixes the older layer makes to a menu
        menu = getattr(u4, "_never_trapped", lambda m: m)(menu)
        if mid == "square_land":
            menu = getattr(u4, "_board_named_title", lambda m: m)(menu)
        if KIND.get(mid) == "shop":
            try:
                said = [re.sub(r"(?<=\d) = (?=\d)", " makes ", str(x)).lstrip(" ~") for x in say_lines or []]   # the key-hint filter eats "+4 = 9"
                menu = dict(menu, news=g["news_lines_0716"](said, menu.get("subtitle") or "", menu.get("options") or [], keep=2))
            except Exception:
                pass
        res = orig(menu, say_lines, prompt)                                    # sets the keys, Enter and Esc
        if mid in KIND and not (mid == "property_list" and len(menu.get("options") or []) > 6):      # more lots than that: the old list, which scrolls
            show(menu, lambda: orig(menu, say_lines, prompt))
        return res

    def turn(menu, tab, back):                                                 # companies or funds: the same window, another page
        _ST["tab"] = tab
        show(menu, back)

    def show(menu, back):
        mid = str(menu.get("id") or "")
        try:
            me = g["gp"].PLAY.get("me")
            cash = "Cash " + g["_fmt_money"](me.cash) if me is not None and not mid.startswith(("cc_", "welcome", "title_")) else ""
            if mid == "desk_qty":                                              # the name, not only its four letters
                act, _, tk = str(menu.get("title") or "").partition(" ")
                if tk in _ST.get("names", {}):
                    menu = dict(menu, title="%s %s" % (act, _ST["names"][tk]))
            if mid == "desk_stocks":
                _ST["names"] = {o["ticker"]: o["name"] for o in menu["options"] if o.get("ticker")}
                menu = dict(menu, tab=_ST.get("tab", "stocks"))
            if KIND[mid] == "wall" and me is not None:                          # the old list has names only: here each card says what it does
                say = {clean(c.get("name")): c.get("text") for pile in ("hand", "deck", "discard") for c in getattr(me, pile, None) or [] if isinstance(c, dict)}
                menu = dict(menu, options=[dict(o, words=say.get(clean(o.get("label"))) or "") for o in menu["options"]])
            got = paint(menu, _pictures(g, menu), cash)
            if got is None:
                return
            im, hits = got
            root, btns = g["modal_root"], g["modal_btns"]
            LS = g["LATEST_STATE"]
            front = KIND[mid] == "title"
            for b in list(btns):
                g["_destroy_quiet"](b)
            btns.clear()
            if front and g.get("_UI0714") is not None:                          # Sound & Music and Holiday Event live in their own file
                u14 = g["_UI0714"]
                tb = u14._ST.get("title_btns") or u14._build_title_btns()
                tb["root"].x = -0.509
                for w_ in ("sound", "holiday"):
                    if not getattr(tb[w_]["txt"], "_large", False):
                        tb[w_]["txt"].scale *= 1.35
                        tb[w_]["txt"]._large = True
            root.y = g.get("MODAL_Y_0716", -0.060)                               # some older windows moved the whole layer up
            dy = 0.060 if front else -0.003
            g["modal_title"].text = g["modal_body"].text = ""
            k = 1.0 / 1080
            sheet = Entity(parent=root, model="quad", texture=Texture(im), scale=(im.width * k, im.height * k), position=(0, dy, -0.012), color=color.white, unlit=True)
            btns.append(sheet)
            for (x0, y0, x1, y1), key, dis, why, r in hits:
                b = Button(text="", parent=root, model="quad", scale=((x1 - x0) * k, (y1 - y0) * k),
                           position=(((x0 + x1) / 2 - im.width / 2) * k, (im.height / 2 - (y0 + y1) / 2) * k + dy, -0.02),
                           color=color.rgba32(255, 255, 255, 0), highlight_color=color.rgba32(120, 214, 170, 0 if dis else 50), pressed_color=color.rgba32(120, 214, 170, 110))
                b.tip082 = _tip(mid, key, menu, dis, why)
                b.on_click = Func(g["show_action_toast"], g["_no_bang"](why or "Not available right now"), 2.2) if dis else Func(turn, menu, key[1:], back) if key.startswith("#") else Func(g["answer_modal"], key)
                btns.append(b)
            if KIND[mid] == "name":                                            # the letters you type, large, on the white line
                bx = NAME_BOX
                LS["modal_text_widget"] = g["_add_modal_txt"]("(type a name)", 0.0, (im.height / 2 - (bx[1] + bx[3]) / 2) * k - 0.003, scale=1.30,
                                                              origin=(0, 0), col=g["INK_DARK"], colorize=False, z=-0.03)
            if mid == "role_retire" and any(o.get("key") == "b" for o in menu.get("options") or []):
                LS["modal_meta"].setdefault("tok_map", {})[""] = "b"           # Esc goes back; it used to retire the first card
            root.enabled = True
            ov = g.get("LOADING_OVERLAY_0713") if front else None
            if ov is not None and ov.ready and not ov.dismissed:               # r2, hand play: the loading page lay unseen under the front page
                ov.dismiss()                                                    # and swallowed the first click
        except Exception as exc:
            import traceback
            traceback.print_exc()
            print("[bigprint] %s: %r. The old window opens instead." % (mid, exc))
            back()

    _menu._bigprint = True
    g["open_structured_menu_ui"] = _menu

    u10, um = sys.modules.get("grindline_ui0710"), sys.modules.get("grindline_ui0717_market")
    if PART_3_ON and u10 is not None and um is not None and hasattr(um, "TILES"):
        mk_orig = u10.open_market

        def _market():
            done = mk_orig()
            hub = u10._ST.get("hub")
            if not done or hub is None:
                return done
            try:
                kinds, tiles, pics = u10._ST["checks"].get("market_hub") or [], [], {}
                for kind, label, blurb, rgb, key, *_ in um.TILES:
                    if kind in kinds:
                        line, closed = um._tile_line(kind, u10)
                        tiles.append({"key": kind, "name": label + (" [%s]" % key if key else ""), "blurb": blurb, "line": line, "closed": closed})
                        pics[kind] = u10._icon_pil(kind, rgb)
                me = g["gp"].PLAY.get("me")
                im, hits = paint({"id": "market_hub", "tiles": tiles}, pics, "Cash " + g["_fmt_money"](me.cash))
                sheet = Texture(im)
                for c in list(hub.children):                               # the old one goes; the dark cloth behind it stays
                    if float(c.scale_x) < 3.0 or type(c).__name__ == "Text":
                        g["_destroy_quiet"](c)
                k = 1.0 / 1080
                Entity(parent=hub, model="quad", texture=sheet, scale=(im.width * k, im.height * k), position=(0, -0.003, 0.02), color=color.white, unlit=True)
                for (x0, y0, x1, y1), key, dis, why, _r in hits:
                    b = Button(text="", parent=hub, model="quad", scale=((x1 - x0) * k, (y1 - y0) * k),
                               position=(((x0 + x1) / 2 - im.width / 2) * k, (im.height / 2 - (y0 + y1) / 2) * k - 0.003, 0.01),
                               color=color.rgba32(255, 255, 255, 0), highlight_color=color.rgba32(120, 214, 170, 50), pressed_color=color.rgba32(120, 214, 170, 110))
                    b._bubble_skip = True
                    b.on_click = Func(u10.close_market) if key == "close" else Func(u10._market_pick, key)
                    b.tip082 = _tip("market_hub", key, {"tiles": tiles}, dis, why)
            except Exception as exc:
                import traceback
                traceback.print_exc()
                print("[bigprint] market: %r. The old window opens instead." % exc)
                u10.close_market()
                return mk_orig()
            return done
        g["open_market"] = _market
        u10.open_market = _market
        mb = (u10._ST.get("market_btn") or {}).get("btn")
        if mb is not None:
            mb.on_click = Func(_market)

    ev_orig = g.get("open_city_event_modal")
    if ev_orig is not None:
        def _event(ev, week=1, blocking=True):
            ev_orig(ev, week, blocking)
            wt = ((g.get("WINDOW_TEXT_061") or {}).get("events") or {}).get(str(ev.get("event_id") or ""), {})
            cap = re.sub(r"\s*\([^)]*[+\-][^)]*\)", "", clean(wt.get("caption") or ev.get("caption") or ""))    # the numbers get their own line
            eff = clean(wt.get("effect_line") or ev.get("effect_short") or "")
            if g["gp"].PLAY.get("dice") == "own" and str(ev.get("event_id")) in ("ev_windfall", "ev_claims", "ev_hr"):      # you have rolled: this page says what came of it
                wt, eff = dict(wt, button_label="Continue"), clean(ev.get("caption") or "")
            show({"id": "city_event", "title": _whose_week(g) + str(wt.get("title") or ev.get("name") or "Crosstown Event"), "subtitle": cap, "big": eff,
                  "options": [{"key": "__CE_OK__", "button_label": clean(wt.get("button_label") or "Continue")}]}, lambda: ev_orig(ev, week, blocking))
        g["open_city_event_modal"] = _event

    wk_orig, wk_root = g.get("open_eow_modal"), g.get("eow_modal_root")
    if PART_2_ON and wk_orig is not None and wk_root is not None:
        def _week(pay, blocking=True):
            seen, rich = {}, g["_apply_rich_text"]

            def spy(ent, text, *a, **k):                                       # read the lines the old window is about to write
                seen[id(ent)] = text
                return rich(ent, text, *a, **k)
            r17, extra = getattr(g["gp"], "R17", None), []
            if r17 is not None:                                                # the 401k, Auto-Invest and your project get rows of their own
                real = r17.sunday_lines
                r17.sunday_lines = lambda p: (extra.extend(x for x in real(p) if x), [])[1]
            g["_apply_rich_text"] = spy
            try:
                wk_orig(pay, blocking)
            finally:
                g["_apply_rich_text"] = rich
                if r17 is not None:
                    del r17.sunday_lines
            try:
                for e in _ST.pop("week", []):
                    g["_destroy_quiet"](e)
                rows = []
                for l in str(seen.get(id(g["eow_nums_txt"]), "")).split("\n"):
                    m = re.match(r"^(Your promotion|Cash|Sunday's bills|Sunday paid you|Rent paid|Rent|Hours worked|Stocks|Everything you own|Herald|Your 401k|401k|Auto-Invest):?\s+(.*)$", l.strip())
                    if m:
                        rows.append([{"Everything you own": "All you own", "Your promotion": "Promotion", "Sunday paid you": "Sunday paid"}.get(m.group(1), m.group(1)), m.group(2)])
                    elif rows and l.strip():
                        rows[-1][1] += " " + l.strip()
                    elif l.strip():
                        rows.append(["", l.strip()])
                at = next((i for i, q in enumerate(rows) if q[0] == "All you own"), len(rows))
                rows[at:at] = [["Helped", x.split(": ", 1)[1]] if x.startswith("What helped you: ") else ["Your 401k" if "401k" in x else "Auto-Invest" if "Auto-Invest" in x else "Next Sunday" if x.startswith("Next Sunday ") else "And", x.replace("Next Sunday the", "The", 1)] for x in extra]
                im, hits = paint({"id": "week_closed", "title": _whose_week(g) + str(g["eow_title_txt"].text).capitalize(), "roz": re.sub(r"^Roz Tuttle: (\w)", lambda q: q.group(1).upper(), str(pay.get("roz_line") or "")) or "The week settles across Crosstown.",
                                  "rows": rows, "next": str(g["eow_cont_txt"].text)})
                k, made = 1.0 / 1080, []
                _ST["week"] = made
                for c in list(wk_root.children):
                    if float(c.scale_x) < 2.0 or type(c).__name__ == "Text":
                        c.enabled = False
                made.append(Entity(parent=wk_root, model="quad", texture=Texture(im), scale=(im.width * k, im.height * k), position=(0, -0.055, -0.05), color=color.white, unlit=True))
                for (x0, y0, x1, y1), key, _d, _w, _r in hits:
                    b = Button(text="", parent=wk_root, model="quad", scale=((x1 - x0) * k, (y1 - y0) * k),
                               position=(((x0 + x1) / 2 - im.width / 2) * k, (im.height / 2 - (y0 + y1) / 2) * k - 0.055, -0.06),
                               color=color.rgba32(255, 255, 255, 0), highlight_color=color.rgba32(120, 214, 170, 50), pressed_color=color.rgba32(120, 214, 170, 110))
                    b.on_click = Func(g["close_eow_modal"], True) if key == "go" else Func(g["open_stat_sheet"], "You")
                    b.tip082 = (clean(str(g["eow_cont_txt"].text)), _tip("week_closed", "go", {}, False, "")[1]) if key == "go" else _tip("week_closed", key, {}, False, "")
                    made.append(b)
            except Exception as exc:
                import traceback
                traceback.print_exc()
                print("[bigprint] week closed: %r. The old window opens instead." % exc)
                wk_orig(pay, blocking)
                for e in _ST.pop("week", []):
                    g["_destroy_quiet"](e)
                for c in list(wk_root.children):
                    c.enabled = True
        g["open_eow_modal"] = _week

    su_orig, su_root = g.get("open_setup_modal"), g.get("setup_modal_root")
    if su_orig is not None and su_root is not None:
        def _setup(info=None):
            su_orig(info)
            if _ST.get("dice"):
                return
            try:
                im, hits = paint({"id": "welcome_difficulty", "title": "Who rolls the dice?", "subtitle": "You can press Tab for your stats and ? for help at any time.",
                                  "options": [{"key": "system", "button_label": "The game rolls \u00b7 You watch the dice on the screen."},
                                              {"key": "own", "button_label": "I roll my own dice \u00b7 Roll on the table, then press the number you got."}]})
                for c in list(su_root.children):                               # the old window goes; the dark cloth behind it stays
                    if float(c.scale_x) < 2.0:
                        c.enabled = False
                k = 1.0 / 1080
                Entity(parent=su_root, model="quad", texture=Texture(im), scale=(im.width * k, im.height * k), position=(0, -0.03, -0.05), color=color.white, unlit=True)
                for (x0, y0, x1, y1), key, _d, _w, _r in hits:
                    b = Button(text="", parent=su_root, model="quad", scale=((x1 - x0) * k, (y1 - y0) * k),
                               position=(((x0 + x1) / 2 - im.width / 2) * k, (im.height / 2 - (y0 + y1) / 2) * k - 0.03, -0.06),
                               color=color.rgba32(255, 255, 255, 0), highlight_color=color.rgba32(120, 214, 170, 50), pressed_color=color.rgba32(120, 214, 170, 110))
                    b.on_click = Func(g["close_setup_modal"], key)
                    b.tip082 = ("The game rolls", "Quicker. You watch the die on the screen.") if key == "system" else ("I roll my own", "Take a real die from the drawer. The game asks what you rolled.")
                _ST["dice"] = True
            except Exception as exc:
                print("[bigprint] dice window: %r" % exc)
        g["open_setup_modal"] = _setup
    return True
