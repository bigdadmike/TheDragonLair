// GRINDLINE in the browser (2026-12-20): the 3D board, the table and the question, drawn with three.js.
// The rules are the game's own (grindline_play.py), run by engine-worker.js; this file only draws and asks.
import * as THREE from "three";
import { OrbitControls } from "./vendor/OrbitControls.js";

const BUILD = "__BUILD__";
const SAVE_KEY = "grindline:season:v1";
const $ = (id) => document.getElementById(id);
const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

// ------------------------------------------------------------------ colours (from the PC game, grindline3d.py)
const DCOL = { Southside: [217, 107, 39], Northgate: [59, 110, 140], Midtown: [122, 139, 153], Harborline: [212, 160, 36] };
const DCOL_HI = { Southside: [242, 159, 88], Northgate: [108, 166, 200], Midtown: [184, 199, 212], Harborline: [245, 203, 92] };
const SEAT_COL = { "You": [56, 189, 248], "Tanner Vance": [244, 63, 94], "Sloane Mercer": [168, 85, 247], "Devon Cho": [16, 185, 129] };
const EXTRA_COL = [[56, 189, 248], [250, 204, 21], [236, 72, 153], [34, 197, 94]];
const SHOP_SPACES = new Set([4, 6, 23, 27]);
const rgb = (c) => `rgb(${c[0]},${c[1]},${c[2]})`;
const col3 = (c) => new THREE.Color(c[0] / 255, c[1] / 255, c[2] / 255);
const METERS = [["bankroll", "Bankroll", "#16a34a"], ["clout", "Clout", "#e0662a"], ["credentials", "Credentials", "#2563eb"], ["joy", "Joy", "#db2777"]];

// ------------------------------------------------------------------ engine (Web Worker)
// A saved season is a list of answers, played again from the start, so it needs the rules it was played on. The page keeps
// the rules of every version that has been live (rules/*.zip) and carries an older season on with its own.
const versionOf = (v) => String(v || "").replace(/-\d{9,}$/, "");
const HERE = versionOf(BUILD);
let worker = null, rulesNow = null, ready = false, reqId = 0, OLD_RULES = [], onReady = null;
const pending = new Map();
function useRules(v) {                      // resolves true when those rules are running
  const want = v && v !== HERE && OLD_RULES.includes(v) ? v : "";
  if (worker && rulesNow === want && ready) return Promise.resolve(true);
  if (worker) worker.terminate();
  pending.clear(); rulesNow = want; ready = false;
  worker = new Worker(new URL("./engine-worker.js?v=" + BUILD + (want ? "&rules=" + encodeURIComponent(want) : ""), import.meta.url), { type: "module" });
  return new Promise((ok) => {
    onReady = ok;
    worker.onmessage = (ev) => {
      const m = ev.data;
      if (m.type === "progress") { $("progBar").style.width = m.pct + "%"; $("progTxt").textContent = m.text; }
      else if (m.type === "ready") { ready = true; $("progBar").style.width = "100%"; const f = onReady; onReady = null; if (f) f(true); }
      else if (m.type === "fatal") {
        const f = onReady; onReady = null;
        if (want && f) { f(false); return; }
        $("loading").classList.add("hidden"); $("fatal").classList.remove("hidden"); $("fatalTxt").textContent = m.text;
      }
      else if (m.type === "snap") { const p = pending.get(m.id); pending.delete(m.id); if (p) p(m); }
    };
  });
}
useRules("").then(() => showTitle());
fetch("rules/list.json?v=" + BUILD).then((r) => r.ok ? r.json() : []).then((l) => { OLD_RULES = l; }).catch(() => {});
function engine(argv, answers) {
  return new Promise((res) => { const id = ++reqId; pending.set(id, res); worker.postMessage({ type: "play", id, argv, answers }); });
}

// ------------------------------------------------------------------ data the page reads itself
let TOKENS = null, LOTS = null, MODES = null, XPS = null, CHARS = null;
// GEM-372: the game's own pictures, shrunk for the web by tools/make_web_art.py; art/web/manifest.json lists them
let ART = { cards: new Set(), untitled: new Set(), stores: new Set(), standees: {}, loading: [], nightmarket: new Set(), other: new Set() };
async function loadArt() {
  try {
    const r = await fetch("art/web/manifest.json?v=" + BUILD);
    if (!r.ok) return;
    const m = await r.json();
    ART.cards = new Set(m.cards || []);
    ART.untitled = new Set(m.untitled || []);
    ART.stores = new Set(m.stores || []);
    for (const s of m.standees || []) ART.standees[s.id] = s;
    ART.loading = m.loading || [];
    ART.nightmarket = new Set(m.nightmarket || []);
    ART.other = new Set(m.other || []);
    ART.pack = !!m.pack;   // GEM-378: the full art pack (cards_big/, art-manifest.json) is on the page
  } catch (e) { /* no pictures: the page keeps its plain cards and pawns */ }
}
const stem = (f) => String(f || "").split(/[\\/]/).pop().replace(/\.(png|jpe?g|webp)$/i, "");
// same stand-ins as the PC's FULL_ART_ALIASES: a card with no face of its own borrows its twin's
const CARD_ALIAS = { shift_1: "st_standard", shift_2: "st_standard", shift_3: "st_standard", shift_4: "st_standard", shift_5: "st_standard",
  study_1: "st_class", study_2: "st_class", c_birthday: "c_bday", c_dogs: "c_dogwalk", c_doubleback: "c_double", c_assembly: "c_ikea",
  c_linkedup: "c_linkedin", c_trainee: "c_train_new", i_hr: "i_hr_cc", i_bounce: "i_reply_back", i_spreadsheet: "i_leak", i_monitor: "i_unplug" };
function cardFace(id) {
  if (!id) return null;
  const f = ART.cards.has(id) ? id : (CARD_ALIAS[id] && ART.cards.has(CARD_ALIAS[id]) ? CARD_ALIAS[id] : null);
  return f ? { url: `art/web/cards/${f}.webp?v=${BUILD}`, untitled: ART.untitled.has(f) } : null;
}
function cardArt(id) { const f = cardFace(id); return f ? f.url : null; }
// a store's front, by its name: "The Boardwalk" -> store_boardwalk, "Gear & Big Buys" -> store_gear_big_buys
function storeArt(name) {
  const k = "store_" + String(name || "").toLowerCase().replace(/^the\s+/, "").replace(/&/g, " ").replace(/[^a-z0-9]+/g, "_").replace(/^_|_$/g, "");
  return ART.stores.has(k) ? `art/web/stores/${k}.webp?v=${BUILD}` : null;
}
function itemArt(o) {
  // a shop item, policy or share has a card picture when Prism drew one (same names as the PC's _item_art)
  const ids = [];
  if (o.card_id) ids.push(o.card_id);
  if (o.policy) ids.push("ins_" + o.policy);
  if (o.ticker) ids.push("stk_" + String(o.ticker).toLowerCase());
  if (o.item_id) ids.push("gear_" + o.item_id, o.item_id);
  for (const i of ids) { const u = cardArt(i); if (u) return { url: u, kind: "card" }; }
  if (o.art) {
    const st = stem(o.art);
    if (ART.standees[st]) return { url: `art/web/standees/${st}.webp?v=${BUILD}`, kind: "standee" };
    if (ART.nightmarket.has(st)) return { url: `art/web/nightmarket/${st}.webp?v=${BUILD}`, kind: "square" };
    for (const d of ["homes", "property"]) if (ART.other.has(d + "/" + st)) return { url: `art/web/${d}/${st}.webp?v=${BUILD}`, kind: "square" };
  }
  return null;
}
function standeeFor(name) {
  // PC rule (grindline_ui0710.seat_picture): rivals and Barnaby have their own; you are the first player character
  const c = CHARS || {};
  let f = ((c.rivals || {})[name] || (c.npcs || {})[name] || {}).file;
  if (!f && (name === "You" || name === (lastTable && lastTable.me))) f = (window.GLCreate && window.GLCreate.look()) || ((c.players || [])[0] || {}).file;   // GEM-378: your chosen look
  if (!f && lastTable) {
    const humans = (lastTable.seats || []).filter((s) => s.human).map((s) => s.name);
    const i = humans.indexOf(name);
    if (i > 0) f = ((c.players || [])[i % Math.max(1, (c.players || []).length)] || {}).file;
  }
  const st = stem(f);
  return st && ART.standees[st] ? ART.standees[st] : null;
}
async function loadJSON(f) { const r = await fetch("game/" + f + "?v=" + BUILD); return r.ok ? r.json() : null; }

// ------------------------------------------------------------------ three.js scene
const canvas = $("scene");
// a browser with 3D graphics turned off still plays the season, without the board
let NO3D = null, renderer;
try {
  renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
} catch (e) {
  NO3D = String(e && e.message || e);
  renderer = { setPixelRatio() {}, setSize() {}, render() {}, shadowMap: {}, capabilities: { getMaxAnisotropy: () => 1 } };
}
renderer.setPixelRatio(Math.min(2, window.devicePixelRatio || 1));
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.05;
const scene = new THREE.Scene();
scene.fog = new THREE.Fog(0xf6ecd9, 60, 120);
const camera = new THREE.PerspectiveCamera(42, 1, 0.1, 400);
const HOME_POS = new THREE.Vector3(0, 27, 25), HOME_TGT = new THREE.Vector3(0, 0, 0.5);
camera.position.copy(HOME_POS);
const controls = new OrbitControls(camera, canvas);
controls.target.copy(HOME_TGT);
controls.enableDamping = true;
controls.maxPolarAngle = Math.PI * 0.44;
controls.minDistance = 6; controls.maxDistance = 60;
controls.screenSpacePanning = false;

