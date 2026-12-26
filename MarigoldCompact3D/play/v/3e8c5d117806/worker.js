// worker.js: the browser copy. Pyodide runs the same starfall/, data/ and front/bridge.py as the PC copy, file for file.
import { loadPyodide } from "./vendor/pyodide/pyodide.mjs";
let py = null, door = null, dirty = 0, busy = Promise.resolve();
const say = (t, at) => postMessage({ say: t, at });
const keep = () => new Promise((r) => py.FS.syncfs(false, () => r()));

async function start() {
  say("Waking the ship's computer.", 0.1);
  py = await loadPyodide({ indexURL: new URL("./vendor/pyodide/", import.meta.url).href });
  say("Loading the Tail.", 0.6);
  const list = await (await fetch("game/files.json")).json();
  for (const d of list.dirs) py.FS.mkdirTree("/game/" + d);
  await Promise.all(list.files.map(async (f) => { const r = await fetch("game/" + f + "?v=" + list.stamp); if (!r.ok) throw new Error("Missing file: " + f); py.FS.writeFile("/game/" + f, new Uint8Array(await r.arrayBuffer())); }));
  py.FS.mkdirTree("/saves"); try { py.FS.mount(py.FS.filesystems.IDBFS, {}, "/saves"); await new Promise((r) => py.FS.syncfs(true, () => r())); } catch (e) { say("This browser keeps no saves in a private window.", 0.9); }
  py.runPython("import os, sys\nos.environ['STARFALL3D_SAVES'] = '/saves'\nsys.path[:0] = ['/game', '/game/front']\nimport bridge");
  door = py.runPython("bridge.call"); postMessage({ ready: true });
}
start().catch((e) => postMessage({ fail: String(e && e.message || e) }));
onmessage = (e) => { const { id, name, args } = e.data; busy = busy.then(async () => {
  const out = door(name, args); postMessage({ id, out });
  const now = py.runPython("bridge._one.dirty if bridge._one else 0"); if (now !== dirty) { dirty = now; await keep(); }
}).catch((err) => postMessage({ id, out: JSON.stringify({ error: "The game hit a fault.", trace: String(err) }) })); };
