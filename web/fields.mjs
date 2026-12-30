// Counting cells under a circle. The same rules as src/slidemap/fields.py; tests compare the two.
// All positions are micrometres from the top left corner of the slide.

export const Z = 1.959964;

/** Read the packed cell file: 5 bytes a cell. x and y are half micrometres, then one byte of flags. */
export function readCells(buffer) {
  const n = Math.floor(buffer.byteLength / 5), v = new DataView(buffer);
  const x = new Float32Array(n), y = new Float32Array(n), positive = new Uint8Array(n), counted = new Uint8Array(n), scorable = new Uint8Array(n);
  for (let i = 0; i < n; i++) {
    x[i] = v.getUint16(i * 5, true) / 2;
    y[i] = v.getUint16(i * 5 + 2, true) / 2;
    const f = v.getUint8(i * 5 + 4);
    positive[i] = f & 1;
    counted[i] = (f >> 1) & 1;
    scorable[i] = (f >> 2) & 1;
  }
  return { n, x, y, positive, counted, scorable };
}

/** Sort cells into square buckets so that a circle only looks at the cells near it. */
export function indexCells(cells, { all = false, bucket = 100 } = {}) {
  const keep = [], box = 50, boxes = new Set();
  let w = 0, h = 0, k = 0;
  for (let i = 0; i < cells.n; i++) if (cells.scorable[i]) boxes.add(Math.floor(cells.y[i] / box) * 65536 + Math.floor(cells.x[i] / box));
  for (let i = 0; i < cells.n; i++) {
    if (!all && !cells.counted[i]) continue;
    keep.push(i);
    k += cells.positive[i];
    w = Math.max(w, cells.x[i]);
    h = Math.max(h, cells.y[i]);
  }
  const cols = Math.floor(w / bucket) + 1, rows = Math.floor(h / bucket) + 1;
  const start = new Uint32Array(cols * rows + 1), at = (i) => Math.floor(cells.y[i] / bucket) * cols + Math.floor(cells.x[i] / bucket);
  for (const i of keep) start[at(i) + 1]++;
  for (let b = 0; b < cols * rows; b++) start[b + 1] += start[b];
  const next = start.slice(), order = new Uint32Array(keep.length);
  for (const i of keep) order[next[at(i)]++] = i;
  // Share of a circle that is tissue: 50 micrometre boxes with any nucleus in a place that can be scored.
  const tissue = (cx, cy, r) => {
    let hit = 0;
    for (let q = Math.floor((cy - r) / box); (q + 0.5) * box <= cy + r; q++) for (let p = Math.floor((cx - r) / box); (p + 0.5) * box <= cx + r; p++)
      if (((p + 0.5) * box - cx) ** 2 + ((q + 0.5) * box - cy) ** 2 <= r * r && boxes.has(q * 65536 + p)) hit++;
    return (hit * box * box) / (Math.PI * r * r);
  };
  return { cells, bucket, cols, rows, start, order, tissue, n: keep.length, k, width: w, height: h };
}

/** Cells and positive cells inside a circle. Pass a function to visit each one. */
export function countCircle(index, cx, cy, r, visit) {
  const { cells, bucket, cols, rows, start, order } = index, r2 = r * r;
  const c0 = Math.max(0, Math.floor((cx - r) / bucket)), c1 = Math.min(cols - 1, Math.floor((cx + r) / bucket));
  const r0 = Math.max(0, Math.floor((cy - r) / bucket)), r1 = Math.min(rows - 1, Math.floor((cy + r) / bucket));
  let n = 0, k = 0;
  for (let q = r0; q <= r1; q++) {
    for (let j = start[q * cols + c0], end = start[q * cols + c1 + 1]; j < end; j++) {
      const i = order[j], dx = cells.x[i] - cx, dy = cells.y[i] - cy;
      if (dx * dx + dy * dy > r2) continue;
      n++;
      k += cells.positive[i];
      if (visit) visit(i);
    }
  }
  return { n, k };
}

