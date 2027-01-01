// GRINDLINE in the browser: the main table. The rules are the game's own, run unchanged by engine-worker.js and bridge.py;
// this file shows what they say and hands back your answers. Looks live in style.css, the board in board.js.
import { Board } from "./board.js?v=0.9.4-1798766228";

const V = "?v=0.9.4-1798766228", SAVE = "grindline:table:v1";
const $ = (q, el = document) => el.querySelector(q);
const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const RGB = { You: [56, 189, 248], "Tanner Vance": [244, 63, 94], "Sloane Mercer": [168, 85, 247], "Devon Cho": [16, 185, 129] };
const WHO = { You: "you", "Tanner Vance": "tanner", "Sloane Mercer": "sloane", "Devon Cho": "devon" };
const PLAYERS = ["you", "player_tech_1", "player_healthcare_1", "player_creator_1"];        // people at one computer: each has a figure
const figure = (n, i) => WHO[n] || PLAYERS[i % 4];
const money = (n) => (n < 0 ? "-$" : "$") + Math.abs(Math.round(n || 0)).toLocaleString("en-US");
const signed = (n, f = String) => (n > 0 ? "+" : "-") + f(Math.abs(n));
const seatRGB = (n, i) => RGB[n] || [[56, 189, 248], [250, 204, 21], [236, 72, 153], [34, 197, 94]][i % 4];

// ------------------------------------------------------------------ the rules, in their own thread
const worker = new Worker(new URL("./engine-worker.js" + V + (/replay/.test(location.search) ? "&replay" : ""), import.meta.url), { type: "module" });
const waits = new Map(); let nextId = 0, ready;
const isReady = new Promise((ok) => (ready = ok));
worker.onmessage = ({ data: m }) => {
  if (m.type === "progress") { const i = $("#ask .load i"); if (i) { i.style.width = m.pct + "%"; $("#ask .sub").textContent = m.text; } }
  else if (m.type === "ready") ready(true);
  else if (m.type === "fatal") trouble("Crosstown couldn't start in this browser.", m.text);
  else if (m.type === "snap") { waits.get(m.id)(m); waits.delete(m.id); }
};
const rules = (argv, answers) => new Promise((ok) => { waits.set(++nextId, ok); worker.postMessage({ type: "play", id: nextId, argv, answers }); });

// ------------------------------------------------------------------ the season
let setup = {}, S = null, snap = null, busy = false, board = null, cards = new Set(), layout = null, lastMs = 0;
const kept = () => { try { return JSON.parse(localStorage.getItem(SAVE)); } catch (e) { return null; } };
const keep = (week) => { try { localStorage.setItem(SAVE, JSON.stringify({ ...S, week })); } catch (e) {} };

async function step() {
  busy = true; document.body.style.cursor = "progress"; for (const b of document.querySelectorAll("#ask button, #end, #market")) b.disabled = true;
  const r = await rules(S.argv, S.answers);
  busy = false; document.body.style.cursor = "";
  if (r.error || !r.snap || r.snap.error) return trouble("The rules stopped here. Your season is kept.", r.error || (r.snap || {}).error || "No answer came back.");
  snap = r.snap; lastMs = r.ms;
  if (snap.stale) S.answers.length = snap.answers_used;
  if (snap.done) { try { localStorage.removeItem(SAVE); } catch (e) {} } else keep((snap.table || {}).week);
  draw();
}
function answer(a) { if (busy) return; play(); S.answers.push(String(a)); step(); }
function back() { if (busy || !S.answers.length) return; S.answers.pop(); step(); }

// ------------------------------------------------------------------ windows
function open(html, cls = "") { const s = $("#shade"); s.innerHTML = `<div id="ask" class="win ${cls}" role="dialog" aria-modal="true">${html}</div>`; s.classList.remove("hidden"); const b = $(".btn.main", s) || $("button, input", s); if (b) b.focus({ preventScroll: true }); return s.firstChild; }
function close() { $("#shade").classList.add("hidden"); $("#shade").innerHTML = ""; }
function trouble(title, text) { open(`<h1>${esc(title)}</h1><div class="told">${esc(text)}</div><div class="opts"><button class="btn main" id="again">Load the page again</button></div>`); $("#again").onclick = () => location.reload(); }
const btn = (label, sub, cls = "", dis = false) => `<button class="btn ${cls}"${dis ? " disabled" : ""}>${esc(label)}${sub ? `<small>${esc(sub)}</small>` : ""}</button>`;

