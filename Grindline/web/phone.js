/* GRINDLINE in the browser: phone and touch layout helpers (Webz, GEM-378).
   On a narrow screen the players list and the story become sheets you open from a small bar under the
   top bar, so the board and your hand keep the screen. Nothing here touches the rules. */
(function () {
  "use strict";
  var d = document, b = d.body;
  var bar = d.createElement("div");
  bar.id = "phonebar";
  function btn(label, title, fn) {
    var x = d.createElement("button"); x.type = "button"; x.className = "small"; x.textContent = label; x.title = title;
    x.addEventListener("click", fn); bar.appendChild(x); return x;
  }
  function sheet(which) {
    var on = !b.classList.contains("show-" + which);
    b.classList.remove("show-roster", "show-story");
    if (on) b.classList.add("show-" + which);
    players.setAttribute("aria-pressed", b.classList.contains("show-roster") ? "true" : "false");
    story.setAttribute("aria-pressed", b.classList.contains("show-story") ? "true" : "false");
  }
  function press(id) { var x = d.getElementById(id); if (x) x.click(); }
  var players = btn("Players", "Everyone's money and meters", function () { sheet("roster"); });
  var story = btn("Story", "What just happened", function () { sheet("story"); });
  btn("Goals", "The five ways to win", function () { press("btnGoals"); });
  btn("\u21B6 Back", "Take back your last answer", function () { press("btnBack"); });
  btn("\uD83C\uDFE0 Town", "Put the camera back", function () { press("btnView"); });
  btn("\u2630", "Title screen (the season is saved)", function () { press("btnMenu"); });
  b.appendChild(bar);
  // tapping the board or answering closes an open sheet
  d.addEventListener("click", function (e) {
    if (!b.classList.contains("show-roster") && !b.classList.contains("show-story")) return;
    if (e.target.closest && (e.target.closest("#phonebar") || e.target.closest("#roster") || e.target.closest("#story"))) return;
    b.classList.remove("show-roster", "show-story");
    players.setAttribute("aria-pressed", "false"); story.setAttribute("aria-pressed", "false");
  }, true);
  // the bar only shows once the season's panels do
  var top = d.getElementById("top");
  function sync() { bar.classList.toggle("hidden", !top || top.classList.contains("hidden")); }
  if (top && window.MutationObserver) new MutationObserver(sync).observe(top, { attributes: true, attributeFilter: ["class"] });
  sync();
})();
