/* The Dragon Lair: New Year trimmings (Muse, 2026-12-28, on Michael word; holiday original by Webs/Webz).
   New Year trimmings default ON Dec 28 - Jan 6; Christmas garland, wreath, holly, stockings and tree retired. visitor toggle persisted in localStorage.
   Never covers text/buttons; respects prefers-reduced-motion. */
(function () {
  "use strict";
  var d = document, b = d.body, KEY = "dragonlair:newyear";
  var now = new Date(), m = now.getMonth(), day = now.getDate();
  var inSeason = (m === 11 && day >= 28) || (m === 0 && day <= 6);
  var saved = null;
  try { saved = localStorage.getItem(KEY); } catch (e) {}
  var on = saved ? (saved === "on") : inSeason;

  var header = d.querySelector("header.lair-head");   // the shop front has one; reader pages do not
  // Date switch (GEM-377): outside Dec 28 - Jan 6 nothing below runs, whatever a visitor saved earlier.
  if (!inSeason) { b.classList.remove("newyear"); return; }

  // Prism's painted trimmings (GEM-354), found next to this script so sub-pages can share it.
  var ART = (d.currentScript && d.currentScript.src ? d.currentScript.src.replace(/[^\/]*$/, "") : "") + "art/storefront/";
  function pic(file, cls, w, h, parent, before) {
    var im = d.createElement("img");
    im.src = ART + file; im.alt = ""; im.width = w; im.height = h;
    im.className = "hol " + cls; im.setAttribute("aria-hidden", "true"); im.decoding = "async";
    if (before) parent.insertBefore(im, before); else parent.appendChild(im);
    return im;
  }



  var greet = d.createElement("div");
  greet.className = "hol hol-greet";
  greet.textContent = "Happy New Year from the Lair";
  if (header) header.appendChild(greet);

  var btn = d.createElement("button");
  btn.type = "button";
  btn.className = "hol-toggle";
  var foot = d.querySelector("footer");
  (header || foot || b).appendChild(btn);



  // Gentle gold sparks canvas (paused when tab is hidden, disabled under prefers-reduced-motion)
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
    function size() { W = cv.width = document.documentElement.clientWidth; H = cv.height = document.documentElement.clientHeight; }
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
        c.fillStyle = "rgba(240,200,110,0.75)";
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
    b.classList.toggle("newyear", on);
    btn.textContent = on ? "New Year trimmings: on" : "New Year trimmings: off";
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
