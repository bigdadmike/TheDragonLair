"""GRINDLINE 0.8.0 in the window: the nine welcome pages, a new feat at every promotion, and your own page (skills, feats, the weekly ability).

The pages are Dexter's (grindline_welcome080_screens, grindline_skills_screens), shown by grindline_skills_window. Every one of them answers a menu
the engine asked, so a save plays them back like any other window. Nothing here decides anything."""
import sys
import time

_G, _ST = {}, {"win": None, "look": None}
PASSIVE = {"corporate": "+2 on every interview", "tech": "Study cards take 2 hours less", "trades": "Trade classes are free up to tier 3",
           "healthcare": "A Burnout card goes away every 4 weeks", "creator": "One shift in six pays double", "finance": "Trading takes no time",
           "hospitality": "Food costs half, and you never get Hangry", "entrepreneur": "Nobody can fire you"}


def _g(k, d=None):
    return _G.get(k, d)


def _part():
    r = getattr(_g("gp"), "R17", None)
    s = r.get("skills") if r is not None else None
    me = _g("gp").PLAY.get("me")
    return s if s is not None and me is not None and s.of(me) is not None else None


# ------------------------------------------------------------------------------------------------ two pages in the shape PageWindow wants
class FeatPage:
    """A promotion: one feat, all 32 on four tabs."""

    def __init__(self, sk, menu):
        self.sk, self.menu, self.tab, self.picked = sk, menu, "work", []

    def paint(self, hover=None):
        import grindline_skills_screens as K
        return K.paint_feats(self.sk.doc, dict(tab=self.tab, picked=self.picked, owned=self.menu["owned"], need=1, grey=self.menu["grey"],
                                               title=self.menu["title"], sub=self.menu["subtitle"], can_back=False), hover)

    def click(self, tok):
        kind, _, i = str(tok).partition(":")
        if kind == "tab":
            self.tab = i
        elif kind == "feat" and i not in self.menu["owned"]:
            self.picked = [] if i in self.picked else [i]
        elif tok == "next" and self.picked:
            return "done"
        return None

    def answer(self):
        return self.picked[0]


class SheetPage:
    """You: skills, feats, the two weekly limits, and the button of your weekly ability. can_use is False when it isn't your turn."""

    def __init__(self, sk, me, sheet, can_use=True):
        self.sk, self.me, self.sh, self.can_use, self.all, self.use = sk, me, sheet, can_use, False, False

    def paint(self, hover=None):
        import grindline_skills_screens as K
        sh, gp = self.sh, _g("gp")
        data = gp.PLAY.get("data") or {}
        n = int((data.get("meta") or {}).get("max_weeks") or 24)
        g76 = getattr(gp, "G076", None)
        xp = int(getattr(self.me, "experience", 0) or 0)
        st = dict(sh, name=(_g("LATEST_STATE") or {}).get("player_display_name") or "You", week_line=f"Week {gp.PLAY.get('week')}" + (f" of {n}" if n < 100 else ""),
                  xp_line=f"Tier {sh['tier']}" + (f", {xp} Experience" if g76 is not None else ""), passive=PASSIVE.get(sh["path"], ""), all_skills=self.all)
        if not self.can_use and sh["ability_state"] == "ready":
            st.update(ability_state="no", ability_why="Ready. Use it on your turn, while your hand is out.")
        doc = dict(self.sk.doc, rules=dict(self.sk.doc["rules"], weekly_hours_cap=self.sk.cap_h, weekly_cash_cap=self.sk.cap_c))
        return K.paint_sheet(doc, st, hover)

    def click(self, tok):
        if tok == "all_skills":
            self.all = not self.all
        elif tok == "use_ability":
            self.use = True
            return "done"
        elif tok == "":
            return "back"
        return None


# ------------------------------------------------------------------------------------------------ on the screen
def _open(page, menu_id, end):
    """Show a page over everything. end(how, page) gets "done" or "back"."""
    import grindline_skills_window as SW
    ls = _g("LATEST_STATE")
    _g("clear_modal_ui")()
    ls["waiting_modal"] = True
    ls["modal_tokens"], ls["modal_meta"] = [], {"id": menu_id, "tok_map": {}, "enter_val": "", "input_mode": "page"}

    def _end(how, pg):
        _ST["win"] = None
        ls["waiting_modal"] = False
        ls["modal_tokens"], ls["modal_meta"] = [], {}
        ls["answered_at"] = time.time()
        end(how, pg)
    _ST["win"] = SW.PageWindow(page, _end, sound=lambda: _g("play_sfx")("ui_click"))


