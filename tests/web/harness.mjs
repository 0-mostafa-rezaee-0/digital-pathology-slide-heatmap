// Loads the real page in jsdom with a real canvas behind it. No browser is involved,
// so this checks behaviour and drawing, not layout.
import { readFileSync } from "node:fs";
import { createCanvas, ImageData, loadImage } from "@napi-rs/canvas";
import { JSDOM } from "jsdom";

const WEB = new URL("../../web/", import.meta.url);
const tick = (ms = 0) => new Promise((r) => setTimeout(r, ms));

export async function openPage({ width = 900, height = 640, broken = null } = {}) {
  const dom = new JSDOM(readFileSync(new URL("index.html", WEB), "utf8").replace(/<script[^>]*><\/script>/, ""), { url: "http://localhost/", pretendToBeVisual: true });
  const { window } = dom, { document } = window, loaded = [], missing = [];
  Object.defineProperty(window.HTMLElement.prototype, "clientWidth", { get: () => width, configurable: true });
  Object.defineProperty(window.HTMLElement.prototype, "clientHeight", { get: () => height, configurable: true });
  window.HTMLElement.prototype.setPointerCapture = () => {};
  const backing = new WeakMap(), real = (e) => {
    let k = backing.get(e);
    if (!k || k.width !== e.width || k.height !== e.height) backing.set(e, k = createCanvas(e.width, e.height));
    return k;
  };
  const unwrap = (v) => (v instanceof window.HTMLCanvasElement ? real(v) : v?.picture ?? v);
  window.HTMLCanvasElement.prototype.getContext = function () {
    const e = this;
    return new Proxy({}, {
      get: (_, p) => { const g = real(e).getContext("2d"), v = g[p]; return typeof v === "function" ? (...a) => g[p](...a.map(unwrap)) : v; },
      set: (_, p, v) => { real(e).getContext("2d")[p] = v; return true; },
    });
  };
  const file = (u) => new URL(String(u).replace(/^http:\/\/localhost\//, ""), WEB);
  class FakeImage {
    set src(u) {
      let bytes;
      try { bytes = readFileSync(file(u)); } catch { missing.push(u); return; }
      loaded.push(u);
      loadImage(bytes).then((p) => { this.picture = p; this.onload?.(); });
    }
  }
  const globals = {
    window, document, ImageData, Image: FakeImage, Option: window.Option, devicePixelRatio: 1,
    requestAnimationFrame: (f) => setTimeout(f, 0), ResizeObserver: class { observe() {} },
    fetch: async (u) => {
      if (broken && String(u).includes(broken)) return { ok: false, status: 404 };
      const b = readFileSync(file(u));
      return { ok: true, status: 200, json: async () => JSON.parse(b), arrayBuffer: async () => b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength) };
    },
  };
  for (const [k, v] of Object.entries(globals)) Object.defineProperty(globalThis, k, { value: v, configurable: true, writable: true });
  const $ = (id) => document.getElementById(id);
  await import(new URL(`app.mjs?${Math.random()}`, WEB));
  await tick(150);
  const canvas = $("canvas"), pointer = (type, x, y, id = 1) => {
    const e = new window.MouseEvent(type, { clientX: x, clientY: y, bubbles: true });
    Object.defineProperty(e, "pointerId", { value: id });
    canvas.dispatchEvent(e);
  };
  return {
    $, document, window, loaded, missing, tick,
    text: (id) => $(id).textContent,
    click: (id) => $(id).click(),
    choose: (id, v) => { $(id).value = v; $(id).dispatchEvent(new window.Event("change")); },
    check: (id, on) => { $(id).checked = on; $(id).dispatchEvent(new window.Event("change")); },
    tap: (x, y) => { pointer("pointerdown", x, y); pointer("pointerup", x, y); },
    drag: (x0, y0, x1, y1) => { pointer("pointerdown", x0, y0); pointer("pointermove", x1, y1); pointer("pointerup", x1, y1); },
    pointer,
    resize: (w, h) => { width = w; height = h; },
    view: () => globalThis.slideViewer.view.scale,
    press: (key) => canvas.dispatchEvent(new window.KeyboardEvent("keydown", { key, bubbles: true, cancelable: true })),
    picture: () => real(canvas).toBuffer("image/png"),
  };
}
