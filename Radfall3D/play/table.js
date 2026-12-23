// table.js: the part of the page that every 3D game of ours shares.
// It fetches the game, starts the game's own Python on Pyodide, hands it the clock, the pointer and the keys,
// and draws what it says. A game's own main.js is a few lines: it calls run() with the little that differs.
//
// The stand-in on the Python side (shim/webmain.py) gives: start, step, key, typed, menu_open, save_out, save_in, missing.
import { loadPyodide } from "./vendor/pyodide/pyodide.mjs";
import { Stage } from "./gl.js";

const $ = (id) => document.getElementById(id);
const canvas = $("table");

let game = null;            // what run() was given
let py, stage, wm;          // Pyodide, the drawing stage, the Python stand-in's module
let mx = 0, my = 0;         // the pointer, in the game's own measure
let last = 0;               // the time of the last picture
let stopped = false;
let stamp = "";             // "?v=<build>" on everything fetched, so a new build is never mixed with an old one
let mp3 = false;            // true where the browser cannot play Ogg and the build carries MP3 beside it
let stats = null;           // window.<game.name>: for the tests and for the curious
const t0 = performance.now();

// ---- words on the page

function say(text, part) {
  $("say").textContent = text;
  if (part != null) $("bar").firstElementChild.style.width = Math.round(part * 100) + "%";
}

function fault(text) {
  const f = $("fault");
  f.style.display = "block";
  f.textContent = "The game hit a fault. Please send us this text (" + game.mail + "):\n\n" + text;
}

function halt(e) {
  stopped = true;
  fault(String(e && e.message || e));
}

// ---- saves
// A save goes to the browser's own store the moment the game has written it, not on a timer: a tab can be closed at any time.

let store = null, keeps = true;

function keep() {
  if (!store || !keeps) return;
  try {
    store.syncfs(false, (e) => { if (e) nokeep(); });
  } catch (e) {
    nokeep();
  }
}

function nokeep() {
  if (!keeps) return;
  keeps = false;
  const n = $("note");
  n.textContent = "This window keeps no saves. When you close it, this game is gone. Use an ordinary window to keep your place.";
  n.style.display = "block";
}

async function openStore(FS) {
  FS.mkdirTree("/saves");
  store = FS;
  let bad = !window.indexedDB;
  try {
    FS.mount(FS.filesystems.IDBFS, {}, "/saves");
    await new Promise((done) => FS.syncfs(true, (e) => { if (e) bad = true; done(); }));
  } catch (e) {
    bad = true;
  }
  if (bad) nokeep();
}

// ---- the shape of the picture
// The game's panels are laid out for a window wider than it is high. A phone held upright gets the picture turned on its
// side (so the player turns the phone), and a nearly square window gets bars, as a PC window would not go narrower either.

const LEAST = 4 / 3;
let turned = false;
let box = { x: 0, y: 0, w: 1, h: 1 };

function shape() {
  const W = window.innerWidth, H = window.innerHeight;
  turned = W / H < 0.8;
  const w = turned ? H : W;                       // the long side goes across
  let h = turned ? W : H;
  if (w / h < LEAST) h = Math.round(w / LEAST);
  const st = canvas.style;
  st.position = "fixed";
  st.width = w + "px";
  st.height = h + "px";
  st.left = (W - w) / 2 + "px";
  st.top = (H - h) / 2 + "px";
  st.transform = turned ? "rotate(90deg)" : "none";
  box = { x: W / 2, y: H / 2, w, h };
  if (stage.w !== w || stage.h !== h) {
    stage.w = w;
    stage.h = h;
    stage.size(w, h, Math.min(2, window.devicePixelRatio || 1));
  }
  return w / Math.max(1, h);
}

// ---- fetching the game

async function fetchGame(list) {
  const FS = py.FS;
  const put = (path, data) => {
    FS.mkdirTree(path.slice(0, path.lastIndexOf("/")));
    FS.writeFile(path, data);
  };
  const all = list.code.length + list.shim.length;
  let done = 0;
  const get = async (url, to) => {
    const r = await fetch(url + stamp);
    if (!r.ok) throw new Error("A file is missing: " + url);
    put(to, new Uint8Array(await r.arrayBuffer()));
    say("Fetching the rules", 0.1 + 0.6 * (++done / all));
  };
  await Promise.all([
    ...list.code.map((f) => get("game/" + f, "/game/" + f)),
    ...list.shim.map((f) => get("shim/" + f, "/shim/" + f)),
  ]);
  // The page fetches pictures and sounds itself; Python only needs to know that they are there.
  for (const f of list.media) put("/game/" + f, new Uint8Array(0));
}