def _welcome(menu):
    def end(how, pg):
        _g("ANS_Q").put(pg.answer() if how == "done" else "")
    _open(menu["page"], "welcome080", end)


def _feat(menu):
    _open(FeatPage(_part(), menu), "feat_pick", lambda how, pg: _g("ANS_Q").put(pg.answer()))


def _sheet(menu):
    _open(SheetPage(_part(), _g("gp").PLAY["me"], menu["sheet"]), "skills_sheet", lambda how, pg: _g("ANS_Q").put("u" if pg.use else ""))


def open_you():
    """The name plate on the top bar, or the U key: your own page. On your turn it can use the ability; at any other time it only shows."""
    sk, ls = _part(), _g("LATEST_STATE")
    if sk is None:
        return _g("open_stat_sheet")("You")
    if _ST["win"] is not None or ls.get("waiting_modal"):
        return None
    if _g("_UI0716") is not None and _g("_UI0716").pause_is_open():          # one window at a time (Oracle: Esc, then this key)
        return None
    if ls.get("waiting_pick"):
        return _g("_UI0717M").open_r17_desk("sheet")
    me = _g("gp").PLAY["me"]
    _open(SheetPage(sk, me, sk.character_sheet(me), can_use=False), "skills_look", lambda how, pg: None)
    return True


def open_money():
    """0.8.3 (Oracle): the Cash figure on the top bar. One line for each change this week, with what caused it. Looking changes nothing."""
    ls, gp = _g("LATEST_STATE"), _g("gp")
    me = gp.PLAY.get("me")
    if me is None or _ST["win"] is not None or ls.get("waiting_modal") or (_g("_UI0716") is not None and _g("_UI0716").pause_is_open()):
        return None
    import grindline_cashbook083 as CB
    _open(CB.Page(me, gp.PLAY.get("week"), me.cash), "money_look", lambda how, pg: _g("open_stat_sheet")("You") if how == "stats" else None)
    return True


def _plate():
    """Top bar: when your weekly ability is ready, the plate with your name says so, in the place of the square you stand on."""
    T = sys.modules.get("grindline_ui0717_table")
    if T is None:
        return
    old_vals, old_who, old_build = T._values, T._who_pil, T._build

    def _values():
        v = old_vals()
        sk = _part()
        if sk is not None:
            me = _g("gp").PLAY["me"]
            sh = sk.ability_block(me, None)
            if sh is None and _g("LATEST_STATE").get("waiting_pick"):
                v["who"] = (v["who"][0], v["who"][1], "\x01" + sk.ability(me)["name"] + ": ready")
        return v

    def _who_pil(w, week, job, place):
        if not place.startswith("\x01"):
            return old_who(w, week, job, place)
        from PIL import ImageDraw
        im = old_who(w, week, job, "")
        d, k, t = ImageDraw.Draw(im), T.K, place[1:]
        f = T._fit(d, t, 21, w - 24)
        x1 = min(w * k - 1, d.textlength(t, font=f) + 24 * k)
        d.rounded_rectangle([0, 72 * k, x1, 103 * k], 14 * k, fill=(176, 234, 204), outline=T.INK, width=2 * k)
        d.text((12 * k, 87 * k), t, font=f, fill=T.INK, anchor="lm")
        return im

    def _build():
        old_build()
        T._ST["seg"]["who"]["ent"].on_click = open_you
        T._ST["seg"]["cash"]["ent"].on_click = open_money
    T._values, T._who_pil, T._build = _values, _who_pil, _build
    seg = (T._ST.get("seg") or {}).get("who")
    if seg is not None:
        seg["ent"].on_click = open_you
        T._ST["seg"]["cash"]["ent"].on_click = open_money


def install(g):
    global _G
    _G = g
    old_menu, old_input = g["open_structured_menu_ui"], g["input"]
    mine = {"welcome080": _welcome, "feat_pick": _feat, "skills_sheet": _sheet}

    def _menu(menu, say_lines=None, prompt=""):
        fn = mine.get((menu or {}).get("id"))
        return fn(menu) if fn is not None else old_menu(menu, say_lines, prompt)

    for k in vars(old_menu):
        setattr(_menu, k, getattr(old_menu, k))

    def _input(key):
        if _ST["win"] is not None:                               # the page has its own keys; the table under it hears none
            return
        if key == "u" and _part() is not None and not g["LATEST_STATE"].get("waiting_modal") and not g["LATEST_STATE"].get("chat_open"):
            open_you()
            return
        return old_input(key)
    for k in vars(old_input):
        setattr(_input, k, getattr(old_input, k))
    g["open_structured_menu_ui"], g["input"], g["open_you"] = _menu, _input, open_you
    _plate()