scene.add(new THREE.HemisphereLight(0xfff6e5, 0xb7a58a, 1.15));
const sun = new THREE.DirectionalLight(0xffffff, 1.6);
sun.position.set(-14, 26, 12);
sun.castShadow = true;
sun.shadow.mapSize.set(2048, 2048);
Object.assign(sun.shadow.camera, { left: -26, right: 26, top: 18, bottom: -18, near: 1, far: 70 });
sun.shadow.bias = -0.0006;
scene.add(sun);

// engine coordinates are (x, y, z) with z to the north; three.js looks the other way, so z flips
const P = (x, y, z) => new THREE.Vector3(x, y, -z);
const MAT_W = 43.0, MAT_H = 27.75;
const town = new THREE.Group();
scene.add(town);

function addTable() {
  const base = new THREE.Mesh(new THREE.BoxGeometry(MAT_W + 1.4, 0.5, MAT_H + 1.3), new THREE.MeshStandardMaterial({ color: 0x3a2a1e, roughness: 0.8 }));
  base.position.y = -0.27; base.receiveShadow = true; town.add(base);
}

// facades: one painted window texture per district
function facade(dist, tall) {
  const c = document.createElement("canvas"); c.width = 128; c.height = 128;
  const g = c.getContext("2d");
  const base = DCOL_HI[dist] || [220, 210, 190], dark = DCOL[dist] || [120, 110, 100];
  g.fillStyle = rgb(base); g.fillRect(0, 0, 128, 128);
  g.fillStyle = "rgba(255,255,255,.18)"; g.fillRect(0, 0, 128, 6);
  const rows = tall ? 6 : 3, cols = tall ? 4 : 3;
  for (let r = 0; r < rows; r++) for (let k = 0; k < cols; k++) {
    const w = 128 / cols, h = 128 / rows;
    g.fillStyle = (r + k) % 5 === 0 ? "#fff4c2" : "#dff1fb";
    g.fillRect(k * w + w * 0.22, r * h + h * 0.22, w * 0.56, h * 0.56);
    g.strokeStyle = rgb(dark); g.lineWidth = 3; g.strokeRect(k * w + w * 0.22, r * h + h * 0.22, w * 0.56, h * 0.56);
  }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
}
const FACADES = {};
function facadeMat(dist, tall) {
  const k = dist + (tall ? "T" : "");
  if (!FACADES[k]) FACADES[k] = new THREE.MeshStandardMaterial({ map: facade(dist, tall), roughness: 0.75 });
  return FACADES[k];
}
const ROOFS = {};
function roofMat(dist) {
  if (!ROOFS[dist]) ROOFS[dist] = new THREE.MeshStandardMaterial({ color: col3(DCOL[dist] || [120, 100, 90]).multiplyScalar(0.8), roughness: 0.6 });
  return ROOFS[dist];
}
function hash(n) { let x = Math.sin(n * 127.1 + 31.7) * 43758.5453; return x - Math.floor(x); }

function building(idx, dist, shop) {
  const g = new THREE.Group();
  const h0 = hash(idx);
  let body, roof;
  if (dist === "Midtown") {
    const h = 1.8 + h0 * 1.6;
    body = new THREE.Mesh(new THREE.BoxGeometry(1.05, h, 1.0), facadeMat(dist, true)); body.position.y = h / 2;
    roof = new THREE.Mesh(new THREE.BoxGeometry(1.15, 0.12, 1.1), roofMat(dist)); roof.position.y = h + 0.06;
    g.add(body, roof);
    const ant = new THREE.Mesh(new THREE.CylinderGeometry(0.03, 0.03, 0.6), roofMat(dist)); ant.position.y = h + 0.4; g.add(ant);
  } else if (dist === "Northgate") {
    const h = 0.9 + h0 * 0.4;
    body = new THREE.Mesh(new THREE.BoxGeometry(1.3, h, 1.0), facadeMat(dist, false)); body.position.y = h / 2;
    const tri = new THREE.Shape([new THREE.Vector2(-0.75, 0), new THREE.Vector2(0.75, 0), new THREE.Vector2(0, 0.62)]);
    roof = new THREE.Mesh(new THREE.ExtrudeGeometry(tri, { depth: 1.12, bevelEnabled: false }), roofMat(dist));
    roof.position.set(0, h, -0.56); g.add(body, roof);
  } else if (dist === "Harborline") {
    const h = 0.8 + h0 * 0.5;
    body = new THREE.Mesh(new THREE.BoxGeometry(1.45, h, 1.05), facadeMat(dist, false)); body.position.y = h / 2;
    g.add(body);
    for (let k = 0; k < 3; k++) {
      const tri = new THREE.Shape([new THREE.Vector2(0, 0), new THREE.Vector2(0.48, 0), new THREE.Vector2(0, 0.34)]);
      const s = new THREE.Mesh(new THREE.ExtrudeGeometry(tri, { depth: 1.05, bevelEnabled: false }), roofMat(dist));
      s.position.set(-0.72 + k * 0.48, h, -0.525); g.add(s);
    }
  } else {
    const h = 1.05 + h0 * 0.5;
    body = new THREE.Mesh(new THREE.BoxGeometry(1.25, h, 1.0), facadeMat(dist || "Southside", false)); body.position.y = h / 2;
    roof = new THREE.Mesh(new THREE.BoxGeometry(1.35, 0.14, 1.1), roofMat(dist || "Southside")); roof.position.y = h + 0.07;
    g.add(body, roof);
  }
  // a door on the street side (local -z is the front)
  const door = new THREE.Mesh(new THREE.BoxGeometry(0.26, 0.42, 0.04), new THREE.MeshStandardMaterial({ color: 0x5b3a22 }));
  door.position.set(0, 0.21, -0.52); g.add(door);
  if (shop) {
    const aw = document.createElement("canvas"); aw.width = 64; aw.height = 16;
    const ag = aw.getContext("2d");
    for (let k = 0; k < 8; k++) { ag.fillStyle = k % 2 ? "#ffffff" : "#e0662a"; ag.fillRect(k * 8, 0, 8, 16); }
    const at = new THREE.CanvasTexture(aw); at.colorSpace = THREE.SRGBColorSpace;
    const awn = new THREE.Mesh(new THREE.BoxGeometry(1.2, 0.06, 0.38), new THREE.MeshStandardMaterial({ map: at }));
    awn.position.set(0, 0.62, -0.68); awn.rotation.x = -0.35; g.add(awn);
  }
  g.traverse((o) => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; } });
  return g;
}

// the painted town with the road and its numbered squares drawn on it, as one picture (the painting carries the lots and names, not the track).
// The line is the PC board's own figure eight; the squares sit where the rules file puts them.
const KIND_MARK = { crossroads: "?", sticky_trap: "!", payday: "$", family: "\u2665", market_pulse: "%", audit: "\u00a7", wildcard: "\u2605" };
const picture = (src) => new Promise((ok) => { const i = new Image(); i.onload = () => ok(i); i.onerror = () => ok(null); i.src = src; });
function addRoad(ground) {
  const W = Math.min(3440, renderer.capabilities.maxTextureSize, Math.min(screen.width, screen.height) < 700 ? 2048 : 3440), H = Math.round(W * MAT_H / MAT_W), k = W / MAT_W;
  const c = document.createElement("canvas"); c.width = W; c.height = H;
  const g = c.getContext("2d"); g.lineJoin = "round";
  if (ground) g.drawImage(ground, 0, 0, W, H); else { g.fillStyle = "#c9dcae"; g.fillRect(0, 0, W, H); }      // no picture: plain grass, and the track still shows
  const at = (x, z) => [(x + MAT_W / 2) * k, (-z + MAT_H / 2) * k];
  const curve = (a, b) => { const o = []; for (let i = 0; i <= 200; i++) { const u = a + (b - a) * i / 200; o.push(at(-18 * Math.sin(u), -9 * Math.sin(2 * u))); } return o; };
  const line = (pts, w, col, dash) => { g.beginPath(); pts.forEach((q, i) => i ? g.lineTo(q[0], q[1]) : g.moveTo(q[0], q[1])); g.setLineDash((dash || []).map((d) => d * k)); g.lineWidth = w * k; g.strokeStyle = col; g.stroke(); g.setLineDash([]); };
  const road = (pts) => { line(pts, 1.86, "#2b2440"); line(pts, 1.72, "#fffaf0"); line(pts, 1.56, "#cfc6da"); line(pts, 0.06, "#ffd166", [0.42, 0.34]); };
  const whole = curve(0, 2 * Math.PI), over = curve(-0.44, 0.44);      // the second pass is the bridge: 27 to 00 crosses on top
  line(whole, 2.5, "rgba(178,222,150,.85)"); road(whole);
  g.save(); g.translate(0.12 * k, 0.16 * k); line(over, 2.0, "rgba(43,36,64,.28)"); g.restore(); road(over);
  g.textAlign = "center"; g.textBaseline = "middle";
  for (const s of TOKENS.lazy8_track.spaces) {
    const [x, y] = at(s.x, s.z), main = s.idx < 28, R = (main ? 0.7 : 0.52) * k;
    const disc = (cx, cy, rr, fill) => { g.beginPath(); g.arc(cx, cy, rr, 0, 7); g.fillStyle = fill; g.fill(); };
    disc(x, y, R, "#2b2440"); disc(x, y, R * 0.92, "#fffaf0"); disc(x, y, R * 0.78, rgb(DCOL[s.district] || [90, 90, 110]));
    g.font = `900 ${R * 0.82}px Trebuchet MS, sans-serif`; g.lineWidth = R * 0.16; g.strokeStyle = "#2b2440"; g.fillStyle = "#fffaf0";
    const n = String(s.idx).padStart(2, "0"); g.strokeText(n, x, y + R * 0.04); g.fillText(n, x, y + R * 0.04);
    if (KIND_MARK[s.kind]) {
      const bx = x + R * 0.68, by = y - R * 0.68; disc(bx, by, R * 0.4, "#2b2440"); disc(bx, by, R * 0.33, "#ffe08a");
      g.font = `900 ${R * 0.5}px Trebuchet MS, sans-serif`; g.fillStyle = "#2b2440"; g.fillText(KIND_MARK[s.kind], bx, by + R * 0.03);
    }
  }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = renderer.capabilities.getMaxAnisotropy();
  const m = new THREE.Mesh(new THREE.PlaneGeometry(MAT_W, MAT_H), new THREE.MeshStandardMaterial({ map: t, roughness: 0.95 }));
  m.rotation.x = -Math.PI / 2; m.receiveShadow = true; town.add(m);
}

