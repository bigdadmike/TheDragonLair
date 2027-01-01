// GRINDLINE in the browser: the rules engine runs here, in its own thread, so the board keeps moving while
// Crosstown thinks. It holds Pyodide (Python in the browser) and the game's own .py and .json files.
import { loadPyodide } from "./vendor/pyodide/pyodide.mjs";

const BUILD = "0.9.4-1798766228";
let play = null;
// where the browser can pause Python, one season stays open here: {argv, answers, next} and next(answer) lets it go on
let live = null, runSync = null, reply = null;

function post(msg) { self.postMessage(msg); }

async function boot() {
  try {
    post({ type: "progress", text: "Starting Python (about 12 MB, the first time only)", pct: 10 });
    const py = await loadPyodide({
      indexURL: new URL("./vendor/pyodide/", import.meta.url).href,
      env: { PYTHONHASHSEED: "0", HOME: "/home/pyodide" },
      stdout: () => {}, stderr: () => {},
    });
    post({ type: "progress", text: "Unpacking Crosstown", pct: 70 });
    const base = new URL("./", import.meta.url).href;
    const list = await (await fetch(base + "game/files.json?v=" + BUILD)).json();
    py.FS.mkdirTree("/game");
    let n = 0;
    await Promise.all(list.map(async (f) => {
      const r = await fetch(base + "game/" + f + "?v=" + BUILD);
      if (!r.ok) throw new Error("missing game file " + f);
      if (f.includes("/")) py.FS.mkdirTree("/game/" + f.slice(0, f.lastIndexOf("/")));
      py.FS.writeFile("/game/" + f, new Uint8Array(await r.arrayBuffer()));
      n += 1;
      if (n % 8 === 0) post({ type: "progress", text: "Unpacking Crosstown", pct: 70 + Math.round(25 * n / list.length) });
    }));
    const src = await (await fetch(base + "bridge.py?v=" + BUILD)).text();
    py.FS.writeFile("/bridge.py", src);
    py.runPython("import sys\nsys.path.insert(0, '/')\nsys.dont_write_bytecode = False\nimport bridge");
    play = py.pyimport("bridge").play;
    if (!/[?&]replay/.test(self.location.search) && "Suspending" in WebAssembly && play.callPromising) {
      runSync = py.runPython("from pyodide.ffi import run_sync\nlambda ask: (lambda snap: run_sync(ask(snap)))");
    }
    post({ type: "ready", live: !!runSync });
  } catch (e) {
    post({ type: "fatal", text: String(e && e.stack || e) });
  }
}

const finish = (snap, error) => { if (reply) { const r = reply; reply = null; post({ type: "snap", id: r.id, snap, error, ms: Math.round(performance.now() - r.t) }); } };

async function openSeason(argv, answers) {
  const me = { argv: JSON.stringify(argv), answers: [...answers], next: null };
  live = me;
  const ask = (snap) => new Promise((ok) => { me.next = ok; if (live === me) finish(JSON.parse(snap), null); });
  let snap = null, err = null;
  try { snap = JSON.parse(await play.callPromising(me.argv, JSON.stringify(answers), runSync(ask))); }
  catch (e) { err = String(e && e.stack || e); }
  if (live === me) { live = null; finish(snap, err); }
}

self.onmessage = async (ev) => {
  const m = ev.data || {};
  if (m.type !== "play") return;
  if (!play) { post({ type: "snap", id: m.id, error: "not ready" }); return; }
  const argv = m.argv || [], answers = m.answers || [];
  reply = { id: m.id, t: performance.now() };
  if (runSync) {
    if (live && live.next && live.argv === JSON.stringify(argv) && answers.length === live.answers.length + 1 && live.answers.every((a, i) => a === answers[i])) {
      const go = live.next; live.next = null; live.answers = [...answers]; go(answers[answers.length - 1]); return;
    }
    if (live && live.next) { const old = live; live = null; old.next(null); await new Promise((ok) => setTimeout(ok, 0)); }   // another season, or a step back
    openSeason(argv, answers); return;
  }
  let snap = null, err = null;
  try { snap = JSON.parse(play(JSON.stringify(argv), JSON.stringify(answers))); } catch (e) { err = String(e && e.stack || e); }
  finish(snap, err);
};

boot();