/** Score a circle on every point of a grid, keeping those with enough cells. */
export function fieldMap(index, radius, { step = 50, minCells = 100, minTissue = 0.5 } = {}) {
  const cols = Math.ceil((index.width + radius) / step) + 1, rows = Math.ceil((index.height + radius) / step) + 1;
  const n = new Uint32Array(cols * rows), k = new Uint32Array(cols * rows), valid = [];
  for (let r = 0; r < rows; r++) for (let c = 0; c < cols; c++) {
    const x = (c + 0.5) * step, y = (r + 0.5) * step, j = r * cols + c;
    if (index.tissue(x, y, radius) < minTissue) continue; // nobody picks a field that is mostly glass
    const f = countCircle(index, x, y, radius);
    n[j] = f.n;
    k[j] = f.k;
    if (f.n >= minCells) valid.push(j);
  }
  const field = (j) => ({ x: ((j % cols) + 0.5) * step, y: (Math.floor(j / cols) + 0.5) * step, n: n[j], k: k[j], r: radius });
  let hot = -1;
  for (const j of valid) if (hot < 0 || k[j] / n[j] > k[hot] / n[hot]) hot = j;
  return { cols, rows, step, radius, n, k, valid, field, hottest: hot < 0 ? null : field(hot) };
}

/**
 * Random fields that never overlap, so no cell counts twice. Returns fewer than asked when there is no more room.
 * (The Python experiments let fields overlap in that case, and leave such slides out of the comparison.)
 */
export function pickApart(map, count, random = Math.random, taken = []) {
  const free = (list, o) => list.filter((f) => Math.hypot(o.x - f.x, o.y - f.y) >= 2 * map.radius), out = [];
  let pool = taken.reduce(free, map.valid.map(map.field));
  while (out.length < count && pool.length) {
    const f = pool[Math.floor(random() * pool.length)];
    out.push(f);
    pool = free(pool, f);
  }
  return out;
}

export const percent = ({ n, k }) => (n ? (100 * k) / n : NaN);

export const pool = (fields) => fields.reduce((a, f) => ({ n: a.n + f.n, k: a.k + f.k }), { n: 0, k: 0 });

/** 0: 5% or less, 1: between, 2: 30% or more. */
export const category = (v) => (v <= 5 ? 0 : v >= 30 ? 2 : 1);

/** 95% interval if every cell were an independent draw (Wilson). */
export function wilson({ n, k }) {
  if (!n) return [0, 100];
  const p = k / n, d = 1 + (Z * Z) / n, mid = (p + (Z * Z) / (2 * n)) / d;
  const half = (Z * Math.sqrt((p * (1 - p)) / n + (Z * Z) / (4 * n * n))) / d;
  return [Math.max(0, 100 * (mid - half)), Math.min(100, 100 * (mid + half))];
}

// 97.5% points of Student's t for 1 to 30 degrees of freedom.
const T = [12.7062, 4.3027, 3.1824, 2.7764, 2.5706, 2.4469, 2.3646, 2.306, 2.2622, 2.2281, 2.201, 2.1788, 2.1604, 2.1448, 2.1314,
  2.1199, 2.1098, 2.1009, 2.093, 2.086, 2.0796, 2.0739, 2.0687, 2.0639, 2.0595, 2.0555, 2.0518, 2.0484, 2.0452, 2.0423];

/** 95% interval that treats each field as one observation, from how much the fields disagree. */
export function betweenFields(fields) {
  const m = fields.length;
  if (m < 2) return null;
  const all = pool(fields), p = all.k / all.n;
  const sum = fields.reduce((a, f) => a + (f.k - p * f.n) ** 2, 0);
  const half = T[Math.min(m - 1, 30) - 1] * (Math.sqrt((m / (m - 1)) * sum) / all.n);
  // Fields can agree by luck, so never claim more than the cells themselves allow.
  const [lo, hi] = wilson(all);
  return [Math.max(0, Math.min(lo, 100 * (p - half))), Math.min(100, Math.max(hi, 100 * (p + half)))];
}