// squares: invisible pick discs (addRoad draws the squares) and a ring that marks where things are
const SQ = {};           // idx -> {pos: Vector3, name, district}
const pickables = [];
const ringGeo = new THREE.RingGeometry(0.5, 0.66, 40);
function addSquares() {
  for (const s of TOKENS.lazy8_track.spaces) {
    const p = P(s.x, 0.02, s.z);
    SQ[s.idx] = { pos: p, name: s.name, short: s.short || s.name, district: s.district, kind: s.kind };
    const d = new THREE.Mesh(new THREE.CircleGeometry(0.62, 24), new THREE.MeshBasicMaterial({ visible: false }));
    d.rotation.x = -Math.PI / 2; d.position.copy(p); d.userData.idx = s.idx; town.add(d); pickables.push(d);
  }
}
function addBuildings() {
  const lots = (LOTS && LOTS.lots) || {};
  for (const [k, lot] of Object.entries(lots)) {
    const idx = +k, sq = SQ[idx];
    if (!sq) continue;
    const b = building(idx, sq.district, SHOP_SPACES.has(idx));
    const [x, y, z] = lot.xyz;
    b.position.copy(P(x, 0, z));
    b.rotation.y = -((lot.yaw || 0) * Math.PI / 180) + Math.PI;
    b.scale.setScalar(0.85 * (lot.scale || 1));
    town.add(b);
  }
}

// pieces
const pieces = {};      // seat name -> {group, pos, colour, anim}
function label(text, colour) {
  const c = document.createElement("canvas"); const g = c.getContext("2d");
  g.font = "bold 40px Trebuchet MS, sans-serif";
  const w = Math.ceil(g.measureText(text).width) + 36; c.width = w; c.height = 64;
  g.font = "bold 40px Trebuchet MS, sans-serif";
  g.fillStyle = "rgba(255,250,240,.95)"; g.strokeStyle = rgb(colour); g.lineWidth = 6;
  const r = 26; g.beginPath(); g.roundRect(3, 3, w - 6, 58, r); g.fill(); g.stroke();
  g.fillStyle = "#1c1917"; g.textBaseline = "middle"; g.fillText(text, 18, 34);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace;
  const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: t, depthTest: false }));
  sp.scale.set(w / 64 * 0.42, 0.42, 1); sp.renderOrder = 10;
  return sp;
}
const texLoader = new THREE.TextureLoader();
function addStandee(g, art, height) {
  // a cut-out picture on a clear acrylic foot, turned to face the camera every frame (like the PC's standees)
  texLoader.load(`art/web/standees/${art.id}.webp?v=${BUILD}`, (tex) => {
    tex.colorSpace = THREE.SRGBColorSpace;
    tex.anisotropy = 4;
    const h = height, w = h * art.w / art.h;
    const geo = new THREE.PlaneGeometry(w, h); geo.translate(0, h / 2, 0);
    const mat = new THREE.MeshBasicMaterial({ map: tex, transparent: true, alphaTest: 0.35, side: THREE.DoubleSide });
    const plane = new THREE.Mesh(geo, mat);
    plane.castShadow = true;
    plane.customDepthMaterial = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, map: tex, alphaTest: 0.35 });
    plane.position.y = 0.02;
    for (const ch of g.children) if (ch.isMesh) ch.visible = false;       // the pawn steps aside
    g.add(plane);
    g.userData.standee = plane;
    g.userData.labelY = h + 0.22;
    if (g.userData.label) g.userData.label.position.y = g.userData.labelY + (g.userData.lift || 0);
  }, undefined, () => { /* missing picture: keep the pawn */ });
}
function makePiece(name, colour, hat, art, height) {
  const g = new THREE.Group();
  const m = new THREE.MeshStandardMaterial({ color: col3(colour), roughness: 0.35, metalness: 0.05 });
  const base = new THREE.Mesh(new THREE.CylinderGeometry(0.26, 0.3, 0.1, 28), m); base.position.y = 0.05;
  const body = new THREE.Mesh(new THREE.LatheGeometry([0.0, 0.2, 0.17, 0.11, 0.08, 0].map((r, i) => new THREE.Vector2(r || 0.001, [0, 0, 0.18, 0.4, 0.52, 0.56][i])), 24), m);
  body.position.y = 0.1;
  const head = new THREE.Mesh(new THREE.SphereGeometry(0.15, 24, 16), m); head.position.y = 0.8;
  g.add(base, body, head);
  if (hat) {
    const hm = new THREE.MeshStandardMaterial({ color: 0x1f1630 });
    const brim = new THREE.Mesh(new THREE.CylinderGeometry(0.22, 0.22, 0.03, 24), hm); brim.position.y = 0.92;
    const top = new THREE.Mesh(new THREE.CylinderGeometry(0.13, 0.14, 0.24, 24), hm); top.position.y = 1.05;
    const band = new THREE.Mesh(new THREE.CylinderGeometry(0.142, 0.142, 0.05, 24), new THREE.MeshStandardMaterial({ color: 0xf5cb5c, metalness: 0.6, roughness: 0.3 }));
    band.position.y = 0.96; g.add(brim, top, band);
  }
  g.traverse((o) => { if (o.isMesh) o.castShadow = true; });
  g.scale.setScalar(1.55);
  if (name) { const lb = label(name, colour); lb.position.y = hat ? 1.45 : 1.25; g.userData.labelY = lb.position.y; g.add(lb); g.userData.label = lb; }
  if (art) addStandee(g, art, (height || 1.9) / 1.55);
  return g;
}
const youRing = new THREE.Mesh(ringGeo, new THREE.MeshBasicMaterial({ color: 0x38bdf8, transparent: true, opacity: 0.85, side: THREE.DoubleSide }));
youRing.rotation.x = -Math.PI / 2; youRing.visible = false; youRing.scale.setScalar(1.3); scene.add(youRing);

function seatColour(name, i) {
  return SEAT_COL[name] || EXTRA_COL[i % EXTRA_COL.length];
}
function slot(idx, k, n) {
  const sq = SQ[idx]; if (!sq) return new THREE.Vector3();
  if (n <= 1) return sq.pos.clone();
  const a = (k / n) * Math.PI * 2 + 0.6;
  const r = Object.keys(ART.standees).length ? 0.8 : 0.45;     // standees are wider than pawns: give them room
  return sq.pos.clone().add(new THREE.Vector3(Math.cos(a) * r, 0, Math.sin(a) * r));
}

let ORDER = [];
function pathBetween(a, b) {
  if (a === b || !ORDER.length) return [b];
  const ia = ORDER.indexOf(a), ib = ORDER.indexOf(b);
  if (ia < 0 || ib < 0) return [b];
  const steps = (ib - ia + ORDER.length) % ORDER.length;
  if (steps === 0 || steps > 12) return [b];          // a shortcut, a bump back or a jump: glide straight there
  const out = []; for (let s = 1; s <= steps; s++) out.push(ORDER[(ia + s) % ORDER.length]); return out;
}

