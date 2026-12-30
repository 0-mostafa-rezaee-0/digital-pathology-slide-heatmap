// A small zoomable picture. It loads only the tiles in view, at the sharpness the zoom needs.
// Positions are micrometres on the slide; scale is screen pixels per micrometre.

const TILE = 512;

/** Which tiles cover the view, and from which level. Kept apart from drawing so it can be tested. */
export function tilesInView(levels, view, width, height, density = 1) {
  const need = 1 / (view.scale * density);
  // The coarsest level that is still sharp enough, else the finest there is.
  let z = 0;
  for (let i = 0; i < levels.length; i++) if (levels[i].mpp <= need * 1.15) z = i;
  const span = TILE * levels[z].mpp, out = [];
  const x0 = view.x - width / 2 / view.scale, y0 = view.y - height / 2 / view.scale;
  const x1 = view.x + width / 2 / view.scale, y1 = view.y + height / 2 / view.scale;
  for (let r = Math.max(0, Math.floor(y0 / span)); r * span < y1 && r < levels[z].rows; r++)
    for (let c = Math.max(0, Math.floor(x0 / span)); c * span < x1 && c < levels[z].cols; c++)
      if (levels[z].has.has(`${c}_${r}`)) out.push({ z, c, r, x: c * span, y: r * span, span });
  return out;
}

export class Viewer {
  constructor(canvas, { overlay, pick }) {
    this.canvas = canvas;
    this.overlay = overlay;
    this.pick = pick;
    this.view = { x: 0, y: 0, scale: 0.05 };
    this.images = new Map();
    this.pointers = new Map();
    canvas.addEventListener("pointerdown", (e) => this.down(e));
    canvas.addEventListener("pointermove", (e) => this.move(e));
    for (const t of ["pointerup", "pointercancel"]) canvas.addEventListener(t, (e) => this.up(e));
    canvas.addEventListener("wheel", (e) => {
      e.preventDefault();
      const b = canvas.getBoundingClientRect();
      this.zoom(Math.exp(-e.deltaY * (e.deltaMode ? 0.05 : 0.0016)), e.clientX - b.left, e.clientY - b.top);
    }, { passive: false });
    canvas.addEventListener("keydown", (e) => this.key(e));
    canvas.addEventListener("focus", () => this.paint());
    canvas.addEventListener("blur", () => this.paint());
    new ResizeObserver(() => this.paint()).observe(canvas);
  }

  open(slide) {
    this.slide = slide;
    this.images.clear();
    this.fit();
  }

  close() {
    this.slide = null;
    this.pointers.clear();
    this.canvas.getContext("2d").clearRect(0, 0, this.canvas.width, this.canvas.height);
  }

  get size() { return [this.canvas.clientWidth || 1, this.canvas.clientHeight || 1]; }

  fit() {
    if (!this.slide) return;
    const [w, h] = this.size, b = this.slide.box;
    this.unfitted = w < 20 || h < 20; // hidden or not laid out yet: fit again at the first real size
    this.view = { x: (b[0] + b[2]) / 2, y: (b[1] + b[3]) / 2, scale: 0.94 * Math.min(w / (b[2] - b[0]), h / (b[3] - b[1])) };
    this.least = this.view.scale * 0.5;
    this.paint();
  }

  goTo(x, y, scale = this.view.scale) {
    this.view = { x, y, scale };
    this.clamp();
    this.paint();
  }

  clamp() {
    const b = this.slide.box, v = this.view;
    v.scale = Math.min(4, Math.max(this.least, v.scale));
    v.x = Math.min(b[2], Math.max(b[0], v.x));
    v.y = Math.min(b[3], Math.max(b[1], v.y));
  }

  toSlide(px, py) {
    const [w, h] = this.size, v = this.view;
    return [v.x + (px - w / 2) / v.scale, v.y + (py - h / 2) / v.scale];
  }

  toScreen(x, y) {
    const [w, h] = this.size, v = this.view;
    return [(x - v.x) * v.scale + w / 2, (y - v.y) * v.scale + h / 2];
  }

  /** Zoom and keep the point under the pointer where it is. */
  zoom(factor, px = this.size[0] / 2, py = this.size[1] / 2) {
    if (!this.slide) return;
    const [x, y] = this.toSlide(px, py);
    this.view.scale = Math.min(4, Math.max(this.least, this.view.scale * factor));
    const [w, h] = this.size;
    this.view.x = x - (px - w / 2) / this.view.scale;
    this.view.y = y - (py - h / 2) / this.view.scale;
    this.clamp();
    this.paint();
  }

  down(e) {
    if (e.button || !this.slide) return; // only the main button or a finger
    this.canvas.setPointerCapture(e.pointerId);
    this.pointers.set(e.pointerId, [e.clientX, e.clientY]);
    if (this.pointers.size === 1) this.press = { x: e.clientX, y: e.clientY, moved: false };
    else if (this.press) this.press.moved = true;
  }