const LAIR = "../../", pick = { mode: null, xp: new Set() };
function start() {
  const old = kept(), M = (setup.modes || {}).modes || []; pick.mode ||= (setup.modes || {}).default;
  let before = null; try { before = JSON.parse(localStorage.getItem("grindline:season:v1")); } catch (e) {}      // a season begun on 0.8.5 goes on there
  const el = open(`<h1>GRINDLINE</h1><div>Forty hours a week, seven cards in your hand, three rivals who want your desk.</div>
    ${old ? `<div class="opts mid" id="go">${btn(`Continue${old.week ? ", week " + old.week : ""}`, "", "main")}</div>` : ""}
    <div class="q">${old ? "Or a new season. Your kept season ends." : "A new season"}</div>
    <div class="opts mid" id="modes">${M.map((m) => `<button class="btn pick" aria-pressed="${m.id === pick.mode}">${esc(m.label)}<small>${esc(m.short)}</small></button>`).join("")}</div>
    <div class="q">Expansions, if you like</div>
    <div class="opts mid" id="xps">${((setup.xps || {}).expansions || []).map((x) => `<button class="btn pick" aria-pressed="${pick.xp.has(x.id)}" title="${esc(x.tagline)}">${esc(x.label)}</button>`).join("")}</div>
    <div class="opts mid" id="new">${btn("New season", "", old ? "" : "main")}</div>
    <div class="foot">${before && before.answers && !before.done ? `<a href="../play-0.8.5/">Finish the season you began in version 0.8.5${before.week ? ", week " + esc(before.week) : ""}</a><br>` : ""}
    <a href="${LAIR}">The Dragon Lair</a> · <a href="${LAIR}#legal">Legal</a> · <a href="vendor/NOTICE.txt">Credits for libraries and fonts</a><br>Simulacrum Studios · version ${esc(setup.version)}</div>`, "start");
  if (old) $("#go button", el).onclick = () => { S = { argv: old.argv, answers: old.answers }; step(); };
  [...$("#modes", el).children].forEach((b, i) => (b.onclick = () => { pick.mode = M[i].id; start(); }));
  [...$("#xps", el).children].forEach((b, i) => (b.onclick = () => { const id = setup.xps.expansions[i].id; pick.xp.has(id) ? pick.xp.delete(id) : pick.xp.add(id); start(); }));
  $("#new button", el).onclick = () => { S = { argv: ["--seed", String(1 + Math.floor(Math.random() * 999999)), "--mode", pick.mode || "standard_36", ...(pick.xp.size ? ["--expansions", [...pick.xp].join(",")] : [])], answers: [] }; step(); };
}