// ---- calls of the PC view that the stand-in does not know
// Written to the console as they turn up, and shown when the table is left, so that every hand that plays widens the guard.

let seen = "{}";

function unknown() {
  let m = "{}";
  try { m = wm.missing(); } catch (e) { /* not started yet */ }
  if (m !== seen) {
    seen = m;
    console.warn("UNKNOWN CALLS " + m);
  }
  return m;
}

// ---- leaving the table

function leave() {
  keep();
  stopped = true;
  const m = unknown();
  if (m !== "{}") {
    $("fault").textContent = "For the makers: the view asked for something this page does not know yet. " + m;
    $("fault").style.display = "block";
  }
  $("files").style.display = "none";
  $("say").textContent = "You have left the table. Your game is kept.";
  $("bar").style.display = "none";
  $("small").innerHTML = '<a href="" style="color:#cc9e4a;font-size:18px">Sit down again</a>';
  $("wait").style.display = "flex";
}

// ---- a seed on the address
// "?seed=2" deals the same dice as the PC game started with seed 2 (radfall3d.py --seed 2), so the two can be laid side
// by side through a whole fight. Without it the game deals its own, as on the PC.

function seed() {
  const s = new URLSearchParams(location.search).get("seed");
  return s !== null && /^\d{1,9}$/.test(s) ? s : "None";
}

// ---- the start

export async function run(g) {
  game = g;
  try {
    await start();
  } catch (e) {
    say("The game did not start.");
    fault(String(e && e.stack || e));
  }
}

async function start() {
  stage = new Stage(canvas, "game/", "shim/");
  const aspect = shape();
  say("Waking the rules", 0.05);
  py = await loadPyodide({ indexURL: new URL("./vendor/pyodide/", import.meta.url).href });

  const list = await (await fetch("files.json", { cache: "no-store" })).json();
  document.title = list.title;
  stamp = "?v=" + list.stamp;
  stage.stamp = stamp;
  const ogg = new Audio().canPlayType('audio/ogg; codecs="vorbis"');
  mp3 = (list.second_sound || []).length > 0 && !ogg;

  await fetchGame(list);
  await openStore(py.FS);

  say("Laying out the board", 0.8);
  py.runPython([
    "import os, sys",
    "os.environ['" + game.saves + "'] = '/saves'",
    "sys.path[:0] = ['/shim']",
    "import webmain",
    "webmain.start('/game', seed=" + seed() + ", aspect=" + aspect + ")",
  ].join("\n"));
  wm = py.globals.get("webmain");

  sound();
  listen();
  files();
  setInterval(unknown, 5000);
  stage.onQuit = leave;

  $("wait").style.display = "none";
  console.log("ready in " + ((performance.now() - t0) / 1000).toFixed(1) + " s");
  stats = { stage, py, ms: 0, py_ms: 0, frames: 0, unknown };
  window[game.name] = stats;

  setInterval(keep, 5000);
  addEventListener("pagehide", keep);
  document.addEventListener("visibilitychange", () => { if (document.hidden) keep(); });
  requestAnimationFrame(frame);
}

// ---- one picture

function frame(t) {
  if (stopped) return;
  const dt = Math.min(0.1, last ? (t - last) / 1000 : 1 / 60);
  last = t;
  try {
    const a = performance.now();
    const ops = wm.step(dt, mx, my, shape());
    const js = ops.toJs({ create_proxies: false });
    ops.destroy();
    const b = performance.now();
    stage.apply(js);
    stage.draw();
    showFiles();
    stats.py_ms = stats.py_ms * 0.95 + (b - a) * 0.05;
    stats.ms = stats.ms * 0.95 + (performance.now() - a) * 0.05;
    stats.frames++;
  } catch (e) {
    halt(e);
    throw e;
  }
  requestAnimationFrame(frame);
}

// ---- keys and the pointer, under the names the PC game knows them by