  move(e) {
    const old = this.pointers.get(e.pointerId);
    if (!old) return;
    const now = [e.clientX, e.clientY];
    if (this.pointers.size === 1) {
      if (!this.press.moved && Math.hypot(now[0] - this.press.x, now[1] - this.press.y) < 5) return;
      this.press.moved = true;
      this.view.x -= (now[0] - old[0]) / this.view.scale;
      this.view.y -= (now[1] - old[1]) / this.view.scale;
      this.clamp();
    } else {
      const other = [...this.pointers].find(([id]) => id !== e.pointerId)[1], b = this.canvas.getBoundingClientRect();
      const gap = (p) => Math.hypot(p[0] - other[0], p[1] - other[1]) || 1;
      this.zoom(gap(now) / gap(old), (now[0] + other[0]) / 2 - b.left, (now[1] + other[1]) / 2 - b.top);
    }
    this.pointers.set(e.pointerId, now);
    this.paint();
  }

  up(e) {
    const tap = this.pointers.size === 1 && this.press && !this.press.moved && e.type === "pointerup";
    this.pointers.delete(e.pointerId);
    if (tap) {
      const b = this.canvas.getBoundingClientRect();
      this.pick(...this.toSlide(e.clientX - b.left, e.clientY - b.top));
    }
  }

  key(e) {
    const step = 60 / this.view.scale, v = this.view;
    const act = {
      ArrowLeft: () => (v.x -= step), ArrowRight: () => (v.x += step), ArrowUp: () => (v.y -= step), ArrowDown: () => (v.y += step),
      "+": () => this.zoom(1.5), "=": () => this.zoom(1.5), "-": () => this.zoom(1 / 1.5), 0: () => this.fit(),
      Enter: () => this.pick(v.x, v.y),
    }[e.key];
    if (!act || !this.slide || e.ctrlKey || e.metaKey || e.altKey) return;
    e.preventDefault();
    act();
    this.clamp();
    this.paint();
  }

  image(t) {
    const id = `${t.z}/${t.c}_${t.r}`, slide = this.slide;
    let im = this.images.get(id);
    if (!im) {
      im = new Image();
      im.decoding = "async";
      im.onload = () => { im.ready = true; if (this.slide === slide) this.paint(); };
      im.onerror = () => { if (this.images.get(id) === im) this.images.delete(id); }; // ask again next time
      im.src = `data/${slide.id}/${id}.webp`;
    }
    // Re-insert, so the oldest unused tiles are the first to go.
    this.images.delete(id);
    this.images.set(id, im);
    if (this.images.size > 400) this.images.delete(this.images.keys().next().value);
    return im;
  }

  paint() {
    if (this.waiting || !this.slide) return;
    this.waiting = true;
    requestAnimationFrame(() => { this.waiting = false; if (this.slide) this.draw(); });
  }

  draw() {
    if (this.unfitted && this.size[0] >= 20 && this.size[1] >= 20) return this.fit();
    const [w, h] = this.size, d = Math.min(2, globalThis.devicePixelRatio || 1), c = this.canvas;
    if (c.width !== Math.round(w * d) || c.height !== Math.round(h * d)) { c.width = Math.round(w * d); c.height = Math.round(h * d); }
    const g = c.getContext("2d");
    g.setTransform(d, 0, 0, d, 0, 0);
    g.fillStyle = this.slide.glass;
    g.fillRect(0, 0, w, h);
    const levels = this.slide.levels, sharp = tilesInView(levels, this.view, w, h, d), last = levels.length - 1;
    const put = (t) => {
      const im = this.image(t);
      if (!im.ready) return;
      const [x, y] = this.toScreen(t.x, t.y), s = t.span * this.view.scale;
      // Whole pixels, or hairlines show between tiles.
      const x0 = Math.round(x), y0 = Math.round(y);
      g.drawImage(im, x0, y0, Math.round(x + s) - x0, Math.round(y + s) - y0);
    };
    // The coarsest level goes underneath, so there is never a hole while tiles load.
    if (!sharp.length || sharp[0].z !== last) tilesInView([levels[last]], this.view, w, h, d).forEach((t) => put({ ...t, z: last }));
    sharp.forEach(put);
    this.overlay(g, this, w, h);
    if (globalThis.document?.activeElement === c && c.matches?.(":focus-visible")) {
      g.strokeStyle = "#191919";
      g.lineWidth = 1.5;
      g.beginPath();
      g.moveTo(w / 2 - 10, h / 2); g.lineTo(w / 2 + 10, h / 2); g.moveTo(w / 2, h / 2 - 10); g.lineTo(w / 2, h / 2 + 10);
      g.stroke();
    }
    this.scaleBar(g, h);
  }

  scaleBar(g, h) {
    const um = [10, 20, 50, 100, 200, 500, 1000, 2000, 5000].find((v) => v * this.view.scale >= 70) ?? 10000, px = um * this.view.scale;
    g.fillStyle = "rgba(255,255,255,.85)";
    g.fillRect(10, h - 36, px + 16, 27);
    g.fillStyle = "#191919";
    g.fillRect(18, h - 16, px, 3);
    g.font = "12px system-ui, sans-serif";
    g.fillText(um >= 1000 ? `${um / 1000} mm` : `${um} µm`, 18, h - 21);
  }
}