// what happened since your last answer, without the numbered choices, the hand and the rulers of the text edition
function story() {
  const L = (snap.lines || []).filter((l) => !/^\s*Enter\. |--no-|^\s*\(Season seed|^\s*THE HERALD'S COUNTER|^\s*SHOP  |^\s*Cash \$[\d,]+\.\s+Today's/.test(l) && !/^\s*[=\-~_]{6,}\s*$/.test(l));
  const shown = new Set((snap.choices || []).map((c) => `${c.key}. ${c.label}`));
  return L.filter((l) => !shown.has(l.trim())).map((l) => l.replace(/^=+\s*|\s*=+$/g, "").replace(/^ {1,3}/, "")).join("\n").replace(/\n{3,}/g, "\n\n").trim();
}
// ---- what stands at the head of a window, and which choices are shown as pictures
const CAREER = ["business_1", "tech_1", "repair_1", "healthcare_1", "creator_1", "business_2", "hospitality_1", "business_3"];      // in the order the game lists the careers
const STORE = { "Corner Bodega": "store_corner_bodega", "Pawn & Refurb": "store_pawn_refurb", "Auto & Tech": "store_auto_tech", "The Boardwalk": "store_boardwalk" };
const base = (f) => String(f || "").split("/").pop().replace(/\.\w+$/, "");
const two = (n) => String(n).padStart(2, "0");
function headPicture(m) {
  const id = m.id || "", a = base(m.art);
  if (a.startsWith("standee_")) return [`who/${a.slice(8)}`, "tall"];
  if (a && setup.win.has(a)) return [`win/${a}`, ""];
  if (m.square_idx != null) return [`sq/${two(m.square_idx)}`, ""];
  if (STORE[m.shop]) return [`win/${STORE[m.shop]}`, ""];
  if (/^deck_barnaby/.test(id)) return ["who/barnaby", "tall"];
  if (/^square_bump/.test(id)) { const w = WHO[m.target] || WHO[Object.keys(WHO).find((n) => String(m.title).startsWith(n.split(" ")[0] + " "))]; return w ? [`who/${w}`, "tall"] : null; }
  if (/^news_/.test(id)) return ["win/herald_reporter", "tall"];
  if (/^property_lot/.test(id) && m.district) return [`win/bld_${m.district.toLowerCase()}_${Math.min(2, m.level || 0)}`, ""];
  const me = snap.table && snap.table.seats.find((s) => s.name === snap.table.me);
  if (/^(square_land|family_stop|shortcut|property_visit)/.test(id) && me) return [`sq/${two(me.pos)}`, ""];
  return null;
}
function choicePicture(o) {
  for (const k of [o.card_id, o.ambition_id, o.item_id, o.item_id && "gear_" + o.item_id, o.policy && "ins_" + o.policy, o.ticker && "stk_" + String(o.ticker).toLowerCase()]) if (k && cards.has(k)) return `card/${k}`;
  const a = base(o.art); return a && setup.win.has(a) ? `win/${a}` : "";
}
const tile = (src, name, cost, text, dis, cls = "") => `<button class="btn tile ${cls}"${dis ? " disabled" : ""}><img alt="" loading="lazy" src="art/${src}.webp${V}"><b>${esc(name)}</b>${cost ? `<i>${esc(cost)}</i>` : ""}${text ? `<small>${esc(text)}</small>` : ""}</button>`;
// the story text, without what the window already says in its title, its text or its choices
function news(m) {
  const flat = (s) => String(s || "").toLowerCase().replace(/[^a-z0-9$]+/g, " ").trim();
  const said = flat([m.title, m.subtitle, ...(m.body_lines || []), ...(m.options || []).map((o) => [o.label, o.cost, o.effect, o.button_label, o.detail].join(" "))].join(" "));
  return story().split("\n").filter((l) => { const f = flat(l.replace(/^\s*(~|STORY|SHOP|ASK|ON THE ROAD|\w{1,2}\.)\s+/, "")); return !l.trim() || !(f.length > 3 && said.includes(f)); }).join("\n").replace(/\n{3,}/g, "\n\n").trim();
}

function question() {
  const m = snap.menu, p = (snap.prompt || "").trim(), opts = [];
  if (snap.done) { const el = open(`<h1>The season is over</h1><div class="told">${esc(story())}</div><div class="opts">${btn("Title screen", "", "main")}</div>`); $("button", el).onclick = start; return; }
  if (!m && /^Pick your career/.test(p)) return careers();
  if (!m && /^Type the numbers, one for each point/.test(p)) return points(p);
  if (!m && /^Two numbers/.test(p)) return feats(p);
  const text = m && m.input_mode === "text";
  if (m && (m.options || []).length && !text) { for (const o of m.options) if (o.key != null) opts.push([o.button_label || o.label || "Continue", o.disabled ? o.disabled_reason : o.button_label ? "" : [o.cost, o.effect].filter(Boolean).join(", "), o.key, o.disabled, o]); }
  else if (!text) for (const c of snap.choices || []) { const k = c.label.indexOf(": "); opts.push(k > 0 && k < 48 ? [c.label.slice(0, k), c.label.slice(k + 2), c.key] : [c.label, "", c.key]); }
  if (!opts.length && /\(y\b/i.test(p)) opts.push(/roll your own dice/i.test(p) ? ["My own dice", "The game asks for your number", "y"] : ["Yes", "", "y"], /roll your own dice/i.test(p) ? ["The game rolls", "", "n"] : ["No", "", "n"]);
  const range = m && m.input_mode === "number" && m.input_range || (!opts.length && /\((\d+)\s*(?:-|to)\s*(\d+)/.exec(p) || []).slice(1).map(Number);
  if (range.length === 2 && range[1] - range[0] < 7 && !opts.length) for (let v = range[0]; v <= range[1]; v++) opts.push([String(v), "", v]);
  const people = /How many people/.test(p);
  if (!people && !opts.some((o) => o[2] === "") && (/enter/i.test(p) || !opts.length)) opts.push([opts.length || text ? "Keep it as it is" : "Continue", "", ""]);
  const s = m && m.title ? news(m) : story(), free = text || /type|numbers/i.test(p), roll = m && m.input_mode === "number" && range.length === 2;
  const head = m ? headPicture(m) : null, pics = opts.map((o) => (o[4] ? choicePicture(o[4]) : "")), shown = pics.filter(Boolean).length > 0, body = m && m.body_lines || [];
  const ask = m && m.title && opts.length ? "" : p.replace(/\s*\((?:y|enter|n\)?)[^)]*\)\s*$/i, "").replace(/\s*\(1[^)]*\)/, "").replace(/ \(y\), or let the game roll \(n\)/, ", or let the game roll").replace(/:\s*$/, "");
  const el = open(`<div class="head">${head ? `<img class="${head[1]}" alt="" src="art/${head[0]}.webp${V}" onerror="this.remove()">` : ""}<div>${m && m.title ? `<h1>${esc(m.title)}</h1>` : ""}${m && m.subtitle ? `<div class="sub">${esc(m.subtitle)}</div>` : ""}${body.length ? `<ul>${body.map((l) => `<li>${esc(l)}</li>`).join("")}</ul>` : ""}</div></div>
    ${s ? `<div class="told" tabindex="0">${esc(s)}</div>` : ""}${ask ? (m || s.length > 300 ? `<div class="q">${esc(ask)}</div>` : `<h1 class="only">${esc(ask)}</h1>`) : ""}
    <div class="opts ${shown ? "tiles" : opts.length > 5 ? "many" : ""}">${opts.map((o, i) => pics[i] ? tile(pics[i], o[4].label || o[0], o[4].cost, o[3] ? o[4].disabled_reason : o[4].effect || o[4].detail, o[3]) : btn(o[0], o[1], (shown ? "wide " : "") + (i === 0 && opts.length < 6 && !shown ? "main" : ""), o[3])).join("")}${roll ? btn("Roll it for me") : ""}</div>
    ${free ? `<form class="free"><input aria-label="Your answer" placeholder="Type here"><button class="btn">Send</button></form>` : ""}`, shown ? "broad" : "");
  const bs = [...$(".opts", el).children]; opts.forEach((o, i) => (bs[i].onclick = () => answer(o[2])));
  if (roll) bs[opts.length].onclick = () => answer(range[0] + Math.floor(Math.random() * (range[1] - range[0] + 1)));
  if (free) $("form", el).onsubmit = (e) => { e.preventDefault(); answer($("input", el).value.trim()); };
}

