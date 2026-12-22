/* SSGMS suite bar. One small file every tool loads: the same bar on every page, one dark / light setting for the whole suite,
   and each tool in its own browser tab. If this file is missing (a tool copied out on its own), the tool still works with its own header. */
(function () {
  "use strict";
  var TOOLS = [
    ["DM_Shield", "DM Shield", "run"], ["Campaign_Tracker", "Campaign Tracker", "run"], ["Table", "Table", "run"],
    ["Map_Forge", "Map Forge", "make"], ["Journey_Forge", "Journey Forge", "make"], ["Campaign_Forge", "Campaign Forge", "make"],
    ["Character_Forge", "Character Forge", "play"], ["Party_Tracker", "Party Tracker", "play"], ["Card_Forge", "Card Forge", "play"], ["Player_Scroll", "Player Scrolls", "play"]
  ];
  var GROUPS = { run: "Run the game", make: "Make the world", play: "For the players" };
  var page = decodeURIComponent(location.pathname.split("/").pop() || "SSGMS_Start.html");
  if (page === "" || page === "index.html") page = "SSGMS_Start.html";
  function get(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
  function put(k, v) { try { localStorage.setItem(k, v); } catch (e) {} }

  /* ---------- one tab for each tool ---------- */
  function isTool(url) { return /^(\.\/)?[A-Za-z_]+\.html([?#].*)?$/.test(url || "") && /^(\.\/)?(SSGMS_|[A-Za-z_]+_Tracker\.html)/.test(url); }
  function tabName(url) { return "ssgms_" + url.replace(/^\.\//, "").replace(/\.html.*$/, "").toLowerCase(); }
  var realOpen = window.open;
  try { if (!window.name || /^ssgms_/.test(window.name)) window.name = tabName(page); } catch (e) {}
  function openTool(url) {
    var name = tabName(url), deep = /[?#]/.test(url), w = null, fresh = true;
    if (name === tabName(page) && !deep) { window.scrollTo(0, 0); return window; }
    try { w = realOpen.call(window, "", name); } catch (e) {}
    if (!w) return realOpen.call(window, url, name);
    try { fresh = !w.location.href || w.location.href === "about:blank"; } catch (e) { fresh = false; }   /* opened as a file: a page we may not read is one that is already there */
    var mail = /Campaign_Tracker/.test(url) && get("ssgms_campaign_inbox");                                /* a campaign is waiting for it: it has to read again */
    if (fresh) { try { w.location.replace(new URL(url, location.href).href); } catch (e) { w = realOpen.call(window, url, name); } }
    else if (deep || mail) {
      w = realOpen.call(window, url, name) || w;
      try { if (w.location.pathname.split("/").pop() === url.replace(/[?#].*$/, "")) setTimeout(function () { try { w.location.reload(); } catch (e) {} }, 60); } catch (e) {}
    }
    try { w.focus(); } catch (e) {}
    return w;
  }
  window.open = function (url, name, feats) { return isTool(url) ? openTool(url) : realOpen.apply(window, arguments); };
  document.addEventListener("click", function (e) {
    if (e.defaultPrevented || e.button || e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return;
    var a = e.target.closest && e.target.closest("a[href]"); if (!a) return;
    var h = a.getAttribute("href"); if (!isTool(h)) return;
    e.preventDefault(); openTool(h);
  });

  /* ---------- one dark / light setting ---------- */
  function want() {
    var v = get("ssgms_dark"); if (v === "1" || v === "0") return v === "1";
    try { var s = JSON.parse(get("ssgms-dm-shield-v1") || "null"); if (s && typeof s.dark === "boolean") return s.dark; } catch (e) {}
    return get("ssgms-start-dark") === "1";
  }
  function theme(d) {
    document.body.classList.toggle("dark", d);
    /* two tools also keep the setting in their own save, and set the page from it when they redraw */
    try { if (page === "SSGMS_DM_Shield.html" && window.S && !!S.dark !== d) { S.dark = d; if (typeof save === "function") save(); } } catch (e) {}
    try { if (/_Tracker\.html$/.test(page) && typeof DARK !== "undefined") { DARK = d; } } catch (e) {}
    var b = document.getElementById("ssb-dark"); if (b) { b.textContent = d ? "Light" : "Dark"; b.setAttribute("aria-label", "Switch the whole suite to " + (d ? "light" : "dark")); }
  }
  window.addEventListener("storage", function (e) {
    if (e.key === "ssgms_dark") theme(e.newValue === "1");
    if (e.key === "ssgms_reload" && e.newValue) { try { Storage.prototype.setItem = function () {}; } catch (x) {} location.reload(); }                 /* a backup or a spreadsheet was loaded on the Start page */
  });

  /* ---------- the bar ---------- */
  var css = [
    "#ssb{position:relative;z-index:60;background:#1d120a;color:#f3e9d2;border-bottom:2px solid #b08a3e;font:14px/1.2 Georgia,'Times New Roman',serif;display:flex;align-items:center;gap:2px;padding:5px 12px;min-height:44px}",
    "#ssb a,#ssb button{font:inherit;color:#e9dcbd;background:none;border:1px solid transparent;border-radius:7px;padding:7px 9px;text-decoration:none;cursor:pointer;white-space:nowrap;min-height:0;min-width:0;display:inline-flex;align-items:center;gap:7px;box-shadow:none;margin:0}",
    "#ssb a:hover,#ssb button:hover{background:#3b2718;color:#fff7e6}#ssb :focus-visible{outline:2px solid #e3c16f;outline-offset:1px}",
    "#ssb a.here{background:#44301f;border-color:#7d6234;color:#f0d284;font-weight:bold}",
    "#ssb .home{font-weight:bold;letter-spacing:.06em;color:#fff7e6;padding-left:4px;margin-right:6px}#ssb .home svg{width:26px;height:26px;flex:none;background:none;border:0;padding:0;margin:0}",
    "#ssb .set{display:flex;gap:1px;padding:0 6px;border-left:1px solid #54432b}#ssb .set .gn{display:none}",
    "#ssb .sp{flex:1}#ssb #ssb-dark{border-color:#5a4a31}#ssb #ssb-more{display:none}",
    "@media(max-width:1240px){#ssb{font-size:13px;padding:5px 8px}#ssb a{padding:7px 6px}#ssb .set{padding:0 3px}}",
    "@media(max-width:1120px){#ssb #ssb-more{display:inline-flex;border-color:#5a4a31}#ssb .ssb-now{display:block;flex:1;font-weight:bold;color:#f0d284;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}#ssb .sp{display:none}",
    " #ssb .sets{display:none;position:absolute;left:0;right:0;top:100%;background:#1d120a;border-bottom:2px solid #b08a3e;box-shadow:0 14px 26px #0009;padding:12px;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px}",
    " #ssb.open .sets{display:grid}#ssb .set{flex-direction:column;border:0;padding:0;gap:3px}#ssb .set .gn{display:block;font-size:12px;letter-spacing:.08em;color:#d9b24c;padding:2px 9px 4px}#ssb .set a{padding:11px 9px;font-size:15px}}",
    "@media(min-width:1121px){#ssb .sets{display:flex}#ssb .ssb-now{display:none}}",
    "@media print{#ssb{display:none!important}}",
    /* what the bar replaces in each tool's own header */
    "html.ssgms-suite .ssb-gone,html.ssgms-suite :is(#top,header) a[href='SSGMS_Start.html'],html.ssgms-suite header button.hs,html.ssgms-suite #top>.stat[style*='5a1710'],html.ssgms-suite #cf-theme,html.ssgms-suite #mod-theme,html.ssgms-suite #thm,html.ssgms-suite #st-theme,html.ssgms-suite #top [data-a='theme'],html.ssgms-suite #top button[onclick*=\"toggle('dark')\"]{display:none!important}",
    /* small shared fixes: readable labels, boxes that match the page, room for a thumb */
    "html.ssgms-suite :is(#top small,.lbl){font-size:12px!important;letter-spacing:.05em}html.ssgms-suite :is(#form,.form,aside)>label{font-size:12px}",
    "html.ssgms-suite input:not([type]){background:var(--in,#fffdf6);color:var(--ink,#2b1d12);border:1px solid var(--line,#c9b27c);border-radius:5px}",
    "html.ssgms-suite a.pill{color:var(--red,#8b1d12)}",
    "html.ssgms-suite body.dark main a:not([class]):not([style*=color]){color:#f0b49f}html.ssgms-suite body.dark .chip.on[style*=background]{color:#fff7e6!important}html.ssgms-suite body.dark button.alt[style*='#a32']{color:#f0937f!important}html.ssgms-suite body.dark #dnd-paper-sheet th{color:#6b5838}",
    "@media(pointer:coarse){html.ssgms-suite :is(button,select,input:not([type=checkbox]):not([type=radio])){min-height:42px}#ssb a,#ssb button{min-height:42px!important}}",
    "@media(max-width:700px){html.ssgms-suite nav:not(.ssb-n){flex-wrap:nowrap;overflow-x:auto;scrollbar-width:thin}html.ssgms-suite nav:not(.ssb-n) button{flex:none}html.ssgms-suite :is(#top,header){position:static!important}html.ssgms-suite :is(img,svg,canvas,table,pre,input,select,textarea){max-width:100%}html.ssgms-suite .row>div[style*='flex:0 0 auto']{flex:1 1 100%!important;min-width:0}}"
  ].join("\n");

  function start() {
    var st = document.createElement("style"); st.id = "ssgms-suite-css"; st.textContent = css; document.head.appendChild(st);
    document.documentElement.classList.add("ssgms-suite");
    var here = page.replace(/^SSGMS_|\.html$/g, ""), base = /^Player_Scroll/.test(here) ? "Player_Scroll" : here, title = "Start";
    TOOLS.forEach(function (t) { if (t[0] === base) title = t[1]; });
    if (title === "Start" && /_Tracker$/.test(here)) title = here.replace(/_Tracker$/, "").replace(/_/g, " ");
    var sets = Object.keys(GROUPS).map(function (g) {
      return '<div class="set"><span class="gn">' + GROUPS[g] + "</span>" + TOOLS.filter(function (t) { return t[2] === g; }).map(function (t) {
        var on = t[0] === base;
        return '<a href="SSGMS_' + t[0] + '.html"' + (on ? ' class="here" aria-current="page"' : ' title="Opens in its own tab"') + ">" + t[1] + "</a>";
      }).join("") + "</div>";
    }).join("");
    var bar = document.createElement("div"); bar.id = "ssb"; bar.className = "noprint"; bar.setAttribute("role", "navigation"); bar.setAttribute("aria-label", "SSGMS tools");
    bar.innerHTML = '<a class="home" href="SSGMS_Start.html" title="The Start page"><svg viewBox="0 0 64 64" aria-hidden="true"><polygon points="32,3 58,18 58,46 32,61 6,46 6,18" fill="#5e140d" stroke="#e3c16f" stroke-width="3"/><polygon points="32,12 49,42 15,42" fill="none" stroke="#e3c16f" stroke-width="2.4"/><circle cx="32" cy="31" r="6" fill="#e3c16f"/></svg>SSGMS</a>' +
      '<span class="ssb-now">' + title + '</span><div class="sets">' + sets + '</div><span class="sp"></span><button type="button" id="ssb-more" aria-expanded="false">Tools</button><button type="button" id="ssb-dark"></button>';
    var strip = document.body.firstElementChild; if (strip && strip.tagName === "DIV" && !strip.id && !strip.className && strip.querySelector("b+span")) strip.classList.add("ssb-gone");
    document.body.insertBefore(bar, document.body.firstChild);
    var more = document.getElementById("ssb-more");
    function shut(o) { bar.classList.toggle("open", !!o); more.setAttribute("aria-expanded", o ? "true" : "false"); }
    more.onclick = function () { shut(!bar.classList.contains("open")); };
    document.addEventListener("click", function (e) { if (!e.target.closest("#ssb") || e.target.closest("#ssb .sets a")) shut(false); });
    document.addEventListener("keydown", function (e) { if (e.key === "Escape") shut(false); });
    document.getElementById("ssb-dark").onclick = function () { var d = !document.body.classList.contains("dark"); put("ssgms_dark", d ? "1" : "0"); theme(d); };
    theme(want());
  }
  window.SSGMS = { open: openTool, theme: theme, tools: TOOLS };
  if (document.body) start(); else document.addEventListener("DOMContentLoaded", start);
})();
