/* GRINDLINE in the browser: character creation with its art (Webz, GEM-378).
   The rules engine still asks the questions and decides everything; this only draws its first four
   questions (career path, how hard, how many players, who rolls the dice) as picture tiles instead of
   a line of text buttons. One thing here is the page's own: which of your career's three looks stands
   on the board. That is a picture choice only, kept in this browser.
   Order (the studio's rule): how hard, then dice, then your character. The engine asks career first, so the
   page asks in our order, holds the answers, and hands all four over together in the engine's own order.
   If the game's welcome text cannot be read, the engine's order is used unchanged. */
(function () {
  "use strict";
  var LOOK_KEY = "grindline:look";
  // career words in the engine's own list -> the art's name for that career
  var CAREER_ART = [[/corporate|finance|business/i, "business"], [/tech|code/i, "tech"], [/trade|logistic|repair/i, "repair"],
    [/health|wellness|care/i, "healthcare"], [/creator|media/i, "creator"], [/hospitality|service|food/i, "hospitality"]];
  var STEPS = [
    { re: /^\s*pick your career path/i, id: "career", n: 4, title: "Who are you in Crosstown?", sub: "Pick the work you walk into on Monday. You can change jobs later; you can't change where you started." },
    { re: /^\s*how hard\?/i, id: "hard", n: 1, title: "How hard should the city be?", sub: "Same rules either way. This sets how much room you start with." },
    { re: /^\s*how many players at this computer/i, id: "players", n: 3, title: "How many of you are playing?", sub: "Up to four at one screen, passing the mouse. The rest of the table is played by the city." },
    { re: /^\s*roll your own dice/i, id: "dice", n: 2, title: "Who rolls the dice?", sub: "Interviews are a d20. Roll your own at the table and type the number, or let the game roll." }
  ];
  function el(tag, cls, text) { var e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }
  function look() { try { return localStorage.getItem(LOOK_KEY) || ""; } catch (e) { return ""; } }
  function setLook(v) { try { localStorage.setItem(LOOK_KEY, v); } catch (e) {} }
  function careerKey(label) { for (var i = 0; i < CAREER_ART.length; i++) if (CAREER_ART[i][0].test(label)) return CAREER_ART[i][1]; return ""; }
  function standee(art, build, id) { return art && art.standees && art.standees[id] ? "art/web/standees/" + id + ".webp?v=" + build : ""; }
  function split(label) { var k = label.indexOf(": "); return k > 0 && k < 48 ? [label.slice(0, k), label.slice(k + 2)] : [label, ""]; }

  function tile(pic, head, rest, onpick, busy) {
    var b = el("button", "ctile");
    b.type = "button"; b.disabled = !!busy;
    var p = el("span", "cpic");
    if (pic && /\.webp/.test(pic)) { var im = el("img"); im.src = pic; im.alt = ""; im.loading = "lazy"; p.appendChild(im); }
    else p.appendChild(el("span", "cglyph", pic || ""));
    b.appendChild(p); b.appendChild(el("b", "", head));
    if (rest) b.appendChild(el("small", "", rest));
    b.onclick = onpick;
    return b;
  }

  // ---- our order: held answers, newest last
  var ORDER = ["hard", "dice", "players", "career"], ENGINE = ["career", "hard", "players", "dice"];
  var held = {}, DIFF = null, lastArgs = null, picking = false;
  try {
    fetch("game/grindline_voice.json").then(function (r) { return r.json(); }).then(function (v) {
      var d = (v.welcome || {}).difficulty || {};
      if (d.story && d.thick && d.master) DIFF = [d.story, d.thick, d.master].map(function (t, i) { return { key: String(i + 1), label: t }; });
    }).catch(function () {});
  } catch (e) {}
  function reset() { held = {}; picking = false; lastArgs = null; }
  function atStart(snap) { return !!(DIFF && snap && !snap.menu && !snap.answers_used && STEPS[0].re.test((snap.prompt || "").trim())); }
  // Back inside creation: true when the page handled it itself
  function back(snap) {
    if (!atStart(snap) || !lastArgs) return false;
    if (picking) picking = false;
    else for (var i = ORDER.length - 1; i >= 0; i--) if (held[ORDER[i]] != null) { delete held[ORDER[i]]; break; }
    redraw(); return true;
  }
  function redraw() { var a = lastArgs; a[0].innerHTML = ""; render.apply(null, a); }

  function render(box, snap, answer, art, build, busy) {
    lastArgs = [box, snap, answer, art, build, busy];
    if (!atStart(snap)) return draw(box, snap, answer, art, build, busy, null);
    var id = "career";
    for (var i = 0; i < ORDER.length; i++) if (held[ORDER[i]] == null) { id = ORDER[i]; break; }
    var step = STEPS.filter(function (s) { return s.id === id; })[0];
    var view = { prompt: snap.prompt, choices: id === "hard" ? DIFF : snap.choices };
    return draw(box, view, function (key, label) {
      held[id] = key;
      if (id !== "career") { redraw(); return; }
      answer(ENGINE.map(function (k) { return held[k]; }), label);
    }, art, build, busy, step);
  }

  function draw(box, snap, answer, art, build, busy, forced) {
    var prompt = (snap.prompt || "").trim(), step = forced;
    if (!step) for (var i = 0; i < STEPS.length; i++) if (STEPS[i].re.test(prompt)) { step = STEPS[i]; break; }
    if (!step || snap.menu) return false;
    var choices = snap.choices || [];
    if ((step.id === "career" || step.id === "hard") && !choices.length) return false;   // not the list we know: leave it to the plain view
    box.appendChild(el("div", "cstep", "Character creation \u00b7 step " + step.n + " of " + STEPS.length));
    box.appendChild(el("div", "title", step.title));
    box.appendChild(el("div", "sub", step.sub));
    var row = el("div", "ctiles"); box.appendChild(row);
    if (step.id === "career") {
      choices.forEach(function (c) {
        var hr = split(c.label), key = careerKey(hr[0]);
        row.appendChild(tile(standee(art, build, "standee_player_" + key + "_1") || "\u2605", hr[0], hr[1], function () {
          var looks = [1, 2, 3].map(function (n) { return "standee_player_" + key + "_" + n; }).filter(function (id) { return standee(art, build, id); });
          if (looks.length < 2) { if (looks[0]) setLook(looks[0]); answer(c.key, hr[0]); return; }
          // the page's own step: which look stands on the board
          picking = true;
          box.innerHTML = "";
          box.appendChild(el("div", "cstep", "Character creation \u00b7 " + hr[0]));
          box.appendChild(el("div", "title", "Pick your look"));
          box.appendChild(el("div", "sub", "This is the standee that walks the board for you. It changes nothing but the picture."));
          var r2 = el("div", "ctiles looks"); box.appendChild(r2);
          looks.forEach(function (id, j) { r2.appendChild(tile(standee(art, build, id), "Look " + (j + 1), "", function () { setLook(id); picking = false; answer(c.key, hr[0]); })); });
          var back = el("button", "small", "\u2190 A different career"); back.type = "button";
          back.onclick = function () { picking = false; redraw(); };
          box.appendChild(back);
        }, busy));
      });
    } else if (step.id === "hard") {
      var glyph = ["\u2615", "\u23F0", "\u26A1"];
      choices.forEach(function (c, j) { var hr = split(c.label); row.appendChild(tile(glyph[j] || "\u2022", hr[0], hr[1], function () { answer(c.key, hr[0]); }, busy)); });
    } else if (step.id === "players") {
      // The browser's rules engine plays a two-to-four player season as bare dice rolls with no hands or choices
      // (the real pass-the-mouse table is in the PC game's 3D front), so only the solo season is offered here.
      [1, 2, 3, 4].forEach(function (n) {
        var id = n === 1 ? (look() || "standee_you") : "standee_player_" + (n);
        var t = tile(standee(art, build, id) || String(n), n === 1 ? "Just me" : n + " players", n === 1 ? "Three rivals played by the city" : "On the PC game for now", function () { answer("1", "Just me"); }, busy || n > 1);
        row.appendChild(t);
      });
      box.appendChild(el("div", "cnote", "Pass-the-mouse play for two to four is in the PC version. It comes to the browser when the full table does."));
    } else {
      row.appendChild(tile("\uD83C\uDFB2", "I roll my own dice", "Roll a real d20 and type what you got", function () { answer("y", "I roll my own dice"); }, busy));
      row.appendChild(tile("\uD83E\uDD16", "The game rolls", "Same odds, rolled for you", function () { answer("n", "The game rolls"); }, busy));
    }
    return true;
  }
  window.GLCreate = { render: render, look: look, reset: reset, back: back, asked: function () { return DIFF ? ORDER.length : 0; } };
})();