// ---- making your character
const named = (c) => { const k = c.label.indexOf(": "); return k > 0 ? [c.label.slice(0, k), c.label.slice(k + 2)] : [c.label, ""]; };
const welcome = () => story().split("\n").filter((l) => !/^\s*\d+\.\s/.test(l)).join("\n").trim();
function careers() {
  const C = snap.choices, el = open(`<h1>Who are you in Crosstown?</h1><div class="sub">${esc(welcome())}</div><div class="opts tiles four">${C.map((c, i) => tile(`who/player_${CAREER[i] || "business_1"}`, ...[named(c)[0], "", named(c)[1]], false, "figure")).join("")}</div>`, "broad");
  [...$(".opts", el).children].forEach((b, i) => (b.onclick = () => answer(C[i].key)));
}
function points(p) {
  const C = snap.choices, n = (/like ([\d ]+)\./.exec(p) || ["", "1 1 1 1 1 1"])[1].trim().split(/\s+/).length, have = {}, tip = (snap.lines || []).map((l) => /Suggested[^:]*: (.*)/.exec(l)).filter(Boolean)[0];
  const el = open(`<h1>What are you good at?</h1><div class="sub">${n} points. Nobody is good at everything. Up to 3 in one skill.</div><div class="rows">${C.map((c, i) => `<div class="rowx" data-i="${i}"><span><b>${esc(named(c)[0])}</b><small>${esc(named(c)[1])}</small></span><button class="btn" aria-label="One less ${esc(named(c)[0])}">−</button><output>0</output><button class="btn" aria-label="One more ${esc(named(c)[0])}">+</button></div>`).join("")}</div>
    <div class="opts">${btn(`Start with these`, "", "main", true)}<button class="btn" id="easy">Take the suggestion${tip ? `<small>${esc(tip[1])}</small>` : ""}</button>${btn("No skills or feats", "A simpler game")}</div>`, "broad");
  const go = $(".btn.main", el), left = () => n - Object.values(have).reduce((a, b) => a + b, 0);
  const show = () => { for (const r of el.querySelectorAll(".rowx")) { const v = have[r.dataset.i] || 0, [a, b] = r.querySelectorAll("button"); $("output", r).textContent = v; a.disabled = !v; b.disabled = v > 2 || !left(); r.classList.toggle("on", v > 0); } go.disabled = left() > 0; go.textContent = left() ? `${left()} point${left() === 1 ? "" : "s"} left` : "Start with these"; };
  for (const r of el.querySelectorAll(".rowx")) { const [a, b] = r.querySelectorAll("button"), i = r.dataset.i; a.onclick = () => { have[i]--; show(); }; b.onclick = () => { have[i] = (have[i] || 0) + 1; show(); }; }
  go.onclick = () => answer(Object.entries(have).flatMap(([i, v]) => Array(v).fill(C[i].key)).join(" ")); $("#easy", el).onclick = () => answer(""); el.querySelector(".opts").lastElementChild.onclick = () => answer("off"); show();
}
function feats(p) {
  const C = snap.choices, on = [], tip = /Enter takes (.*?):?$/.exec(p);
  const el = open(`<h1>Two things people say about you</h1><div class="sub">Pick two feats. They stay with you all season.</div><div class="opts many scroll">${C.map((c) => `<button class="btn pick" aria-pressed="false">${esc(named(c)[0])}<small>${esc(named(c)[1])}</small></button>`).join("")}</div><div class="opts">${btn("Pick two", "", "main", true)}<button class="btn" id="easy">Take the suggestion${tip ? `<small>${esc(tip[1])}</small>` : ""}</button></div>`, "broad");
  const [list, foot] = el.querySelectorAll(".opts"), go = foot.firstElementChild;
  [...list.children].forEach((b, i) => (b.onclick = () => { const k = on.indexOf(i); k >= 0 ? on.splice(k, 1) : on.push(i); if (on.length > 2) on.shift(); [...list.children].forEach((x, j) => x.setAttribute("aria-pressed", on.includes(j))); go.disabled = on.length !== 2; go.textContent = on.length === 2 ? "These two" : on.length ? "Pick one more" : "Pick two"; }));
  go.onclick = () => answer(on.map((i) => C[i].key).join(" ")); $("#easy", el).onclick = () => answer("");
}