function placePieces(table) {
  const who = [];
  (table.seats || []).forEach((s, i) => who.push({ name: s.name, short: s.short_name || s.name, pos: s.pos, colour: seatColour(s.name, i), me: s.name === table.me || s.human }));
  if (table.barnaby) who.push({ name: table.barnaby.name, short: table.barnaby.name, pos: table.barnaby.pos, colour: [120, 70, 150], hat: true });
  for (const tv of table.travellers || []) {
    const st = stem(tv.art);
    who.push({ name: "tv:" + tv.id, short: tv.name, pos: tv.pos, colour: [140, 130, 120], traveller: true, art: ART.standees[st] || null });
  }
  const at = {};
  who.forEach((w) => { (at[w.pos] = at[w.pos] || []).push(w.name); });
  for (const w of who) {
    let pc = pieces[w.name];
    if (!pc) {
      const art = w.traveller ? w.art : standeeFor(w.name);
      const nm = w.traveller ? "" : (w.short === "You" ? "You" : w.short.split(" ")[0]);
      pc = pieces[w.name] = { group: makePiece(nm, w.colour, w.hat, art, w.traveller ? 2.2 : 2.8), sq: w.pos, queue: [], t: 0, traveller: !!w.traveller };
      if (w.traveller && !art) pc.group.scale.setScalar(1.1);
      pc.group.position.copy(slot(w.pos, at[w.pos].indexOf(w.name), at[w.pos].length));
      scene.add(pc.group);
    }
    const target = slot(w.pos, at[w.pos].indexOf(w.name), at[w.pos].length);
    // GEM-372: names on a shared square step up so they don't sit on top of each other (travellers carry no name)
    const named = at[w.pos].filter((n) => !n.startsWith("tv:"));
    const ud = pc.group.userData; ud.lift = named.length > 1 ? Math.max(0, named.indexOf(w.name)) * 0.32 : 0;
    if (ud.label) ud.label.position.y = (ud.labelY || ud.label.position.y) + ud.lift;
    if (pc.sq !== w.pos) {
      const path = pathBetween(pc.sq, w.pos).map((q) => (q === w.pos ? target : SQ[q] ? SQ[q].pos.clone() : target));
      pc.queue.push(...path); pc.sq = w.pos;
    } else if (!pc.queue.length) {
      pc.queue.push(target);
    }
    pc.me = w.me;
  }
}
function stepPieces(dt) {
  for (const pc of Object.values(pieces)) {
    if (!pc.queue.length) { pc.group.position.y = 0; continue; }
    if (!pc.from) { pc.from = pc.group.position.clone(); pc.t = 0; }
    const to = pc.queue[0];
    const dist = pc.from.distanceTo(to);
    const dur = Math.min(0.9, 0.16 + dist * 0.05);
    pc.t += dt / dur;
    const t = Math.min(1, pc.t);
    const e = t < 0.5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2;
    pc.group.position.lerpVectors(pc.from, to, e);
    pc.group.position.y = Math.sin(t * Math.PI) * Math.min(0.9, 0.25 + dist * 0.06);
    if (dist > 0.01) pc.group.rotation.y = Math.atan2(to.x - pc.from.x, to.z - pc.from.z);
    if (t >= 1) { pc.queue.shift(); pc.from = null; }
  }
}

// ------------------------------------------------------------------ hover: square names
const ray = new THREE.Raycaster(), mouse = new THREE.Vector2();
let lastTable = null;
canvas.addEventListener("pointermove", (ev) => {
  mouse.set((ev.clientX / innerWidth) * 2 - 1, -(ev.clientY / innerHeight) * 2 + 1);
  ray.setFromCamera(mouse, camera);
  const hit = ray.intersectObjects(pickables)[0];
  const tip = $("tip");
  if (!hit) { tip.style.display = "none"; return; }
  const idx = hit.object.userData.idx, sq = SQ[idx];
  const sp = lastTable && lastTable.spaces && lastTable.spaces[idx];
  const here = [];
  if (lastTable) {
    for (const s of lastTable.seats || []) if (s.pos === idx) here.push(s.short_name || s.name);
    if (lastTable.barnaby && lastTable.barnaby.pos === idx) here.push(lastTable.barnaby.name);
    for (const tv of lastTable.travellers || []) if (tv.pos === idx) here.push(tv.name);
  }
  tip.innerHTML = `<b>${esc(sp ? sp.name : sq.name)}</b> <small>#${idx} · ${esc(sq.district)}${sp && sp.type ? " · " + esc(sp.type) : ""}</small>` +
    (here.length ? `<br><small>Here: ${esc(here.join(", "))}</small>` : "");
  tip.style.display = "block"; tip.style.left = ev.clientX + 14 + "px"; tip.style.top = ev.clientY + 12 + "px";
});
canvas.addEventListener("pointerleave", () => { $("tip").style.display = "none"; });

// ------------------------------------------------------------------ render loop
let follow = true, introSpin = true;
function frameView() {
  const W = innerWidth, H = innerHeight;
  const vis = (id) => !$(id).classList.contains("hidden") && getComputedStyle($(id)).display !== "none";
  let left = 0, right = 0, bottom = 0, top = 0;
  if (W > 820) {
    if (vis("roster")) left = $("roster").getBoundingClientRect().right;
    if (vis("story")) right = W - $("story").getBoundingClientRect().left;
  }
  if (vis("ask")) bottom = Math.min(H * 0.5, H - $("ask").getBoundingClientRect().top);
  if (vis("top")) top = 50;
  const dx = (left - right) / 2, dy = (top - bottom) / 2;
  camera.setViewOffset(W, H, -dx, -dy, W, H);
  camera.updateProjectionMatrix();
}
function resize() {
  renderer.setSize(innerWidth, innerHeight, false);
  camera.aspect = innerWidth / innerHeight; camera.updateProjectionMatrix();
  frameView();
}
addEventListener("resize", resize); resize();
const clock = new THREE.Clock();
let ringT = 0, frameT = 0;
function frame() {
  const dt = Math.min(0.05, clock.getDelta());
  stepPieces(dt);
  for (const pc of Object.values(pieces)) {
    const sp = pc.group.userData.standee;
    if (sp) sp.rotation.y = Math.atan2(camera.position.x - pc.group.position.x, camera.position.z - pc.group.position.z) - pc.group.rotation.y;
  }
  ringT += dt;
  const me = Object.values(pieces).find((p) => p.me);
  if (me) {
    youRing.visible = true; youRing.position.set(me.group.position.x, 0.03, me.group.position.z);
    youRing.scale.setScalar(1.3 + Math.sin(ringT * 3) * 0.1);
    if (follow && !introSpin) {
      const d = new THREE.Vector3(me.group.position.x * 0.6, 0, me.group.position.z * 0.6).sub(controls.target).multiplyScalar(0.05);
      controls.target.add(d); camera.position.add(d);
    }
  }
  if (introSpin) {
    const a = ringT * 0.06;
    camera.position.set(Math.sin(a) * 30, 24, Math.cos(a) * 30);
    controls.target.set(0, 0, 0);
  }
  if ((frameT += dt) > 0.25) { frameT = 0; if (!introSpin) frameView(); else { camera.clearViewOffset(); } }
  controls.update();
  renderer.render(scene, camera);
  requestAnimationFrame(frame);
}

// ------------------------------------------------------------------ the season
let season = null;          // {argv, answers}
let busy = false, snap = null, lastMs = 0;

const myCash = (t) => { const me = t && (t.seats || []).find((x) => x.name === t.me); return me && me.cash != null ? Math.round(me.cash) : null; };
function saveSeason(week, done) {
  try { localStorage.setItem(SAVE_KEY, JSON.stringify({ argv: season.argv, answers: season.answers, week, done: !!done, cash: myCash(snap && snap.table), ts: Date.now(), v: season.v || BUILD })); } catch (e) {}
}
function loadSave() { try { return JSON.parse(localStorage.getItem(SAVE_KEY) || "null"); } catch (e) { return null; } }

async function advance() {
  busy = true;
  const t = setTimeout(() => { $("busy").style.display = "block"; }, 180);
  renderAsk(true);
  const r = await engine(season.argv, season.answers);
  clearTimeout(t); $("busy").style.display = "none"; busy = false;
  if (season && season.restored && (r.error || !r.snap)) { cannotCarryOn(); return; }
  if (r.error || !r.snap) { showError(r.error || "no answer from the rules"); return; }
  const s = r.snap;
  lastMs = r.ms;
  if (season.restored) {
    // it does not fit these rules, or lands somewhere else: leave the save exactly as it was
    const k = season.kept || {}, off = (k.week != null && s.table && s.table.week !== k.week) || (k.cash != null && myCash(s.table) !== k.cash);
    if (s.error || s.stale || off || !k.known) { cannotCarryOn(); return; }
    season.restored = false;
  }
  if (s.stale && s.answers_used < season.answers.length) season.answers = season.answers.slice(0, s.answers_used);
  snap = s;
  if (s.error) { addFeed(s.lines, null); showError(s.error); return; }
  if (s.table) { lastTable = s.table; if (s.table.order && s.table.order.length) ORDER = s.table.order; drawTable(s.table); placePieces(s.table); }
  addFeed(trimForFeed(s), season.lastAnswerLabel);
  saveSeason(s.table && s.table.week, s.done);
  renderAsk(false);
}

