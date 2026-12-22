/* GRINDLINE in the browser: the Goals page (Webz). The five ways to win, what each still needs, and everyone at the table.
   The facts come from bridge.py (_goals), which reads the game's own table. Nothing here touches the rules. */
(function () {
  "use strict";
  var d = document, open = d.getElementById("btnGoals"), tab = "me";
  var dlg = d.createElement("dialog"); dlg.id = "goals"; dlg.setAttribute("aria-labelledby", "goalsT"); d.body.appendChild(dlg);
  function el(tag, cls, text) { var x = d.createElement(tag); if (cls) x.className = cls; if (text != null) x.textContent = text; return x; }
  function usd(n) { return (n < 0 ? "-$" : "$") + Math.abs(n).toLocaleString("en-US"); }
  function bar(pct, label) {
    var b = el("div", "gbar"), i = el("i"); i.style.width = Math.max(0, Math.min(100, pct)) + "%"; b.appendChild(i);
    b.setAttribute("role", "img"); b.setAttribute("aria-label", label + ": " + pct + "%"); return b;
  }
  function mine(g, box) {
    g.wins.forEach(function (w, n) {
      var top = n === 0 && !w.closed, r = el("section", "gwin" + (top ? " top" : "") + (w.closed ? " closed" : ""));
      var im = el("img"); im.src = "art/web/ui/win_" + w.id + ".webp"; im.alt = ""; im.onerror = function () { im.remove(); }; r.appendChild(im);
      var c = el("div", "gbody"), h = el("div", "ghead"); h.appendChild(el("h3", "", w.name));
      if (w.closed) h.appendChild(el("span", "late", "Too late for this one now")); else if (top) h.appendChild(el("span", "near", "your closest"));
      h.appendChild(bar(w.pct, w.name)); h.appendChild(el("b", "gpct", w.pct + "%")); c.appendChild(h);
      var u = el("ul"); w.needs.forEach(function (q) {
        var l = el("li", q[1] ? "met" : ""); var t = el("span", "tick", q[1] ? "\u2713" : ""); t.setAttribute("role", "img"); t.setAttribute("aria-label", q[1] ? "done:" : "still to do:");
        l.appendChild(t); l.appendChild(d.createTextNode(q[0])); u.appendChild(l);
      });
      c.appendChild(u); r.appendChild(c); box.appendChild(r);
    });
  }
  function everyone(g, box) {
    g.seats.forEach(function (s) {
      var r = el("section", "gseat" + (s.you ? " top" : "")), a = el("div", "who");
      a.appendChild(el("h3", "", s.you ? "You" : s.name)); a.appendChild(el("small", "", (s.job ? s.job + ", " : "") + "tier " + s.tier)); r.appendChild(a);
      var m = el("dl"); [["Worth", usd(s.worth)], ["Cash", usd(s.cash)], ["Clout", s.clout], ["Credentials", s.credentials], ["Joy", s.joy]].forEach(function (k) {
        var x = el("div"); x.appendChild(el("dt", "", k[0])); x.appendChild(el("dd", "", k[1])); m.appendChild(x);
      }); r.appendChild(m);
      var q = el("div", "gclose"); q.appendChild(el("small", "", "Closest goal")); q.appendChild(el("b", "", s.goal + " " + s.pct + "%")); q.appendChild(bar(s.pct, s.goal));
      if (s.brink) q.appendChild(el("span", "late", "About to win")); r.appendChild(q); box.appendChild(r);
    });
  }
  function draw() {
    var snap = window.__grindline && window.__grindline.snap, g = snap && snap.goals; dlg.textContent = "";
    var h = el("header"), t = el("h2", "", tab === "me" ? "Goals: five ways to win, and you need only one" : "Everyone at the table"); t.id = "goalsT"; h.appendChild(t);
    var x = el("button", "small", "Close"); x.type = "button"; x.onclick = function () { dlg.close(); };
    var nav = el("div", "gtabs"); [["me", "Your goals"], ["all", "Everyone"]].forEach(function (k) {
      var b = el("button", "small", k[1]); b.type = "button"; b.setAttribute("aria-pressed", String(tab === k[0]));
      b.onclick = function () { tab = k[0]; draw(); var n = dlg.querySelector('[aria-pressed="true"]'); if (n) n.focus(); }; nav.appendChild(b);
    });
    nav.appendChild(x); h.appendChild(nav); dlg.appendChild(h);
    var box = el("div", "glist"); dlg.appendChild(box);
    if (!g) box.appendChild(el("p", "", snap && (snap.goals_error || !("goals" in snap)) ? "This season began on an older version, before the Goals page. Your next season has it." : "Your goals show here once week 1 is under way."));
    else if (tab === "me") mine(g, box); else everyone(g, box);
  }
  // keys pressed in this window must not answer the question behind it
  dlg.addEventListener("keydown", function (e) { e.stopPropagation(); });
  dlg.addEventListener("click", function (e) { if (e.target === dlg) dlg.close(); });
  if (open) open.addEventListener("click", function () { if (window.__grindline && window.__grindline.busy) return; tab = "me"; draw(); dlg.showModal(); });
})();