// ------------------------------------------------------------------ music: the game's own tunes, which stand on the site's listen page
const TUNES = ["title_first_train_first_coffee", "board_corner_store_shuffle", "board_sunday_laundry", "board_rooftop_bossa", "board_bookshop_window", "board_lunch_rush", "board_rain_on_the_crosstown"];
const music = { el: null, i: 0, on: (() => { try { return localStorage.getItem("grindline:sound") !== "off"; } catch (e) { return true; } })() };
function play() {
  if (!music.on) return;
  if (!music.el) { music.el = new Audio(); music.el.volume = .35; music.el.onended = () => { music.i = 1 + (music.i % (TUNES.length - 1)); music.el.removeAttribute("src"); play(); }; }
  if (!music.el.getAttribute("src")) music.el.src = `${LAIR}listen/grindline/${TUNES[music.i]}.mp3`;
  music.el.play().catch(() => {});
}
function sound(on) { music.on = on; try { localStorage.setItem("grindline:sound", on ? "on" : "off"); } catch (e) {} on ? play() : music.el && music.el.pause(); }
addEventListener("visibilitychange", () => music.el && (document.hidden ? music.el.pause() : play()));

// ------------------------------------------------------------------ the table
const ICON = {
  Goals: '<path d="M7 3h10v6a5 5 0 0 1-10 0zM12 14v4M8 20h8" fill="var(--gold)"/><path d="M7 5H4c0 3 1 5 3 5M17 5h3c0 3-1 5-3 5" fill="none"/>',
  Stats: '<path d="M4 20v-7h4v7zM10 20V9h4v11zM16 20V4h4v16z" fill="var(--main)"/>', Back: '<path d="M10 5 4 11l6 6M4 11h10a6 6 0 0 1 6 6v2" fill="none"/>', Menu: '<path d="M4 6h16M4 12h16M4 18h16" fill="none"/>' };
