// The board, as the PC game dresses it (grindline_board082.py): one painted ground, one level road, square tiles, plots with
// standing painted buildings, and the standees. Everything is a flat picture without lights, so it also runs on a phone.
import * as THREE from "three";

const KERB = { Southside: [222, 128, 74], Northgate: [92, 142, 176], Midtown: [126, 138, 160], Harborline: [224, 172, 74] };
const INK = [74, 56, 44];
const ROAD_HALF = 0.93, ROAD_Y = 0.045, TILE = 1.52, TILE_Y = 0.129;
const NEAR = new Set([0, 1, 2, 3, 14, 15, 16, 17]);
const NO_BUILDING = new Set([28, 30, 31, 33, 34, 36, 37, 39]);
const css = (c, a = 1) => `rgba(${c.map((v) => Math.min(255, Math.round(v))).join(",")},${a})`;

export class Board {
  constructor(canvas, { spaces, lots, order, onPick }) {
    this.canvas = canvas; this.spaces = spaces; this.order = order; this.onPick = onPick || (() => {});
    this.pieces = new Map(); this.stands = [];
    this.look = { x: 0, z: 0, dist: 11.4, tilt: 38, far: false }; this.want = { ...this.look }; this.pan = { x: 0, z: 0 };
    this.pad = { left: 0, right: 0, top: 0, bottom: 0 };
    this.scene = new THREE.Scene(); this.scene.background = new THREE.Color(0xb9d58c);
    this.cam = new THREE.PerspectiveCamera(30, 1, 0.1, 300);
    try { this.r = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: "low-power" }); } catch (e) { this.r = null; }
    this.load = new THREE.TextureLoader(); this.tex = new Map();
    this.SQ = {}; for (const s of spaces) this.SQ[s.idx] = s;
    if (!this.r) return;
    this.r.setPixelRatio(Math.min(2, devicePixelRatio || 1));
    this.ground(); this.road(); this.stops((lots || {}).lots || {});
    this.input(); this.resize(); addEventListener("resize", () => this.resize());
    this.clock = new THREE.Clock(); this.r.setAnimationLoop(() => this.frame());
  }
  picture(url) {
    if (!this.tex.has(url)) {
      const t = this.load.load(url, () => { for (const f of t.userData.wait) f(t); t.userData.wait = []; });
      t.userData = { wait: [] }; t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = this.r.capabilities.getMaxAnisotropy(); this.tex.set(url, t);
    }
    return this.tex.get(url);
  }
  whenLoaded(t, f) { t.image && t.image.width ? f(t) : t.userData.wait.push(f); }
  drawn(w, h, paint) {
    const c = document.createElement("canvas"); c.width = w; c.height = h; paint(c.getContext("2d"), w, h);
    const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = this.r.capabilities.getMaxAnisotropy(); return t;
  }
  // a picture lying on the table; order keeps pictures that lie on each other from flickering
  flat(tex, x, z, w, d, y, order, turn = 0) {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(w, d), new THREE.MeshBasicMaterial({ map: tex, transparent: true, depthWrite: false }));
    m.rotation.x = -Math.PI / 2; m.rotation.z = turn; m.position.set(x, y, -z); m.renderOrder = order; this.scene.add(m); return m;
  }
  ground() {
    const m = this.flat(this.picture("art/board.webp"), 0, 0, 43, 27.75, 0, 0); m.material.transparent = false;
  }
  road() {
    const pt = (u) => [-18 * Math.sin(u), -9 * Math.sin(2 * u)], tan = (u) => { const x = -18 * Math.cos(u), z = -18 * Math.cos(2 * u), n = Math.hypot(x, z) || 1; return [x / n, z / n]; };
    let run = 0, last = null;
    [["Southside", 0, .5], ["Northgate", .5, 1], ["Midtown", 1, 1.5], ["Harborline", 1.5, 2]].forEach(([dist, a, b]) => {
      const v = [], uv = [], ix = [], n = 150;
      for (let i = 0; i <= n; i++) {
        const u = (a + (b - a) * i / n) * Math.PI, [x, z] = pt(u), [tx, tz] = tan(u);
        if (last) run += Math.hypot(x - last[0], z - last[1]);
        last = [x, z];
        for (const s of [-1, 1]) { v.push(x - tz * ROAD_HALF * s, 0, -(z + tx * ROAD_HALF * s)); uv.push(s < 0 ? 0 : 1, run / 2.6); }
        if (i) { const k = 2 * i; ix.push(k - 2, k - 1, k + 1, k - 2, k + 1, k); }
      }
      const g = new THREE.BufferGeometry();
      g.setAttribute("position", new THREE.Float32BufferAttribute(v, 3)); g.setAttribute("uv", new THREE.Float32BufferAttribute(uv, 2)); g.setIndex(ix);
      const t = this.drawn(384, 512, (c, w, h) => {
        const rgb = KERB[dist], bar = (x, col) => { c.fillStyle = col; c.fillRect(x, 0, w - 2 * x, h); };
        bar(0, css(INK)); bar(5, css(rgb)); bar(24, css(rgb.map((q) => q * 1.14 + 10))); bar(29, css(INK)); bar(34, "rgb(84,92,108)");
        for (let i = 0; i < 380; i++) { c.fillStyle = i % 2 ? "rgba(104,112,128,.35)" : "rgba(70,78,94,.35)"; c.beginPath(); c.arc(42 + (i * 97) % 300, (i * 211) % 512, 1 + i % 3, 0, 7); c.fill(); }
        c.fillStyle = "rgb(250,226,150)"; for (const y of [64, 320]) { c.beginPath(); c.roundRect(w / 2 - 9, y, 18, 128, 8); c.fill(); }
      });
      t.wrapT = THREE.RepeatWrapping;
      const m = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ map: t, side: THREE.DoubleSide, depthWrite: false, transparent: true }));
      m.position.y = ROAD_Y; m.renderOrder = 2; this.scene.add(m);
    });
    const plaza = this.drawn(512, 512, (c) => {
      const disc = (r, col) => { c.fillStyle = col; c.beginPath(); c.arc(256, 256, r, 0, 7); c.fill(); };
      disc(254, css(INK)); disc(250, "rgb(240,226,192)"); disc(234, css(INK));
      for (let r = 230, k = 0; r > 45; r -= 31, k++) {
        disc(r, k % 2 ? "rgb(222,198,160)" : "rgb(206,178,138)"); c.strokeStyle = "rgb(168,138,100)"; c.lineWidth = 2.5; c.stroke();
        const m = Math.max(8, Math.floor(r / 5.5)); for (let j = 0; j < m; j++) { const a = 2 * Math.PI * (j + .5 * (k % 2)) / m; c.beginPath(); c.moveTo(256 + Math.cos(a) * (r - 31), 256 + Math.sin(a) * (r - 31)); c.lineTo(256 + Math.cos(a) * r, 256 + Math.sin(a) * r); c.stroke(); }
      }
      disc(54, css(INK)); disc(51, "rgb(240,226,192)"); c.fillStyle = "rgb(214,142,74)"; c.beginPath();
      for (let j = 0; j < 16; j++) { const a = Math.PI * j / 8, r = j % 2 ? 17 : 42; c.lineTo(256 + Math.cos(a) * r, 256 + Math.sin(a) * r); } c.fill();
    });
    this.flat(plaza, 0, 0, 3.3, 3.3, ROAD_Y + .004, 3);
  }
  plate(words, rgb) {
    const probe = document.createElement("canvas").getContext("2d"); probe.font = "800 58px Nunito"; const w = Math.ceil(probe.measureText(words).width) + 76;
    const t = this.drawn(w, 104, (c) => {
      const pill = (i, col) => { c.fillStyle = col; c.beginPath(); c.roundRect(i, i, w - 2 * i, 104 - 2 * i, 52 - i); c.fill(); };
      pill(2, css(INK)); pill(8, css(rgb)); pill(14, "rgb(255,252,244)"); c.fillStyle = "rgb(46,34,28)"; c.font = "800 58px Nunito"; c.textAlign = "center"; c.textBaseline = "middle"; c.fillText(words, w / 2, 55);
    });
    return [t, w / 104];
  }
  // a painted building or person that stands on its foot and always faces you
  stand(url, x, z, hMax, wMax, y = .05, order = 20) {
    const g = new THREE.Group(); g.position.set(x, y, -z);
    const t = this.picture(url), m = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshBasicMaterial({ map: t, transparent: true, alphaTest: .35 }));
    m.geometry.translate(0, .5, 0); m.visible = false; m.renderOrder = order;
    this.whenLoaded(t, () => { const a = t.image.width / t.image.height, h = Math.min(hMax, wMax / a); m.scale.set(h * a, h, 1); m.visible = true; });
    g.add(m); g.userData.face = m; this.scene.add(g); this.stands.push(m); return g;
  }
  stops(lots) {
    const shadow = this.shadow = this.drawn(128, 128, (c) => { const g = c.createRadialGradient(64, 64, 8, 64, 64, 58); g.addColorStop(0, "rgba(52,44,30,.55)"); g.addColorStop(1, "rgba(52,44,30,0)"); c.fillStyle = g; c.fillRect(0, 0, 128, 128); });
    const slab = {}; for (const [d, rgb] of Object.entries(KERB)) slab[d] = this.drawn(256, 256, (c) => { c.fillStyle = css(rgb.map((v) => v * .55)); c.beginPath(); c.roundRect(2, 2, 252, 252, 37); c.fill(); });
    for (const s of this.spaces) {
      const d = s.district || "Southside", L = lots[s.idx] || {}, sc = Math.max(.8, L.scale || .85);
      const bx = s.building_xyz[0], bz = s.building_xyz[2] - (NEAR.has(s.idx) ? .55 : 0);
      for (let k = 0; k < 3; k++) this.flat(slab[d], s.x, s.z, TILE + .035, TILE + .035, ROAD_Y + .02 + k * .026, 6 + k);
      const tile = this.flat(this.picture(`art/sq/${String(s.idx).padStart(2, "0")}.webp`), s.x, s.z, TILE, TILE, TILE_Y, 9); tile.userData.idx = s.idx; (this.tiles ||= []).push(tile);
      this.flat(this.picture(`art/plot_${d.toLowerCase()}.webp`), bx, bz, 1.92 * sc, 1.56 * sc, .02, 4);
      const [pt, pa] = this.plate(String(L.label || s.short || s.name).slice(0, 16), KERB[d]), h = Math.min(.5 * sc + .02, 2.3 * sc / pa);
      this.flat(pt, bx, bz - .62 * sc, h * pa, h, .03, 5);
      if (!NO_BUILDING.has(s.idx)) { const w = (NEAR.has(s.idx) ? 1.42 : 1.8) * sc; this.flat(shadow, bx, bz - .2 * sc, w * 1.05, .5, .055, 10); this.stand(`art/stop/${String(s.idx).padStart(2, "0")}.webp`, bx, bz - .3 * sc, 1.9 * sc, w); }
    }
    this.flat(shadow, 0, -3.2, 2.6, .5, .055, 10); this.stand("art/station.webp", 0, -3.3, 3.2, 2.45);
    const [t, a] = this.plate("Crosstown Station", [214, 142, 74]); this.flat(t, 0, -4.95, .62 * a, .62, .03, 5);
  }
  // ---- people
  piece(p) {
    const g = this.stand(p.art, 0, 0, 1.75, 1.3, .135, 22), rgb = p.rgb;
    const foot = this.drawn(256, 256, (c) => { for (const [r, col] of [[126, css(rgb, .45)], [104, "#fff"], [94, css(rgb)]]) { c.fillStyle = col; c.beginPath(); c.arc(128, 128, r, 0, 7); c.fill(); } });
    const f = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshBasicMaterial({ map: foot, transparent: true, depthWrite: false })); f.rotation.x = -Math.PI / 2; f.position.y = .005; f.renderOrder = 12; f.scale.setScalar(p.me ? 1.15 : .85); g.add(f);
    const probe = document.createElement("canvas").getContext("2d"); probe.font = "800 40px Nunito"; const w = Math.ceil(probe.measureText(p.tag).width) + 44;
    const tag = this.drawn(w, 74, (c) => { c.fillStyle = "#2a2030"; c.beginPath(); c.roundRect(0, 0, w, 72, 18); c.fill(); c.fillStyle = "#fffaec"; c.beginPath(); c.roundRect(3, 3, w - 6, 66, 15); c.fill(); c.fillStyle = css(rgb); c.fillRect(14, 58, w - 28, 7); c.fillStyle = "#2a2030"; c.font = "800 40px Nunito"; c.textAlign = "center"; c.textBaseline = "middle"; c.fillText(p.tag, w / 2, 33); });
    const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: tag, depthTest: false })); s.scale.set(.36 * w / 74, .36, 1); s.position.y = 2.02; s.renderOrder = 40; g.add(s);
    const o = { g, tag: p.tag, sq: p.pos, queue: [], s, p }; this.pieces.set(p.name, o); return o;
  }
  spot(idx, k, n) { const s = this.SQ[idx]; if (!s) return [0, 0]; return n < 2 ? [s.x, s.z - .1] : [s.x + (k - (n - 1) / 2) * .62, s.z - .1 + (k % 2 ? .22 : -.12)]; }
  people(list) {
    if (!this.r) return;
    const at = {}; list.forEach((p) => (at[p.pos] ||= []).push(p.name));
    for (const p of list) {
      let o = this.pieces.get(p.name);
      if (o && (o.tag !== p.tag || o.p.art !== p.art)) { const pos = o.g.position.clone(), sq = o.sq; this.scene.remove(o.g); this.stands = this.stands.filter((m) => m !== o.g.userData.face); o = this.piece(p); o.g.position.copy(pos); o.sq = sq; }
      const to = this.spot(p.pos, at[p.pos].indexOf(p.name), at[p.pos].length);
      if (!o) { o = this.piece(p); o.g.position.set(to[0], .135, -to[1]); }
      if (o.sq !== p.pos) for (const q of this.path(o.sq, p.pos)) o.queue.push(this.spot(q, 0, 1));
      o.queue.push(to); o.sq = p.pos; o.p = p; if (p.me) this.meName = p.name;
    }
  }
  path(a, b) { const i = this.order.indexOf(a), j = this.order.indexOf(b); if (i < 0 || j < 0) return []; const n = (j - i + this.order.length) % this.order.length; return n > 12 ? [] : Array.from({ length: Math.max(0, n - 1) }, (_, k) => this.order[(i + k + 1) % this.order.length]); }
  // ---- looking
  see(name) { const o = this.pieces.get(name || this.meName); if (o) { this.who = o.p.name; this.pan = { x: 0, z: 0 }; this.far(false); } }
  far(on) { this.want.far = on; this.want.dist = on ? 58 : 11.4; this.want.tilt = on ? 60 : 38; this.pan = { x: 0, z: 0 }; }
  resize() { const w = innerWidth, h = innerHeight; this.r.setSize(w, h, false); this.cam.aspect = w / h; this.phone = w < 821; }
  frame() {
    const dt = Math.min(.05, this.clock.getDelta()), L = this.look, W = this.want;
    for (const o of this.pieces.values()) {
      if (!o.queue.length) { o.g.position.y = .135; continue; }
      const [x, z] = o.queue[0], p = o.g.position, dx = x - p.x, dz = -z - p.z, d = Math.hypot(dx, dz), step = dt * (o.queue.length > 1 ? 6.5 : 4.5);
      if (d <= step) { p.x = x; p.z = -z; o.queue.shift(); } else { p.x += dx / d * step; p.z += dz / d * step; p.y = .135 + Math.abs(Math.sin((p.x + p.z) * 3)) * .1; }
    }
    const me = this.pieces.get(this.who || this.meName), k = 1 - Math.exp(-dt * 6);
    W.x = W.far ? 0 : (me ? me.g.position.x : 0) + this.pan.x; W.z = W.far ? -.35 : (me ? -me.g.position.z : 0) + this.pan.z;
    for (const f of ["x", "z", "dist", "tilt"]) L[f] += (W[f] - L[f]) * k;
    // the field of view is given across the screen; the free part of the screen is what the panels leave
    const w = innerWidth, h = innerHeight, P = this.pad, fw = Math.max(200, w - P.left - P.right), fh = Math.max(160, h - P.top - P.bottom);
    const fov = 46 * Math.PI / 180, across = this.phone && !W.far ? w / 700 : 1, dist = W.far ? L.dist * Math.max(1, w / fw * .98, (h / w) * (w / fh) * .42) : L.dist * Math.max(.62, across);
    this.cam.fov = 2 * Math.atan(Math.tan(fov / 2) / this.cam.aspect) * 180 / Math.PI;
    const a = L.tilt * Math.PI / 180; this.cam.position.set(L.x, dist * Math.sin(a) + .6, -L.z + dist * Math.cos(a)); this.cam.lookAt(L.x, .6, -L.z);
    this.cam.setViewOffset(w, h, (P.right - P.left) / 2, (P.bottom - P.top) / 2, w, h); this.cam.updateProjectionMatrix();
    for (const m of this.stands) m.quaternion.copy(this.cam.quaternion);
    const big = L.dist > 30 ? 3.2 : 1; for (const o of this.pieces.values()) { o.s.scale.set(.36 * big * o.s.material.map.image.width / 74, .36 * big, 1); o.s.position.y = 2.02 + (big - 1) * .35; }
    // a name tag stays whole and inside the board, also when its figure stands at the edge
    this.cam.updateMatrixWorld(); const v = new THREE.Vector3(), up = h / (2 * Math.tan(this.cam.fov * Math.PI / 360));
    for (const o of this.pieces.values()) {
      const s = o.s, k = up / v.copy(o.g.position).applyMatrix4(this.cam.matrixWorldInverse).z * -1, tw = s.scale.x * k / 2 + 4, th = s.scale.y * k / 2 + 4;
      v.copy(o.g.position).project(this.cam); s.visible = Math.abs(v.x) < 1 && Math.abs(v.y) < 1.1;
      v.set(o.g.position.x, o.g.position.y + s.position.y, o.g.position.z).project(this.cam);
      const px = (v.x + 1) / 2 * w, py = (1 - v.y) / 2 * h, cx = Math.max(tw, Math.min(w - tw, px)), cy = Math.max(P.top + th, Math.min(h - P.bottom - th, py));
      s.position.x = s.position.z = 0;
      if (cx !== px || cy !== py) { v.x = cx / w * 2 - 1; v.y = 1 - cy / h * 2; v.unproject(this.cam); s.position.copy(v.sub(o.g.position)); }
    }
    this.r.render(this.scene, this.cam);
  }
  input() {
    const c = this.canvas, on = new Map(); let moved = 0, gap = 0;
    c.addEventListener("pointerdown", (e) => { c.setPointerCapture(e.pointerId); on.set(e.pointerId, e); moved = 0; gap = 0; });
    c.addEventListener("pointermove", (e) => {
      const b = on.get(e.pointerId); if (!b) return;
      if (on.size === 1 && !this.want.far) { const s = this.look.dist / innerWidth * .9; this.pan.x = Math.max(-40, Math.min(40, this.pan.x - (e.clientX - b.clientX) * s)); this.pan.z = Math.max(-26, Math.min(26, this.pan.z + (e.clientY - b.clientY) * s * 1.4)); moved += Math.abs(e.clientX - b.clientX) + Math.abs(e.clientY - b.clientY); }
      on.set(e.pointerId, e);
      if (on.size === 2) { const [p, q] = [...on.values()], g = Math.hypot(p.clientX - q.clientX, p.clientY - q.clientY); if (gap) this.zoom(gap / g); gap = g; moved = 99; }
    });
    const up = (e) => { if (on.has(e.pointerId) && moved < 6 && e.type === "pointerup") this.pick(e); on.delete(e.pointerId); gap = 0; };
    c.addEventListener("pointerup", up); c.addEventListener("pointercancel", up);
    c.addEventListener("wheel", (e) => { e.preventDefault(); this.zoom(Math.exp(e.deltaY * .001)); }, { passive: false });
  }
  zoom(f) { this.want.far = false; this.want.dist = Math.max(7, Math.min(58, this.want.dist * f)); this.want.tilt = 38 + (this.want.dist - 11.4) / 46.6 * 22; }
  pick(e) { const r = new THREE.Raycaster(); r.setFromCamera(new THREE.Vector2(e.clientX / innerWidth * 2 - 1, 1 - e.clientY / innerHeight * 2), this.cam); const h = r.intersectObjects(this.tiles)[0]; if (h) this.onPick(h.object.userData.idx); }
}