function answer(a, shown) {
  if (busy || !season) return;
  hidePreview(); selKey = null;
  season.answers.push(...(Array.isArray(a) ? a.map(String) : [String(a)]));   // character creation hands its four answers over together
  season.lastAnswerLabel = shown != null ? shown : (a === "" ? "(Enter)" : a);
  advance();
}

// ------------------------------------------------------------------ story feed
function fmtLine(l) {
  if (/^[=\-]{8,}/.test(l.trim()) && !/[A-Za-z]/.test(l.replace(/[=\-]/g, ""))) return "<hr>";
  const t = esc(l);
  if (/CROSSTOWN TICKER|CROSSTOWN HERALD|THE LIFE|THE GRIND|^ ?[A-Z][A-Z &'!.]{6,}$/.test(l.trim())) return `<span class="hd">${t.replace(/=+/g, "").trim()}</span>`;
  if (/^\s*Roz[: ]/.test(l) || /^\s*ROZ /.test(l)) return `<span class="roz">${t}</span>`;
  return t;
}
// the buttons already show the numbered choices and the hand; the story keeps the story
const OPT_LINE = /^\s{1,6}([0-9]{1,2}|[a-z]|b[0-9])\.\s+/;
const CLI_LINE = /^\s*(Buy: a number\b|.*Start the game with --|Type a number, b and a number)/;
function trimForFeed(s) {
  let lines = (s.lines || []).slice();
  const m = s.menu;
  if ((m && Array.isArray(m.options) && m.options.length) || (s.choices && s.choices.length)) {
    let k = lines.length;
    while (k > 0 && (OPT_LINE.test(lines[k - 1]) || lines[k - 1].trim() === "")) k--;
    lines = lines.slice(0, k);
  }
  if (m && m.id === "human_pick") lines = lines.filter((l) => !/^\s*(YOU |Hand: |Hours left: )/.test(l) && !/^\s{2,}(\(|\[)?[A-Z][^.]*\b(dead card|clutter, playable|played or can't play now)/.test(l));
  // GEM-378: lines that only make sense at a keyboard prompt (typed commands, launch switches) stay out of the browser story
  if (m && m.id === "desk_stocks") { m.__lines = s.lines || []; lines = lines.filter((l) => !/^\s*[bs]\d+\.\s/.test(l)); }      // the tiles say all of it
  if (m && CARD_MENUS.has(m.id)) lines = lines.filter((l) => !OPT_LINE.test(l));                  // ...in every shop, wherever the list sits in the text
  lines = lines.filter((l) => !CLI_LINE.test(l)).map((l) => l.replace(/\s*\((?:press )?Enter (?:for|to)[^)]*\)\s*$/i, "").replace(/:\s*y = [^,]+, Enter = .*$/i, ""));
  return lines;
}
function addFeed(lines, said) {
  const feed = $("feed");
  for (const b of feed.querySelectorAll(".blk")) b.classList.add("old");
  const isSep = (l) => /^\s*[=\-]{8,}\s*$/.test(l);
  const lines2 = [];
  for (const l of lines || []) {
    const prev = lines2.length ? lines2[lines2.length - 1] : "";
    if (l.trim() === "" && (!lines2.length || prev.trim() === "" || isSep(prev))) continue;
    if (isSep(l) && (!lines2.length || isSep(prev))) continue;
    if (isSep(l) && prev.trim() === "") lines2.pop();
    lines2.push(l);
  }
  while (lines2.length && (lines2[lines2.length - 1].trim() === "" || isSep(lines2[lines2.length - 1]))) lines2.pop();
  if (!lines2.length && !said) return;
  const d = document.createElement("div"); d.className = "blk";
  d.innerHTML = (said != null ? `<div class="you-said">&#9656; ${esc(said)}</div>` : "") + lines2.map(fmtLine).join("\n");
  feed.appendChild(d);
  while (feed.children.length > 80) feed.removeChild(feed.firstChild);
  feed.scrollTop = feed.scrollHeight;
}

// ------------------------------------------------------------------ the table (roster)
function money(v) { const n = Math.round(+v || 0); return (n < 0 ? "-$" : "$") + Math.abs(n).toLocaleString(); }
function drawTable(t) {
  $("weekLbl").textContent = t.week ? `Week ${t.week}${t.max_weeks ? " of " + t.max_weeks : ""}` : "Before the first week";
  const me = (t.seats || []).find((s) => s.name === t.me);
  $("actLbl").textContent = me ? `${me.job} · ${money(me.cash)}` : "";
  const box = $("roster"); box.innerHTML = "";
  box.classList.toggle("hidden", !(t.seats || []).length);
  const order = (t.seats || []).map((s, i) => [s, i]).sort((a, b) => (b[0].name === t.me) - (a[0].name === t.me));
  order.forEach(([s, i]) => {
    const c = seatColour(s.name, i), m = s.meters || {};
    const d = document.createElement("div"); d.className = "seat" + (s.name === t.me ? " me" : "");
    d.innerHTML = `<div class="nm"><span class="dot" style="background:${rgb(c)}"></span>${esc(s.short_name || s.name)}<span class="cash">${money(s.cash)}</span></div>
      <div class="job">Tier ${s.tier} ${esc(s.job)} · ${esc(s.path_name)}</div>
      <div class="meters">${METERS.map(([k, lbl, colr]) => `<span>${lbl}</span><span class="bar"><i style="width:${Math.max(2, Math.min(100, +m[k] || 0))}%;background:${colr}"></i></span><span>${m[k] ?? 0}</span>`).join("")}</div>
      <div class="where">&#128205; ${esc(s.space_name)} · ${esc(s.housing)}${s.burnout_count ? ` · ${s.burnout_count} Burnout` : ""}</div>`;
    d.onclick = () => { const pc = pieces[s.name]; if (pc) { introSpin = false; controls.target.copy(pc.group.position); } };
    box.appendChild(d);
  });
}

// ------------------------------------------------------------------ the question
const DESK_LETTER = { career: "j", shop: "s", insurance: "i", stocks: "x", night: "l", nightmarket: "l", projects: "o" };
// The windows this week offers, as the rules list them. A window the page has never heard of still gets its button,
// as long as the rules gave it a letter and will take that letter now.
function deskList() {
  const m = snap && snap.menu; if (!m) return [];
  const takes = new Set((snap.choices || []).map((c) => c.key)), out = [];
  for (const d of m.desk || []) {
    const letter = d.letter || DESK_LETTER[d.key];
    if (letter && (d.disabled || takes.has(letter)) && !out.some((x) => x.letter === letter)) out.push({ letter, label: d.label, hours: d.hours, note: d.note, disabled: d.disabled, reason: d.reason });
  }
  if (m.property) out.push({ letter: "p", label: "Property", hours: 0, note: m.property.note || "" });
  if (takes.has("w") && !out.some((x) => x.letter === "w")) out.push({ letter: "w", label: "Weekly Draw", hours: 0, note: "Tickets for Monday's draw" });
  return out;
}
function optButton(label, sub, key, shown, disabled, primary) {
  const b = document.createElement("button");
  b.innerHTML = esc(label) + (sub ? `<small>${esc(sub)}</small>` : "");
  // the green button is one painted strip: it holds one line, so longer words get the plain button. A desk window lists
  // things to weigh, so none of them is held up as the one to press.
  const mid = (snap && snap.menu && snap.menu.id) || "";
  if (primary && (String(label).length + String(sub || "").length) <= 40 && !/^(desk_|project)/.test(mid)) b.className = "primary";
  b.disabled = !!disabled || busy;
  b.onclick = () => answer(key, shown ?? label);
  return b;
}
const CARD_MENUS = new Set(["shop_visit", "news_counter_shop", "property_visit", "property_lot", "property_list", "deck_pack",
  "role_draft", "desk_gear", "desk_insurance", "desk_stocks", "desk_shop", "desk_home", "desk_nightmarket", "nm_barnaby",
  "nm_repair", "nm_swap", "shop_haggle_pick", "deck_barnaby_card", "lottery_tickets", "deck_retire", "deck_retire_plain",
  "role_retire", "shop_warranty"]);
const isNight = (m) => !!m && (/^nm_|nightmarket/.test(m.id || "") || /night market|lantern alley/i.test((m.title || "") + " " + (m.subtitle || "")));
const KIND_ICON = { buy: "🛍️", bargain: "🏷️", upgrade: "⬆️", sell: "💵", cancel: "✖️", role: "🧰", policy: "🛡️", ticker: "📈", lot: "🏠", deed: "🏠" };
function tileHead(o, title) {
  const shop = /shops?$/i.test(title || "") ? storeArt(String(o.label || "").split(" · ")[0]) : null;
  if (shop) return `<div class="pic store"><img loading="lazy" src="${shop}" alt=""></div>`;
  const a = itemArt(o);
  if (a) return `<div class="pic ${a.kind}"><img loading="lazy" src="${a.url}" alt=""></div>`;
  const k = o.policy ? "policy" : o.ticker ? "ticker" : (o.category || "");
  const icon = KIND_ICON[k] || (/property|lot/i.test(title || "") ? "🏠" : /counter|herald/i.test(title || "") ? "☂️" : /night/i.test(title || "") ? "🏮" : /pack/i.test(title || "") ? "🎴" : "🃏");
  return `<div class="pic plain"><span>${icon}</span></div>`;
}
function renderCardMenu(box, m, prompt) {
  const front = m.id === "shop_visit" ? storeArt(m.shop || m.title) : null;
  box.insertAdjacentHTML("beforeend", `<div class="mhead">${front ? `<img class="front" src="${front}" alt="">` : ""}<div><div class="title">${esc(m.title || "")}</div>${m.subtitle ? `<div class="sub">${esc(m.subtitle)}</div>` : ""}</div></div>`);
  const grid = document.createElement("div"); grid.className = "tiles"; box.appendChild(grid);
  const row = document.createElement("div"); row.className = "opts"; box.appendChild(row);
  const opts = (m.options || []).filter((o) => o.key != null);
  // a bargain is the same item at the lower price: one tile with two buttons
  // ...and a share's Sell sits beside its Buy (one tile per ticker)
  const ik = (o) => o.item_id || o.ticker || null;
  const bargainOf = {};
  for (const o of opts) if ((o.category === "bargain" || o.category === "sell") && ik(o)) bargainOf[ik(o)] = o;
  // how each share moved this week: the rules print it beside the price, and the tile is where a player looks
  const moved = {};
  if (m.id === "desk_stocks") for (const l of m.__lines || []) { const x = /^\s*b\d+\.\s*Buy (\w+)\b.*?\((up|down) (\$[\d,]+) this week\)/.exec(l); if (x) moved[x[1]] = [x[2], x[3]]; }
  // the Exchange of 0.7.17 says it all on the option itself: the name, the move, the reason, what you hold
  if (m.id === "desk_stocks") for (const o of opts) if (o.category === "buy" && typeof o.change === "number" && o.change) moved[o.ticker] = [o.change > 0 ? "up" : "down", money(Math.abs(o.change))];
  let tiles = 0;
  for (const o of opts) {
    const plain = o.key === "" || o.category === "leave" || o.category === "action" || /^(pass|never mind|leave shop|walk on|stay lean)/i.test(o.label || "");
    if (plain) { row.appendChild(optButton(o.label || "Continue", o.key === "" ? "" : (o.effect || ""), o.key, o.label || "Continue", o.disabled, false)); continue; }
    if ((o.category === "bargain" || o.category === "sell") && ik(o) && opts.some((x) => ik(x) === ik(o) && x.category === "buy")) continue;
    const t = document.createElement("div");
    t.className = "tile" + (o.disabled ? " off" : "");
    const name = String(o.label || "").replace(/^(Buy|Bargain|Sell|Cancel)\s+/, "").replace(/\s*\((common|uncommon|rare|legendary)\)$/i, "") + (m.id === "desk_stocks" && o.name ? ` · ${o.name}` : "");
    const rarity = (/\((common|uncommon|rare|legendary)\)$/i.exec(o.label || "") || [])[1];
    const get = o.effect || "";
    const detail = [o.detail, m.id === "desk_stocks" ? o.news_line : "", m.id === "desk_stocks" && o.own ? `You own ${o.own}, worth ${money(o.worth)}` : ""].filter(Boolean).join(" · ");
    t.innerHTML = tileHead(o, m.title) + `<div class="tn">${esc(name)}${rarity ? ` <em>${esc(rarity)}</em>` : ""}</div>
      ${o.cost ? `<div class="pay"><b>You pay</b> ${esc(o.cost)}</div>` : ""}
      ${moved[ik(o)] ? `<div class="mv ${moved[ik(o)][0]}">${moved[ik(o)][0] === "up" ? "&#9650; Up" : "&#9660; Down"} ${esc(moved[ik(o)][1])} this week</div>` : m.id === "desk_stocks" && o.ticker ? `<div class="mv">No change this week</div>` : ""}
      ${get ? `<div class="get"><b>You get</b> ${esc(get).replace(/\n/g, "<br>")}</div>` : ""}
      ${detail ? `<div class="dt">${esc(detail)}</div>` : ""}
      ${o.disabled && o.disabled_reason ? `<div class="why">${esc(o.disabled_reason)}</div>` : ""}`;
    const btns = document.createElement("div"); btns.className = "tb";
    const verb = o.category === "buy" ? "Buy" : o.category === "sell" ? "Sell" : o.category === "cancel" ? "Cancel" : o.category === "upgrade" ? "Upgrade" : (m.id === "deck_pack" || m.id === "role_draft") ? "Keep" : "Choose";
    btns.appendChild(optButton(`${verb}${o.cost && o.category === "buy" ? " " + o.cost : ""}`, "", o.key, o.label, o.disabled, !tiles));
    const bg = ik(o) && o.category === "buy" ? bargainOf[ik(o)] : null;
    if (bg) { const b = optButton(`${bg.category === "sell" ? "Sell" : "Bargain"} ${bg.category === "sell" ? "" : (bg.cost || "")}`, bg.effect || "", bg.key, bg.label, bg.disabled, false); b.title = bg.disabled_reason || bg.effect || ""; btns.appendChild(b); }
    t.appendChild(btns);
    grid.appendChild(t); tiles++;
  }
  if (!row.children.length) row.remove();
}

function renderAsk(waiting) {
  const box = $("ask");
  if (!snap) { box.classList.add("hidden"); return; }
  box.classList.remove("hidden");
  box.classList.remove("create");
  box.innerHTML = "";
  const m = snap.menu, prompt = (snap.prompt || "").trim();
  box.classList.toggle("night", isNight(m));
  if (isNight(m) && ART.loading.some((x) => x.includes("night"))) box.style.setProperty("--nightbg", `url("art/web/loading/${ART.loading.find((x) => x.includes("night"))}.webp?v=${BUILD}")`);
  hidePreview();
  if (snap.done) {
    box.innerHTML = `<div class="title">The season is over.</div><div class="sub">The story panel has how it ended. Your last season stays saved in this browser.</div>`;
    const row = document.createElement("div"); row.className = "opts";
    row.appendChild(Object.assign(document.createElement("button"), { className: "primary", textContent: "Title screen", onclick: () => showTitle() }));
    box.appendChild(row); return;
  }
  if (m && m.id === "human_pick") { renderHand(box, m, prompt); return; }
  if (m && m.id === "traveller_meet") {
    // GEM-372: a traveller stops you on the road: their standee beside what they say, the choices under it
    const st = stem(m.art);
    const pic = ART.standees[st] ? `<img class="meetpic" src="art/web/standees/${st}.webp?v=${BUILD}" alt="">` : "";
    box.insertAdjacentHTML("beforeend", `<div class="meet">${pic}<div><div class="title">${esc(m.title || "On the road")}</div>${m.subtitle ? `<div class="sub">${esc(m.subtitle)}</div>` : ""}</div></div>`);
    const row = document.createElement("div"); row.className = "opts"; box.appendChild(row);
    (m.options || []).filter((o) => o.key != null).forEach((o, i) =>
      row.appendChild(optButton(o.button_label || o.label || "Carry on", o.effect || "", o.key, o.label || "Carry on", o.disabled || waiting, i === 0)));
    return;
  }
  if (m && Array.isArray(m.options) && m.input_mode !== "text" && (CARD_MENUS.has(m.id) || m.options.some((o) => itemArt(o)))) {
    renderCardMenu(box, m, prompt);
    if (waiting) for (const b of box.querySelectorAll("button,input")) b.disabled = true;
    return;
  }
  // GEM-378: the first four questions are drawn as character creation (create.js); anything else falls through
  if (window.GLCreate && window.GLCreate.render(box, snap, answer, ART, BUILD, waiting || busy)) { box.classList.add("create"); return; }
  if (m && (m.title || m.subtitle)) {
    box.insertAdjacentHTML("beforeend", `<div class="title">${esc(m.title || "")}</div>${m.subtitle ? `<div class="sub">${esc(m.subtitle)}</div>` : ""}`);
  }
  const weekDone = /^\s*\(enter for next week\)\s*$/i.test(prompt || ""), justGo = /^\s*(\((press )?enter[^)]*\)|continue\?)\s*$/i.test(prompt || "");   // GEM-378: a keyboard hint, not a question
  box.insertAdjacentHTML("beforeend", `<div class="prompt">${esc(weekDone ? "That's the week." : justGo ? "" : prompt)}</div>`);
  const row = document.createElement("div"); row.className = "opts"; box.appendChild(row);
  let n = 0;
  const textOnly = m && (m.input_mode === "text");
  if (m && Array.isArray(m.options) && m.options.length && !textOnly) {
    const dice = m.input_mode === "number" && Array.isArray(m.input_range);      // a die the player rolls: no number is the suggested one
    for (const o of m.options) {
      if (o.key == null) continue;
      const lbl = o.button_label || o.label || (o.key === "" ? "Continue" : o.key);
      const sub = o.disabled ? (o.disabled_reason || "") : (o.button_label ? "" : o.effect || o.cost || "");
      row.appendChild(optButton(o.key === "" && !o.label ? "Continue" : lbl, sub, o.key, o.label || lbl, o.disabled, n === 0 && !dice)); n++;
    }
    if (dice) {
      const [lo, hi] = m.input_range;
      const b = optButton(`🎲 Roll it for me (${lo}-${hi})`, "", "", "", false, true);
      b.onclick = () => { const v = lo + Math.floor(Math.random() * (hi - lo + 1)); answer(String(v), "Rolled " + v); };
      row.appendChild(b);
    }
  } else if (snap.choices && snap.choices.length && !textOnly) {
    if (snap.choices.length > 4) row.classList.add("grid");
    for (const c of snap.choices) {
      const k = c.label.indexOf(": ");
      const head = k > 0 && k < 48 ? c.label.slice(0, k) : c.label, rest = k > 0 && k < 48 ? c.label.slice(k + 2) : "";
      row.appendChild(optButton(`${c.key}. ${head}`, rest, c.key, head, false, false)); n++;
    }
  }
  const low = prompt.toLowerCase();
  const rng = !n && /\((\d+)\s*-\s*(\d+)/.exec(prompt);
  if (rng && +rng[2] - +rng[1] <= 6) {
    for (let v = +rng[1]; v <= +rng[2]; v++) { row.appendChild(optButton(String(v), "", String(v), String(v), false, false)); n++; }
  }
  if (!n && /\(y\b|y\/n|\by\)|\(y,|y =/.test(low)) {
    row.appendChild(optButton("Yes", "", "y", "Yes", false, true));
    row.appendChild(optButton("No", "", "n", "No", false, false)); n += 2;
  }
  const hasEnter = m && Array.isArray(m.options) && m.options.some((o) => o.key === "");
  if (!hasEnter && (/enter/.test(low) || !n)) {
    row.appendChild(optButton(/next week/.test(low) ? "Next week" : /enter/.test(low) ? "Pass (Enter)" : "Continue", "", "", "(Enter)", false, !n));
  }
  const free = document.createElement("div"); free.className = "free";
  const inp = Object.assign(document.createElement("input"), { placeholder: textOnly ? "Type here, or leave it empty to keep it" : "Or type an answer", disabled: busy });
  const go = Object.assign(document.createElement("button"), { textContent: "Send", disabled: busy });
  go.onclick = () => answer(inp.value.trim());
  inp.onkeydown = (e) => { if (e.key === "Enter") { e.preventDefault(); answer(inp.value.trim()); } };
  free.append(inp, go); const allButtons = !textOnly && n > 0 && (rng || (m && Array.isArray(m.options) && m.options.length));
  if (!weekDone && !justGo && !allButtons) box.appendChild(free);   // no typing box where the buttons are the whole answer
  if (textOnly) setTimeout(() => inp.focus(), 30);
  if (waiting) for (const b of box.querySelectorAll("button,input")) b.disabled = true;
}

let selKey = null;
function hidePreview() { const p = $("preview"); if (p) p.classList.add("hidden"); }
function showPreview(hc, o, url) {
  const p = $("preview");
  if (url && ART.pack) url = url.replace("/cards/", "/cards_big/");   // GEM-378: the preview shows the big face
  p.innerHTML = `<div class="pv">${url ? `<img src="${url}" alt="">` : `<div class="noart">${esc(hc.name || o.label)}</div>`}
    <div class="pt"><div class="tn">${esc(hc.name || o.label)}</div>
    <div class="pay"><b>Costs</b> ${esc(o.cost || hc.cost || "0h")}${o.overtime ? " · overtime" : ""}</div>
    <div class="get"><b>Does</b> ${esc(o.effect_line || o.effect || "")}</div>
    ${o.flavor ? `<div class="fl">${esc(o.flavor)}</div>` : ""}</div></div>`;
  const row = document.createElement("div"); row.className = "opts";
  row.appendChild(optButton(`Play ${hc.name || o.label}`, "", o.key, "Played " + (hc.name || o.label), false, true));
  const no = Object.assign(document.createElement("button"), { textContent: "Not this one" });
  no.onclick = () => { selKey = null; hidePreview(); for (const c of document.querySelectorAll("#hand .card.sel")) c.classList.remove("sel"); };
  row.appendChild(no); p.appendChild(row);
  p.classList.remove("hidden");
}
// GEM-378: the engine labels a dream step just "Milestone". Its real name is in the typed-menu line; the art id and the step count come from the game's own dream list.
let DREAMS = null;
fetch("./game/grindline_heart.json").then((r) => r.json()).then((d) => { DREAMS = d.ambitions || []; }).catch(() => {});
function dreamStep(o) {
  const mm = /^DREAM\s+(.+?):\s+(.+?),\s*\d+h/.exec(o.cli_text || "");
  if (!mm) return null;
  const amb = (DREAMS || []).find((a) => a.name === mm[1]);
  const ms = amb && (amb.milestones || []).find((x) => x.name === mm[2]);
  return { name: mm[2], line: ms ? `${mm[1]} · step ${ms.n} of ${amb.milestones.length}` : mm[1], card_id: ms ? `${amb.id}_m${ms.n}` : "", pitch: amb ? amb.pitch || "" : "" };
}
function renderHand(box, m, prompt) {
  selKey = null;
  box.insertAdjacentHTML("beforeend", `<div class="title">${esc(m.title || "Your Week")} <small style="font-weight:normal;color:#6b6259">${esc(m.subtitle || "")}</small></div>`);
  const hand = document.createElement("div"); hand.id = "hand"; box.appendChild(hand);
  const byIdx = {};
  for (const o of m.options || []) if (o.hand_idx >= 0 && !(o.hand_idx in byIdx)) byIdx[o.hand_idx] = o;
  const cards = [];
  for (const hc of m.hand_cards || []) cards.push({ hc, o: hc.playable ? (byIdx[hc.idx] || (m.options || []).find((x) => x.key === hc.key)) : null });
  for (const o of m.options || []) if (o.hand_idx < 0 && o.key && o.key !== "e") {
    const d = o.act === "milestone" ? dreamStep(o) : null;      // GEM-378: the dream step gets its own name and painted face
    if (d) cards.push({ hc: { name: d.name, type: "milestone", card_id: d.card_id }, o: Object.assign({}, o, { label: d.name, effect: d.line, effect_line: d.line, flavor: d.pitch }) });
    else cards.push({ hc: { name: o.label, type: o.act || "", card_id: o.card_id }, o });
  }
  const tableMe = lastTable && (lastTable.seats || []).find((s) => s.name === lastTable.me);
  const dist = tableMe && SQ[tableMe.pos] ? SQ[tableMe.pos].district : "Southside";
  for (const { hc, o } of cards) {
    const c = document.createElement("div");
    const off = !o || o.disabled || busy;
    const face = cardFace(hc.card_id || (o && o.card_id));
    const url = face && face.url;

    const cost = esc((o && o.cost) || hc.cost || "");
    const eff = esc((o && (o.effect || o.effect_line)) || hc.effect || hc.effect_line || "");
    let reason = (!o && hc.disabled_reason) || (o && o.disabled && o.disabled_reason) || "";
    const played = /already played this week/i.test(reason);                 // the engine says so itself from 0.7.16
    if (played) reason = "Played this week";
    const why = reason ? `<div class="why">${esc(reason)}</div>` : "";
    c.className = "card" + (url ? " face" : "") + (off ? " off" : "") + (played ? " played" : "") + (o && o.overtime ? " ot" : "");
    if (url) {
      c.innerHTML = `<div class="art"><img loading="lazy" src="${url}" alt="${esc(hc.name || "")}">${face.untitled || (hc.name && !ART.cards.has(hc.card_id || "") ) ? `<span class="ribbon">${esc(hc.name || "")}</span>` : ""}${cost ? `<span class="badge">${cost}</span>` : ""}${o && o.overtime ? `<span class="badge ot">OT</span>` : ""}</div>
        <div class="eff">${eff}</div>${why}`;
    } else {
      const stripe = hc.type === "clutter" ? "#9ca3af" : hc.type === "rival" ? "#f43f5e" : hc.type === "move" ? "#38bdf8" : rgb(DCOL[dist] || DCOL.Southside);
      c.innerHTML = `<div class="stripe" style="background:${stripe}"></div><div class="cn">${esc(hc.name || (o && o.label) || "?")}</div>
        <div class="cost">${cost}${o && o.overtime ? " · overtime" : ""}</div><div class="eff">${eff}</div>${why}
        <div class="fl">${esc((o && o.flavor) || hc.flavor || "")}</div>`;
    }
    c.title = (hc.name || (o && o.label) || "") + (o && o.flavor ? " — " + o.flavor : "");
    if (!off) c.onclick = () => {
      if (selKey === o.key) { answer(o.key, "Played " + (hc.name || o.label)); return; }   // a second click plays it
      selKey = o.key;
      for (const x of hand.querySelectorAll(".card.sel")) x.classList.remove("sel");
      c.classList.add("sel");
      showPreview(hc, o, url);
    };
    hand.appendChild(c);
  }
  const desk = document.createElement("div"); desk.className = "desk"; box.appendChild(desk);
  for (const d of deskList()) {
    const b = optButton(`${d.label}${d.hours ? ` (${d.hours}h)` : ""}`, "", d.letter, d.label, d.disabled || busy, false);
    b.title = d.disabled ? (d.reason || "") : (d.note || ""); b.className = "small"; desk.appendChild(b);
  }
  desk.appendChild(Object.assign(document.createElement("span"), { className: "sp" }));
  const end = optButton("End the week", "", "e", "End the week", busy, false); desk.appendChild(end);
}

function showError(text) {
  const box = $("ask"); box.classList.remove("hidden");
  box.innerHTML = `<div class="title">Something in the rules tripped.</div><div class="sub">Your season is safe. Go back one step and try another answer.</div><pre style="white-space:pre-wrap;font-size:11px;max-height:120px;overflow:auto">${esc(text)}</pre>`;
  const b = Object.assign(document.createElement("button"), { className: "primary", textContent: "Back one step" });
  b.onclick = () => back(); box.appendChild(b);
}
function back() {
  if (busy || !season) return;
  if (window.GLCreate && window.GLCreate.back(snap)) return;                  // still inside character creation
  if (!season.answers.length) return;
  const made = window.GLCreate ? window.GLCreate.asked() : 0;
  if (made && season.answers.length <= made) { season.answers = []; window.GLCreate.reset(); }   // back into creation: start it again in our order
  else season.answers.pop();
  season.lastAnswerLabel = "(took back the last answer)"; advance();
}

// keyboard: numbers and letters answer, Enter continues
addEventListener("keydown", (e) => {
  if (!snap || busy || !season || e.target.tagName === "INPUT") return;
  if (e.key === "Escape") { hidePreview(); selKey = null; return; }
  if (e.key === "Enter") { const p = document.querySelector("#preview:not(.hidden) button.primary:not(:disabled)") || document.querySelector("#ask button.primary:not(:disabled)"); if (p) { e.preventDefault(); p.click(); } return; }
  if (/^[0-9a-z]$/i.test(e.key) && !e.ctrlKey && !e.metaKey && !e.altKey) {
    if ($("ask").classList.contains("create")) {                               // creation tiles: 1, 2, 3 pick the tile you see
      const t = document.querySelectorAll("#ask .ctile")[+e.key - 1]; if (t && !t.disabled) { e.preventDefault(); t.click(); }
      return;
    }
    const keys = new Set();
    if (snap.menu && snap.menu.options) for (const o of snap.menu.options) if (o.key && !o.disabled) keys.add(o.key);
    if (snap.menu && snap.menu.id === "human_pick") for (const d of deskList()) if (!d.disabled) keys.add(d.letter);
    for (const c of snap.choices || []) keys.add(c.key);
    if (keys.has(e.key.toLowerCase())) { e.preventDefault(); answer(e.key.toLowerCase()); }
  }
});

// ------------------------------------------------------------------ title screen
let chosenMode = null;
const chosenXp = new Set();
function coverScene(prefer) {
  if (!ART.loading.length) return;
  const pick = (prefer && ART.loading.find((x) => x.includes(prefer))) || ART.loading[Math.floor(Math.random() * ART.loading.length)];
  $("cover").style.backgroundImage = `linear-gradient(rgba(246,236,217,.12), rgba(246,236,217,.12)), url("art/web/loading/${pick}.webp?v=${BUILD}")`;
  $("cover").classList.add("scene");
}
function showTitle() {
  $("cover").classList.remove("hidden");
  coverScene();
  $("loading").classList.add("hidden");
  $("titleMenu").classList.remove("hidden");
  for (const id of ["top", "roster", "story", "ask", "tools"]) $(id).classList.add("hidden");
  introSpin = true;
  const sv = loadSave();
  const cont = $("contRow"); cont.innerHTML = "";
  if (sv && sv.answers && !sv.done) {
    const b = Object.assign(document.createElement("button"), { className: "primary", textContent: `Continue your season (week ${sv.week || 1})` });
    b.onclick = () => start(sv.argv, sv.answers, sv.v, { week: sv.week, cash: sv.cash });
    cont.appendChild(b);
  }
  const modes = $("modes"); modes.innerHTML = "";
  const list = (MODES && MODES.modes) || [];
  chosenMode = chosenMode || (MODES && MODES.default) || null;
  for (const md of list) {
    const b = document.createElement("button");
    b.innerHTML = `${esc(md.label)}<br><small>${esc(md.short)}</small>`;
    b.title = md.blurb || "";
    if (md.id === chosenMode) b.classList.add("sel");
    b.onclick = () => { chosenMode = md.id; showTitle(); };
    modes.appendChild(b);
  }
  const xps = $("xps"); xps.innerHTML = "";
  for (const x of (XPS && XPS.expansions) || []) {
    const b = document.createElement("button");
    b.textContent = (chosenXp.has(x.id) ? "☑ " : "☐ ") + x.label;
    b.title = x.tagline || "";
    if (chosenXp.has(x.id)) b.classList.add("sel");
    b.onclick = () => { chosenXp.has(x.id) ? chosenXp.delete(x.id) : chosenXp.add(x.id); showTitle(); };
    xps.appendChild(b);
  }
  $("btnStart").onclick = () => {
    const seed = 1 + Math.floor(Math.random() * 999999);
    const argv = ["--seed", String(seed)];
    if (chosenMode) argv.push("--mode", chosenMode);
    if (chosenXp.size) argv.push("--expansions", [...chosenXp].join(","));
    start(argv, []);
  };
}
// a season that will not replay is put on one side, whole, and the player is told in a window with one button
function cannotCarryOn() {
  try { localStorage.setItem(SAVE_KEY + ":kept", localStorage.getItem(SAVE_KEY)); } catch (e) {}
  season = null; snap = null;
  const box = $("ask"); box.className = "panel"; box.classList.remove("hidden", "create", "night");
  box.innerHTML = `<div class="title">This season cannot carry on here.</div><div class="sub">It was played on an older version of the rules that this page no longer has. Nothing has been changed: your season is still kept in this browser.</div>`;
  const row = document.createElement("div"); row.className = "opts";
  row.appendChild(Object.assign(document.createElement("button"), { className: "primary", textContent: "Title screen", onclick: () => showTitle() }));
  box.appendChild(row);
}
async function start(argv, answers, v, kept) {
  const began = answers.length ? versionOf(v) : "", old = began && began !== HERE && OLD_RULES.includes(began);
  if (!ready || rulesNow !== (old ? began : "")) {
    $("titleMenu").classList.add("hidden"); $("loading").classList.remove("hidden"); $("progBar").style.width = "0%";
    $("progTxt").textContent = old ? "Fetching the rules your season began with" : "Fetching the rules";
    const there = await useRules(old ? began : "");
    $("loading").classList.add("hidden");
    if (!there) { $("cover").classList.add("hidden"); cannotCarryOn(); return; }
  }
  if (window.GLCreate) window.GLCreate.reset();
  season = { v: old ? v : BUILD, restored: !!answers.length, kept: { ...(kept || {}), known: old || began === HERE }, argv: [...argv], answers: [...answers], lastAnswerLabel: answers.length ? "(season restored)" : null };
  for (const k of Object.keys(pieces)) { scene.remove(pieces[k].group); delete pieces[k]; }
  $("feed").innerHTML = ""; snap = null;
  $("cover").classList.add("hidden");
  for (const id of ["top", "story", "tools"]) $(id).classList.remove("hidden");
  introSpin = false;
  camera.position.copy(HOME_POS); controls.target.copy(HOME_TGT);
  advance();
}
$("btnBack").onclick = back;
$("btnView").onclick = () => { follow = false; $("btnFollow").classList.remove("primary"); introSpin = false; camera.position.copy(HOME_POS); controls.target.copy(HOME_TGT); };
$("btnFollow").onclick = () => { follow = !follow; introSpin = false; $("btnFollow").classList.toggle("primary", follow); };
$("btnFollow").classList.add("primary");
$("btnMenu").onclick = () => { if (!busy) showTitle(); };
canvas.addEventListener("pointerdown", () => { if (season) introSpin = false; });

// ------------------------------------------------------------------ boot
(async () => {
  try {
    await loadArt();
    coverScene("morning");
    [TOKENS, LOTS, MODES, XPS, CHARS] = await Promise.all(["grindline_style_tokens.json", "grindline_lots.json", "grindline_modes.json", "grindline_expansions.json", "grindline_characters.json"].map(loadJSON));
    try { $("ver").textContent = (await (await fetch("VERSION.txt?v=" + BUILD)).text()).trim(); } catch (e) {}
    if (NO3D) {
      $("cover").querySelector(".tag").insertAdjacentHTML("afterend", `<p><small><b>Your browser has 3D graphics (WebGL) turned off, so the season plays without the board.</b> Turning on hardware acceleration in the browser's settings brings the board back.</small></p>`);
    } else {
      addTable();
      if (TOKENS && TOKENS.lazy8_track) { addRoad(await picture("art/board_ground.jpg?v=" + BUILD)); addSquares(); addBuildings(); }
    }
  } catch (e) {
    console.error("GRINDLINE board:", e);
  }
  frame();
  if (ready) showTitle();
})();
window.__grindline = { answer, get snap() { return snap; }, get season() { return season; }, get busy() { return busy; }, get lastMs() { return lastMs; }, get table() { return lastTable; }, camera, controls };
