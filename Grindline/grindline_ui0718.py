"""GRINDLINE 0.7.18: "Finish My Season" in the window.

season_won   the night somebody wins: the last page prints as before, and its green button is Finish My Season.
end_year     a row in the Menu, while the season is won and you are still playing. It asks once more (the engine's own menu).
The words come from the menu and from grindline_finish0718.json; nothing here decides anything."""
_G, _ST = {}, {"asking": False, "help": None, "row": None, "home": None}


def _g(k, d=None):
    return _G.get(k, d)


def _fin():
    r = getattr(_g("gp"), "R17", None)
    return r.get("finish") if r is not None else None


def _answer(val):
    if not _ST["asking"]:
        return
    _ST["asking"] = False
    _g("play_sfx")("ui_click")
    _g("finale_root").enabled = False
    _dress(False)
    ls = _g("LATEST_STATE")
    ls["waiting_modal"] = False
    ls["modal_tokens"], ls["modal_meta"] = [], {}
    ls["answered_at"] = __import__("time").time()
    _g("ANS_Q").put(val)


def _dress(asking, menu=None):
    """The last page's own buttons: two while it asks, the usual three after that."""
    from ursina import Func, Text
    new, same, quit_ = ((_g("finale_%s_btn" % k), _g("finale_%s_txt" % k)) for k in ("new", "same", "quit"))
    if _ST["home"] is None:
        _ST["home"] = [(b.x, b.scale_x, t.text) for b, t in (new, same, quit_)]
        _ST["help"] = Text("", parent=_g("finale_root"), position=(0.05, -0.292, -0.02), origin=(0, 0), scale=0.78, color=_g("INK_DARK"))
    for (b, t), (x, w, words) in zip((new, same, quit_), _ST["home"]):
        b.x = t.x = x
        b.scale_x, t.text = w, words
        b.enabled = t.enabled = True
    _ST["help"].enabled = bool(asking)
    if not asking:
        return
    o = menu["options"]
    for (b, t), x, w, opt in ((new, -0.42, 0.38, o[0]), (same, 0.43, 0.36, o[1])):
        b.x = t.x = x
        b.scale_x, t.text = w, opt["button_label"]
        b.on_click = Func(_answer, opt["key"])
    quit_[0].enabled = quit_[1].enabled = False
    _ST["help"].text = str(menu.get("subtitle") or "").replace(". ", ".\n", 1)
    _ST["help"].enabled = True


def _ask(menu):
    ls = _g("LATEST_STATE")
    _g("clear_modal_ui")()
    _g("show_herald_finale")(dict(menu.get("result") or {}))
    ls["waiting_modal"] = True
    ls["modal_tokens"], ls["modal_meta"] = [], {"id": "season_won", "tok_map": {}, "enter_val": "f", "input_mode": "buttons"}
    _ST["asking"] = True
    _dress(True, menu)


def _pause_row():
    """"End the Year Here" under the Menu's other rows, only in the weeks after a win."""
    u16 = _g("_UI0716")
    p = u16._ST.get("pause") if u16 is not None else None
    if p is None:
        return
    if _ST["row"] is None:
        from ursina import Button, Func, Text, color
        b = Button(text="", parent=p["root"], model="quad", scale=(0.44, 0.066), position=(0, -0.268, -0.01), color=color.rgb32(244, 244, 244), highlight_color=color.white)
        bub = u16._mod("grindline_bubble")
        if bub is not None:
            bub.style(b, "end")
        b.on_click = Func(_end_year)
        _ST["row"] = (b, Text("End the Year Here", parent=p["root"], position=(0, -0.268, -0.02), origin=(0, 0), scale=0.76, color=_g("INK_DARK")))
    f = _fin()
    on = f is not None and bool(f.on)
    if on:
        _ST["row"][1].text = f.w["stop_early"]["menu_button"]
    for x in _ST["row"]:
        x.enabled = on


def _end_year():
    _g("_UI0716").close_pause()
    if not _g("LATEST_STATE").get("waiting_pick"):
        return _g("show_action_toast")("You can end the year on your turn, while your hand is out.", 2.2)
    _g("_UI0717M").open_r17_desk("end_year")


def install(g):
    global _G
    _G = g
    old_menu, old_input, old_page, u16 = g["open_structured_menu_ui"], g["input"], g["show_herald_finale"], g["_UI0716"]

    def _menu(menu, say_lines=None, prompt=""):
        if isinstance(menu, dict) and menu.get("id") == "season_won":
            return _ask(menu)
        return old_menu(menu, say_lines, prompt)

    def _input(key):
        if _ST["asking"] and g["finale_root"].enabled:           # only Enter, or a click, answers this page
            if key == "enter":
                _answer("f")
            return
        mid = str((g["LATEST_STATE"].get("modal_meta") or {}).get("id") or "")
        if key == "enter" and g["modal_root"].enabled and mid.startswith(("cc_step_", "welcome_", "heart_intake_dream")):    # NetRunner: the choice under the mouse is green, so Enter takes it
            from ursina import mouse
            h = mouse.hovered_entity
            if h is not None and h in g["modal_btns"] and callable(getattr(h, "on_click", None)):
                return h.on_click()
        return old_input(key)
    for k in vars(old_input):
        setattr(_input, k, getattr(old_input, k))

    def _page(res, preview_mode=False):
        _ST["asking"] = False
        if _ST["home"] is not None:
            _dress(False)
        return old_page(res, preview_mode)

    old_pause = u16.open_pause

    def _pause():
        old_pause()
        _pause_row()
    u16.open_pause = _pause
    for k, v in list(g.items()):
        if v is old_pause:
            g[k] = _pause
    g["open_structured_menu_ui"], g["input"], g["show_herald_finale"] = _menu, _input, _page
