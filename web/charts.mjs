// Small SVG charts. Every one is redrawn from data and has a text label for screen readers.

const NS = "http://www.w3.org/2000/svg";

export function el(name, attrs = {}, ...kids) {
  const e = document.createElementNS(NS, name);
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
  e.append(...kids);
  return e;
}

export function svg(width, height, label) {
  return el("svg", { viewBox: `0 0 ${width} ${height}`, role: "group", "aria-label": label });
}

/** Show a note beside the pointer or the focused mark. */
export function tip(box, mark, text) {
  // Marks that take the keyboard also need a name that a screen reader can say.
  if (mark.hasAttribute("tabindex")) {
    mark.setAttribute("role", "img");
    if (!mark.hasAttribute("aria-label")) mark.setAttribute("aria-label", text);
  }
  const show = (e) => {
    box.querySelector(".tip")?.remove();
    const t = document.createElement("div");
    t.className = "tip";
    t.textContent = text;
    box.append(t);
    const b = box.getBoundingClientRect(), m = mark.getBoundingClientRect(), x = (e.clientX ?? m.left + m.width / 2) - b.left;
    t.style.left = `${Math.max(0, Math.min(x + 10, b.width - t.offsetWidth))}px`;
    t.style.top = `${Math.max(0, m.top - b.top - t.offsetHeight - 6)}px`;
  };
  const hide = () => box.querySelector(".tip")?.remove();
  mark.addEventListener("pointerenter", show);
  mark.addEventListener("pointerleave", hide);
  mark.addEventListener("focus", show);
  mark.addEventListener("blur", hide);
}

export const scale = (d0, d1, r0, r1) => (v) => r0 + ((v - d0) / (d1 - d0)) * (r1 - r0);

export function axis(root, x, ticks, y0, y1, unit = "%") {
  for (const t of ticks) {
    root.append(el("line", { x1: x(t), x2: x(t), y1: y0, y2: y1, class: "grid" }));
    root.append(el("text", { x: x(t), y: y1 + 15, "text-anchor": "middle" }, `${t}${unit}`));
  }
}

export function ticksFor(max) {
  const step = [1, 2, 5, 10, 20, 25].find((s) => max / s <= 6) ?? 25, out = [];
  for (let v = 0; v <= max + 1e-9; v += step) out.push(v);
  return out;
}

/** Distribution of all possible fields, with named markers above it. */
export function strip(box, values, { max, markers, cuts }) {
  const W = 460, H = 166, top = 62, base = 138, x = scale(0, max, 8, W - 12), bins = Math.min(40, Math.max(10, Math.round(max)));
  const count = new Array(bins).fill(0);
  for (const v of values) count[Math.min(bins - 1, Math.floor((v / max) * bins))]++;
  const peak = Math.max(1, ...count);
  const s = svg(W, H, `Index of ${values.length} possible fields. ${markers.map((m) => `${m.name} ${m.value.toFixed(1)}%`).join(", ")}.`);
  axis(s, x, ticksFor(max), top, base);
  count.forEach((c, i) => {
    if (!c) return;
    const a = x((i / bins) * max), b = x(((i + 1) / bins) * max), h = Math.max(1.5, ((base - top) * c) / peak);
    const r = el("rect", { x: a + 1, width: Math.max(1, b - a - 2), y: base - h, height: h, rx: Math.min(3, h), class: "bar" });
    s.append(r);
    tip(box, r, `${((i / bins) * max).toFixed(0)} to ${(((i + 1) / bins) * max).toFixed(0)}%: ${((100 * c) / values.length).toFixed(0)}% of fields`);
  });
  for (const c of cuts) if (c < max) {
    s.append(el("line", { x1: x(c), x2: x(c), y1: top - 4, y2: base, class: "ref" }));
    s.append(el("text", { x: x(c), y: top - 8, "text-anchor": "middle" }, `cut-off ${c}%`));
  }
  // Marker names sit in rows of their own, so close values do not collide.
  markers.forEach((m, i) => {
    const px = x(Math.min(m.value, max)), right = px > W - 110;
    s.append(el("line", { x1: px, x2: px, y1: 14, y2: base, class: `mark ${m.cls}` }));
    s.append(el("circle", { cx: px, cy: base, r: 5, class: `dot ${m.cls}` }));
    s.append(el("text", { x: px + (right ? -6 : 6), y: 12 + i * 12, "text-anchor": right ? "end" : "start", class: "strong" }, m.name));
  });
  box.replaceChildren(s);
}

/** Horizontal intervals against one reference value. */
export function intervals(box, rows, { max, reference, name }) {
  const W = 460, left = 150, x = scale(0, max, left, W - 14), step = 38, H = 24 + rows.length * step + 22, base = H - 22;
  const s = svg(W, H, rows.map((r) => `${r.name}: ${r.lo.toFixed(1)} to ${r.hi.toFixed(1)}%`).join(". "));
  axis(s, x, ticksFor(max), 16, base);
  if (reference != null) {
    s.append(el("line", { x1: x(reference), x2: x(reference), y1: 14, y2: base, class: "ref" }));
    s.append(el("text", { x: x(reference), y: 10, "text-anchor": x(reference) > W - 60 ? "end" : "middle", class: "strong" }, name));
  }
  rows.forEach((r, i) => {
    const y = 34 + i * step;
    s.append(el("text", { x: 0, y: y - 2, class: "strong" }, r.name));
    s.append(el("text", { x: 0, y: y + 12 }, r.sub));
    const g = el("g", { tabindex: 0, class: "hit" });
    g.append(el("rect", { x: left, y: y - 14, width: W - left, height: 28, fill: "transparent" }));
    g.append(el("line", { x1: x(r.lo), x2: x(Math.max(r.hi, r.lo + max / 200)), y1: y, y2: y, class: `band ${r.cls}` }));
    g.append(el("circle", { cx: x(r.mid), cy: y, r: 5, class: `dot ${r.cls}` }));
    s.append(g);
    g.setAttribute("aria-label", `${r.name}: ${r.lo.toFixed(1)} to ${r.hi.toFixed(1)}%`);
    tip(box, g, `${r.lo.toFixed(1)} to ${r.hi.toFixed(1)}%`);
  });
  box.replaceChildren(s);
}
