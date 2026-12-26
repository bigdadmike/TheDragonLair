// main.js: the six panels, the flow and the player's hands. Every number on screen comes from the snapshot; nothing here is a rule.
import { Stage } from "./stage.js";
import { connect, call, tell, isPC } from "./link.js";
import * as snd from "./sound.js";
import * as art from "./art.js";
import { FILMS } from "./films.js";

const $ = (s) => document.querySelector(s), mk = (n) => Number(n || 0).toLocaleString("en-US");
const el = (tag, cls = "", text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text !== undefined) e.textContent = text; return e; };
const btn = (cls, text, f) => { const b = el("button", cls, text); b.type = "button"; b.onclick = f; return b; };
let S = null, view = "", tab = "", page = 0, busy = false, stage, said = [], good = "", hand = null, P = { sfx: 0.7, music: 0.35, calm: false, quality: "high", size: 1, dice: true, hints: true }, holdDie = null, stepOn = null, onTitle = true, W = { captions: {}, hints: {}, tooltips: {}, tips: [] }, next = null;
const M2 = { galley: false };                                              // the galley view is built and waits for Milestone 2 (Oracle, Dec 21 18:08: three views in Milestone 1)

// ------------------------------------------------------------------ moving the game on
async function act(cmds, o = {}) {
  if (busy) return; busy = true; document.body.classList.add("wait"); snd.wake();
  try {
    let asked = false; const list = [].concat(cmds), opt = S && S.Options.find((x) => x.Cmd === list[list.length - 1]);
    if (S && S.OwnDice && P.dice && opt && opt.Roll && !o.rolled) { if (!(await askDie(opt))) return; asked = true; }
    const was = S, r = await call("act", list.length > 1 ? list : list[0]);
    if (r.error) return fault(r);
    await play(was, r, asked);
  } catch (e) { fault({ error: "The game hit a fault.", trace: String(e && e.stack || e) }); }
  finally { busy = false; document.body.classList.remove("wait"); if (next) { const f = next; next = null; f(); } }
}
function fault(r) { console.error(r.trace || r.error); toast(r.error + (r.trace ? " Your last landing is saved." : "")); }

function askDie(opt) {                                                     // the captain's own hand: click the die, or Space; Esc puts it down
  return new Promise((ok) => {
    stage.hold(true); holdDie = (yes) => { holdDie = null; stage.dieWaits = false; if (!yes) { stage.hold(false); replies(); } else prompt("Your roll", opt.Text, []); ok(yes); };
    prompt("Your roll", opt.Text + (opt.Odds && !opt.Text.includes(opt.Odds + "%") ? ` ${opt.Odds}% to make it.` : ""), [["Roll the die", "Space", () => holdDie && holdDie(true)], ["Put it down", "Esc", () => holdDie && holdDie(false)]]);
  });
}
function waitDie(r) {                                                      // a roll the story asks for with no odds on the reply still waits for the hand it belongs to
  return new Promise((ok) => { stage.hold(true); holdDie = () => { holdDie = null; stage.dieWaits = false; prompt("Your roll", r.By, []); ok(); }; prompt("Your roll", r.By + ".", [["Roll the die", "Space", () => holdDie && holdDie(true)]]); });
}
function prompt(head, words, buttons, num) {                               // the replies panel while the table is busy: one thing to press, never a box over the picture
  const T = $("#tabs"), O = $("#opts"), ask = $("#ask"); if (ask) ask.remove(); T.replaceChildren(btn("on", head, () => { })); O.className = "prompt"; O.replaceChildren(); if (words) O.append(el("p", "", words)); if (num) O.append(el("p", "num", num));
  buttons.forEach(([t, k, f], i) => { const b = btn("big" + (i ? " quiet" : ""), t, f); b.append(el("small", "", k)); O.append(b); });
}
const carry = [["Carry on", "Space", () => { stage.skip(); stepOn && stepOn(); }]];
function mine(s, r) { const foes = [...(s && s.Fight ? s.Fight.Foes : []), ...(s && s.Board ? s.Board.Them : [])].map((f) => f.Name); return !foes.some((n) => r.By.startsWith(n)) && r.By !== "Arrival"; }

async function play(was, now, asked) {
  const moves = now.Moves || [], span = moves.find((m) => m.Type === "span"), ours = now.Rolls.filter((x) => mine(was, x)), r = ours[0];
  now.Sound.Cues.forEach((c, i) => snd.play(c, i * 0.28));
  if (P.dice && r && was && !onTitle) { if (was.OwnDice && !asked) await waitDie(r); await showRoll(r); if (was.Mode === "fight" || was.Mode === "boarding") for (const x of ours.slice(1, 3)) await showRoll(x); } else stage.hold(false);
  const shots = moves.filter((m) => m.Type === "shot");
  if (shots.length && stage.set === "fight") {
    for (const m of shots) await stage.shot(m);
    for (const m of moves.filter((x) => x.Type === "hurt")) { const at = m.Who === "me" ? stage.my : stage.foes[m.Who] && stage.foes[m.Who].g; if (at) stage.pop("-" + m.N, at.position.clone().setY(2.6), m.Who === "me" ? "bad" : "good"); if (m.Dead && stage.foes[m.Who]) { stage.foes[m.Who].dead = true; stage._sink(stage.foes[m.Who]); } }
    if (moves.some((m) => m.Type === "hurt")) await stage.wait(600);
    if (moves.some((m) => m.Type === "fightover")) await stage.wait(1100);
  }
  if (was && was.Board && stage.set === "boarding") {                        // blows land on whoever they landed on
    let hurt = 0; const then = Object.fromEntries([...was.Board.Us, ...was.Board.Them].map((p) => [p.Name, p.Hp[0]]));
    if (now.Board) for (const [side, l] of [["bad", now.Board.Us], ["good", now.Board.Them]]) for (const p of l) { const w = stage.who[p.Name], n = (then[p.Name] ?? p.Hp[0]) - p.Hp[0]; if (w && n > 0) { hurt++; stage.pop("-" + n, w.g.position.clone().setY(3.4), side); if (side === "bad") stage.flash(0xf0705a, 0.25); } }
    if (hurt) await stage.wait(900);
  }
  for (const f of now.Films || []) await film(f.Slot, f.End, f.Line);
  if (span) await theLong(was, now, span);
  else if (now.Stage.Still === "quay" && now.Mode === "scene" && was && was.Mode !== "scene" && /customs/i.test(now.Lines.map((l) => l.T).join(" "))) await card("customs", "CUSTOMS", [], 0);
  else if (was && was.Mode !== now.Mode && now.Mode === "boarding") await card("boarding", "BOARDING", [], 0);
  show(now); if (now.OpenLedger) next = () => { snd.play("level", 0, 0.6); act("sub:ledger"); };
  for (const m of moves) { if (m.Type === "level") { toast(`Level ${m.N}. Your record is on the Captain tab.`); snd.play("level", 0.3); } if (m.Type === "days" && !span) toast(m.N === 1 ? "A day passes." : `${m.N} days pass.`); }
  if (now.saved) toast("Saved at the landing.", 1400); if (now.toast) toast(now.toast);
}

