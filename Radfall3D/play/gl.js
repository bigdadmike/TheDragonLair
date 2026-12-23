// gl.js: the page's only job is to draw what the game hands it. Meshes, a matrix for each, a tint, an order. No rule, no layout, no text is decided here.
// The game's own view files run in Python (see shim/websg.py) and send a short list of things to do before every picture.
import * as THREE from "./vendor/three.module.js";

THREE.ColorManagement.enabled = false;                       // the PC game's colours are plain numbers; so are these

export class Stage {
  constructor(canvas, artBase, shimBase) {
    this.canvas = canvas; this.art = artBase; this.shim = shimBase;
    this.r = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: false, powerPreference: "high-performance" });
    this.r.outputColorSpace = THREE.LinearSRGBColorSpace; this.r.autoClear = false; this.r.sortObjects = true;
    this.world = new THREE.Scene(); this.glass = new THREE.Scene();
    for (const s of [this.world, this.glass]) { s.matrixAutoUpdate = false; s.matrixWorldAutoUpdate = false; }
    this.eye = this.cam(); this.flat = this.cam();
    this.m = new Map(); this.tex = new Map(); this.paint = new Map(); this.sky = new THREE.Color(0.13, 0.10, 0.09);
    this.sounds = new Map(); this.onSound = null; this.onFull = null; this.aniso = Math.min(4, this.r.capabilities.getMaxAnisotropy());
    this.waiting = 0; this.clones = new Set(); this.late = new Set();
  }
  cam() { const c = new THREE.Camera(); c.matrixAutoUpdate = false; c.matrixWorldAutoUpdate = false; return c; }
  size(w, h, ratio) { this.r.setPixelRatio(ratio || 1); this.r.setSize(w, h, false); }

  texture(key, clamp) {
    const id = key + (clamp ? "|c" : "|r");
    let t = this.tex.get(id);
    if (t) return t;
    const set = (x) => { x.colorSpace = THREE.NoColorSpace; x.wrapS = x.wrapT = clamp ? THREE.ClampToEdgeWrapping : THREE.RepeatWrapping; x.anisotropy = this.aniso; x.generateMipmaps = true; x.minFilter = THREE.LinearMipmapLinearFilter; x.magFilter = THREE.LinearFilter; return x; };
    if (key[0] === "@" && key !== "@font") {
      t = set(new THREE.CanvasTexture(this.painted(key))); t.needsUpdate = true;
    } else {
      t = set(new THREE.Texture()); t.userData.loading = true; this.waiting++;
      const im = new Image();
      im.onload = () => { t.image = this.fit(im); t.userData.loading = false; t.needsUpdate = true; this.waiting--; };
      im.onerror = () => { this.waiting--; console.warn("no picture", key); };
      im.src = (key === "@font" ? this.shim + "font.png" : this.art + key) + (this.stamp || "");
    }
    this.tex.set(id, t);
    return t;
  }
  fit(im) {                                                  // the PC game shrinks anything over 1024 a side; so does this
    const k = Math.min(1, 1024 / Math.max(im.naturalWidth, im.naturalHeight));
    if (k >= 1) return im;
    const c = document.createElement("canvas"); c.width = Math.round(im.naturalWidth * k); c.height = Math.round(im.naturalHeight * k);
    const g = c.getContext("2d"); g.imageSmoothingQuality = "high"; g.drawImage(im, 0, 0, c.width, c.height); return c;
  }
  painted(key) {
    const p = this.paint.get(key), c = document.createElement("canvas");
    c.width = p ? p.size[0] : 4; c.height = p ? p.size[1] : 4;
    const g = c.getContext("2d"), css = (f) => `rgba(${f[0]},${f[1]},${f[2]},${(f.length > 3 ? f[3] : 255) / 255})`;
    for (const o of (p ? p.ops : [])) {
      if (o[0] === "raw") { g.putImageData(new ImageData(new Uint8ClampedArray(o[1].buffer ? o[1].buffer.slice(o[1].byteOffset, o[1].byteOffset + o[1].byteLength) : o[1]), c.width, c.height), 0, 0); continue; }
      g.fillStyle = css(o[o.length - 1]);
      if (o[0] === "fill") g.fillRect(0, 0, c.width, c.height);
      else if (o[0] === "rect") g.fillRect(o[1][0], o[1][1], o[1][2] - o[1][0], o[1][3] - o[1][1]);
      else if (o[0] === "ellipse") { const b = o[1]; g.beginPath(); g.ellipse((b[0] + b[2]) / 2, (b[1] + b[3]) / 2, (b[2] - b[0]) / 2, (b[3] - b[1]) / 2, 0, 0, Math.PI * 2); g.fill(); }
      else if (o[0] === "polygon") { g.beginPath(); o[1].forEach((q, i) => (i ? g.lineTo(q[0], q[1]) : g.moveTo(q[0], q[1]))); g.closePath(); g.fill(); }
    }
    return c;
  }

  material(e) {
    const [key, tr, dt, dw, cull, region, clamp] = e.look;
    const ui = region === "ui";
    const mk = (blend, test, write) => {
      const m = new THREE.MeshBasicMaterial({ vertexColors: true, side: cull === 2 ? THREE.BackSide : cull === 1 ? THREE.FrontSide : THREE.DoubleSide, transparent: blend || ui, alphaTest: test, depthTest: !!dt, depthWrite: write, toneMapped: false, fog: false });
      if (key) { let t = this.texture(key, clamp); if (e.texxf && (e.texxf[0] || e.texxf[1] || e.texxf[2] !== 1 || e.texxf[3] !== 1)) { if (!e.ownTex || e.ownTex.source !== t.source) { e.ownTex = t.clone(); e.ownTex.userData = { of: t, done: !t.userData.loading }; e.ownTex.needsUpdate = !t.userData.loading; this.clones.add(e.ownTex); } t = e.ownTex; t.offset.set(e.texxf[0], e.texxf[1]); t.repeat.set(e.texxf[2], e.texxf[3]); } m.map = t; }
      return m;
    };
    if (tr === 2 && !ui) return [mk(false, 0.5, !!dw), mk(true, 0.004, false)];   // Panda's "dual": the solid part first, with depth; then the soft edge over it
    return [mk(tr !== 0, tr !== 0 ? 0.004 : 0, !!dw)];
  }
  dress(e) {
    const scene = e.look[5] === "ui" ? this.glass : this.world;
    for (const o of e.obj) { o.parent && o.parent.remove(o); o.material.dispose(); }
    e.obj = this.material(e).map((mat) => { const o = new THREE.Mesh(e.geo, mat); o.matrixAutoUpdate = false; o.matrixWorldAutoUpdate = false; o.frustumCulled = false; scene.add(o); return o; });
    e.ui = e.look[5] === "ui";
    this.paintAll(e);
  }
  paintAll(e) {
    for (const o of e.obj) {
      if (e.mat) { o.matrix.fromArray(e.mat); o.matrixWorld.fromArray(e.mat); }
      o.visible = e.vis !== 0 && !(o.material.map && (o.material.map.userData.of || o.material.map).userData.loading);
      if (!o.visible && e.vis !== 0) this.late.add(e);
      const cs = e.tint ? e.tint[0] : [1, 1, 1, 1], col = e.tint ? e.tint[1] : null, m = o.material;
      if (col) { if (m.vertexColors) { m.vertexColors = false; m.needsUpdate = true; } m.color.setRGB(cs[0] * col[0], cs[1] * col[1], cs[2] * col[2]); m.opacity = cs[3] * col[3]; }
      else { if (!m.vertexColors) { m.vertexColors = true; m.needsUpdate = true; } m.color.setRGB(cs[0], cs[1], cs[2]); m.opacity = cs[3]; }
      o.renderOrder = e.ui ? (e.order || 0) : 0;
    }
  }

  apply(ops) {
    for (const op of ops) {
      const k = op[0];
      if (k === "geom") {
        const g = new THREE.BufferGeometry(), f = (a) => (a instanceof Float32Array ? a : new Float32Array(a));
        g.setAttribute("position", new THREE.BufferAttribute(f(op[2]), 3)); g.setAttribute("color", new THREE.BufferAttribute(f(op[3]), 4)); g.setAttribute("uv", new THREE.BufferAttribute(f(op[4]), 2));
        g.setIndex(new THREE.BufferAttribute(op[5] instanceof Uint32Array ? op[5] : new Uint32Array(op[5]), 1));
        this.m.set(op[1], { id: op[1], geo: g, obj: [], look: ["", 0, true, true, null, "3d", false], vis: 1 });
        continue;
      }
      if (k === "cam") { this.view(op[1], op[2], op[3]); continue; }
      if (k === "sky") { this.sky.setRGB(op[1][0], op[1][1], op[1][2]); continue; }
      if (k === "paint") { this.paint.set(op[1], { size: op[2], ops: op[3] }); continue; }
      if (k === "order") { const a = op[1]; for (let i = 0; i < a.length; i += 2) { const e = this.m.get(a[i]); if (e) { e.order = a[i + 1]; if (e.ui) for (const o of e.obj) o.renderOrder = e.order; } } continue; }
      if (k[0] === "s" && k !== "sky") { this.onSound && this.onSound(op); continue; }
      if (k === "full") { this.onFull && this.onFull(op[1]); continue; }
      if (k === "quit") { this.onQuit && this.onQuit(); continue; }
      const e = this.m.get(op[1]);
      if (!e) continue;
      if (k === "mat") { e.mat = op[2]; for (const o of e.obj) { o.matrix.fromArray(e.mat); o.matrixWorld.fromArray(e.mat); } }
      else if (k === "tint") { e.tint = [op[2], op[3]]; this.paintAll(e); }
      else if (k === "vis") { e.vis = op[2]; this.paintAll(e); }
      else if (k === "look") { e.look = op[2]; this.dress(e); }
      else if (k === "texxf") { e.texxf = op[2]; if (e.obj.length) this.dress(e); }
      else if (k === "del") { for (const o of e.obj) { o.parent && o.parent.remove(o); o.material.dispose(); } e.geo.dispose(); if (e.ownTex) { this.clones.delete(e.ownTex); e.ownTex.dispose(); } this.m.delete(op[1]); }
    }
  }
  view(v, p, aspect) {
    const c = this.eye;
    c.matrixWorldInverse.fromArray(v); c.matrixWorld.copy(c.matrixWorldInverse).invert(); c.projectionMatrix.fromArray(p); c.projectionMatrixInverse.copy(c.projectionMatrix).invert();
    const u = this.flat;
    u.projectionMatrix.set(2 / aspect, 0, 0, 0, 0, 2, 0, 0, 0, 0, 0.001, 0, 0, 0, 0, 1); u.projectionMatrixInverse.copy(u.projectionMatrix).invert();
  }
  draw() {
    for (const t of this.clones) if (!t.userData.done && !t.userData.of.userData.loading) { t.userData.done = true; t.needsUpdate = true; }
    if (this.late.size) { const l = [...this.late]; this.late.clear(); for (const e of l) if (this.m.has(e.id)) this.paintAll(e); }
    const r = this.r;
    r.setClearColor(this.sky, 1); r.clear(true, true, true);
    r.render(this.world, this.eye); r.clearDepth(); r.render(this.glass, this.flat);
  }
}