const NAMES = {
  " ": "space", Enter: "enter", Escape: "escape", Backspace: "backspace", Tab: "tab", Delete: "delete",
  ArrowUp: "up arrow", ArrowDown: "down arrow", ArrowLeft: "left arrow", ArrowRight: "right arrow",
  Shift: "shift", Control: "control", Alt: "alt",
};
// Keys the browser would otherwise take for itself.
const OURS = /^(f1|f5|f9|f11|space|tab|backspace|.* arrow|'|\/)$/;

function name(e) {
  if (NAMES[e.key]) return NAMES[e.key];
  if (/^F\d+$/.test(e.key)) return e.key.toLowerCase();
  return e.key.length === 1 ? e.key.toLowerCase() : "";
}

function send(k) {
  if (stopped || !k) return;
  try {
    const full = wm.key(k);                       // 1: the game wants the whole screen; 0: it wants it back
    if (!k.endsWith(" up") && !k.endsWith(" hold")) keep();
    const root = document.documentElement;
    if (full === 1 && root.requestFullscreen) root.requestFullscreen().catch(() => {});
    else if (full === 0 && document.fullscreenElement) document.exitFullscreen();
  } catch (e) {
    halt(e);
    throw e;
  }
}

function point(e) {
  let dx = e.clientX - box.x, dy = e.clientY - box.y;
  if (turned) [dx, dy] = [dy, -dx];
  mx = dx / box.h;
  my = -dy / box.h;
}

const button = (e) => (e.button === 2 ? "right mouse" : e.button === 1 ? "middle mouse" : "left mouse");

function listen() {
  addEventListener("keydown", (e) => {
    const k = name(e);
    if (!k) return;
    if (OURS.test(k)) e.preventDefault();
    send(e.repeat ? k + " hold" : k);
    if (e.key.length === 1 && !e.ctrlKey && !e.metaKey) {
      try { wm.typed(e.key); } catch (x) { console.warn(x); }
    }
  });
  addEventListener("keyup", (e) => {
    const k = name(e);
    if (k) send(k + " up");
  });
  // A key let go while the window is elsewhere is never heard of: let the held ones go, so Shift cannot stick.
  addEventListener("blur", () => { for (const k of ["shift", "control", "alt"]) send(k + " up"); });
  canvas.addEventListener("pointermove", point);
  canvas.addEventListener("pointerdown", (e) => {
    canvas.focus();
    point(e);
    wake();
    // A finger gives no "move" before it lands: let the game see where it is before the press.
    if (e.pointerType !== "mouse") {
      try { wm.step(0, mx, my, shape()).destroy(); } catch (x) { /* the next picture will show it */ }
    }
    send(button(e) + " down");
  });
  canvas.addEventListener("pointerup", (e) => {
    point(e);
    send(button(e) + " up");
  });
  canvas.addEventListener("contextmenu", (e) => e.preventDefault());
  canvas.addEventListener("wheel", (e) => {
    e.preventDefault();
    send(e.deltaY < 0 ? "scroll up" : "scroll down");
  }, { passive: false });
  canvas.focus();
}

// ---- a save out to a file and one back in
// The two buttons show while the game's own menu is open, and only then.

let menuWas = false;

function saveOut() {
  const r = wm.save_out();
  if (!r) return;
  const [file, text] = r.toJs();
  r.destroy();
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([text], { type: "application/json" }));
  a.download = file;
  document.body.appendChild(a);
  a.click();
  setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 2000);
  keep();
  canvas.focus();
}

async function saveIn(e) {
  const f = e.target.files[0];
  e.target.value = "";
  if (!f || f.size > 4e6) return;
  try {
    wm.save_in(await f.text());
    keep();
  } catch (x) {
    halt(x);
  }
  canvas.focus();
}

function files() {
  $("out").addEventListener("click", saveOut);
  $("in").addEventListener("click", () => $("pick").click());
  $("pick").addEventListener("change", saveIn);
}

function showFiles() {
  const on = !!wm.menu_open();
  if (on === menuWas) return;
  menuWas = on;
  $("files").style.display = on ? "flex" : "none";
}

// ---- sound: one <audio> a file
// A browser plays nothing until the first click, so music asked for before that waits for it.

const snd = new Map();
const held = new Set();
let awake = false;

function wake() {
  if (awake) return;
  awake = true;
  for (const s of held) s.el.play().catch(() => {});
  held.clear();
}

function sound() {
  stage.onSound = (op) => {
    const [k, id, a, b] = op;
    if (k === "snd") {
      const el = new Audio("game/" + (mp3 ? a.replace(/\.ogg$/, ".mp3") : a) + stamp);
      el.preload = b ? "none" : "auto";
      snd.set(id, { el, music: !!b });
      return;
    }
    const s = snd.get(id);
    if (!s) return;
    if (k === "svol") s.el.volume = Math.max(0, Math.min(1, a));
    else if (k === "sloop") s.el.loop = !!a;
    else if (k === "srate") {
      try { s.el.playbackRate = a; s.el.preservesPitch = false; } catch (e) { /* not everywhere */ }
    } else if (k === "splay") {
      if (!s.el.loop) {
        try { s.el.currentTime = 0; } catch (e) { /* not loaded yet */ }
      }
      if (awake) s.el.play().catch(() => {});
      else if (s.el.loop) held.add(s);
    } else if (k === "sstop") {
      s.el.pause();
      held.delete(s);
    }
  };
}
