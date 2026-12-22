// GRINDLINE in the browser: the rules engine runs here, in its own thread, so the board keeps moving while
// Crosstown thinks. It holds Pyodide (Python in the browser) and the game's own .py and .json files.
import { loadPyodide } from "./vendor/pyodide/pyodide.mjs";

const BUILD = "__BUILD__";
const RULES = new URL(self.location.href).searchParams.get("rules") || "";      // an older season runs on the rules it began with
let play = null;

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
    if (RULES) {
      const z = await fetch(base + "rules/" + RULES + ".zip?v=" + BUILD);
      if (!z.ok) throw new Error("the " + RULES + " rules are not here");
      py.unpackArchive(await z.arrayBuffer(), "zip", { extractDir: "/" });      // /game/... and /bridge.py
      py.runPython("import sys\nsys.path.insert(0, '/')\nimport bridge");
      play = py.pyimport("bridge").play;
      post({ type: "ready" });
      return;
    }
    const list = await (await fetch(base + "game/files.json?v=" + BUILD)).json();
    py.FS.mkdirTree("/game");
    let n = 0;
    await Promise.all(list.map(async (f) => {
      const r = await fetch(base + "game/" + f + "?v=" + BUILD);
      if (!r.ok) throw new Error("missing game file " + f);
      py.FS.writeFile("/game/" + f, new Uint8Array(await r.arrayBuffer()));
      n += 1;
      if (n % 8 === 0) post({ type: "progress", text: "Unpacking Crosstown", pct: 70 + Math.round(25 * n / list.length) });
    }));
    const src = await (await fetch(base + "bridge.py?v=" + BUILD)).text();
    py.FS.writeFile("/bridge.py", src);
    py.runPython("import sys\nsys.path.insert(0, '/')\nsys.dont_write_bytecode = False\nimport bridge");
    play = py.pyimport("bridge").play;
    post({ type: "ready" });
  } catch (e) {
    post({ type: "fatal", text: String(e && e.stack || e) });
  }
}

self.onmessage = (ev) => {
  const m = ev.data || {};
  if (m.type === "play") {
    if (!play) { post({ type: "snap", id: m.id, error: "not ready" }); return; }
    const t = performance.now();
    let snap = null, err = null;
    try {
      snap = JSON.parse(play(JSON.stringify(m.argv || []), JSON.stringify(m.answers || [])));
    } catch (e) {
      err = String(e && e.stack || e);
    }
    post({ type: "snap", id: m.id, snap, error: err, ms: Math.round(performance.now() - t) });
  }
};

boot();