function draw() {
  const t = snap.table || {}, me = (t.seats || []).find((s) => s.name === t.me), hand = snap.menu && snap.menu.id === "human_pick";
  $("#table").classList.toggle("hidden", !me);
  if (me) { drawTop(t, me); drawSeats(t); drawTicker(t); drawTray(t, me, hand); people(t); drawMap(t); pads(); }
  if (hand) { close(); const s = snap.more.moves.filter((x) => x.who === t.me).pop(); tell(S.answers.length && s ? s.text : ""); } else question();
}
function drawTop(t, me) {
  const m = me.meters, d = me.week_deltas || {}, need = me.promo_targets || {}, more = snap.more || {}, h = /(-?\d+)h left/.exec((snap.menu || {}).subtitle || ""), left = h ? +h[1] : null;
  const ready = /: ready$/.test(more.ability || "");
  const meter = (k, name, big, change, bar, flag, note) => `<div class="meter" style="--c:var(--${k})"><img alt="" src="art/icon_${k}.webp${V}"><div class="n">${name}</div><div class="v">${big}${change ? `<i class="${change[0] === "+" ? "up" : "down"}">${change}</i>` : ""}</div>${bar != null ? `<div class="bar"><i style="width:${Math.max(0, Math.min(100, bar))}%"></i>${flag ? `<u style="left:${Math.min(99, flag)}%" title="Your next job asks for ${flag}"></u>` : ""}</div>` : `<div class="note">${note}</div>`}</div>`;
  $("#top").innerHTML = `<div id="who"><b>Week ${t.week}${t.max_weeks ? " of " + t.max_weeks : ""}</b><div class="job">${esc(me.job)}, tier ${me.tier}</div><div class="place ${ready ? "ready" : ""}">${esc(ready ? more.ability : "At " + me.space_name)}</div></div>`
    + meter("cash", "Cash", money(me.cash), d.cash ? signed(Math.round(d.cash), money) : "", null, 0, "worth " + money(me.net_worth))
    + meter("clout", "Clout", m.clout, d.clout ? signed(d.clout) : "", m.clout, need.clout) + meter("cred", "Credentials", m.credentials, d.credentials ? signed(d.credentials) : "", m.credentials, need.credentials)
    + meter("joy", "Joy", m.joy, d.joy ? signed(d.joy) : "", m.joy) + meter("hours", "Hours left", left == null ? "0h" : left + "h", "", left == null ? 0 : left / 40 * 100)
    + `<div id="btns">${Object.keys(ICON).map((n) => `<button data-n="${n}"><span><svg viewBox="0 0 24 24" stroke="var(--ink)" stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round">${ICON[n]}</svg></span>${n}</button>`).join("")}</div>`;
  for (const b of document.querySelectorAll("#btns button")) b.onclick = () => ({ Goals: goals, Stats: () => stats(t.me), Back: back, Menu: menu }[b.dataset.n]());
}
function drawSeats(t) {
  const order = [...t.seats].sort((a, b) => (b.name === t.me) - (a.name === t.me));
  $("#seats").innerHTML = "<h2>Players</h2>" + order.map((s) => {
    const last = (s.last_plays || []).slice(-1)[0];
    return `<button class="seat" data-n="${esc(s.name)}" style="--c:rgb(${seatRGB(s.name, t.seats.indexOf(s))})"><img alt="" src="art/face/${figure(s.name, t.seats.indexOf(s))}.webp${V}"><span><b>${esc(s.short_name)}</b><span class="l2 ${(s.job + money(s.cash)).length > 14 ? "long" : ""}"><span class="jobl">${esc(s.job)} · </span>${money(s.cash)}<span class="jobl"> · Joy ${s.meters.joy}</span></span><small>${esc(last && s.name !== t.me ? last.name + ", " + last.effect_text : "at " + s.space_name)}</small></span></button>`;
  }).join("");
  for (const b of document.querySelectorAll(".seat")) b.onclick = () => { board.see(b.dataset.n); stats(b.dataset.n, true); };
}
let tape = "";
function drawTicker(t) {
  const x = snap.more || {}, bits = (x.headlines || []).map((h) => `<span class="t">HERALD</span> ${esc(h)}`).concat((x.prices || []).map(([k, v, c]) => `<span class="t">${esc(k)}</span> $${v} ${c > 0 ? `<span class="tu">up $${c}</span>` : c < 0 ? `<span class="td">down $${-c}</span>` : "no change"}`));
  const s = bits.join("&ensp;·&ensp;") + "&ensp;·&ensp;"; if (s === tape) return; tape = s;
  $("#ticker").innerHTML = `<b>CROSSTOWN</b><div>${s}${s}</div>`; $("#ticker").onclick = () => note("The Crosstown ticker", (x.headlines || []).concat("", (x.prices || []).map(([k, v, c]) => `${k}  $${v}  ${c ? (c > 0 ? "up" : "down") + " $" + Math.abs(c) : "no change"}`)).join("\n"));
}
const picture = (c, full) => { const id = (c.art || []).find((a) => cards.has(a)); return id ? `art/card/${id}${full ? "@full" : ""}.webp${V}` : ""; };
const soft = (rgb) => `rgb(${rgb.map((v) => Math.round(v * .42 + 148))})`;
function fxHTML(w) { const p = String(w || "").split(", ").slice(0, 2); return p.map((x) => `<span class="${/^-|Burnout/.test(x) ? "down" : /\+/.test(x) ? "up" : ""}">${esc(x)}</span>`).join(""); }
function drawTray(t, me, hand) {
  $("#piles").innerHTML = `<span>Deck (${me.deck_count})</span><span>Discard (${me.discard_count})</span>`;
  const F = hand ? snap.faces || [] : [], end = $("#end"), left = (/(-?\d+)h left/.exec((snap.menu || {}).subtitle || "") || [])[1];
  $("#hand").innerHTML = F.map((c, i) => `<button class="card ${{ no: "no", done: "no", over: "over" }[c.state] || ""}" data-i="${i}" style="--tint:${soft(c.tint)}" aria-label="${esc(`${c.name}, ${c.hours} hours, ${c.words}`)}"><span class="pic"${picture(c) ? ` style="background-image:url('${picture(c)}')"` : ` style="background:url('art/icon_joy.webp${V}') center/auto 74% no-repeat"`}></span><span class="cn">${esc(c.name)}</span><span class="fx ${String(c.words).split(", ").some((x) => x.length > 11) ? "long" : ""}">${fxHTML(c.words)}</span><span class="h">${c.hours}h</span></button>`).join("");
  for (const b of document.querySelectorAll(".card")) { const c = F[+b.dataset.i]; b.onclick = () => big(c); b.ondblclick = () => c.key && answer(c.key); }
  for (const n of document.querySelectorAll(".card .cn")) { let f = parseFloat(getComputedStyle(n).fontSize); while (f > 7 && (n.scrollHeight > n.clientHeight || n.scrollWidth > n.clientWidth)) n.style.fontSize = (f -= .5) + "px"; }   // a long name gets smaller until it fits
  end.innerHTML = hand ? `End Week<br>(${left}h left)` : "End Week"; end.disabled = !hand; end.style.backgroundImage = `url(art/end.webp${V})`; end.onclick = () => answer("e");
  $("#market").innerHTML = `<img alt="" src="art/market.webp${V}"><span>Market<small>shops · stocks · homes</small></span>`; $("#market").disabled = !hand; $("#market").onclick = market;
  $("#finish").textContent = (snap.more || {}).finish || ""; $("#finish").classList.toggle("hidden", !$("#finish").textContent);
  $("#hint").textContent = "Click a card to open it · Double-click to play · End Week when done"; $("#hint").classList.toggle("hidden", t.week > 2 || !hand);
}
function big(c) {
  if (busy) return; const s = $("#shade"), src = picture(c, true) || `art/icon_joy.webp${V}`; s.classList.remove("hidden");
  s.innerHTML = `<div id="big" class="win" role="dialog" aria-modal="true"><div><img alt="" src="${src}"></div><div><h1>${esc(c.name)}</h1><div class="fx">${c.key ? fxHTML(c.words).replace("</span><span", "</span>, <span") : ""}</div><div><b>${esc(c.cost || "")}</b></div><p>${esc(c.line)}</p>${c.flavor ? `<p class="fl">${esc(c.flavor)}</p>` : ""}${c.why ? `<p class="why">${esc(c.why)}</p>` : ""}${c.state === "over" ? `<p class="why">This runs into overtime.</p>` : ""}<div class="row">${btn("Play card", "", "main", !c.key)}${btn("Put it back")}</div></div></div>`;
  const [p, q] = s.querySelectorAll(".row button"); p.onclick = () => answer(c.key); q.onclick = close; (c.key ? p : q).focus({ preventScroll: true });
}
let sayT; function tell(text) { const e = $("#say"); clearTimeout(sayT); if (!text) return e.classList.add("gone"); e.textContent = text; e.classList.remove("gone"); sayT = setTimeout(() => e.classList.add("gone"), 5200); }