async function showRoll(r) {
  r = { ...r, By: tidy(r.By) };
  prompt("The die", r.By, []); const done = await stage.roll(r); snd.play(r.D20 === 20 ? "crit" : r.D20 === 1 ? "fail" : "dice", 0, 0.8);
  prompt("The die", r.By, carry, r.Say[0].toUpperCase() + r.Say.slice(1)); await step(P.calm ? 1100 : 1700); done();
}
function step(ms) { return new Promise((ok) => { let t = setTimeout(fin, ms); function fin() { clearTimeout(t); stepOn = null; ok(); } stepOn = fin; }); }   // a beat the player can cut short

// ---- the Long: the gold line, a day at a time, whoever is talking beside the table and in the log; then a loading card with the leg's own numbers
async function theLong(was, now, m) {
  onTitle = false; if (was && was.Map) { if (stage.set !== "chart") stage.show({ ...was, Stage: { Set: "chart" } }, "chart"); stage.select(m.ToId); stage.longView(true); }
  snd.setTune("m_long"); snd.setBed("a_long"); const N = $("#now"), days = el("div", "days"), count = el("b"), R = $("#right"), crew = (now.Crew || { Rows: [] }).Rows; for (let i = 0; i < m.Days; i++) days.append(el("i"));
  R.replaceChildren(el("h2", "", "In the Long"), el("div", "sub", `${m.From} to ${m.To}`)); const dr = row("Day", ""); dr.lastChild.replaceWith(count); R.append(dr, days, row("Fuel burned", m.Fuel === 1 ? "1 span" : `${m.Fuel} spans`, "ship"), row("Due to land", `day ${m.Day + m.Days}`)); hint(R, "tut_07");
  if (current) { (current.Mode === "port" ? current.Lines.slice(0, current.New) : current.Lines).filter((l) => l.K !== "gap").forEach((l) => $("#past").append(line(l))); current = null; } N.replaceChildren(el("h4", "ln head", `In the Long, ${m.From} to ${m.To}.`)); toEnd();
  const tick = (d) => { [...days.children].forEach((x, i) => x.classList.toggle("f", i < d)); count.textContent = `${d} of ${m.Days}`; stage.creep(m, d / m.Days); prompt(`Day ${d} in the Long`, "", carry); }, light = (w) => document.querySelectorAll("#left .hand").forEach((h) => h.classList.toggle("say", !!w && h.querySelector("b").textContent.includes(w)));
  await stage.wait(700); const said_ = m.Said, at = new Map(); said_.forEach((l, i) => { const d = Math.max(1, Math.min(m.Days, Math.round((i + 0.6) * m.Days / said_.length))); at.set(d, [...(at.get(d) || []), l]); });
  for (let d = 1; d <= m.Days; d++) {
    tick(d); const L = at.get(d); if (!L) { await step(P.calm ? 160 : 420); continue; }
    for (const l of L) { const c = crew.find((x) => x.Name.includes(l.Who) || l.Who.includes(x.Name.split(" ").pop())); stage.beside(c ? c.Pic : null, c ? c.Name : "", c ? c.Post : ""); light(c ? l.Who : ""); N.append(line({ K: c ? "said" : "ship", Who: l.Who, T: l.T }, true)); toEnd(); await step(1300 + l.T.length * 46); }
  }
  light(""); stage.longView(false); stage.landed(); stage.sel = null;
  await card(/Redoubt/.test(m.To) ? "redoubt" : m.Day % 2 ? "span" : "long", `${m.From} to ${m.To}`, [["Days", m.Days], [m.Fuel === 1 ? "Span of fuel" : "Spans of fuel", m.Fuel, "ship"], ["Marks", (m.Marks >= 0 ? "+" : "") + mk(m.Marks)]], 5600);
}

function card(key, title, facts, ms) {                                     // a loading screen: a comic panel, one line, and true numbers. Never padded: Space or a click ends it.
  const [still, line] = W.captions[key] || ["flight", ""], c = $("#card"); c.replaceChildren(); const pic = el("div", "pic"), w = el("div", "words"), f = el("div", "facts"); pic.style.backgroundImage = `url(${art.scene(still) || art.dark})`;
  w.append(el("h1", "", title), el("p", "", line)); for (const [a, b, k] of facts) { const d = el("div", k || "", a); d.prepend(el("b", "", String(b))); f.append(d); } w.append(f); if (W.tips.length && key !== "customs" && key !== "boarding") { const t = el("p", "tip"); P.tip = ((P.tip || 0) + 1) % W.tips.length; t.append(el("b", "", "Dock talk"), document.createTextNode(W.tips[(P.tip + W.tips.length - 1) % W.tips.length])); w.append(t); } c.append(pic, w, btn("skip", "Carry on", () => stepOn && stepOn())); c.hidden = false; stage.covered = true; c.classList.remove("in"); void c.offsetWidth; c.classList.add("in");
  return step(ms || 2600 + line.length * 30).then(() => { c.hidden = true; stage.covered = false; });
}
async function film(slot, end, said_) {                                                // the file if it is there, the story cards if not; either can be skipped
  const F = FILMS[slot], box = $("#film"); if (!F) return; const src = art.film(F.file);
  if (!src && !F.cards.length) return; let over = false; const quit = btn("skip", "Skip the film (Esc)", () => { over = true; stepOn && stepOn(); }); box.hidden = false; stage.covered = true; snd.setTune(slot === "opening" ? "m_title" : "m_long");
  if (src) { const v = document.createElement("video"); v.src = src; v.autoplay = true; v.playsInline = true; box.className = ""; box.replaceChildren(v, quit); await new Promise((ok) => { stepOn = () => { stepOn = null; ok(); }; v.onended = v.onerror = stepOn; v.play().catch(() => ok()); }); v.pause(); v.removeAttribute("src"); }
  else for (const [still, words, below_, cls] of F.cards) { const line = end || words, under = said_ || below_; const pic = el("div", "pic"), w = el("div", "words"); pic.style.backgroundImage = `url(${art.scene(still) || art.dark})`; w.append(cls === "mark" ? mark("art/wordmark.webp") : el("h1", "", line)); if (under) w.append(el("p", "", under)); box.className = cls || ""; if (quit.parentNode !== box) box.replaceChildren(quit); for (const x of [...box.children]) if (x !== quit) x.remove(); quit.before(pic, w); await step(3000 + (line.length + under.length) * 42); if (over) break; }
  box.hidden = true; stage.covered = false; box.replaceChildren(); if (S) snd.setTune(S.Sound.Tune);
}

