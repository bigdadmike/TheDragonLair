// stage.js: the 3D table (GEM-368). It draws what the snapshot says and plays what moved; it decides nothing.
// Sets: chart (the main view), dock, diorama (scenes, creation, the galley), space (hails, the mark, the Engagement).
import * as THREE from "./vendor/three.module.js";
import * as art from "./art.js";

const V = (x, y, z) => new THREE.Vector3(x, y, z);
const COL = { amber: 0xf0a83a, cyan: 0x54c6e0, red: 0xe0503a, bone: 0xe6dcc4, ink: 0x0a0c12, navy: 0x122038, rust: 0x9c5530, dim: 0x5f6b80 };
const FACTION = { CH: 0x9fb4d9, VA: 0xe07a5f, HA: 0xf2c14e, SA: 0xb392f0, OS: 0x6fd3ff, DO: 0xc9a26b, CV: 0x7bdcb5, RW: 0xff5d5d, LL: 0xff944d, FH: 0xb8e986, "-": 0x8b93a8 };
const ease = (t) => t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
const out3 = (t) => 1 - Math.pow(1 - t, 3);
const hash = (n) => { const x = Math.sin(n * 127.1 + 31.7) * 43758.5453; return x - Math.floor(x); };

export class Stage {
  constructor(canvas, labels, on) {
    this.canvas = canvas; this.labels = labels; this.on = on;             // on.world(id) on.contact(key) on.hover(id) on.die()
    this.set = ""; this.snap = null; this.tweens = []; this.live = []; this.tags = []; this.pick = []; this.mouse = new THREE.Vector2(9, 9); this.sway = new THREE.Vector2();
    this.calm = false; this.quality = "high"; this.texs = new Map(); this.sel = null; this.hot = null; this.busyN = 0;
    this.renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: "high-performance" });
    this.renderer.shadowMap.enabled = true; this.renderer.shadowMap.type = THREE.PCFShadowMap;
    this.renderer.setClearColor(0x05070c, 1);
    this.scene = new THREE.Scene(); this.scene.fog = new THREE.Fog(0x05070c, 16, 46);
    this.camera = new THREE.PerspectiveCamera(34, 2, 0.1, 200);
    this.eye = V(0, 9, 13); this.at = V(0, 0, 0); this.eyeTo = this.eye.clone(); this.atTo = this.at.clone();
    this._lights(); this._post(); this._die();
    this.root = new THREE.Group(); this.scene.add(this.root);
    this.ray = new THREE.Raycaster(); this.clock = { last: performance.now(), getDelta() { const n = performance.now(), d = (n - this.last) / 1000; this.last = n; return d; } }; this.t = 0;
    canvas.addEventListener("pointermove", (e) => { const r = canvas.getBoundingClientRect(); this.mouse.set(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1); this._hover(); });
    canvas.addEventListener("pointerleave", () => { this.mouse.set(9, 9); this._hover(); });
    canvas.addEventListener("click", () => this._click()); canvas.addEventListener("wheel", (e) => { if (this.set !== "chart") return; e.preventDefault(); this.zoomBy(e.deltaY < 0 ? 0.12 : -0.12); }, { passive: false });
    new ResizeObserver(() => this.resize()).observe(canvas.parentElement);
    this.resize(); this._loop = this._loop.bind(this); requestAnimationFrame(this._loop);
  }

  // ---------------------------------------------------------------- light, finish
  _lights() {
    this.hemi = new THREE.HemisphereLight(0x5a6c90, 0x120c08, 0.75); this.scene.add(this.hemi);
    this.key = new THREE.SpotLight(0xffdba6, 260, 60, 0.62, 0.7, 1.7); this.key.position.set(-6, 13, 8);
    this.key.castShadow = true; this.key.shadow.mapSize.set(1024, 1024); this.key.shadow.bias = -0.0008; this.key.shadow.radius = 3; this.key.shadow.camera.near = 3; this.key.shadow.camera.far = 40;
    this.scene.add(this.key, this.key.target);
    this.rim = new THREE.DirectionalLight(0x4f8fd0, 1.1); this.rim.position.set(8, 7, -9); this.scene.add(this.rim);
    this.fill = new THREE.PointLight(0xf0a83a, 0, 14, 1.8); this.fill.position.set(3, 3, 4); this.scene.add(this.fill);
  }

  _post() {
    this.rt = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, samples: 4 });
    this.postMat = new THREE.ShaderMaterial({
      uniforms: { t: { value: this.rt.texture }, res: { value: new THREE.Vector2(1, 1) }, time: { value: 0 }, ink: { value: 1 }, flash: { value: 0 }, flashCol: { value: new THREE.Color(1, 0.8, 0.5) }, fade: { value: 1 } },
      vertexShader: "varying vec2 u; void main(){u=uv;gl_Position=vec4(position.xy,0.,1.);}",
      fragmentShader: `
        varying vec2 u; uniform sampler2D t; uniform vec2 res; uniform float time,ink,flash,fade; uniform vec3 flashCol;
        vec3 aces(vec3 x){return clamp((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14),0.,1.);}
        vec3 srgb(vec3 c){return mix(c*12.92,1.055*pow(max(c,vec3(1e-5)),vec3(1./2.4))-.055,step(.0031308,c));}
        float h(vec2 p){return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453);}
        void main(){
          vec3 c=texture2D(t,u).rgb;
          vec2 p=1.3/res; vec3 b=vec3(0.);                                     // a small warm bloom from the lamps and the drive
          for(int i=0;i<8;i++){float a=float(i)*.785; vec2 d=vec2(cos(a),sin(a)); b+=max(texture2D(t,u+d*p*5.).rgb-1.05,0.)+max(texture2D(t,u+d*p*12.).rgb-1.05,0.);}
          c+=b*.09; c=aces(c*1.02);
          float l=dot(c,vec3(.3,.59,.11));
          vec2 q=mat2(.707,-.707,.707,.707)*(u*res/3.6); float dot_=length(fract(q)-.5);   // halftone lives in the half-shadows only
          float sh=smoothstep(.02,.10,l)*(1.-smoothstep(.10,.26,l));
          c*=1.-ink*.30*sh*smoothstep(.36,.30,dot_);
          vec2 v=u-.5; c*=1.-dot(v,v)*.85;
          c=mix(c,flashCol,flash*.75);
          c=srgb(c)*fade; c+=(h(u*res+fract(time)*91.)-.5)*.022;
          gl_FragColor=vec4(c,1.);
        }` });
    this.postScene = new THREE.Scene(); this.postCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
    const q = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), this.postMat); q.frustumCulled = false; this.postScene.add(q);
  }

  setQuality(q) { this.quality = q; this.renderer.shadowMap.enabled = q !== "low"; this.postMat.uniforms.ink.value = q === "low" ? 0 : 1; this.scene.traverse((o) => { if (o.material) [].concat(o.material).forEach((m) => (m.needsUpdate = true)); }); this.resize(); }

  full(on) { this.wide = on; document.body.append(this.canvas); if (!on) document.getElementById("stage").prepend(this.canvas); this.canvas.style.cssText = on ? "position:fixed;inset:0;z-index:5" : ""; this.resize(); }

  resize() {
    const el = this.canvas.parentElement, w = Math.max(2, el.clientWidth), h = Math.max(2, el.clientHeight);
    const low = this.quality === "low", pr = low ? Math.min(1, 1280 / w) : Math.min(2, window.devicePixelRatio || 1); if (this.rt.samples !== (low ? 0 : 4)) { this.rt.dispose(); this.rt.samples = low ? 0 : 4; }
    this.renderer.setPixelRatio(pr); this.renderer.setSize(w, h, false); this.W = w; this.H = h;
    this.rt.setSize(Math.round(w * pr), Math.round(h * pr)); this.postMat.uniforms.res.value.set(w * pr, h * pr);
    this.camera.aspect = w / h; this.camera.updateProjectionMatrix();
  }

  // ---------------------------------------------------------------- pictures and materials
  tex(url, make) {
    if (this.texs.has(url)) return this.texs.get(url);
    const t = make ? make() : new THREE.TextureLoader().load(url, () => { }, undefined, () => { t.missing = true; (t.onMissing || []).forEach((f) => f()); });
    t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; this.texs.set(url, t); return t;
  }
  canvasTex(key, w, h, draw) {
    return this.tex("canvas:" + key, () => { const c = document.createElement("canvas"); c.width = w; c.height = h; draw(c.getContext("2d"), w, h); return new THREE.CanvasTexture(c); });
  }
  plate(kind) {                                                            // riveted deck, dark felt, brass: inked, not photographed
    return this.canvasTex("plate-" + kind, 1024, 1024, (g, w, h) => {
      const base = { deck: "#2a2f36", table: "#1c1613", brass: "#6d5230", wall: "#39342c" }[kind] || "#2a2f36";
      g.fillStyle = base; g.fillRect(0, 0, w, h);
      for (let i = 0; i < 2600; i++) { const a = hash(i) * 0.11; g.fillStyle = hash(i + 9) > 0.5 ? `rgba(255,240,210,${a * 0.5})` : `rgba(0,0,0,${a * 1.8})`; g.fillRect(hash(i * 3) * w, hash(i * 7) * h, 2 + hash(i * 5) * 46, 1 + hash(i * 11) * 2.4); }
      if (kind === "table") { for (let i = 0; i < 9; i++) { g.fillStyle = `rgba(0,0,0,${0.35 + hash(i) * 0.25})`; g.fillRect(0, i * h / 8 - 2, w, 4); } return; }
      const n = 4, s = w / n;
      for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
        g.strokeStyle = "rgba(0,0,0,.75)"; g.lineWidth = 7; g.strokeRect(x * s, y * s, s, s); g.strokeStyle = "rgba(255,235,200,.10)"; g.lineWidth = 2; g.strokeRect(x * s + 6, y * s + 6, s - 12, s - 12);
        if (hash(x * 7 + y) > 0.55) { const r = g.createRadialGradient(x * s + s * hash(x + y), y * s + s * 0.6, 4, x * s + s * 0.5, y * s + s * 0.5, s * 0.6); r.addColorStop(0, "rgba(150,78,38,.42)"); r.addColorStop(1, "rgba(150,78,38,0)"); g.fillStyle = r; g.fillRect(x * s, y * s, s, s); }
        for (let k = 0; k < 5; k++) for (const [rx, ry] of [[k / 4, 0], [k / 4, 1], [0, k / 4], [1, k / 4]]) { const cx = x * s + 18 + rx * (s - 36), cy = y * s + 18 + ry * (s - 36); g.fillStyle = "rgba(0,0,0,.8)"; g.beginPath(); g.arc(cx, cy, 5.5, 0, 7); g.fill(); g.fillStyle = "rgba(255,235,205,.30)"; g.beginPath(); g.arc(cx - 1.5, cy - 1.5, 2.4, 0, 7); g.fill(); }
      }
    });
  }
  mat(o) { return new THREE.MeshStandardMaterial({ roughness: 0.85, metalness: 0.1, ...o }); }
  mesh(geo, mat, x = 0, y = 0, z = 0, sh = 3) { const m = new THREE.Mesh(geo, mat); m.position.set(x, y, z); m.castShadow = !!(sh & 1); m.receiveShadow = !!(sh & 2); return m; }

  // ---------------------------------------------------------------- a standee: a die-cut picture in a slotted base
  standee(pic, o = {}) {
    const g = new THREE.Group(), ship = o.ship, H = o.h || (ship ? 1.7 : 2.5), W = ship ? H * 1.5 : H * 512 / 768, col = o.col ?? COL.bone;
    const card = new THREE.Group(); g.add(card); g.card = card; g.userData.h = H;
    const lift = o.lift ?? (ship ? 0.5 : 0.05);
    const baseR = o.r || (ship ? Math.max(0.55, W * 0.24) : 0.56);
    if (!o.noBase) {
      g.add(this.mesh(new THREE.CylinderGeometry(baseR, baseR * 1.08, 0.09, 40), this.mat({ color: 0x14161c, roughness: 0.45, metalness: 0.4 }), 0, 0.045, 0));
      const ring = this.mesh(new THREE.TorusGeometry(baseR * 0.93, 0.022, 8, 56), new THREE.MeshStandardMaterial({ color: col, emissive: col, emissiveIntensity: 1.1 }), 0, 0.094, 0, 0); ring.rotation.x = Math.PI / 2; g.add(ring); g.ring = ring;
      if (ship && lift > 0.1) { const rod = lift + H * 0.3; g.add(this.mesh(new THREE.CylinderGeometry(0.025, 0.035, rod, 10), this.mat({ color: 0x9aa3b2, metalness: 0.7, roughness: 0.3 }), 0, rod / 2 + 0.05, -0.09)); }
    }
    const pawn = () => { if (card.children.length && card.userData.pawn) return; card.clear(); card.userData.pawn = true; card.add(ship ? this._pawnShip(H, col) : this._pawn(H, col)); };
    if (!pic || pic === "pawn" || !art.standee(pic)) { pawn(); card.position.y = lift; return this._tagPick(g, o); }
    const url = art.standee(pic), t = this.tex(url);
    const geo = new THREE.PlaneGeometry(W, H); geo.translate(0, H / 2, 0);
    if (o.flip) { const uv = geo.attributes.uv; for (let i = 0; i < uv.count; i++) uv.setX(i, 1 - uv.getX(i)); }
    const front = new THREE.MeshStandardMaterial({ map: t, emissiveMap: t, emissive: 0xffffff, emissiveIntensity: o.glow ?? 0.5, alphaTest: 0.5, roughness: 0.95, side: THREE.FrontSide });
    const edge = new THREE.MeshStandardMaterial({ color: 0x8d8472, alphaMap: null, map: t, alphaTest: 0.5, roughness: 1, side: THREE.DoubleSide });
    edge.onBeforeCompile = (s) => { s.fragmentShader = s.fragmentShader.replace("#include <map_fragment>", "vec4 sm = texture2D(map, vMapUv); diffuseColor = vec4(diffuse * 0.8, sm.a);"); };
    for (let i = 1; i <= 4; i++) { const m = new THREE.Mesh(geo, edge); m.position.z = -0.011 * i; card.add(m); }
    const f = new THREE.Mesh(geo, front); f.castShadow = true; f.receiveShadow = false;
    f.customDepthMaterial = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, map: t, alphaTest: 0.5, side: THREE.DoubleSide });
    f.material.shadowSide = THREE.DoubleSide; card.add(f); g.front = f; card.position.y = lift;
    if (t.missing) pawn(); else (t.onMissing = t.onMissing || []).push(pawn);
    return this._tagPick(g, o);
  }
  _tagPick(g, o) { if (o.pick) { g.userData.pick = o.pick; const b = this.mesh(new THREE.BoxGeometry(o.ship ? 2.2 : 1.3, g.userData.h + 0.4, 0.7), new THREE.MeshBasicMaterial({ visible: false }), 0, g.userData.h / 2, 0, 0); b.userData.pick = o.pick; b.userData.owner = g; g.add(b); this.pick.push(b); } return g; }
  _pawn(H, col) {
    const g = new THREE.Group(), m = this.mat({ color: 0x20242e, roughness: 0.4, metalness: 0.3 });
    const p = [[0.0, 0], [0.34, 0], [0.34, 0.08], [0.24, 0.16], [0.15, 0.45], [0.12, 0.66], [0.2, 0.7], [0.12, 0.74], [0.0, 0.76]].map(([x, y]) => new THREE.Vector2(x * H * 0.5, y * H * 0.8));
    g.add(this.mesh(new THREE.LatheGeometry(p, 36), m)); g.add(this.mesh(new THREE.SphereGeometry(H * 0.115, 28, 20), m, 0, H * 0.69, 0));
    const r = this.mesh(new THREE.TorusGeometry(H * 0.1, 0.018, 8, 36), new THREE.MeshStandardMaterial({ color: col, emissive: col, emissiveIntensity: 1 }), 0, H * 0.56, 0, 0); r.rotation.x = Math.PI / 2; g.add(r); return g;
  }
  _pawnShip(H, col) { const g = new THREE.Group(), m = this.mat({ color: 0x232833, roughness: 0.4, metalness: 0.4 }); const b = this.mesh(new THREE.CapsuleGeometry(H * 0.18, H * 0.7, 6, 16), m, 0, H * 0.45, 0); b.rotation.z = Math.PI / 2; g.add(b); const r = this.mesh(new THREE.TorusGeometry(H * 0.19, 0.02, 8, 30), new THREE.MeshStandardMaterial({ color: col, emissive: col, emissiveIntensity: 1 }), 0, H * 0.45, 0, 0); r.rotation.y = Math.PI / 2; g.add(r); return g; }

  // ---------------------------------------------------------------- labels: words that belong to a thing on the table
  tag(text, obj, dy = 0, cls = "", sub = "") {
    const d = document.createElement("div"); d.className = "tag " + cls; d.innerHTML = ""; const b = document.createElement("b"); b.textContent = text ? text[0].toUpperCase() + text.slice(1) : ""; d.append(b);
    if (sub) { const s = document.createElement("span"); s.textContent = sub; d.append(s); }
    d.style.transform = "translate(-999px,-999px)"; this.labels.append(d); const t = { d, obj, dy }; this.tags.push(t); return t;
  }
  _tags() {
    if (this.set === "chart") return this._mapTags(); const p = V(0, 0, 0);
    for (const t of this.tags) {
      if (t.obj.isObject3D) { t.obj.getWorldPosition(p); } else p.copy(t.obj);
      p.y += t.dy; p.project(this.camera);
      const hide = p.z > 1 || t.hide || Math.abs(p.x) > 1.15; t.d.style.display = hide ? "none" : "";
      if (t.cls !== t.d.className || t.hw < 6) { t.cls = t.d.className; t.hw = t.d.offsetWidth / 2 + 4; } const hw = t.hw;          // a name never leaves the picture
      if (!hide) t.d.style.transform = `translate(-50%,-100%) translate(${Math.max(hw, Math.min(this.W - hw, (p.x + 1) / 2 * this.W)).toFixed(1)}px,${((1 - p.y) / 2 * this.H).toFixed(1)}px)`;
    }
  }
  _mapTags() {                                                             // the chart's names: nearest business first; a name with no room above goes below, then beside, then waits
    const p = V(0, 0, 0), rank = (t) => { const c = t.d.classList; return t.top || c.contains("folk") ? 0 : c.contains("picked") ? 1 : c.contains("here") ? 2 : c.contains("near") ? 3 : c.contains("target") ? 4 : 5; }, put = [], at = (o, dy) => { if (o.isObject3D) o.getWorldPosition(p); else p.copy(o); p.y += dy; p.project(this.camera); return [(p.x + 1) / 2 * this.W, (1 - p.y) / 2 * this.H, p.z]; };
    const list = this.tags.filter((t) => { if (t.hide) t.d.style.display = "none"; return !t.hide; }).sort((a, b) => rank(a) - rank(b));
    for (const t of list) {
      if (!t.w || t.cls !== t.d.className) { t.d.style.display = ""; t.w = t.d.offsetWidth; t.h = t.d.offsetHeight; t.cls = t.d.className; } const [x, y, z] = at(t.obj, t.dy), [, y0] = at(t.obj, 0), w = t.w, h = t.h; let spot = null;
      if (z < 1 && x > -40 && x < this.W + 40) for (const [a, b] of t.top || rank(t) === 0 ? [[x - w / 2, y - h]] : [[x - w / 2, y - h], [x - w / 2, y0 + 12], [x + 18, (y + y0) / 2 - h / 2], [x - w - 18, (y + y0) / 2 - h / 2]]) { if (rank(t) && (a < 2 || a + w > this.W - 2 || b < 2 || b + h > this.H - 2)) continue; if (put.every((q) => a + w + 3 < q[0] || a > q[2] + 3 || b + h + 2 < q[1] || b > q[3] + 2)) { spot = [a, b]; break; } }
      if (!spot) { t.d.style.display = "none"; continue; } put.push([spot[0], spot[1], spot[0] + w, spot[1] + h]); t.d.style.display = ""; t.d.style.transform = `translate(${spot[0].toFixed(1)}px,${spot[1].toFixed(1)}px)`;
    }
  }
  pop(text, pos, cls = "") { const t = this.tag(text, pos.clone(), 0, "pop " + cls); setTimeout(() => { t.d.remove(); this.tags = this.tags.filter((x) => x !== t); }, 1300); }

  // ---------------------------------------------------------------- time
  tween(ms, f, e = ease) { if (this.calm) ms = Math.min(ms, 260); if (this.slow) ms *= this.slow; return new Promise((res) => { this.tweens.push({ t0: performance.now(), ms, f, e, res }); }); }
  wait(ms) { return this.tween(ms, () => { }); }
  skip() { for (const w of this.tweens) w.ms = Math.min(w.ms, 60); }
  look(eye, at, now) { this.eyeTo.copy(eye); this.atTo.copy(at); if (now || this.calm) { this.eye.copy(eye); this.at.copy(at); } }

  clear() {
    this.root.traverse((o) => { if (o.geometry) o.geometry.dispose(); }); this.scene.remove(this.root); this.root = new THREE.Group(); this.scene.add(this.root);
    this.labels.replaceChildren(); this.tags = []; this.live = []; this.pick = []; this.fill.intensity = 0; this.ships = {}; this.nodes = {}; this.scene.fog.near = 16; this.scene.fog.far = 46; this.hot = null;
  }

  _loop() {
    requestAnimationFrame(this._loop);
    document.body.classList.toggle("dieup", this.die.visible);
    const dt = Math.min(0.05, this.clock.getDelta()); this.t += dt;
    const now = performance.now();
    for (const w of [...this.tweens]) { const k = Math.min(1, (now - w.t0) / Math.max(1, w.ms)); w.f(w.e(k), k); if (k >= 1) { this.tweens.splice(this.tweens.indexOf(w), 1); w.res(); } }
    if (document.hidden || this.covered) return;                          // nothing is drawn under a film or a loading card
    const k = 1 - Math.pow(0.02, dt); this.eye.lerp(this.eyeTo, k); this.at.lerp(this.atTo, k);
    if (Math.abs(this.mouse.x) <= 1 && !this.calm) this.sway.lerp(this.mouse, dt * 2); else this.sway.multiplyScalar(1 - dt);
    const sh = this.shake || 0; this.shake = Math.max(0, sh - dt * 1.6);
    this.camera.position.set(this.eye.x + this.sway.x * 0.55 + (Math.random() - 0.5) * sh, this.eye.y + this.sway.y * 0.3 + (Math.random() - 0.5) * sh, this.eye.z); this.camera.lookAt(this.at);
    if (!this.calm) for (const f of this.live) f(this.t, dt);
    const u = this.postMat.uniforms; u.time.value = this.t; u.flash.value = Math.max(0, u.flash.value - dt * 3.2);
    this.renderer.setRenderTarget(this.rt); this.renderer.render(this.scene, this.camera); this.renderer.setRenderTarget(null); this.renderer.render(this.postScene, this.postCam);
    this._tags(); this.frames = (this.frames || 0) + 1;
  }
  flash(hex = COL.amber, v = 1) { this.postMat.uniforms.flashCol.value.set(hex); this.postMat.uniforms.flash.value = this.calm ? v * 0.25 : v; }

  // ---------------------------------------------------------------- picking
  _hit() { if (Math.abs(this.mouse.x) > 1) return null; this.ray.setFromCamera(this.mouse, this.camera); const h = this.ray.intersectObjects(this.pick, false)[0]; return h ? h.object : null; }
  _hover() {
    const o = this._hit(), id = o ? o.userData.pick : null;
    if (id === this.hot) return; this.hot = id; this.canvas.style.cursor = id ? "pointer" : "default";
    for (const c of Object.values(this.folk || {})) if (c.tag) c.tag.d.classList.toggle("hot", !!id && id === "contact:" + c.key);
    for (const b of this.pick) if (b.userData.owner && b.userData.owner.ring) b.userData.owner.ring.material.emissiveIntensity = b.userData.pick === id ? 3 : 1.1;
    this.on.hover(id);
  }
  _click() { const o = this._hit(); if (this.dieWaits) return this.on.die(); if (o) this.on.pick(o.userData.pick); }

  // ---------------------------------------------------------------- the sets
  show(snap, view) {
    this.snap = snap; const st = snap.Stage || {}; let want = st.Set; if (want === "dock" && view === "chart") want = "chart"; if (view === "galley") want = "galley";
    let key = want + "|" + (want === "chart" ? "" : want === "dock" ? snap.Dock.Port + st.Still : JSON.stringify([st.Still, st.Cast, st.Foe, st.World, want === "create" ? snap.Captain.Look : ""]));
    const war = snap.Fight || (want === "boarding" && snap.Board); if (war) { const who = war.Foes ? war.Foes[0].Name : "aboard"; if (who !== this.warWho || war.Round < this.warRound) this.warN = (this.warN || 0) + 1; this.warWho = who; this.warRound = war.Round; key += "#" + this.warN; }      // a second fight straight after the first is a new table: its own ships, its own names
    if (key !== this.setKey) { this.setKey = key; this.clear(); this.set = want; (this["set_" + want] || this.set_diorama).call(this, snap, st); this.postMat.uniforms.fade.value = 0; this.tween(420, (e) => (this.postMat.uniforms.fade.value = e)); }
    if (want === "chart") this.fresh_chart(snap); if (want === "dock") this.fresh_dock(snap); if (want === "fight") this.fresh_fight(snap); if (want === "create") this.fresh_create(snap); if (want === "pad3d") this.fresh_pad3d(snap);
  }

  table(w, d, top) {                                                       // the slab every set stands on
    const g = this.root, m = this.mesh(new THREE.BoxGeometry(w, 0.5, d), [0, 0, 1, 0, 0, 0].map((x) => x ? this.mat({ map: top, roughness: 0.9 }) : this.mat({ color: 0x15110e, roughness: 0.6 })), 0, -0.26, 0); g.add(m);
    const brass = this.mat({ map: this.plate("brass"), color: 0xc9a56a, metalness: 0.65, roughness: 0.38 });
    for (const [x, z, a, b] of [[0, d / 2 + 0.09, w + 0.36, 0.18], [0, -d / 2 - 0.09, w + 0.36, 0.18], [w / 2 + 0.09, 0, 0.18, d], [-w / 2 - 0.09, 0, 0.18, d]]) g.add(this.mesh(new THREE.BoxGeometry(a, 0.34, b), brass, x, -0.12, z));
    const floor = this.mesh(new THREE.PlaneGeometry(90, 70), this.mat({ color: 0x0a0b10, roughness: 1 }), 0, -2.6, 0, 2); floor.rotation.x = -Math.PI / 2; g.add(floor);
  }
  panel(still, w, h, x, y, z, ry = 0, o = {}) {                            // a comic panel standing at the back of the table
    const g = new THREE.Group(); g.position.set(x, y, z); g.rotation.y = ry; this.root.add(g);
    g.add(this.mesh(new THREE.BoxGeometry(w + 0.22, h + 0.22, 0.07), this.mat({ color: 0xe0d6bd, roughness: 1 }), 0, 0, -0.05));
    g.add(this.mesh(new THREE.BoxGeometry(w + 0.07, h + 0.07, 0.075), this.mat({ color: 0x07080b, roughness: 1 }), 0, 0, -0.045, 0));
    const t = this.tex(art.scene(still) || art.dark), m = new THREE.MeshStandardMaterial({ map: t, emissiveMap: t, emissive: 0xffffff, emissiveIntensity: o.glow ?? 0.42, roughness: 1 });
    const p = this.mesh(new THREE.PlaneGeometry(w, h), m, 0, 0, 0, 2), fit = () => { const i = t.image; if (!i || !i.width) return; const a = i.width / i.height, b = w / h; const uv = p.geometry.attributes.uv; const sx = a > b ? b / a : 1, sy = a > b ? 1 : a / b, cx = o.cx ?? 0.5, cy = o.cy ?? 0.5; const x0 = (1 - sx) * cx, y0 = (1 - sy) * cy; [[0, 1], [1, 1], [0, 0], [1, 0]].forEach(([a1, b1], k) => uv.setXY(k, x0 + a1 * sx, y0 + b1 * sy)); uv.needsUpdate = true; };
    if (t.image && t.image.width) fit(); else { const im = setInterval(() => { if (t.missing) clearInterval(im); if (t.image && t.image.width) { clearInterval(im); fit(); } }, 40); }
    g.add(p); return g;
  }
  crate(x, z, s, r = 0, y = 0) {
    const t = this.canvasTex("crate", 256, 256, (g) => { g.fillStyle = "#7c5a36"; g.fillRect(0, 0, 256, 256); for (let i = 0; i < 5; i++) { g.fillStyle = `rgba(0,0,0,${0.08 + 0.1 * hash(i)})`; g.fillRect(0, i * 51, 256, 48); g.fillStyle = "#1a120a"; g.fillRect(0, i * 51 + 48, 256, 4); } g.strokeStyle = "#1a120a"; g.lineWidth = 26; g.strokeRect(6, 6, 244, 244); g.strokeStyle = "#93703f"; g.lineWidth = 18; g.strokeRect(12, 12, 232, 232); g.strokeStyle = "#1a120a"; g.lineWidth = 5; g.beginPath(); g.moveTo(26, 26); g.lineTo(230, 230); g.stroke(); });
    const m = this.mesh(new THREE.BoxGeometry(s, s, s), this.mat({ map: t }), x, y + s / 2, z); m.rotation.y = r; this.root.add(m); return m;
  }
  dust(n, w, h, d, col = 0xffd9a0, size = 0.03, op = 0.5) {
    const p = new Float32Array(n * 3); for (let i = 0; i < n; i++) { p[i * 3] = (hash(i) - 0.5) * w; p[i * 3 + 1] = hash(i + 50) * h; p[i * 3 + 2] = (hash(i + 99) - 0.5) * d; }
    const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.BufferAttribute(p, 3)); const m = new THREE.Points(g, new THREE.PointsMaterial({ color: col, size, transparent: true, opacity: op, depthWrite: false })); this.root.add(m);
    this.live.push((t, dt) => { m.rotation.y += dt * 0.012; m.position.y = Math.sin(t * 0.25) * 0.12; }); return m;
  }
  lamp(x, z, h = 4.4, col = 0xffcf8a, power = 34, haze = 0.02) {
    const g = new THREE.Group(); g.position.set(x, h, z); this.root.add(g);
    const c = this.mesh(new THREE.ConeGeometry(0.5, 0.36, 28, 1, true), this.mat({ color: 0x3a2f22, metalness: 0.5, roughness: 0.4, side: THREE.DoubleSide }), 0, 0, 0, 0); g.add(c); g.add(this.mesh(new THREE.SphereGeometry(0.13, 16, 12), new THREE.MeshBasicMaterial({ color: new THREE.Color(col).multiplyScalar(3) }), 0, -0.14, 0, 0)); g.add(this.mesh(new THREE.CylinderGeometry(0.018, 0.018, 6), this.mat({ color: 0x111111 }), 0, 3.1, 0, 0));
    const l = new THREE.PointLight(col, power, 11, 1.8); l.position.y = -0.3; g.add(l);
    const beam = new THREE.Mesh(new THREE.ConeGeometry(2.0, h, 32, 1, true), new THREE.MeshBasicMaterial({ color: col, transparent: true, opacity: haze, side: THREE.DoubleSide, depthWrite: false, blending: THREE.AdditiveBlending })); beam.position.y = -h / 2 - 0.1; if (haze) g.add(beam);
    this.live.push((t) => { l.intensity = power * (0.95 + 0.05 * Math.sin(t * 9 + x) * Math.sin(t * 2.3)); }); return g;
  }

  set_title() {
    this._space(); this.planet("foundry", 9, 13, -1.5, -20); const me = this.mine({ Ship: { Pic: "ship_tern" } }, 3.4); me.position.set(2.9, -1.2, 0); this.root.add(me); const f = this.standee("foe_kite", { ship: true, h: 1.0, col: COL.red, lift: 0.75, r: 0.4, noBase: true }); f.position.set(9.4, 3.4, -9); this.root.add(f);
    this.live.push((t) => { me.position.y = -1.2 + Math.sin(t * 0.7) * 0.1; me.rotation.z = Math.sin(t * 0.5) * 0.015; me.rotation.y = 0.08 + Math.sin(t * 0.21) * 0.10; f.position.x = 9.4 - Math.sin(t * 0.05) * 1.2; });
    this.key.position.set(-7, 9, 11); this.key.target.position.set(2, 1, 0); this.key.intensity = 520; this.look(V(-0.2, 1.8, 11.2), V(-0.2, 1.3, -1), true);
  }

  // ---- the chart table
  set_chart(snap) {
    const m = snap.Map, W = 15.4, D = 9.4; this.cs = { m, k: Math.min((W - 1.8) / m.W, (D - 1.5) / m.H), cx: m.X0 + m.W / 2 - 0.5, cy: m.H / 2 };
    const pos = this.cpos = (s) => V((s.X - this.cs.cx) * this.cs.k, 0, (s.Y - this.cs.cy) * this.cs.k), px = 2048, py = Math.round(px * D / W), S = px / W;
    const t = new THREE.CanvasTexture((() => { const c = document.createElement("canvas"); c.width = px; c.height = py; const g = c.getContext("2d");
      const bg = g.createRadialGradient(px / 2, py / 2, 100, px / 2, py / 2, px * 0.6); bg.addColorStop(0, "#1b3150"); bg.addColorStop(0.6, "#101f36"); bg.addColorStop(1, "#080f1c"); g.fillStyle = bg; g.fillRect(0, 0, px, py);
      const cloud = (x, y, r, col) => { const q = g.createRadialGradient(x, y, 10, x, y, r); q.addColorStop(0, col); q.addColorStop(1, "rgba(0,0,0,0)"); g.fillStyle = q; g.fillRect(0, 0, px, py); };
      cloud(px * 0.76, py * 0.3, 520, "rgba(150,70,40,.20)"); cloud(px * 0.2, py * 0.7, 600, "rgba(60,110,170,.22)"); cloud(px * 0.55, py * 0.85, 420, "rgba(120,90,160,.12)");
      for (let i = 0; i < 1100; i++) { const a = hash(i * 1.7); g.fillStyle = `rgba(230,225,205,${0.10 + a * a * 0.6})`; const r = 0.6 + a * a * 1.9; g.fillRect(hash(i) * px, hash(i + 400) * py, r, r); }
      g.strokeStyle = "rgba(140,170,210,.09)"; g.lineWidth = 1.5; const R = 0.58 * this.cs.k * S; for (let j = -1; j < 14; j++) for (let i = -1; i < 20; i++) { const x = i * R * 1.732 + (j % 2 ? R * 0.866 : 0), y = j * R * 1.5; g.beginPath(); for (let k = 0; k < 6; k++) { const a = Math.PI / 6 + k * Math.PI / 3; g[k ? "lineTo" : "moveTo"](x + R * Math.cos(a), y + R * Math.sin(a)); } g.closePath(); g.stroke(); }
      const P = (s) => { const v = pos(s); return [(v.x + W / 2) * S, (v.z + D / 2) * S]; }, by = {}; m.Systems.forEach((s) => (by[s.Id] = s));
      for (const [a, b] of m.Lanes) { if (!by[a] || !by[b]) continue; const [x1, y1] = P(by[a]), [x2, y2] = P(by[b]); g.strokeStyle = "rgba(4,8,16,.9)"; g.lineWidth = 7; g.beginPath(); g.moveTo(x1, y1); g.lineTo(x2, y2); g.stroke(); g.strokeStyle = "rgba(196,120,70,.62)"; g.lineWidth = 2.6; g.beginPath(); g.moveTo(x1, y1); g.lineTo(x2, y2); g.stroke(); }
      for (const s of m.Systems) { const [x, y] = P(s); g.fillStyle = "rgba(5,9,18,.9)"; g.beginPath(); g.arc(x, y, 21, 0, 7); g.fill(); g.strokeStyle = "rgba(226,214,184,.5)"; g.lineWidth = 2; g.beginPath(); g.arc(x, y, 21, 0, 7); g.stroke(); if (s.Danger >= 3) { g.strokeStyle = "rgba(224,80,58,.55)"; g.lineWidth = 2; for (let k = -4; k < 5; k++) { g.save(); g.beginPath(); g.arc(x, y, 50, 0, 7); g.clip(); g.beginPath(); g.moveTo(x + k * 13 - 50, y + 50); g.lineTo(x + k * 13 + 50, y - 50); g.stroke(); g.restore(); } } }
      g.strokeStyle = "rgba(240,168,58,.75)"; g.lineWidth = 4; g.strokeRect(26, 26, px - 52, py - 52); g.lineWidth = 1.5; g.strokeRect(38, 38, px - 76, py - 76);
      for (let i = 1; i < 32; i++) { const x = 38 + i * (px - 76) / 32; g.beginPath(); g.moveTo(x, 38); g.lineTo(x, i % 4 ? 48 : 60); g.moveTo(x, py - 38); g.lineTo(x, py - (i % 4 ? 48 : 60)); g.stroke(); }
      g.font = "700 46px 'Bebas Neue'"; g.fillStyle = "rgba(240,168,58,.85)"; g.fillText("THE TAILINGS", 66, 104); g.font = "600 19px 'Barlow Condensed'"; g.fillStyle = "rgba(226,214,184,.6)"; g.fillText("FORTY SYSTEMS AT THE FAR END OF THE LANES", 68, 130);
      return c; })()); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8;
    this.table(W, D, t); this.root.children[0].material[2].emissive = new THREE.Color(0xffffff); this.root.children[0].material[2].emissiveMap = t; this.root.children[0].material[2].emissiveIntensity = 0.5;
    this.nodes = {}; const small = m.Systems.length > 24;
    for (const s of m.Systems) {
      const g = new THREE.Group(), p = pos(s), c = new THREE.Color(FACTION[s.Faction] || COL.bone).lerp(new THREE.Color(0x9a978c), 0.42), port = !!s.Type; g.position.copy(p); this.root.add(g);
      const hgt = port ? 0.42 : 0.2; g.add(this.mesh(new THREE.CylinderGeometry(0.02, 0.028, hgt, 8), this.mat({ color: 0xb9b2a0, metalness: 0.8, roughness: 0.3 }), 0, hgt / 2, 0));
      const head = this.mesh(new THREE.SphereGeometry(s.Seat ? 0.15 : port ? 0.115 : 0.07, 22, 16), new THREE.MeshStandardMaterial({ color: c, emissive: c, emissiveIntensity: 0.25, roughness: 0.4, metalness: 0.2 }), 0, hgt + 0.06, 0); g.add(head);
      const ring = this.mesh(new THREE.TorusGeometry(0.27, 0.022, 8, 44), new THREE.MeshStandardMaterial({ color: COL.amber, emissive: COL.amber, emissiveIntensity: 1.4, transparent: true }), 0, 0.03, 0, 0); ring.rotation.x = Math.PI / 2; g.add(ring);
      const hit = this.mesh(new THREE.CylinderGeometry(0.42, 0.42, 1, 12), new THREE.MeshBasicMaterial({ visible: false }), 0, 0.5, 0, 0); hit.userData.pick = "sys:" + s.Id; g.add(hit); this.pick.push(hit);
      this.nodes[s.Id] = { g, head, ring, p, tag: this.tag(s.Name, g, hgt + 0.27, "world") };
    }
    this.line = new THREE.Group(); this.root.add(this.line); this.me = this.standee(snap.Ship.Pic === "ship_tern" ? "ship_marigold" : snap.Ship.Pic, { ship: true, h: 0.58, col: COL.cyan, lift: 0.14, r: 0.2 }); this.root.add(this.me);
    this.rivals = []; this.live.push((t) => { const h = snap.Map && this.nodes[this.hereId]; if (h) { h.ring.scale.setScalar(1.25 + 0.12 * Math.sin(t * 2.6)); } this.me.card.position.y = 0.16 + Math.sin(t * 1.3) * 0.02; for (const d of this.line.children) if (d.userData.run !== undefined) { const u = (d.userData.run + t * 0.10) % 1; d.position.lerpVectors(this.line.userData.a, this.line.userData.b, u); d.position.y = 0.12 + Math.sin(u * Math.PI) * 0.55; } });
    // what a captain leaves on the table
    const mug = this.mesh(new THREE.CylinderGeometry(0.34, 0.3, 0.62, 28), this.mat({ color: 0x59636f, metalness: 0.6, roughness: 0.45 }), W / 2 - 0.95, 0.31, D / 2 - 0.95); this.root.add(mug); const cof = this.mesh(new THREE.CylinderGeometry(0.3, 0.3, 0.02, 28), this.mat({ color: 0x1a0e07, roughness: 0.15 }), W / 2 - 0.95, 0.6, D / 2 - 0.95, 0); this.root.add(cof); const hd = this.mesh(new THREE.TorusGeometry(0.19, 0.045, 10, 24), mug.material, W / 2 - 0.6, 0.33, D / 2 - 0.95); this.root.add(hd);
    const pap = this.tex(art.scene("paper") || art.dark), sheet = this.mesh(new THREE.BoxGeometry(1.9, 0.09, 1.2), [0, 0, 1, 0, 0, 0].map((x) => x ? this.mat({ map: pap }) : this.mat({ color: 0xcdbf9d })), -W / 2 + 1.1, 0.05, D / 2 - 0.75); sheet.rotation.y = 0.22; this.root.add(sheet);
    this.dust(90, 16, 5, 10);
    this.key.position.set(-6, 13, 7); this.key.target.position.set(0, 0, 0); this.key.intensity = 340; this.aim = null; this.zoom = this.zoom ?? 0.72; this.long = null;
  }
  fresh_chart(snap) {
    const m = snap.Map, here = m.Systems.find((s) => s.Here); this.hereId = here && here.Id; this.cs.m = m;
    for (const s of m.Systems) {
      const n = this.nodes[s.Id]; if (!n) continue; const near = !!s.Go || (s.Reach && !s.Here), hc = s.Here ? COL.cyan : COL.amber;
      n.ring.visible = s.Here || near || s.Target || s.Log; const rc = s.Target ? COL.red : s.Log && !near && !s.Here ? COL.bone : hc; n.ring.material.color.set(rc); n.ring.material.emissive.set(rc); n.ring.material.emissiveIntensity = s.Here ? 2 : near ? 1.3 : 0.5; n.ring.scale.setScalar(1);
      n.head.material.emissiveIntensity = s.Seen || s.Here ? 0.85 : 0.18; n.tag.d.className = "tag world " + (s.Here ? "here" : near ? "near" : s.Seen ? "seen" : "far") + (s.Target ? " target" : ""); n.tag.base = n.tag.hide = !(s.Here || near || s.Seen || s.Target || s.Seat || s.Log);
    }
    if (here && !this.flying) { const p = this.nodes[here.Id].p; this.me.position.set(p.x + 0.42, 0, p.z + 0.36); }
    this.rivals.forEach((r) => { this.root.remove(r.g); r.tag.d.remove(); this.tags = this.tags.filter((x) => x !== r.tag); }); this.rivals = [];
    let k = 0; for (const s of m.Systems) for (const r of s.Rivals || []) { if (!s.Seen && !s.Reach && !s.Here) continue; const g = this.standee(["foe_kite", "foe_cruiser", "foe_courier"][k++ % 3], { ship: true, h: 0.36, col: COL.dim, lift: 0.08, r: 0.14, glow: 0.2 }); const p = this.nodes[s.Id].p; g.position.set(p.x - 0.36, 0, p.z + 0.26 + 0.24 * (k % 2)); this.root.add(g); const t = this.tag(r, g, 0.55, "rival"); t.hide = true; this.rivals.push({ g, tag: t, at: s.Id }); }
    this.select(this.sel && this.nodes[this.sel] ? this.sel : null); this.frame(!this.aim);
  }
  frame(now) {                                                             // where the eye sits over the chart: close over your own corner, or the whole table (wheel, Z)
    if (this.set !== "chart" || !this.hereId) return; const z = this.zoom, a = this.nodes[this.hereId].p, b = this.sel && this.nodes[this.sel] ? this.nodes[this.sel].p : a, f = a.clone().lerp(b, 0.4);
    if (this.long) { const x = Math.max(-5, Math.min(3.6, (a.x + b.x) / 2)), y = Math.max(-2.4, Math.min(1.8, (a.z + b.z) / 2)); this.aim = this.long.at = V(x, 0, y); return this.look(V(x + 1.1, 4.9, y + 6.6), V(x + 1.1, 0.75, y - 0.1), now); }
    const lim = 1 - (1 - z) * 0.25; f.x = Math.max(-5.2, Math.min(5.2, f.x)) * z * lim; f.z = Math.max(-2.6, Math.min(2.8, f.z)) * z; this.aim = f;
    const h = 10.6 - 4.6 * z, d = 8.65 - 3.75 * z; this.look(V(f.x, h, f.z + d + 0.1), V(f.x, 0, f.z + 0.3 * (1 - z)), now);
  }
  zoomBy(d) { this.zoom = Math.max(0, Math.min(1, this.zoom + d)); this.frame(); }
  // the Long: the table from the captain's chair, the leg drawn, whoever is talking beside it
  longView(on) { this.long = on ? {} : null; if (!on && this.aside) { this.root.remove(this.aside.g); if (this.aside.t) { this.aside.t.d.remove(); this.tags = this.tags.filter((x) => x !== this.aside.t); } this.aside = null; } this.frame(); }
  beside(pic, name, post) {
    if (this.aside && this.aside.name === name) return; const old = this.aside; if (old) { old.t.d.remove(); this.tags = this.tags.filter((x) => x !== old.t); const x0 = old.g.position.x; this.tween(300, (e) => (old.g.position.x = x0 + e * 5)).then(() => this.root.remove(old.g)); } this.aside = null; if (!pic) return;
    const o = this.long && this.long.at || V(0, 0, 0), g = this.standee(pic, { h: 2.5, col: COL.bone, r: 0.5 }); g.position.set(o.x + 7, 0, o.z + 1.5); g.rotation.y = -0.12; this.root.add(g); this.aside = { g, name, t: this.tag(name, g, 2.62, "folk on", post || "") }; this.tween(520, (e) => (g.position.x = o.x + 7 - 3.9 * e), out3);
  }
  creep(move, u) { const A = this.nodes[move.FromId], B = this.nodes[move.ToId]; if (!A || !B) return; const a = A.p, b = B.p, from = this.at_ ?? 0; this.flying = true; this.me.card.scale.x = b.x < a.x ? -1 : 1; this.at_ = u; return this.tween(520, (e) => { const k = from + (u - from) * e; this.me.position.set(a.x + (b.x - a.x) * k, 0.12 + Math.sin(k * Math.PI) * 0.35, a.z + (b.z - a.z) * k); }); }
  landed() { this.flying = false; this.at_ = 0; if (this.me) this.me.card.scale.x = 1; }

  select(id) {                                                             // the plotted leg, before you commit
    this.sel = id; if (!this.line || this.set !== "chart") return; this.line.clear(); const m = this.cs.m, s = m.Systems.find((x) => x.Id === id);
    for (const x of m.Systems) { const n = this.nodes[x.Id]; if (n.tag.base !== undefined) n.tag.hide = n.tag.base && x.Id !== id; n.tag.d.classList.toggle("picked", x.Id === id); }
    this.rivals.forEach((r) => (r.tag.hide = r.at !== id)); this.frame(); if (!s || s.Here || !this.nodes[this.hereId]) return;
    const a = this.nodes[this.hereId].p, b = this.nodes[id].p, ok = s.Go, c = ok ? COL.amber : COL.dim; this.line.userData = { a: a.clone(), b: b.clone() };
    const curve = new THREE.QuadraticBezierCurve3(V(a.x, 0.12, a.z), V((a.x + b.x) / 2, 1.2, (a.z + b.z) / 2), V(b.x, 0.12, b.z)); const mt = new THREE.MeshBasicMaterial({ color: new THREE.Color(c).multiplyScalar(ok ? 1.6 : 0.8), transparent: true, opacity: ok ? 0.95 : 0.5 });
    const n = 22; for (let i = 0; i < n; i++) { const p = curve.getPoint((i + 0.25) / n), q = curve.getPoint((i + 0.75) / n), d = new THREE.Mesh(new THREE.CylinderGeometry(0.028, 0.028, p.distanceTo(q), 6), mt); d.position.copy(p).lerp(q, 0.5); d.quaternion.setFromUnitVectors(V(0, 1, 0), q.clone().sub(p).normalize()); this.line.add(d); }
  }
  async fly(move) {                                                        // the ship standee crosses the chart
    if (this.set !== "chart" || !this.nodes[move.FromId] || !this.nodes[move.ToId]) return; const a = this.nodes[move.FromId].p, b = this.nodes[move.ToId].p; this.flying = true;
    this.me.card.scale.x = b.x < a.x ? -1 : 1; await this.tween(1900, (e) => { this.me.position.set(a.x + (b.x - a.x) * e, Math.sin(e * Math.PI) * 0.7, a.z + (b.z - a.z) * e); this.me.rotation.z = Math.sin(e * Math.PI) * 0.1 * (b.x < a.x ? 1 : -1); }); this.me.rotation.z = 0; this.me.card.scale.x = 1; this.flying = false;
  }

  // ---- dockside
  set_dock(snap, st) {
    this.table(17, 9, this.plate("deck")); const D = snap.Dock;
    this.panel(st.Still, 9.6, 4.3, -3.4, 2.1, -4.1, 0.07, { glow: 0.36, cx: 0.4 }); this.panel({ quay: "exchange", yard: "quay", exchange: "quay" }[st.Still] || "exchange", 6.2, 3.5, 5.2, 1.75, -3.7, -0.16, { glow: 0.3, cx: 0.6 });
    const ship = this.standee(snap.Ship.Pic === "ship_tern" ? "ship_marigold_dock" : snap.Ship.Pic, { ship: true, h: 4.1, col: COL.cyan, lift: 0.02, r: 1.5, pick: "ship" }); ship.position.set(-4.7, 0, -1.7); ship.rotation.y = 0.12; this.root.add(ship); this.tag(snap.Ship.Name, ship, 4.05, "mine", snap.Ship.Class);
    this.folk = {}; D.Contacts.forEach((c, i) => { const g = this.standee(c.Pic, { h: 2.55, col: COL.bone, pick: "contact:" + c.Key }), x = -1.0 + i * 1.72; g.position.set(x, 0, 1.15 + Math.sin(i * 1.7) * 0.45); g.rotation.y = -x * 0.03; this.root.add(g); this.folk[c.Key] = { g, key: c.Key, tag: this.tag(c.Name, g, i % 2 ? 3.12 : 2.70, "folk who", c.Does), z: g.position.z }; });
    this.crates = new THREE.Group(); this.root.add(this.crates); this.lotsAt = null;
    for (const [x, z, s, r] of [[7.6, -1.3, 1.0, 0.2], [7.0, -2.2, 0.8, -0.3], [7.65, -1.4, 0.6, 0.5]]) this.crate(x, z, s, r, s === 0.6 ? 1.0 : 0);
    const rail = this.mat({ color: 0x8a4f2c, roughness: 0.6, metalness: 0.4 }); for (let i = 0; i < 7; i++) this.root.add(this.mesh(new THREE.CylinderGeometry(0.045, 0.045, 1, 8), rail, 0.4 + i * 1.2, 0.5, -2.6)); for (const y of [0.55, 0.98]) { const b = this.mesh(new THREE.CylinderGeometry(0.04, 0.04, 7.4, 8), rail, 4, y, -2.6); b.rotation.z = Math.PI / 2; this.root.add(b); }
    this.lamp(1.2, -1.2, 5, 0xffc37a, 44); this.lamp(5.6, -0.4, 5.3, 0xffc37a, 36); this.dust(130, 17, 5, 9, 0xbfd0e8, 0.028, 0.4); this.steam(-3.2, 0.2); this.steam(-6.4, -0.4);
    this.key.position.set(-5, 12, 10); this.key.target.position.set(0, 0, -0.5); this.key.intensity = 300; this.look(V(0.4, 4.5, 12.4), V(0.2, 1.55, -0.6), true);
  }
  fresh_dock(snap) {
    const D = snap.Dock; for (const c of D.Contacts) { const f = this.folk[c.Key]; if (!f) continue; f.g.visible = c.On; f.tag.hide = !c.On; const on = D.Busy === c.Key; f.g.ring.material.color.set(on ? COL.amber : COL.bone); f.g.ring.material.emissive.set(on ? COL.amber : COL.bone); f.tag.d.classList.toggle("on", on); const z0 = f.g.position.z, z1 = f.z + (on ? 0.75 : 0); if (Math.abs(z0 - z1) > 0.01) this.tween(380, (e) => (f.g.position.z = z0 + (z1 - z0) * e)); }
    const b = D.Busy && this.folk[D.Busy]; this.look(b ? V(0.4 + b.g.position.x * 0.10, 4.1, 11.7) : V(0.4, 4.5, 12.4), b ? V(0.2 + b.g.position.x * 0.10, 1.5, -0.3) : V(0.2, 1.55, -0.6));
    const n = D.Tiles.filter((t) => t.Kind !== "free").reduce((a, t) => a + t.N, 0); if (n !== this.lotsAt) { const was = this.lotsAt; this.lotsAt = n; this.stack(n, was); }
  }
  stack(n, was) {                                                          // one crate a lot, by the ramp; a new one is carried in
    const at = (i) => V(-7.6 + (i % 4) * 0.62, Math.floor(i / 4) % 3 * 0.56, 2.9 + Math.floor(i / 12) * 0.62), show = Math.min(n, 24);
    while (this.crates.children.length > show) { const c = this.crates.children[this.crates.children.length - 1]; this.crates.remove(c); if (was !== null) { this.root.add(c); const p = c.position.clone(); this.tween(620, (e) => { c.position.set(p.x + e * 7, p.y + Math.sin(e * Math.PI) * 1.2, p.z - e * 0.8); }).then(() => this.root.remove(c)); } }
    for (let i = this.crates.children.length; i < show; i++) { const c = this.crate(0, 0, 0.54, (hash(i) - 0.5) * 0.3); this.root.remove(c); this.crates.add(c); const p = at(i); p.y += 0.27; if (was === null || was === undefined) c.position.copy(p); else { c.position.set(3, 0.3, 2.2); const d = (i - was) * 110; this.wait(d).then(() => this.tween(640, (e) => c.position.set(3 + (p.x - 3) * e, p.y + Math.sin(e * Math.PI) * 1.4, 2.2 + (p.z - 2.2) * e))); } }
  }
  steam(x, z) {
    const t = this.canvasTex("puff", 128, 128, (g) => { const r = g.createRadialGradient(64, 64, 4, 64, 64, 62); r.addColorStop(0, "rgba(210,220,235,.55)"); r.addColorStop(1, "rgba(210,220,235,0)"); g.fillStyle = r; g.fillRect(0, 0, 128, 128); });
    for (let i = 0; i < 5; i++) { const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: t, transparent: true, opacity: 0, depthWrite: false })); this.root.add(s); const f = (tt) => { const u = (tt * 0.16 + i / 5) % 1; s.position.set(x + Math.sin(i * 9) * 0.3 + u * 0.8, 0.2 + u * 1.6, z); s.scale.setScalar(0.5 + u * 2); s.material.opacity = 0.26 * Math.sin(u * Math.PI); }; f(i); this.live.push(f); }
  }

  // ---- a scene, creation, the galley: people in front of a comic page
  set_boarding(snap, st) { this.set_diorama(snap, st, "boarding"); this.lamp(-1.2, 1.4, 4.4, 0xff5a3c, 30); this.key.intensity = 190; }
  board(B) {                                                               // who is hurt, who is down: the tag says it and the standee goes over
    for (const [side, l] of [["mine", B.Us], ["threat", B.Them]]) for (const p of l) { const w = this.who[p.Name]; if (!w) continue; w.t.d.className = "tag " + side; let s = w.t.d.querySelector("span"); if (!s) { s = document.createElement("span"); w.t.d.append(s); } s.textContent = p.Down ? "down" : `${p.Hp[0]} of ${p.Hp[1]}`; if (p.Down && !w.down) { w.down = true; const g = w.g, y = g.card.position.y, a = side === "mine" ? 1 : -1; this.tween(520, (e) => { g.card.rotation.z = a * 1.35 * e; g.card.position.y = y + 0.35 * e; }); } }
  }
  set_diorama(snap, st, want = "") {
    this.table(14, 7.6, this.plate("deck")); const s = st.Still || "quay";
    if (s === "pad") { this.panel("pad", 10.4, 4.9, 0, 2.4, -3.3, 0, { glow: 0.4 }); }
    else { const side = { galley: ["corridor", "engine"], engine: ["corridor", "galley"], bridge: ["outer", "flight"], trust: ["paper", "stamp"], exchange: ["quay", "berth"], quay: ["berth", "exchange"], corridor: ["engine", "boarding"], outer: ["bridge", "flight"], berth: ["quay", "kiteout"] }[s] || ["corridor", "engine"];
      this.panel(s, 7.4, 4.5, 0, 2.2, -3.2, 0, { glow: 0.42, cy: s === "trust" ? 0.62 : 0.5 }); this.panel(side[0], 3.0, 3.6, -5.35, 1.75, -2.75, 0.3, { glow: 0.24 }); this.panel(side[1], 3.0, 3.6, 5.35, 1.75, -2.75, -0.3, { glow: 0.24 }); }
    const cast = st.Cast || [], them = cast.filter((c) => c.Side === "them"), me = cast.find((c) => c.Side === "you"); this.who = {};
    const put = (c, x, z, ry) => { const g = this.standee(c.Pic, { h: 2.9, col: c.Side === "you" ? COL.cyan : COL.bone, flip: c.Side === "them" && c.Pic === "contact_officer" }); g.position.set(x, 0, z); g.rotation.y = ry; this.root.add(g); const t = this.tag(c.Name, g, 3.05, c.Side === "you" ? "mine" : "folk"); this.who[c.Name] = { g, t }; const y = g.card.position.y; g.card.position.y = y + 1.6; this.tween(420, (e) => (g.card.position.y = y + 1.6 * (1 - e)), out3); return g; };
    if (me) put(me, them.length ? -2.5 : -1.6, 1.0, 0.18); them.forEach((c, i) => put(c, want === "boarding" ? 0.85 + i * 4.6 / Math.max(3, them.length) : 1.0 + i * 1.95, 0.8 - (i % 2) * (want === "boarding" ? 0.9 : 0.35), -0.16));
    if (want === "boarding") cast.filter((c) => c.Side === "ours").forEach((c, i) => put(c, [-4.15, -1.15, -5.5][i] ?? -5.5, [0.3, 0.1, 1.3][i] ?? 0.2, 0.18));
    if (["quay", "exchange", "corridor", "berth"].includes(s)) { this.crate(5.6, 1.4, 0.9, 0.3); this.crate(5.2, 0.4, 0.7, -0.2); this.crate(-5.6, 1.2, 0.8, -0.3); }
    if (s === "trust") { const d = this.mesh(new THREE.BoxGeometry(2.6, 0.72, 0.8), this.mat({ map: this.plate("table"), color: 0xe0b078 }), -0.75, 0.36, 0.5); this.root.add(d); const pp = this.mesh(new THREE.BoxGeometry(1.1, 0.12, 0.7), [0, 0, 1, 0, 0, 0].map((x) => x ? this.mat({ map: this.tex(art.scene("paper") || art.dark) }) : this.mat({ color: 0xcdbf9d })), -0.7, 0.78, 0.5); pp.rotation.y = -0.2; this.root.add(pp); }
    this.lamp(0.4, 0.4, 5.0, 0xffcf8a, 46); this.dust(110, 14, 5, 7);
    this.key.position.set(-5, 11, 9); this.key.target.position.set(0, 0.5, 0); this.key.intensity = 280; this.look(V(0, 3.5, 10.6), V(0, 1.75, -0.6), true);
  }
  set_galley(snap) {
    this.table(14, 7.6, this.plate("deck")); this.panel("galley", 3.6, 4.4, -3.2, 2.2, -3.1, 0.12, { glow: 0.4, cx: 0 }); this.panel("corridor", 3.5, 4.4, 0.7, 2.2, -3.25, 0, { glow: 0.4 }); this.panel("engine", 4.2, 3.4, 4.9, 1.75, -2.8, -0.24, { glow: 0.3, cx: 0.8 });
    const t = this.mesh(new THREE.CylinderGeometry(1.55, 1.55, 0.12, 48), this.mat({ map: this.plate("table"), color: 0xc79a64 }), 0.3, 0.95, 1.2); this.root.add(t, this.mesh(new THREE.CylinderGeometry(0.16, 0.4, 0.92, 18), this.mat({ color: 0x2c3036, metalness: 0.6 }), 0.3, 0.46, 1.2));
    this.who = {}; const rows = snap.Crew.Rows, n = rows.length; rows.slice(0, 6).forEach((c, i) => { const a = Math.PI * (0.98 - 0.96 * (n > 1 ? i / (n - 1) : 0.5)), g = this.standee(c.Pic, { h: 2.7, col: i ? COL.bone : COL.cyan }); g.position.set(0.3 + Math.cos(a) * 3.3, 0, 0.6 - Math.sin(a) * 1.15); g.rotation.y = -Math.cos(a) * 0.22; this.root.add(g); this.who[c.Name] = { g, t: this.tag(c.Name, g, 2.86, i ? "folk" : "mine", c.Post) }; });
    for (let i = 0; i < 4; i++) { const m = this.mesh(new THREE.CylinderGeometry(0.11, 0.1, 0.2, 18), this.mat({ color: 0x7b8794, metalness: 0.7, roughness: 0.35 }), 0.3 + Math.cos(i * 1.7) * 0.9, 1.11, 1.2 + Math.sin(i * 1.7) * 0.75); this.root.add(m); }
    this.lamp(0.3, 1.2, 4.3, 0xffc37a, 60); this.dust(80, 12, 4, 6); this.steam(-2.6, -0.6); this.key.position.set(-4, 11, 9); this.key.target.position.set(0, 0.5, 0); this.key.intensity = 170; this.look(V(0.2, 3.9, 10.2), V(0.2, 1.5, -0.4), true);
  }
  speak(name) { for (const [n, w] of Object.entries(this.who || {})) { const on = name && (n.includes(name) || name.includes(n.split(" ").pop())); w.t.d.classList.toggle("on", !!on); if (on) { const y = w.g.card.position.y; this.tween(340, (e, k) => (w.g.card.position.y = y + Math.sin(k * Math.PI) * 0.16)); } } }
  set_pad3d(snap, st) {                                                    // the welcome: a ship nobody has named yet, dark on her pad
    this.table(15, 8, this.plate("deck")); const ship = this.padShip = this.standee("ship_marigold_dock", { ship: true, h: 4.6, col: COL.dim, lift: 0.02, r: 1.7 }); ship.position.set(0.2, 0, -0.9); this.root.add(ship); this.crate(5.4, 0.6, 0.9, 0.3); this.crate(6.1, 1.4, 0.6, -0.2); this.crate(-5.9, 1.0, 0.8, -0.4);
    const rail = this.mat({ color: 0x3a3f49, roughness: 0.5, metalness: 0.6 }); for (const x of [-6.4, 6.6]) { this.root.add(this.mesh(new THREE.BoxGeometry(0.3, 6.4, 0.3), rail, x, 3.2, -2.9)); for (let i = 0; i < 5; i++) { const b = this.mesh(new THREE.BoxGeometry(0.12, 1.5, 0.12), rail, x + (x < 0 ? 0.45 : -0.45), 0.9 + i * 1.2, -2.9); b.rotation.z = i % 2 ? 0.7 : -0.7; this.root.add(b); } } this.root.add(this.mesh(new THREE.BoxGeometry(13.4, 0.3, 0.3), rail, 0.1, 6.2, -2.9));
    this.lamp(-4.6, 0.4, 4.6, 0xffc37a, 22); this.dust(150, 15, 5, 8, 0xbfd0e8, 0.03, 0.45); this.steam(-2.4, 0.8); this.steam(3.0, 0.6); this.ink2 = null; this.key.position.set(-5, 11, 9); this.key.target.position.set(0, 1.4, 0); this.key.intensity = 150; this.look(V(-0.6, 3.0, 11.6), V(0, 2.15, -0.6), true); this.fresh_pad3d(snap);
  }
  fresh_pad3d(snap) { const k = { welcome: 0.05, dice: 0.12, ship: 0.45, tail: 0.75 }[snap.Captain.Step] ?? 0.05, f = this.padShip.front, from = this.ink2 ?? k; this.ink2 = k; if (f) this.tween(1100, (e) => { const v = from + (k - from) * e; f.material.color.setScalar(0.04 + 0.96 * v); f.material.emissiveIntensity = 0.03 + 0.3 * v; this.key.intensity = 110 + 240 * v; }); }
  set_create(snap, st) {
    this.table(11, 7, this.plate("deck")); this.panel("corridor", 3.2, 4.4, 0, 2.2, -3.0, 0, { glow: 0.22 }); this.panel("berth", 3.0, 3.5, -4.0, 1.75, -2.5, 0.3, { glow: 0.16 }); this.panel("bridge", 3.4, 3.5, 4.1, 1.75, -2.5, -0.3, { glow: 0.16, cx: 0.6 });
    this.cap = this.standee(snap.Captain.Look, { h: 3.5, col: COL.cyan }); this.cap.position.set(0, 0, 0.9); this.root.add(this.cap); this.capTag = this.tag(snap.Captain.Name || "", this.cap, 3.62, "mine"); this.dust(120, 10, 5, 6);
    this.key.position.set(-4, 11, 8); this.key.target.position.set(0, 1, 0.6); this.key.intensity = 300; this.look(V(0, 3.0, 9.2), V(0, 1.9, 0), true); this.live.push((t) => (this.cap.rotation.y = Math.sin(t * 0.5) * 0.16)); this.ink = null;
  }
  fresh_create(snap) {                                                     // the standee starts as ink and fills in as you answer
    const k = { welcome: 0, dice: 0.02, name: 0.3, abilities: 0.55, home: 0.64, career: 0.72, skill: 0.8, event: 0.86, after: 0.92, payoff: 0.96 }[snap.Captain.Step] ?? 1, f = this.cap.front, from = this.ink ?? k; this.ink = Math.max(k, this.ink || 0); if (!snap.Captain.Career && this.ink > 0.7) this.ink = k;
    if (f) this.tween(900, (e) => { const v = Math.pow(from + (this.ink - from) * e, 1.9); f.material.color.setScalar(0.03 + 0.97 * v); f.material.emissiveIntensity = 0.02 + 0.48 * v; });
    this.capTag.d.firstChild.textContent = snap.Captain.Name || "Who are you?";
  }

  // ---- space: hails, the mark, the Engagement
  _space() {
    const n = 1500, p = new Float32Array(n * 3), c = new Float32Array(n * 3); for (let i = 0; i < n; i++) { const a = hash(i) * 6.283, r = 34 + hash(i + 7) * 40; p[i * 3] = Math.cos(a) * r; p[i * 3 + 1] = -14 + hash(i + 3) * 44; p[i * 3 + 2] = -Math.abs(Math.sin(a)) * r - 4; const b = 0.35 + hash(i + 5) * 1.1, w = hash(i + 11); c[i * 3] = b * (w > 0.8 ? 1.2 : 0.9); c[i * 3 + 1] = b * 0.93; c[i * 3 + 2] = b * (w > 0.8 ? 0.7 : 1.15); }
    const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.BufferAttribute(p, 3)); g.setAttribute("color", new THREE.BufferAttribute(c, 3)); this.root.add(new THREE.Points(g, new THREE.PointsMaterial({ size: 0.16, vertexColors: true, fog: false })));
    const neb = this.canvasTex("nebula", 1024, 512, (q, w, h) => { q.fillStyle = "#04060b"; q.fillRect(0, 0, w, h); for (let i = 0; i < 46; i++) { const x = hash(i) * w, y = h * (0.25 + hash(i + 20) * 0.5), r = 60 + hash(i + 40) * 190, col = ["24,48,86", "72,34,22", "18,34,66", "44,30,64"][i % 4], z = q.createRadialGradient(x, y, 2, x, y, r); z.addColorStop(0, `rgba(${col},.34)`); z.addColorStop(1, `rgba(${col},0)`); q.fillStyle = z; q.fillRect(0, 0, w, h); } });
    const b = new THREE.Mesh(new THREE.PlaneGeometry(150, 66), new THREE.MeshBasicMaterial({ map: neb, fog: false })); b.position.set(0, 4, -60); this.root.add(b); this.scene.fog.near = 60; this.scene.fog.far = 140;
    for (let i = 0; i < 16; i++) { const s = 0.18 + hash(i) * 0.55, m = this.mesh(new THREE.DodecahedronGeometry(s, 0), this.mat({ color: 0x3b3a3c, flatShading: true, roughness: 1 }), (hash(i + 3) - 0.5) * 34, -3 + hash(i + 6) * 9, -7 - hash(i + 9) * 14); m.scale.set(1, 0.7, 0.85); this.root.add(m); this.live.push((t, dt) => { m.rotation.x += dt * 0.12; m.rotation.y += dt * 0.09 * (i % 2 ? 1 : -1); }); }
  }
  planet(type, r, x, y, z) {
    const pal = { farm: ["#c9a24a", "#7d7a35", "#3f4a26"], mine: ["#7a6e62", "#4b4340", "#2b2728"], foundry: ["#b2512a", "#5d2a1e", "#241414"], market: ["#4d7f9c", "#2b5673", "#d8cfb0"], hub: ["#6c7f98", "#3c4a61", "#a08457"], haven: ["#84508e", "#40264f", "#c07a5a"], depot: ["#8d97a4", "#4c5665", "#2b3340"], yard: ["#6f86a0", "#36465a", "#96633d"] }[type] || ["#77706a", "#443f3d", "#262325"];
    const t = this.canvasTex("planet-" + type, 1024, 512, (g, w, h) => { g.fillStyle = pal[1]; g.fillRect(0, 0, w, h); for (let i = 0; i < 90; i++) { g.fillStyle = pal[i % 3]; g.globalAlpha = 0.25 + hash(i) * 0.4; const y = hash(i + 4) * h; g.beginPath(); g.ellipse(hash(i + 8) * w, y, 40 + hash(i + 2) * 230, 4 + hash(i + 1) * 22, 0, 0, 7); g.fill(); } g.globalAlpha = 1; g.strokeStyle = "rgba(6,7,10,.5)"; for (let i = 0; i < 40; i++) { g.lineWidth = 1 + hash(i) * 2; g.beginPath(); const y = hash(i + 60) * h; g.moveTo(0, y); g.bezierCurveTo(w * 0.3, y + 16, w * 0.6, y - 16, w, y); g.stroke(); } });
    const m = this.mesh(new THREE.SphereGeometry(r, 64, 48), new THREE.MeshStandardMaterial({ map: t, roughness: 1, emissive: 0x0a0f1a, fog: false }), x, y, z, 0); this.root.add(m); this.live.push((_, dt) => (m.rotation.y += dt * 0.02));
    const halo = new THREE.Mesh(new THREE.SphereGeometry(r * 1.10, 64, 48), new THREE.ShaderMaterial({ transparent: true, side: THREE.BackSide, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { c: { value: new THREE.Color(0x3f7fc0) } }, vertexShader: "varying vec3 n; void main(){n=normalize(normalMatrix*normal);gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}", fragmentShader: "varying vec3 n; uniform vec3 c; void main(){float a=pow(smoothstep(0.,.42,abs(n.z)),2.6);gl_FragColor=vec4(c*a*.8,a);}" })); halo.position.copy(m.position); this.root.add(halo); return m;
  }
  flame(g, x, y, s = 1, blue) { const t = this.canvasTex("plume-" + (blue ? "b" : "o"), 256, 64, (q, w, h) => { const im = q.createImageData(w, h); for (let i = 0; i < w; i++) for (let j = 0; j < h; j++) { const u = i / w, v = Math.abs(j - h / 2 + 0.5) / (h / 2), wide = 0.16 + 0.74 * Math.sqrt(u), e = Math.max(0, 1 - v / wide), a = Math.pow(u, 1.7) * Math.pow(e, 1.5) * Math.min(1, (1 - u) * 7), core = Math.pow(e, 4) * u, k = (j * w + i) * 4, c = blue ? [70 + 185 * core, 150 + 105 * core, 255] : [255, 130 + 120 * core, 40 + 190 * core]; im.data.set([c[0], c[1], c[2], 255 * a], k); } q.putImageData(im, 0, 0); });
    const geo = new THREE.PlaneGeometry(1.9 * s, 0.42 * s); geo.translate(-0.95 * s, 0, 0); const m = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ map: t, color: new THREE.Color(1.5, 1.5, 1.5), transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide })); m.position.set(x + 0.10 * s, y, 0.02); g.card.add(m); this.live.push((t2) => m.scale.set(0.82 + 0.2 * Math.sin(t2 * 31 + x * 9) * Math.sin(t2 * 17), 1, 1)); return m; }
  mine(snap, h = 2.1) { const g = this.standee(snap.Ship.Pic === "ship_tern" ? "ship_marigold" : snap.Ship.Pic, { ship: true, h, col: COL.cyan, lift: 0.75, r: 0.8 }); const w = h * 1.5; for (const [x, y] of [[-0.435, 0.80], [-0.455, 0.665], [-0.45, 0.585]]) this.flame(g, w * x, h * y, h * 0.34, true).rotation.z = -0.3; return g; }
  foePic(p, h) { return this.standee(p, { ship: true, h, col: COL.red, lift: 0.75, r: 0.72 }); }
  tint(g) { if (g.front) g.front.material.color.set(0xd98a78); }

  set_mark(snap, st) {
    this._space(); this.planet(st.Type, 7, 9.5, 1.6, -17); const me = this.mine(snap, 2.6); me.position.set(-2.1, -0.45, 0.9); this.root.add(me); this.tag(snap.Ship.Name, me, 3.9, "mine"); this.live.push((t) => { me.position.y = -0.45 + Math.sin(t * 0.8) * 0.08; me.rotation.z = Math.sin(t * 0.6) * 0.012; });
    if (st.Foe) { const f = this.foePic(st.Foe, 2.0); f.position.set(3.9, -0.8, -0.6); this.root.add(f); this.tag("Unknown contact", f, 3.0, "threat"); this.live.push((t) => (f.position.y = -0.8 + Math.sin(t * 0.7 + 2) * 0.08)); } else this.tag(st.World, V(6.2, 4.6, -14), 0, "folk");
    this.key.position.set(-8, 10, 10); this.key.target.position.set(0, 1, 0); this.key.intensity = 420; this.look(V(-0.4, 2.7, 10.4), V(0.5, 1.6, -1), true);
  }
  set_hail(snap, st) {
    this._space(); const me = this.mine(snap, 2.4); me.position.set(-4.2, -0.8, 1.2); this.root.add(me); this.tag(snap.Ship.Name, me, 3.6, "mine");
    [["foe_tern", 3.4, -1.8, 2.1], ["foe_courier", 5.6, 0.6, 1.1], ["foe_courier", 1.7, 1.2, 1.1]].forEach(([p, x, z, h], i) => { const f = this.foePic(p, h); f.position.set(x, -0.8, z); this.root.add(f); this.live.push((t) => (f.position.y = -0.8 + Math.sin(t * 0.8 + i * 2) * 0.07)); if (!i) this.tag("Lowlaners", f, 3.0, "threat"); });
    this.key.position.set(-8, 10, 10); this.key.target.position.set(0, 1, 0); this.key.intensity = 420; this.look(V(-0.2, 3.0, 11), V(0.2, 1.2, -1), true);
  }
  set_fight(snap) {
    this._space(); const T = new THREE.Group(); this.root.add(T);
    const grid = this.canvasTex("rings", 1024, 1024, (g, w) => { g.clearRect(0, 0, w, w); const c = w / 2; [[0.96, "LONG", "-4"], [0.66, "MEDIUM", "0"], [0.36, "CLOSE", "+2"]].forEach(([r, n], i) => { const R = c * r; g.fillStyle = `rgba(24,46,78,${0.26 + i * 0.12})`; g.beginPath(); g.arc(c, c, R, 0, 7); g.fill(); g.strokeStyle = "rgba(226,214,184,.75)"; g.lineWidth = 3.5; g.beginPath(); g.arc(c, c, R, 0, 7); g.stroke(); g.strokeStyle = "rgba(226,214,184,.35)"; g.lineWidth = 2; for (let k = 0; k < 72; k++) { const a = k * Math.PI / 36, l = k % 6 ? 8 : 20; g.beginPath(); g.moveTo(c + Math.cos(a) * R, c + Math.sin(a) * R); g.lineTo(c + Math.cos(a) * (R - l), c + Math.sin(a) * (R - l)); g.stroke(); } }); });
    const disc = new THREE.Mesh(new THREE.CircleGeometry(7.6, 96), new THREE.MeshStandardMaterial({ map: grid, emissiveMap: grid, emissive: 0xffffff, emissiveIntensity: 0.5, transparent: true, roughness: 0.6 })); disc.rotation.x = -Math.PI / 2; disc.position.set(-3.6, -0.02, 0.4); disc.receiveShadow = true; T.add(disc);
    this.C = V(-3.6, 0, 0.4); this.R = { close: 7.6 * 0.30, medium: 7.6 * 0.58, long: 7.6 * 0.90 }; this.bandTags = [["close", 0.36], ["medium", 0.66], ["long", 0.96]].map(([n, r]) => [n, this.tag(n, V(-3.6 + 7.6 * r * 0.72, 0, 0.4 + 7.6 * r * 0.72), 0, "band")]);
    this.my = this.mine(snap, 2.0); this.my.position.copy(this.C); this.root.add(this.my); this.myTag = this.tag(snap.Ship.Name, this.my, 2.9, "mine"); this.foes = []; this.foeAt = null;
    this.key.position.set(-7, 13, 9); this.key.target.position.set(-1, 0, 0); this.key.intensity = 420; this.look(V(-1.5, 7.2, 13.4), V(-1.5, 0.35, 0.1), true);
  }
  spot(i, n, band) { const r = this.R[band], a = -0.10 + (n > 1 ? (i - (n - 1) / 2) * (band === "close" ? 1.15 : band === "medium" ? 0.8 : 0.6) : -0.12); return V(this.C.x + Math.cos(a) * r, 0, this.C.z + Math.sin(a) * r); }
  fresh_fight(snap) {
    const F = snap.Fight; if (!F) return; const list = F.Foes, n = list.length;
    list.forEach((f, i) => { if (!this.foes[i]) { const small = /wasp/.test(f.Kind), g = this.foePic(f.Pic, small ? 1.25 : 1.85); g.position.copy(this.spot(i, n, F.Band)); this.root.add(g); this.foes[i] = { g, tag: this.tag(f.Name, g, small ? 2.2 : 2.8, "threat"), dead: false }; if (f.N > 1) { const h = this.foePic(f.Pic, 1.05); h.position.set(0.9, 0, -0.9); g.add(h); this.foes[i].twin = h; } }
      const o = this.foes[i], s = o.tag.d.querySelector("span") || o.tag.d.appendChild(document.createElement("span")); s.textContent = `hull ${f.Hull[0]} of ${f.Hull[1]}`; if (o.twin) o.twin.visible = f.N > 1; if (f.Out && !o.dead) { o.dead = true; this._sink(o); } });
    const s = this.myTag.d.querySelector("span") || this.myTag.d.appendChild(document.createElement("span")); s.textContent = `hull ${snap.Ship.Hull[0]} of ${snap.Ship.Hull[1]}`;
    this.bandTags.forEach(([b, t]) => t.d.classList.toggle("on", b === F.Band)); if (this.foeAt !== F.Band) { const was = this.foeAt; this.foeAt = F.Band; if (was) this.foes.forEach((o, i) => { if (o.dead) return; const a = o.g.position.clone(), b = this.spot(i, n, F.Band); this.tween(1100, (e) => o.g.position.lerpVectors(a, b, e)); }); }
  }
  _sink(o) { const g = o.g, p = g.position.clone(); o.tag.d.classList.add("gone"); this.tween(1500, (e) => { g.rotation.z = e * 0.9; g.rotation.x = e * 0.5; g.position.set(p.x + e * 1.4, p.y - e * 1.6, p.z - e * 2.5); }).then(() => { g.visible = false; o.tag.hide = true; }); }
  async shot(m) {
    const foe = (i) => this.foes[i] && this.foes[i].g, from = m.From === "me" ? this.my : foe(m.From), to = m.To === "me" ? this.my : foe(m.To); if (!from || !to) return;
    const a = from.position.clone().add(V(m.From === "me" ? 1.2 : -0.8, 1.45, 0.06)), b = to.position.clone().add(V(0, 1.4, 0.1)); if (!m.Hit) b.add(V((m.From === "me" ? 1 : -1) * 3.2, 0.9 + hash(m.D20 || 3) * 0.9, -0.6));
    const c = m.From === "me" ? 0x9be8ff : 0xff7a50, len = a.distanceTo(b), beam = new THREE.Mesh(new THREE.CylinderGeometry(0.045, 0.045, 1, 8, 1, true), new THREE.MeshBasicMaterial({ color: new THREE.Color(c).multiplyScalar(3), transparent: true, blending: THREE.AdditiveBlending, depthWrite: false })); beam.quaternion.setFromUnitVectors(V(0, 1, 0), b.clone().sub(a).normalize()); this.root.add(beam);
    const fx = from.position.x; this.tween(220, (e, k) => (from.position.x = fx - Math.sin(k * Math.PI) * (m.From === "me" ? 0.16 : -0.16)));
    await this.tween(190, (e) => { beam.scale.y = len * e; beam.position.copy(a).lerp(b, e / 2); }, (t) => t);
    this.pop(m.Held ? "Shield" : m.Hit ? "Hit" : "Miss", m.Hit ? b : to.position.clone().add(V(0, 2.4, 0)), m.Held ? "held" : m.Hit ? (m.To === "me" ? "bad" : "good") : "dull");
    if (m.Hit) { this.shake = this.calm ? 0 : m.To === "me" && !m.Held ? 0.34 : 0.16; this.flash(m.Held ? COL.cyan : m.To === "me" ? COL.red : COL.amber, m.To === "me" && !m.Held ? 0.35 : 0.2); this.burst(b, c); const z = to.rotation.z; this.tween(380, (e, k) => (to.rotation.z = z + Math.sin(k * 18) * 0.10 * (1 - k))); }
    await this.tween(440, (e) => (beam.material.opacity = 1 - e)); this.root.remove(beam);
  }
  burst(p, col) { const n = 26, g = new THREE.Group(); g.position.copy(p); this.root.add(g); const mt = new THREE.MeshBasicMaterial({ color: new THREE.Color(col).multiplyScalar(2.4), transparent: true }), d = []; for (let i = 0; i < n; i++) { const m = new THREE.Mesh(new THREE.TetrahedronGeometry(0.05 + hash(i) * 0.08), mt); g.add(m); d.push(V(hash(i) - 0.5, hash(i + 9) - 0.35, hash(i + 5) - 0.5).multiplyScalar(3.6)); } this.tween(620, (e, k) => { g.children.forEach((m, i) => { m.position.copy(d[i]).multiplyScalar(out3(k)); m.rotation.set(k * 9, k * 7, 0); }); mt.opacity = 1 - k; }).then(() => this.scene && this.root.remove(g)); }

  // ---------------------------------------------------------------- the captain's d20
  _die() {
    const geo = new THREE.IcosahedronGeometry(0.62, 0), n = 20, uv = geo.attributes.uv, pos = geo.attributes.position; this.faceN = [];
    const cols = 5, rows = 4; for (let f = 0; f < n; f++) { const cx = (f % cols + 0.5) / cols, cy = 1 - (Math.floor(f / cols) + 0.5) / rows, r = 0.092; for (let k = 0; k < 3; k++) { const a = Math.PI / 2 + k * 2.0944; uv.setXY(f * 3 + k, cx + Math.cos(a) * r, cy + Math.sin(a) * r * cols / rows); }
      const p = [0, 1, 2].map((k) => V(pos.getX(f * 3 + k), pos.getY(f * 3 + k), pos.getZ(f * 3 + k))), c = p[0].clone().add(p[1]).add(p[2]).divideScalar(3), up = p[0].clone().sub(c).normalize(), nn = c.clone().normalize(); this.faceN.push({ n: nn, up }); }
    const num = this.dieNum = [20, 8, 14, 2, 11, 5, 17, 3, 9, 12, 1, 19, 6, 15, 10, 18, 4, 13, 7, 16];
    const t = this.canvasTex("d20", 1280, 1024, (g, w, h) => { g.fillStyle = "#17202e"; g.fillRect(0, 0, w, h); for (let f = 0; f < 20; f++) { const x = (f % 5 + 0.5) * w / 5, y = (Math.floor(f / 5) + 0.5) * h / 4, R = 0.092 * w, s = 1; g.beginPath(); for (let k = 0; k < 3; k++) { const a = -Math.PI / 2 - k * 2.0944; g[k ? "lineTo" : "moveTo"](x + Math.cos(a) * R * s, y + Math.sin(a) * R * s); } g.closePath(); g.fillStyle = num[f] === 20 ? "#7a5414" : num[f] === 1 ? "#5a1c14" : "#1f2c40"; g.fill(); g.strokeStyle = "#e6dcc4"; g.lineWidth = 7; g.stroke(); g.fillStyle = num[f] === 20 ? "#ffd98a" : "#f0e8d2"; g.font = "700 74px 'Bebas Neue', sans-serif"; g.textAlign = "center"; g.textBaseline = "middle"; g.fillText(String(num[f]) + (num[f] === 6 || num[f] === 9 ? "." : ""), x, y + 6); } });
    this.dieTex = t; this.die = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ map: t, emissiveMap: t, emissive: 0xffffff, emissiveIntensity: 0.3, roughness: 0.35, metalness: 0.25, flatShading: true })); this.die.castShadow = true; this.die.visible = false; this.scene.add(this.die); this.dieWaits = false;
  }
  _dieSpot() { const f = this.atTo.clone().sub(this.eyeTo).normalize(), r = f.clone().cross(V(0, 1, 0)).normalize(), u = r.clone().cross(f); return this.eyeTo.clone().add(f.multiplyScalar(6)).add(u.multiplyScalar(-0.75)); }
  _faceQuat(v) { const i = this.dieNum.indexOf(v), F = this.faceN[i], p = this._dieSpot(), z = this.eyeTo.clone().sub(p).normalize(), y = V(0, 1, 0).sub(z.clone().multiplyScalar(z.y)).normalize(), x = y.clone().cross(z), A = new THREE.Matrix4().makeBasis(x, y, z), fx = F.up.clone().cross(F.n), B = new THREE.Matrix4().makeBasis(fx, F.up, F.n); return new THREE.Quaternion().setFromRotationMatrix(A.multiply(B.invert())); }
  hold(on) { this.dieWaits = on; this.die.visible = on; this.canvas.style.cursor = on ? "pointer" : "default"; if (on) { this.dieTex.needsUpdate = true; const p = this._dieSpot(); this.die.position.copy(p); this.die.quaternion.copy(this._faceQuat(20)); const spin = () => { if (!this.dieWaits) return; this.die.rotateY(0.012); this.die.position.y = p.y + Math.sin(performance.now() / 330) * 0.06; requestAnimationFrame(spin); }; spin(); } }
  async roll(r) {
    this.dieWaits = false; const p = this._dieSpot(), q = this._faceQuat(r.D20), ax = V(0.8, 0.5, 0.3).normalize(), d = this.die; d.visible = true; const s = V(p.x - 3.4, p.y + 1.6, p.z);
    await this.tween(760, (e, k) => { const o = out3(k); d.position.set(s.x + (p.x - s.x) * o, p.y + Math.abs(Math.cos(k * Math.PI * 2.5)) * 1.3 * (1 - k), p.z); d.quaternion.copy(q).premultiply(new THREE.Quaternion().setFromAxisAngle(ax, (1 - o) * 15)); }, (t) => t);
    d.quaternion.copy(q); if (r.D20 === 20) this.flash(COL.amber, 0.45); if (r.D20 === 1) this.flash(COL.red, 0.35);
    const gun = /turret| at /.test(r.By), words = [`${r.Total ?? r.D20}${r.Need ? `, needed ${r.Need}` : ""}`, r.Res === "win" ? (gun ? "Hit" : "Success") : r.Res === "lose" ? (gun ? "Miss" : "Failed") : ""]; const tg = this.tag(words[0], d, 1.12, "roll " + r.Res, words[1]); tg.top = true;
    return () => { d.visible = false; tg.d.remove(); this.tags = this.tags.filter((x) => x !== tg); };
  }
}