// ------------------------------------------------------------------ small windows
function note(title, text, buttons = []) {
  if (!$("#shade").classList.contains("hidden")) return;
  const el = open(`<h1>${esc(title)}</h1>${text ? `<div class="told">${esc(text)}</div>` : ""}<div class="opts ${buttons.length > 5 ? "many" : ""}">${btn(title === "Menu" ? "Resume" : "Close", "", "main")}${buttons.map((b) => btn(b[0], b[1], "", b[3])).join("")}</div>`), bs = [...$(".opts", el).children];
  bs[0].onclick = close; buttons.forEach((b, i) => (bs[i + 1].onclick = b[2]));
}
const LETTER = { career: "j", shop: "s", insurance: "i", stocks: "x", lottery: "w", property: "p" };
function market() {
  const m = snap.menu, L = [...(m.desk || []), ...(m.property ? [{ ...m.property, key: "property", disabled: !m.property.unlocked }] : [])], typed = new Set((snap.choices || []).map((c) => c.key));
  note("Market", "", L.map((d) => { const k = d.letter || LETTER[d.key] || (snap.choices || []).find((c) => c.label.startsWith(d.label))?.key; return [d.label + (d.hours ? `, ${d.hours}h` : ""), d.disabled ? d.reason || d.note : d.note, () => { close(); answer(k); }, d.disabled || !k || !typed.has(k)]; }));
}
function stats(name) {
  const s = snap.table.seats.find((x) => x.name === name); if (!s) return; const m = s.meters;
  note(`${s.short_name}: ${s.job}, tier ${s.tier}`, `${s.path_name}\nCash ${money(s.cash)}, worth ${money(s.net_worth)}${s.debt ? ", debt " + money(s.debt) : ""}\nClout ${m.clout}   Credentials ${m.credentials}   Joy ${m.joy}   Bankroll ${m.bankroll}\nLives in ${s.housing}, stands at ${s.space_name}\n${s.item_names.length ? "Has: " + s.item_names.join(", ") + "\n" : ""}${s.last_plays.length ? "\nThis week\n" + s.last_plays.map((p) => p.caption).join("\n") : ""}`);
}
function goals() { const me = snap.table.seats.find((s) => s.name === snap.table.me), n = me.promo_targets || {}; note("Goals", [(snap.more || {}).finish, n.next_job ? `Next job: ${n.next_job}. It asks for ${n.clout} Clout and ${n.credentials} Credentials. You have ${me.meters.clout} and ${me.meters.credentials}.` : "", ...(snap.lines || []).filter((l) => /^ (DREAM|PEOPLE)/.test(l)).map((l) => l.trim().replace(/^DREAM\s+/, "Dream: ").replace(/^PEOPLE\s+/, "Friends: "))].filter(Boolean).join("\n\n")); }
function menu() {
  note("Menu", "Your season keeps itself in this browser after every answer.", [[music.on ? "Sound is on. Turn it off" : "Sound is off. Turn it on", "", () => { sound(!music.on); close(); menu(); }], ["Take back your last answer", "", () => { close(); back(); }, !S.answers.length],
    ["How to play", "", () => { close(); help(); }], ["See the whole board", "", () => { close(); board.far(true); }], ["Title screen", "", () => start()], ["The Dragon Lair", "", () => (location.href = LAIR)]]);
}
function help() {
  note("How to play", `Each week you have 40 hours and a hand of cards. The number on a card's corner is its hours.

Click a card to open it. Double-click to play it. On a phone, tap it, then Play card.
Hours past 40 are overtime, and overtime tires you.
Market holds the shops, stocks and homes. End Week when you are done.

The flag on a bar shows what your next job asks for. Goals shows how close you are to the end.
Keys: 1 to 9 open a card, K the Market, M the whole board.`);
}