// ------------------------------------------------------------------ the panels
function show(s) {
  const first = !S || S.Mode !== s.Mode || S.Sub !== s.Sub; const old = S; S = s; onTitle = false; $("#title").hidden = true;
  if (s.Mode !== "port") view = ""; if (first) page = 0;
  if (!s.Tabs.includes(tab)) tab = s.Tabs[0] || ""; if (s.Mode === "fight" && first) tab = "The move"; if (s.Mode === "fight" && old && old.Mode === "fight" && s.New) tab = "The move"; if (s.Sub === "chart" && first) tab = "Go Long"; if (old && old.Mode === "port" && s.Mode === "port" && s.Root && old.Sub && !s.Sub) tab = hand || tab; if (s.Root && s.Tabs.includes(tab)) hand = tab;
  stage.show(s, view); if (s.Board) stage.board(s.Board); snd.setBed(s.Sound.Bed); snd.setTune(s.Sound.Tune); strip(); left(); right(); log(old); replies(); reader();
  window.__snap = s;
}
function strip() {
  const t = S.Strip, f = $("#facts"), v = $("#views"); f.replaceChildren(); v.replaceChildren();
  const port = S.Mode === "port"; for (const [k, name] of [["dock", "Dockside"], ["chart", "Chart"], ...(M2.galley ? [["galley", "Galley"]] : [])]) { const b = btn(place() === k ? "on" : "", name, () => go(k)); b.disabled = !port; v.append(b); } v.hidden = !t;
  $("#bLedger").hidden = !t || !port; if (!t) return;
  const fact = (cls, a, b, tip) => { const d = el("div", "fact " + cls, a); d.append(el("b", "", b)); d.title = W.tooltips[tip] || ""; f.append(d); }; $("#bLedger").title = W.tooltips.ledger || "";
  fact("at", "At", t.At, "at"); fact("", "Day", String(t.Day), "day"); fact("money", "Marks", mk(t.Marks), "marks"); if (t.DueDay) fact(t.Left <= 7 || t.Marks < t.DueSum ? "bad" : "money", t.Left > 0 ? `Paper due day ${t.DueDay}` : "Paper due before you lift", mk(t.DueSum), "paper"); else fact("money", "Paper", "clear", "paper");
  fact(t.Hull[0] * 2 <= t.Hull[1] ? "bad" : "ship", "Hull", t.Hull.join("/"), "hull"); fact("ship", "Shield", String(t.Soak), "shield"); f.lastChild.title = f.lastChild.title.replaceAll("{n}", t.Soak); fact(t.Fuel[0] < 2 ? "bad" : "ship", "Fuel", t.Fuel.join("/"), "fuel"); fact("ship", "Hold", t.Hold.join("/"), "hold");
}
const place = () => view === "galley" ? "galley" : S && S.Stage.Set === "chart" ? "chart" : S && S.Mode === "port" ? "dock" : "";
function go(k) {
  if (!S || S.Mode !== "port" || busy) return; const at = place(); if (k === at) return;
  if (k === "galley") { view = "galley"; return show(S); } view = "";
  if (k === "chart") return S.Sub === "chart" ? show(S) : S.Options.some((o) => o.Cmd === "sub:chart") ? act("sub:chart") : act(["sub:", "sub:chart"]);
  return S.Options.some((o) => o.Cmd === "sub:") ? act("sub:") : show(S);
}
const pips = (a, b, cls = "") => { const d = el("div", "bar " + cls), n = Math.min(24, b); for (let i = 0; i < n; i++) d.append(el("i", i < Math.round(a / Math.max(1, b) * n) ? "f" : "")); return d; };
const row = (a, b, cls = "") => { const d = el("div", "row " + cls, a); d.append(el("b", "", String(b))); return d; };
const face = (pic) => { const d = el("div", "pic" + (art.standee(pic) ? "" : " plain")); if (art.standee(pic)) d.style.backgroundImage = `url(${art.standee(pic)})`; return d; };
function left() {
  const L = $("#left"), s = S.Ship; L.replaceChildren();
  if (!s) { const c = S.Captain; L.append(el("h2", "", c.Name || "A new captain"), el("p", "sub", "You are making a captain. Every answer goes on the record, and the standee inks in as you go.")); sheet(L); return; }
  L.append(el("h2", "", s.Name), el("div", "sub", s.Class)); L.append(row("Hull", s.Hull.join(" of "), s.Hull[0] * 2 <= s.Hull[1] ? "bad" : "ship"), pips(...s.Hull), row("Fuel", `${s.Fuel[0]} ${s.Fuel[0] === 1 ? "span" : "spans"}`, "ship"), pips(...s.Fuel), Object.assign(row("Shield", s.Soak), { title: (W.tooltips.shield || "").replaceAll("{n}", s.Soak) }), row("Turrets", s.Turrets));
  if (s.Hurt.length) L.append(row("Damaged", s.Hurt.join(", "), "bad"));
  L.append(el("h3", "", S.Crew.Rows.length > 1 ? `Crew, ${S.Crew.Rows.length} signed on` : "Crew: only you, so far")); S.Crew.Rows.forEach((c, i) => { const d = el("div", "hand" + (i ? "" : " me")), t = el("span"); t.append(el("b", "", c.Name), el("small", "", `${c.Post}, ${c.Skill}`)); d.append(face(c.Pic), t); L.append(d); });
  const h = S.Strip.Hold; L.append(el("h3", "", `Hold, ${h[0]} of ${h[1]} lots`)); const g = el("div", "tiles"); for (const t of S.Dock.Tiles) for (let i = 0; i < t.N; i++) { const x = el("i", t.Kind, t.Kind === "cargo" ? short(t.Name) : t.Kind === "freight" ? "Lot" : ""); x.title = t.Name; g.append(x); } L.append(g);
  L.append(el("h3", "", "The paper"), row("Still owed", mk(s.Balance), "money"));
}
function sheet(box) {
  const c = S.Captain, a = Object.entries(c.Abilities); if (a.length) { box.append(el("h3", "", "Abilities")); const g = el("div", "stats"); a.forEach(([k, v]) => { const d = el("div"); d.append(el("b", "", String(typeof v === "object" ? v.Score ?? "" : v)), el("span", "", k)); g.append(d); }); box.append(g); }
  const k = Object.entries(c.Skills).filter(([, v]) => v > 0 || v === 0); if (k.length) { box.append(el("h3", "", "Skills")); k.sort((x, y) => y[1] - x[1]).slice(0, 14).forEach(([n, v]) => box.append(row(n, v))); }
}
function right() { const R = $("#right"); rail(R); hint(R, S.Hint === "tut_05" && stage.sel ? "tut_06" : S.Hint === "tut_03" && (P.done || {}).tut_03 && S.Strip && S.Strip.Day > 7 && S.Strip.DueDay ? "tut_10" : S.Hint); }
function hint(R, id) {                                                     // the first hour's lines, in the rail, until they are ticked off
  const h = id && W.hints[id]; if (h && h[0].includes("{day}") && S.Strip && S.Strip.Left < 0) return; if (!h || P.hints === false || (P.done || {})[id]) return; const d = el("details", "hint"); d.open = true; const say = (t) => t.replaceAll("{sum}", S.Strip ? mk(S.Strip.DueSum) : "").replaceAll("{day}", S.Strip ? S.Strip.DueDay : ""); d.append(el("summary", "", say(h[0])), el("p", "", say(h[1])), btn("", "Got it", () => { P.done = { ...(P.done || {}), [id]: true }; call("prefs", P); d.remove(); })); const g = R.querySelector(".go, .deal"); g ? g.before(d) : R.append(d); if (R.scrollHeight > R.clientHeight + 4) d.open = false; if (g && g.className === "deal" && R.scrollHeight > R.clientHeight + 4) d.remove();
}
function rail(R) {
  R.replaceChildren(); const D = S.Dock;
  if (S.Mode === "create" || (S.Mode === "port" && view !== "galley" && ((tab === "Captain" && S.Root) || ["sheet", "life", "train", "levels", "talents", "growth"].includes(S.Sub)))) return looks(R);
  if (S.Mode === "fight") return foes(R); if (S.Mode === "boarding") return deck(R);
  if (view === "galley") { R.append(el("h2", "", "The galley"), el("p", "sub", "What was said on the way here.")); const w = said.slice(-7); if (!w.length) R.append(el("p", "", "Nobody has said anything worth the ink yet. They talk in the Long.")); w.forEach((x) => { const p = el("p", "ln said"); p.append(el("b", "", x.Who), document.createTextNode(x.T)); R.append(p); }); R.append(el("h3", "", "Pay"), row("A cycle", mk(S.Crew.Rows.reduce((n, c) => n + (c.Pay || 0), 0)), "money"), row("Berths", `${S.Crew.Rows.length} of ${S.Crew.Berths}`)); return; }
  if (S.Stage.Set === "chart") return world(R);
  if (S.Mode === "port" && D && D.Goods.length && (D.Trading || (S.Root && tab === "Trade"))) return market(R);
  if (S.Mode === "port" && D) { R.append(el("h2", "", D.Port), el("div", "sub", `${D.Type ? D.Type[0].toUpperCase() + D.Type.slice(1) + " port, " : ""}${D.Holder}`), el("div", D.Danger >= 3 ? "sub bad" : "sub", `Law ${D.Law ?? "none"}, danger ${D.Danger}`)); R.append(el("h3", "", "On the quay")); D.Contacts.filter((c) => c.On).forEach((c) => { const b = btn("hand", "", () => meet(c.Key)), t = el("span"); t.append(el("b", "", c.Name), el("small", "", c.Does)); b.append(face(c.Pic), t); R.append(b); }); R.append(Object.assign(btn("go", "Open the chart", () => go("chart")))); return; }
  if (S.Mode === "arrive" && D) { R.append(el("h2", "", D.Port), el("div", "sub", D.Holder), row("Law", D.Law ?? "none"), row("Danger", D.Danger, D.Danger >= 3 ? "bad" : "")); const m = S.Map.Systems.find((x) => x.Here); if (m && m.Line) R.append(el("p", "", m.Line)); if (m && m.Buys) deals(R, m); return; }
  const who = S.Stage.Cast || []; R.append(el("h2", "", "With you")); who.filter((c) => c.Side === "them").forEach((c) => { const d = el("div", "hand"), t = el("span"); t.append(el("b", "", c.Name)); d.append(face(c.Pic), t); R.append(d); }); if (who.length < 2) R.append(el("p", "sub", "Nobody. Just you and the deck plates.")); if (S.Mode === "over") sheet(R);
}
function looks(R) {
  R.append(el("h2", "", S.Captain.Name || "Your captain"), el("p", "sub", S.Captain.Career ? `${S.Captain.Career[0].toUpperCase() + S.Captain.Career.slice(1)}${S.Captain.Rank ? ", " + S.Captain.Rank : ""}` : "Pick the look of your captain. You can change it whenever you like."));
  if (S.Mode !== "create") { const h = el("div", "likeness"); h.append(face(S.Captain.Look)); R.append(h); sheet(R); }
  const g = el("div", "looks"); S.Captain.Looks.forEach((p, i) => { const b = btn((p === S.Captain.Look ? "on" : "") + (p === "pawn" ? " plain" : ""), p === "pawn" ? "Plain pawn" : "", async () => { if (busy) return; const r = await call("look", p); if (!r.error) { snd.play("dice", 0, 0.5); S.Captain = r.Captain; S.Stage = r.Stage; S.Crew = r.Crew; show(S); } }); b.title = p === "pawn" ? "Plain pawn" : "Look " + (i + 1); b.setAttribute("aria-label", b.title); if (art.standee(p)) b.style.backgroundImage = `url(${art.standee(p)})`; g.append(b); }); if (S.Mode === "create") return R.append(g);
  const d = el("details", "hint wear"); d.append(el("summary", "", "Change your look"), g); R.append(d);
}
function market(R) {
  const D = S.Dock, rows = D.Goods.filter((g) => g.Sells || g.Pays || g.Have); R.append(el("h2", "", "The market"), el("div", "sub", "Marks for a lot of ten tons")); const h = el("div", "ghead"); h.append(el("span", "", "Good"), el("i", "num", "Buy"), el("i", "num", "Sell")); R.append(h);
  if (!rows.some((g) => g.Id === good)) good = (rows.find((g) => g.Have && g.Pays) || rows.find((g) => g.CanBuy) || rows[0] || {}).Id;
  for (const g of rows) { const b = btn("gd" + (g.Id === good ? " on" : "") + (g.Shut ? " off" : ""), "", () => { good = g.Id; right(); }), n = el("span", "", g.Name.replace(" and ice", ", ice")); if (g.Have) n.append(el("span", "have", ` ×${g.Have}`)); b.append(n, el("b", g.Sells ? "" : "no", g.Sells ? mk(g.Sells) : "none"), el("b", g.Pays ? "" : "no", g.Pays ? mk(g.Pays) : "none")); R.append(b); }
  const g = rows.find((x) => x.Id === good); if (!g) return; const d = el("div", "deal"); d.append(el("b", "", g.Name), el("div", "sub", g.Have ? `You hold ${g.Have}${g.Paid ? `, bought at ${mk(g.Paid)}` : ""}` : g.Shut ? "Shut to you for now." : "None aboard.")); const q = el("div"); d.lastChild.style.display = "block";
  const deal = (word, n, sum, ok, c, why) => { const b = btn("", word, () => act(D.Trading ? c : [D.TradeCmd || "sub:trade", c])); b.append(el("b", ok ? "" : "why", ok ? mk(sum) : why || "no")); b.disabled = !ok; q.append(b); };
  deal("Buy 1", 1, g.Sells, g.CanBuy > 0, `buy:${g.Id}:1`, g.NoBuy); deal("Sell 1", 1, g.Pays, g.CanSell > 0, `sell:${g.Id}:1`, g.NoSell); deal(g.CanBuy > 1 ? `Buy ${g.CanBuy}` : "Buy all", g.CanBuy, g.BuyAll, g.CanBuy > 1, `buy:${g.Id}:${g.CanBuy}`, g.NoBuy || "Only 1"); deal(g.CanSell > 1 ? `Sell ${g.CanSell}` : "Sell all", g.CanSell, g.SellAll, g.CanSell > 1, `sell:${g.Id}:${g.CanSell}`, g.NoSell || "Only 1"); d.append(q); R.append(d);
}
function deals(R, s) {
  const all = (l) => l.length >= 7, words = (l) => (all(l) ? "All seven bulk goods" : l.join(", ") || "Nothing");
  if (all(s.Sells) && all(s.Buys)) return R.append(el("h3", "", "Buys and sells"), el("div", "", words(s.Buys))); R.append(el("h3", "", "Sells"), el("div", "", words(s.Sells)), el("h3", "", "Buys"), el("div", "", words(s.Buys)));
}
function world(R) {
  const m = S.Map, here = m.Systems.find((x) => x.Here), s = m.Systems.find((x) => x.Id === stage.sel); if (!s) { R.append(el("h2", "", "The chart"), el("p", "", "Click a world to look at it. Gold rings are one span away; white rings are in your log."), btn("small", stage.zoom > 0.4 ? "Whole chart (Z)" : "Come closer (Z)", zoom), el("h3", "", "In reach")); m.Systems.filter((x) => x.Reach && !x.Here).forEach((x) => { const b = btn("gd", "", () => choose(x.Id)); b.append(el("span", "", x.Name), el("b", "", x.Odds ? x.Odds + "%" : ""), el("b", "price", x.Wants && x.Wants.length ? "buys" : "")); R.append(b); }); return; }
  R.append(el("h2", "", s.Name), el("div", "sub", `${s.Type ? s.Type[0].toUpperCase() + s.Type.slice(1) + " port, " : ""}${s.Holder}`), el("div", s.Danger >= 3 ? "sub bad" : "sub", `Law ${s.Law ?? "none"}, danger ${s.Danger}`)); if (!s.Here) R.append(row("Distance", `${s.Spans} ${s.Spans === 1 ? "span" : "spans"}, ${s.Spans * m.Days} days`), el("p", s.Go && s.Left <= 1 && !s.Pump ? "warn" : "", s.Go ? (s.Left <= 1 && !s.Pump ? `That leaves ${s.Left === 1 ? "one span of" : "no"} fuel, and ${s.Name} has no pump.` : `${s.Odds ? `A clean plot ${s.Odds}%. ` : ""}${s.Left ? `Leaves ${s.Left} ${s.Left === 1 ? "span" : "spans"} of fuel` : "Lands with an empty tank"}. Lands day ${s.Lands}.`) : s.Why || "More than one span. Go port by port, or set the autopilot.")); if (s.Line) R.append(el("p", "", s.Line));
  if (s.Buys) deals(R, s); if (s.Rivals && s.Rivals.length) R.append(el("h3", "", "In port"), el("div", "", s.Rivals.join(", ")));
  if (s.Here) return R.append(el("p", "sub", "You are here.")); const b = btn("go", s.Go ? "Plot the span" : "Out of reach", () => act(S.Sub === "chart" ? "go:" + s.Id : ["sub:chart", "go:" + s.Id])); b.disabled = !s.Go; R.append(b);
}
function choose(id) { stage.select(id); snd.play("dice", 0, 0.35); right(); replies(); }
function zoom() { stage.zoomBy(stage.zoom > 0.4 ? -1 : 0.72); right(); }
function deck(R) {
  const B = S.Board; R.append(el("h2", "", `Round ${B.Round}`), row("Fighting in", B.Room)); if (B.Melee) R.append(row("Range", "blades", "bad")); if (B.Cover) R.append(row("Cover", "yes", "ship")); if (B.Hatch) R.append(row("They are", "in the hatch", "ship"));
  const list = (t, l, k) => { R.append(el("h3", "", t)); l.forEach((p) => R.append(row(p.Name, p.Down ? "down" : `${p.Hp[0]} of ${p.Hp[1]}`, p.Down ? "bad" : k), Object.assign(pips(p.Hp[0], p.Hp[1], k === "bad" ? "foe" : "")))); }; list("Your side", B.Us, "ship"); list(B.What[0].toUpperCase() + B.What.slice(1), B.Them, "bad");
}
function foes(R) {
  const F = S.Fight; R.append(el("h2", "", `Round ${F.Round}`), row("Range", F.Band), row("To hit you", F.Def, "ship")); if (F.Run) R.append(row("Breaking off", `${F.Run} of 2`, "ship"));
  for (const f of F.Foes) { R.append(el("h3", "", f.Name[0].toUpperCase() + f.Name.slice(1)), row(f.Out ? "Out of it" : f.Name.toLowerCase().endsWith(f.What.toLowerCase()) ? "Hull" : f.What[0].toUpperCase() + f.What.slice(1), `${f.Hull[0]} of ${f.Hull[1]}`, "bad"), Object.assign(pips(f.Hull[0], f.Hull[1], "foe")), row("To hit them", f.Def), row("Shield", f.Soak)); for (const [k, v] of Object.entries(f.Sys)) R.append(row(k, v >= 2 ? "gone" : "hurt")); }
  R.append(el("h3", "", "Stations")); for (const [k, v] of Object.entries(F.Seats)) R.append(row(k[0].toUpperCase() + k.slice(1), v)); R.append(row("Power to", F.Power), row("Scanning", { lock: "lock on", jam: "jamming" }[F.Sensors] || F.Sensors)); if (F.Aim) R.append(row("Aiming at her", F.Aim));
}
const tidy = (t) => t.replace(/^\*\*\* | \*\*\*$/g, "").replace(/\[([#-]+)\]\s*/g, "").trim().replace(/^Day +(\d+) {2,}/, "Day $1 \u00b7 ").replace(/([.!?:]) {2,}/g, "$1 ").replace(/ {2,}/g, " \u00b7 ").replace(/^-+ (.*) -+$/, "$1").replace(/^the /, "The ").replace(/^two /, "Two ");   // the flat game spaces its columns; here a dot does it
function line(l, isNew) { const p = el(l.K === "head" ? "h4" : "p", "ln " + l.K + (isNew ? " new" : "")), h = l.K === "head" && /^([^a-z]{4,}?[.:]) +(.*[a-z].*)$/.exec(tidy(l.T)); if (h) { p.append(document.createTextNode(h[1] + " "), el("span", "", h[2])); return p; } if (l.K === "gap") return p; if (l.Who) p.append(el("b", "", l.Who)); p.append(document.createTextNode(tidy(l.T))); return p; }
let current = null;
function log(old) {
  const now = $("#now"), past = $("#past"), same = current && current.Mode === S.Mode && current.Sub === S.Sub && S.New === 0 && current.t === S.Lines.map((l) => l.T).join("|"); if (same) return;
  if (S.Sub === "ledger") return;                                          // the book is on the table; the log keeps what was said
  if (current) { const keep = current.Mode === "port" ? current.Lines.slice(0, current.New) : current.Lines; keep.filter((l) => l.K !== "gap").forEach((l) => past.append(line(l))); while (past.children.length > 160) past.firstChild.remove(); }
  current = { Mode: S.Mode, Sub: S.Sub, Lines: S.Lines, New: S.New, t: S.Lines.map((l) => l.T).join("|") }; now.replaceChildren(...S.Lines.map((l, i) => line(l, i < S.New || S.Mode !== "port"))); while (now.firstChild && now.firstChild.classList.contains("gap")) now.firstChild.remove();
  for (const l of S.Lines.slice(0, S.New)) if (l.Who) said.push(l); settle(now.offsetTop - $("#log").offsetTop - parseFloat(getComputedStyle($("#log")).paddingTop)); whole(); below(); setTimeout(() => { whole(); below(); }, 650);
}
function settle(want) {                                                      // put the newest words at the top; if there are too few of them, start on a whole line of what came before, never half of one
  const L = $("#log"), now = $("#now"); now.style.paddingBottom = ""; L.scrollTop = want; if (L.scrollTop > want - 2) return; const pad = parseFloat(getComputedStyle(L).paddingTop), p = [...$("#past").children, ...now.children].find((x) => yOf(x) >= pad - 1);
  if (p) { const more = yOf(p) - pad; if (more > 0) { now.style.paddingBottom = more + "px"; L.scrollTop += more; } }
}
const yOf = (x) => x.offsetTop - $("#log").offsetTop - $("#log").scrollTop;      // where a line stands in the panel, whatever a fade-in is doing to it
const toEnd = () => settle(1e6);
function turn(d) { const L = $("#log"); L.addEventListener("scrollend", whole, { once: true }); L.scrollBy({ top: L.clientHeight * d, behavior: P.calm ? "auto" : "smooth" }); }
function whole() {                                                         // after a page is turned, the top line is a whole one, inside a long paragraph too
  const L = $("#log"), top = L.getBoundingClientRect().top + parseFloat(getComputedStyle(L).paddingTop), q = document.createRange(); let cut = 0;
  for (const x of L.querySelectorAll(".ln")) { q.selectNodeContents(x); for (const c of q.getClientRects()) if (c.top < top - 2 && c.bottom > top + 2) cut = Math.max(cut, c.bottom - top); } if (!cut) return;
  const short = L.scrollTop + cut + L.clientHeight - L.scrollHeight; if (short > 0) $("#now").style.paddingBottom = (parseFloat($("#now").style.paddingBottom) || 0) + short + 1 + "px"; L.scrollTop += cut; below();
}
function below() {                                                         // the bar under the words covers the last line when only part of it fits
  const L = $("#log"), b = $("#below"); b.style.height = ""; b.hidden = true; b.hidden = L.scrollTop + L.clientHeight >= L.scrollHeight - 14; if (b.hidden) return;
  const end = L.clientHeight, edge = end - b.offsetHeight, p = [...$("#now").children, ...$("#past").children].find((x) => yOf(x) < edge && yOf(x) + x.offsetHeight > edge); if (!p) return;
  const c = getComputedStyle(p), lh = parseFloat(c.lineHeight), top = yOf(p) + parseFloat(c.paddingTop), fit = Math.floor((edge - top) / lh); b.style.height = Math.ceil(end - Math.min(edge, fit > 0 ? top + fit * lh : yOf(p) - 4)) + "px";
}
function reader() { const r = $("#reader"); if (S.Sub !== "ledger" || view) { r.hidden = true; return; } 
  const t = S.Strip, wages = S.Crew.Rows.reduce((n, c) => n + (c.Pay || 0), 0), cut = S.Lines.findIndex((l) => /^PRICES YOU HAVE SEEN/.test(l.T)), box = el("div", "book"), tiles = el("div", "tiles3"), tile = (a, b, c, k = "") => { const d = el("div", k); d.append(el("small", "", a), el("b", "", b), el("span", "", c)); tiles.append(d); };
  tile(t.DueDay ? `The paper, day ${t.DueDay}` : "The paper", t.DueDay ? mk(t.DueSum) : "clear", t.DueDay ? `${t.Left > 0 ? `in ${t.Left} ${t.Left === 1 ? "day" : "days"}` : "due before you lift"}; ${mk(t.Balance)} still owed` : "nothing owed"); tile("Wages, a cycle", mk(wages), `${S.Crew.Rows.length - 1} hands`); const left = t.Marks - (t.DueDay ? t.DueSum : 0) - wages; tile("In hand", mk(t.Marks), "marks today"); tile("After both", mk(left), left < 0 ? "short" : "to trade with", left < 0 ? "short" : "");
  box.append(el("h2", "", `The captain's ledger, day ${t.Day}`), tiles, ...S.Lines.slice(1, cut < 0 ? undefined : cut).map((l) => line(l)));
  const seen = S.Map.Systems.filter((s) => s.Prices && s.Prices.Rows.length).sort((a, b) => b.Prices.Day - a.Prices.Day || a.Spans - b.Spans); if (cut >= 0 && seen.length) { const goods = S.Dock.Goods.map((g) => g.Name), T = el("table"), h = el("tr"); h.append(el("th", "", "Prices you have seen"), ...goods.map((g) => el("th", "num", g))); T.append(h); for (const s of seen) { const w = el("tr"), n = el("td", "", s.Name); n.append(el("small", "", ` day ${s.Prices.Day}, ${s.Here ? "here" : s.Spans === 1 ? "1 span" : s.Spans + " spans"}`)); w.append(n); for (const g of goods) { const p = s.Prices.Rows.find((x) => x[0] === g), c = el("td", "num"); if (p) { c.append(el("i", p[1] ? "" : "no", p[1] ? mk(p[1]) : "none"), el("i", p[2] ? "pays" : "no", p[2] ? mk(p[2]) : "none")); } w.append(c); } T.append(w); } box.append(T, el("p", "sub", "Top figure: what a lot costs you there. Lower figure, in amber: what they pay you for one.")); }
  r.replaceChildren(btn("x", "Close (Esc)", closeReader), box); r.hidden = false; r.scrollTop = 0; }
function closeReader() { act("sub:"); }

function replies() {
  const T = $("#tabs"), O = $("#opts"); T.replaceChildren(); O.replaceChildren(); const ask = $("#ask"); if (ask) ask.remove(); O.className = "";
  const tabs = S.Tabs.filter((t) => t !== "Back"), list = S.Options.filter((o) => (tabs.length < 2 || o.Tab === tab) && o.Tab !== "Back"), back = S.Options.find((o) => o.Tab === "Back"); if (!tabs.includes(tab)) { tab = tabs[0] || ""; if (tabs.length > 1) return replies(); }
  if (tabs.length > 1) tabs.forEach((t) => { const b = btn(t === tab ? "on" : "", t, () => pick(t)), n = S.Root && t === "Captain" && /^(\d+) to spend/.exec((S.Options.find((o) => o.Cmd === "sub:train") || {}).Note || ""); if (n) { b.append(" ", el("span", "due", n[1])); b.title = `${n[1]} to spend in training`; } T.append(b); }); else T.append(btn("on", S.Mode === "create" ? "Your answer" : S.Mode === "scene" ? "What do you say?" : S.Mode === "arrive" || S.Mode === "boarding" ? "Your orders" : "Replies", () => { }));
  const longest = Math.max(0, ...list.map((o) => (o.Note || "").length)), wide = longest > 84, per = wide ? 3 : back ? 5 : 6, n = Math.max(1, Math.ceil(list.length / per)); page = Math.min(page, n - 1); if (n > 1) { const p = btn("pg", `More, ${page + 1} of ${n}`, () => { page = (page + 1) % n; replies(); }); p.title = "0"; T.append(p); }
  const part = list.slice(page * per, page * per + per); part.forEach((o, i) => O.append(reply(o, i + 1))); if (back) O.append(reply(back, 6));
  if (wide || part.some((o) => o.Text.length > 118)) O.className = "tall"; else if (part.length < 5) O.className = "few";
  if (S.Input) { const a = el("form"), i = el("input"); a.id = "ask"; i.maxLength = 28; i.placeholder = { "name:": "Or type a name of your own", "ship:": "Or name her yourself", "tail:": "Or type a map number" }[S.Input] || "Type it"; i.setAttribute("aria-label", i.placeholder); const ok = btn("", "Take it", () => { }); ok.type = "submit"; a.append(i, ok); a.onsubmit = (e) => { e.preventDefault(); if (i.value.trim()) act(S.Input + i.value.trim()); }; $("#replies").append(a); }
}
const SHORT = { Provisions: "Food", Machinery: "Mach", Textiles: "Cloth", Chemicals: "Chem", Electronics: "Elec", "Water and ice": "Ice", Munitions: "Mun", "Glasshouse coffee": "Coffee", "Live cargo": "Live", Contraband: "Contr", Dreamleaf: "Leaf", Luxuries: "Luxe", Medicine: "Med", "Rare metals": "Metal", "Ship parts": "Parts", Salvage: "Salv" };
const short = (n) => SHORT[n] || SHORT[n[0].toUpperCase() + n.slice(1)] || (n.length > 6 ? n.slice(0, 4) + "." : n);
function reply(o, n) { const leg = o.Cmd.startsWith("go:") && S.Stage.Set === "chart" ? o.Cmd.slice(3) : "", ready = leg && stage.sel === leg, b = btn("opt" + (o.Tab === "Back" ? " back" : "") + (ready ? " picked" : ""), "", () => leg && !ready ? choose(leg) : act(o.Cmd)), t = el("span"), r = el("div"); t.append(el("em", "", o.Text)); if (o.Note) { const s = el("small", "", ready ? "Again to plot the span" : o.Note); t.append(s); b.title = o.Note; } if (o.Odds) r.append(el("b", "odds" + (o.Odds < 40 ? " lo" : "") + (o.Roll && S.OwnDice ? " die" : ""), o.Odds + "%")); else if (o.Price && !o.Off) r.append(el("b", "price" + (o.Earns ? " in" : ""), (o.Earns ? "+" : "") + o.Price)); if (o.Off) b.disabled = true; b.append(el("k", "", String(n)), t, r); b.dataset.cmd = o.Cmd; return b; }
function pick(t) { tab = t; page = 0; if (S.Root) { hand = t; } replies(); if (S.Root || S.Mode === "port") right(); }
function meet(key) { const c = S.Dock.Contacts.find((x) => x.Key === key); if (!c || busy) return; const back = !S.Root; if (c.Cmd.startsWith("tab:")) { hand = c.Tab; if (back) return act("sub:").then(() => pick(c.Tab)); return pick(c.Tab); } hand = c.Tab; return act(back ? ["sub:", c.Cmd] : c.Cmd); }

// ------------------------------------------------------------------ title, saves, options
function mark(src) { const h = el("h1", "mark"), i = el("img"); i.src = src; i.alt = "The Marigold Compact"; h.append(i); return h; }
async function title() {
  onTitle = true; S = null; current = null; view = ""; said = []; $("#past").replaceChildren(); $("#now").replaceChildren(); const h = await call("hello"), T = $("#title"), box = el("div"), last = h.saves.find((s) => !s.Bad); T.replaceChildren(box); T.hidden = false; stage.show({ Stage: { Set: "title" }, Ship: { Pic: "ship_tern", Name: "" } }); snd.setBed(""); snd.setTune("m_title");
  $("#facts").replaceChildren(); $("#views").replaceChildren(); $("#bLedger").hidden = true; for (const x of ["#left", "#right", "#tabs", "#opts"]) $(x).replaceChildren(); $("#game").style.visibility = "hidden"; stage.full(true);
  box.append(mark("art/wordmark-stacked.webp"), el("h2", "", "A Space Trading Game"), el("p", "line", "Debt is the weather.")); if (h.playing) { const b = btn("mbtn first", "Back to the game", async () => { shut(); const r = await call("again"); show(r); }); box.append(b); }
  if (last && !h.playing) { const b = btn("mbtn first", "Continue", () => load(last.File)); b.append(el("small", "", `${last.Name}, level ${last.Level}, ${last.At}, day ${last.Day}`)); box.append(b); }
  const n = btn("mbtn" + (last ? "" : " first"), "New captain", fresh); n.append(el("small", "", "Make a captain, sign for a ship")); box.append(n); if (h.saves.length) box.append(btn("mbtn", "Saved captains", () => saves())); box.append(btn("mbtn", "Options", options), btn("mbtn", "Watch the opening", () => { snd.wake(); film("opening"); })); if (isPC()) box.append(btn("mbtn", "Leave", leave));
  box.append(el("div", "foot", `The Marigold Compact 3D, rules ${h.version}, ${h.build}. Simulacrum Studios. The people and ships are painted. Some rooms are still stand-ins, cut from the studio's own comics.`)); return h;
}
function shut() { $("#title").hidden = true; $("#game").style.visibility = ""; stage.full(false); onTitle = false; }
async function fresh() { snd.wake(); if (!P.seen) { P.seen = true; call("prefs", P); await film("opening"); } const r = await call("new"); if (r.error) return fault(r); current = null; said = []; $("#past").replaceChildren(); shut(); show(r); if (r.toast) toast(r.toast); }
async function load(f) { snd.wake(); menu(); const r = f ? await call("load", f) : await call("load"); if (r.error) return toast(r.error); current = null; said = []; $("#past").replaceChildren(); const t = r.Strip; if (t) await card("berth", r.Ship.Name, [["Day", t.Day], ["Marks", mk(t.Marks)], ["Hull", t.Hull.join("/"), "ship"]], 3600); shut(); show(r); }
async function save(slot) { const r = await call("save", slot || null); toast(r.ok ? (slot ? `Saved in slot ${slot}.` : "Saved.") : r.why); if (r.ok) snd.play("dice", 0, 0.5); return r; }
async function leave() { if (S) await call("save", null); await tell("quit"); }

function menu(build) { const m = $("#menu"); m.hidden = !build; m.replaceChildren(); if (build) { const d = el("div"); d.setAttribute("role", "dialog"); d.setAttribute("aria-modal", "true"); m.append(d); build(d); const f = d.querySelector("button"); f && f.focus(); } }
function pause() { menu((d) => { d.append(el("h2", "", "The ship can wait"), btn("mbtn first", "Carry on", () => menu())); d.append(btn("mbtn", "Save", async () => { await save(); menu(); }), btn("mbtn", "Save in a slot", () => slots()), btn("mbtn", "Saved captains", () => saves()), btn("mbtn", "Options", options), btn("mbtn", "Save and go to the title", async () => { await call("save", null); menu(); title(); })); if (isPC()) d.append(btn("mbtn", "Save and leave", leave)); }); }
async function slots() { const have = await call("saves"); menu((d) => { d.append(el("h2", "", "Save in a slot")); for (let i = 1; i <= 6; i++) { const s = have.find((x) => x.File === `slot-${i}.json`), b = btn("mbtn", `Slot ${i}`, async () => { await save(i); menu(); }); b.append(el("small", "", s ? `${s.Name}, ${s.At}, day ${s.Day}. Saving here replaces it.` : "Empty")); d.append(b); } d.append(btn("mbtn", "Back", () => S ? pause() : menu())); }); }
async function saves() { const have = await call("saves"); menu((d) => { d.append(el("h2", "", "Saved captains")); if (!have.length) d.append(el("p", "", "None yet.")); for (const s of have) { const b = btn("save", "", () => s.Bad ? toast("That save cannot be read.") : load(s.File)), t = el("span"); t.append(el("b", "", s.Bad ? s.Name : `${s.Name}, level ${s.Level}`), el("small", "", s.Bad ? s.File : `${s.Ship}, ${s.At}, day ${s.Day}, ${mk(s.Marks)} mk`)); b.append(face(s.Look), t, el("span", "sub", s.Kind || "")); d.append(b); } d.append(btn("mbtn", "Back", () => S ? pause() : menu())); }); }
function options() {
  menu((d) => { d.append(el("h2", "", "Options")); const set = (name, ctl) => { const r = el("div", "set", name); r.append(ctl); d.append(r); }, keep = () => { apply(); call("prefs", P); };
    const slide = (k, name) => { const i = el("input"); i.type = "range"; i.min = 0; i.max = 1; i.step = 0.05; i.value = P[k]; i.setAttribute("aria-label", name); i.oninput = () => { P[k] = +i.value; apply(); }; i.onchange = keep; set(name, i); }; const pick2 = (name, k, list, f) => { const p = el("div", "pick"); list.forEach(([v, t]) => p.append(btn(P[k] === v ? "on" : "", t, () => { P[k] = v; keep(); f && f(v); options(); }))); set(name, p); };
    slide("sfx", "Sound"); slide("music", "Music"); pick2("Words", "size", [[1, "Normal"], [1.12, "Large"], [1.25, "Largest"]]); pick2("Motion", "calm", [[false, "Full"], [true, "Calm"]]); pick2("Picture", "quality", [["high", "Full"], ["low", "Light"]]); pick2("Dice on the table", "dice", [[true, "Show"], [false, "Hide"]]); pick2("First-hour hints", "hints", [[true, "Show"], [false, "Hide"]], (v) => { if (v) { P.done = {}; call("prefs", P); } if (S) right(); });
    if (S) { const p = el("div", "pick"); [[true, "I do"], [false, "The game"]].forEach(([v, t]) => p.append(btn(!!S.OwnDice === v ? "on" : "", t, async () => { const r = await call("own_dice", v); if (!r.error) { S.OwnDice = r.OwnDice; replies(); } options(); }))); set("Who rolls your dice?", p); }
    d.append(el("p", "sub", "Keys: 1 to 6 reply, up and down light a choice and Enter takes it, 0 more, left and right change tab, Page Up and Down read the log, C chart, D dockside, Z near or whole chart, G ledger, F5 save, F9 load, Space carries on and reads on, Esc menu."), btn("mbtn", "Back", () => S ? pause() : menu())); });
}
function apply() { snd.level({ sfx: P.sfx, music: P.music }); document.documentElement.style.setProperty("--z", P.size); document.body.classList.toggle("calm", P.calm); stage.calm = P.calm; if (stage.quality !== P.quality) stage.setQuality(P.quality); }
let tt = 0; function toast(t, ms = 3200) { const d = $("#toast"); d.textContent = t; d.classList.add("on"); clearTimeout(tt); tt = setTimeout(() => d.classList.remove("on"), ms); }

// ------------------------------------------------------------------ keys and the table
// Every screen can be worked from the keyboard (Oracle, Dec 22): Up and Down move the light, Enter takes it, a number picks. The menu is on top of the title, and the title of the replies.
function byKey(e, typing) {
  const top = !$("#menu").hidden ? "#menu" : !$("#title").hidden ? "#title" : ""; if (typing && e.key !== "ArrowUp" && e.key !== "ArrowDown") return false; if (!top && (!S || busy || holdDie || !$("#film").hidden || !$("#card").hidden)) return false;
  const list = [...document.querySelectorAll(top ? `${top} button` : "#opts .opt")].filter((b) => !b.disabled && b.offsetParent), on = list.indexOf(document.activeElement); if (!list.length) return false;
  if (/^[1-9]$/.test(e.key)) { if (!top) return false; const b = list[e.key - 1]; if (b) { e.preventDefault(); b.click(); } return true; }
  if (e.key === "Enter") { if (on >= 0 || document.activeElement.tagName === "BUTTON" || typing) return false; e.preventDefault(); list[0].focus({ focusVisible: true }); return true; }
  if (document.activeElement.type === "range") return false; e.preventDefault(); list[on < 0 ? (e.key === "ArrowDown" ? 0 : list.length - 1) : (on + (e.key === "ArrowDown" ? 1 : list.length - 1)) % list.length].focus({ focusVisible: true }); return true;
}
addEventListener("keydown", (e) => {
  if (e.key === "F5") { e.preventDefault(); if (S) save(); return; } if (e.key === "F9") { e.preventDefault(); return void (busy || load()); }
  if (e.ctrlKey || e.metaKey || e.altKey) return; const typing = /INPUT/.test(document.activeElement.tagName) && document.activeElement.type !== "range";
  if (e.key === "Escape") { e.preventDefault(); if (holdDie) return holdDie(false); if (!$("#film").hidden) return $("#film .skip").click(); if (!$("#menu").hidden) return menu(); if (!$("#reader").hidden) return closeReader(); if (S && !busy) pause(); return; }
  if (e.key === " " && !typing) { if (holdDie) { e.preventDefault(); return holdDie(true); } if (stepOn) { e.preventDefault(); stage.skip(); return stepOn(); } if (busy) { e.preventDefault(); return stage.skip(); } if (S && !$("#below").hidden && $("#menu").hidden && document.activeElement.tagName !== "BUTTON") { e.preventDefault(); $("#below").click(); } return; }
  if (["ArrowUp", "ArrowDown", "Enter"].includes(e.key) || /^[1-9]$/.test(e.key)) { if (byKey(e, typing)) return; }
  if (typing || !S || !$("#menu").hidden || busy) return;
  if (/^[1-9]$/.test(e.key)) { const b = [...document.querySelectorAll("#opts .opt")].find((x) => x.querySelector("k").textContent === e.key); if (b) { b.click(); e.preventDefault(); } return; }
  if (e.key === "PageDown" || e.key === "PageUp") { e.preventDefault(); turn(e.key === "PageDown" ? 0.8 : -0.8); return; }
  if (e.key === "0") { const p = $("#tabs .pg"); return p && p.click(); } if (e.key === "ArrowRight" || e.key === "ArrowLeft") { const t = S.Tabs.filter((x) => x !== "Back"); if (t.length > 1) pick(t[(t.indexOf(tab) + (e.key === "ArrowRight" ? 1 : t.length - 1)) % t.length]); return; }
  const k = e.key.toLowerCase(); if (k === "c") go("chart"); if (k === "d") go("dock"); if (k === "b" && M2.galley) go("galley"); if (k === "z" && stage.set === "chart") zoom(); if (k === "g") ledger();
});
function ledger() { if (S && S.Mode === "port" && !busy) { view = ""; S.Sub === "ledger" ? closeReader() : act(S.Root ? "sub:ledger" : ["sub:", "sub:ledger"]); } }
$("#log").addEventListener("scroll", below); addEventListener("resize", below); $("#below").onclick = () => turn(0.8);
$("#bLedger").onclick = ledger; $("#bMenu").onclick = () => S && !busy && pause(); $("#card").addEventListener("click", () => stepOn && stepOn()); $("#film").addEventListener("click", (e) => { const b = $("#film .skip"); if (!b || e.target.closest(".skip")) return; const r = b.getBoundingClientRect(); if (e.clientX > r.left - 40 && e.clientY > r.top - 30) return b.click(); if (stepOn && !$("#film video")) stepOn(); });   // a near miss of Skip is a Skip

(async function begin() {
  stage = new Stage($("#gl"), $("#labels"), { hover() { }, die() { if (holdDie) holdDie(true); }, pick(id) { if (busy || !S) return; if (id.startsWith("sys:")) choose(id.slice(4)); else if (id.startsWith("contact:")) meet(id.slice(8)); else if (id === "ship" && S.Mode === "port") { if (S.Root) pick("Ship"); else act("sub:").then(() => pick("Ship")); } } }); window.__stage = stage; window.__call = call; window.__act = act; window.__load = load;
  try { try { W = await (await fetch("words.json")).json(); } catch (e) { console.error("words.json", e); } await art.load(); await connect((t, at) => { $("#bootSay").textContent = t; if (at) $("#bootBar").style.width = at * 100 + "%"; }); Object.assign(P, await call("prefs")); await document.fonts.ready; await Promise.all(["400 20px 'Bebas Neue'", "600 20px 'Barlow Condensed'", "600 20px Plex"].map((f) => document.fonts.load(f))); apply(); await title(); $("#boot").remove(); window.focus(); const f = $("#title button"); f && f.focus({ focusVisible: false }); window.__ready = true; }
  catch (e) { console.error(e.stack || e); $("#bootSay").textContent = "She would not start: " + (e.message || e); }
})();
