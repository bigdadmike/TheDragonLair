/* The Dragon Lair: holiday trimmings (Webs, GEM-355; Prism art and date switch added by Webz, GEM-377, 2026-12-21).
   Holiday trimmings default ON Dec 1 - Jan 6; visitor toggle persisted in localStorage.
   Never covers text/buttons; respects prefers-reduced-motion. */
(function () {
  "use strict";
  var d = document, b = d.body, KEY = "dragonlair:holiday";
  var now = new Date(), m = now.getMonth(), day = now.getDate();
  var inSeason = (m === 11) || (m === 0 && day <= 6);
  var saved = null;
  try { saved = localStorage.getItem(KEY); } catch (e) {}
  var on = saved ? (saved === "on") : inSeason;

  var header = d.querySelector("header.lair-head");   // the shop front has one; reader pages do not
  // Date switch (GEM-377): outside Dec 1 - Jan 6 nothing below runs, whatever a visitor saved earlier.
  if (!inSeason) { b.classList.remove("holiday"); return; }

  // Prism's painted trimmings (GEM-354), found next to this script so sub-pages can share it.
  var ART = (d.currentScript && d.currentScript.src ? d.currentScript.src.replace(/[^\/]*$/, "") : "") + "art/storefront/";
  function pic(file, cls, w, h, parent, before) {
    var im = d.createElement("img");
    im.src = ART + file; im.alt = ""; im.width = w; im.height = h;
    im.className = "hol " + cls; im.setAttribute("aria-hidden", "true"); im.decoding = "async";
    if (before) parent.insertBefore(im, before); else parent.appendChild(im);
    return im;
  }

  var g = d.createElement("div");
  g.className = "hol hol-garland";
  g.setAttribute("aria-hidden", "true");
  g.style.backgroundImage = "url(" + ART + "hol_garland.png)";
  if (header) header.insertBefore(g, header.firstChild);

  var crest = d.querySelector(".lair-crest-wrap");
  if (crest) pic("hol_wreath.png", "hol-wreath", 400, 400, crest, crest.firstChild);

  var greet = d.createElement("div");
  greet.className = "hol hol-greet";
  greet.textContent = "Happy holidays from the Lair";
  if (header) header.appendChild(greet);

  var btn = d.createElement("button");
  btn.type = "button";
  btn.className = "hol-toggle";
  var foot = d.querySelector("footer");
  (header || foot || b).appendChild(btn);

  // Holly on the vellum scroll (Welcome tab, article and story pages)
  var wl = d.querySelector(".wl, .page");
  if (wl) pic("hol_holly.png", "hol-holly", 240, 180, wl);

  // Stockings above the footer; the tree stands in the right margin on wide screens only
  if (foot) pic("hol_stocking_row.png", "hol-stockings", 1000, 250, foot, foot.firstChild);
  pic("hol_tree.png", "hol-tree", 360, 540, b);

  // Gentle snowfall canvas (paused when tab is hidden, disabled under prefers-reduced-motion)
  var cv = null, raf = 0, flakes = [];
  function snow(start) {
    var reduced = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (!start || reduced) {
      if (raf) cancelAnimationFrame(raf);
      raf = 0;
      if (cv) { cv.remove(); cv = null; }
      return;
    }
    if (cv) return;
    cv = d.createElement("canvas");
    cv.id = "hol-snow";
    cv.setAttribute("aria-hidden", "true");
    b.insertBefore(cv, b.firstChild);
    var c = cv.getContext("2d"), W = 0, H = 0;
    function size() { W = cv.width = window.innerWidth; H = cv.height = window.innerHeight; }
    size();
    window.addEventListener("resize", size);
    flakes = [];
    for (var i = 0; i < 64; i++) {
      flakes.push({ x: ((i * 97) % Math.max(1, W)), y: ((i * 53) % Math.max(1, H)), r: 1 + (i % 3) * 0.65, v: 0.25 + (i % 5) * 0.11, p: i });
    }
    (function tick() {
      if (!cv) return;
      if (!d.hidden) {
        c.clearRect(0, 0, W, H);
        c.fillStyle = "rgba(255,255,255,0.72)";
        for (var j = 0; j < flakes.length; j++) {
          var f = flakes[j];
          f.y += f.v;
          f.x += Math.sin((f.y + f.p * 40) / 50) * 0.28;
          if (f.y > H + 4) { f.y = -4; f.x = (f.x + 173) % Math.max(1, W); }
          c.beginPath();
          c.arc(f.x, f.y, f.r, 0, 6.283);
          c.fill();
        }
      }
      raf = requestAnimationFrame(tick);
    })();
  }

  function apply() {
    b.classList.toggle("holiday", on);
    btn.textContent = on ? "Holiday trimmings: on" : "Holiday trimmings: off";
    btn.setAttribute("aria-pressed", on ? "true" : "false");
    snow(on);
  }

  btn.addEventListener("click", function () {
    on = !on;
    try { localStorage.setItem(KEY, on ? "on" : "off"); } catch (e) {}
    apply();
  });

  apply();
})();