// ------------------------------------------------------------------ board, map, room for the panels
function people(t) {
  if (!board) { document.fonts.load("800 40px Nunito"); board = new Board($("#scene"), { ...layout, order: t.order, onPick: (i) => tell(t.spaces[i] ? t.spaces[i].name : "") }); window.GRL = { board, get snap() { return snap; }, get ms() { return lastMs; } }; }
  board.order = t.order;
  const L = t.seats.map((s, i) => ({ name: s.name, pos: s.pos, tag: `${s.short_name} T${s.tier}`, rgb: seatRGB(s.name, i), art: `art/who/${figure(s.name, i)}.webp${V}`, me: s.name === t.me }));
  if (t.barnaby) L.push({ name: "Barnaby", pos: t.barnaby.pos, tag: t.barnaby.name.split(" ")[0], rgb: [201, 162, 77], art: `art/who/barnaby.webp${V}` });
  board.people(L);
}
function drawMap(t) {
  const c = $("#map canvas"), g = c.getContext("2d"), X = (x) => (x + 20) / 40 * 492, Y = (z) => 118 - z / 11 * 100, col = { Southside: "#c4602a", Northgate: "#3d7396", Midtown: "#66748a", Harborline: "#b9831c" };
  g.clearRect(0, 0, 492, 236); g.lineWidth = 5; g.strokeStyle = "#8d7f72"; g.beginPath();
  for (let i = 0; i <= 120; i++) { const u = i / 60 * Math.PI; g.lineTo(X(-18 * Math.sin(u)), Y(-9 * Math.sin(2 * u))); } g.stroke();
  for (const s of layout.spaces) { g.fillStyle = col[s.district]; g.beginPath(); g.roundRect(X(s.x) - 8, Y(s.z) - 8, 16, 16, 4); g.fill(); }
  const dot = (p, rgb, r) => { const s = layout.spaces[p]; g.fillStyle = `rgb(${rgb})`; g.strokeStyle = "#2a2030"; g.lineWidth = 4; g.beginPath(); g.arc(X(s.x), Y(s.z), r, 0, 7); g.fill(); g.stroke(); };
  if (t.barnaby) dot(t.barnaby.pos, [255, 214, 120], 11); [...t.seats].sort((a, b) => (a.name === t.me) - (b.name === t.me)).forEach((s) => dot(s.pos, seatRGB(s.name, t.seats.indexOf(s)), s.name === t.me ? 17 : 13));
  $("#map").onclick = () => (board.want.far ? board.see() : board.far(true));
}
function pads() { const r = (q) => $(q).getBoundingClientRect(), phone = innerWidth < 821; board.pad = { left: phone ? 0 : r("#seats").right, right: 0, top: phone ? r("#seats").bottom : r("#ticker").bottom, bottom: innerHeight - r("#tray").top }; }
addEventListener("resize", () => board && pads());
addEventListener("keydown", (e) => {
  if (e.target.tagName === "INPUT" || busy || e.ctrlKey || e.metaKey || e.altKey) return;
  const up = !$("#shade").classList.contains("hidden"), own = $("#big") || (up && snap && snap.menu && snap.menu.id === "human_pick");
  if (e.key === "Escape" && own) return close();
  if (up || !snap || !snap.menu || snap.menu.id !== "human_pick") return;
  const n = "123456789".indexOf(e.key); if (n >= 0 && (snap.faces || [])[n]) big(snap.faces[n]); if (e.key === "k") market(); if (e.key === "m") $("#map").click();
});

// ------------------------------------------------------------------ go
open(`<h1>GRINDLINE</h1><div class="load"><i></i></div><div class="sub">Loading the city</div>`, "start");
(async () => {
  const j = async (f) => (await fetch(f + V)).json();
  const [tok, lots, list, modes, xps, version, win] = await Promise.all([j("game/grindline_style_tokens.json"), j("game/grindline_lots.json"), j("art/cards.json"), j("game/grindline_modes.json"), j("game/grindline_expansions.json"), fetch("VERSION.txt" + V).then((r) => r.text()), j("art/win.json")]);
  setup = { modes, xps, version: version.trim(), win: new Set(win) };
  layout = { spaces: tok.lazy8_track.spaces, lots }; cards = new Set(list);
  await Promise.all([isReady, document.fonts.load("800 40px Nunito")]); start();
})().catch((e) => trouble("Crosstown couldn't start in this browser.", String(e && e.stack || e)));
