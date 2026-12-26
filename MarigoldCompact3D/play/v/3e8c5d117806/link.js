// link.js: the page's one way to the rules. On the PC the game's own window answers at api/; in a browser a worker runs the same Python.
let mode = "", worker = null, seq = 0; const waits = new Map();

export async function connect(say) {
  try { const r = await fetch("api/ping", { headers: { "X-Starfall": "1" } }); if (r.ok && (await r.json()).starfall) mode = "pc"; } catch (e) { /* not the PC window */ }
  if (mode === "pc") return mode;
  mode = "web"; worker = new Worker("worker.js", { type: "module" });
  await new Promise((ok, bad) => {
    worker.onmessage = (e) => {
      const m = e.data;
      if (m.say) return say(m.say, m.at); if (m.ready) return ok(); if (m.fail) return bad(new Error(m.fail));
      const w = waits.get(m.id); if (w) { waits.delete(m.id); w(m.out); }
    };
    worker.onerror = (e) => bad(new Error(e.message || "The game's rules did not load."));
  });
  return mode;
}
export async function call(name, ...args) {
  if (mode === "pc") { const r = await fetch("api/call", { method: "POST", headers: { "Content-Type": "application/json", "X-Starfall": "1" }, body: JSON.stringify({ name, args }) }); return r.json(); }
  return new Promise((ok) => { const id = ++seq; waits.set(id, (t) => ok(JSON.parse(t))); worker.postMessage({ id, name, args: JSON.stringify(args) }); });
}
export async function tell(what) { if (mode === "pc") try { return await (await fetch("api/" + what, { method: "POST", headers: { "X-Starfall": "1" } })).json(); } catch (e) { return {}; } return {}; }
addEventListener("pagehide", () => { if (mode === "pc") fetch("api/bye", { method: "POST", keepalive: true, headers: { "X-Starfall": "1" } }).catch(() => { }); });
addEventListener("pageshow", (e) => { if (e.persisted && mode === "pc") fetch("api/ping", { headers: { "X-Starfall": "1" } }).catch(() => { }); });
// The browser copy has no window to close: when the tab is hidden or left, the captain is saved as the PC window saves on closing.
// (The rules refuse it, quietly, while there is no captain with a ship.) The worker keeps the file in the browser's store after it.
const park = () => { if (mode === "web" && worker) worker.postMessage({ id: ++seq, name: "save", args: "[null]" }); };
document.addEventListener("visibilitychange", () => { if (document.hidden) park(); });
addEventListener("pagehide", park);
export const isPC = () => mode === "pc";
