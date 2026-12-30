import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { betweenFields, category, countCircle, fieldMap, indexCells, percent, pickApart, pool, readCells, wilson } from "../../web/fields.mjs";

const golden = JSON.parse(readFileSync(new URL("../golden.json", import.meta.url)));
const bytes = Buffer.from(golden.cells, "base64"), cells = readCells(bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.length));
const index = indexCells(cells), map = fieldMap(index, 250), near = (a, b, d = 1e-3) => assert.ok(Math.abs(a - b) <= d, `${a} is not ${b}`);

test("same cells and slide index as Python", () => {
  assert.equal(index.n, golden.counted);
  near(percent(index), golden.index, 1e-9);
});

test("same fields, counts and hottest place as Python", () => {
  assert.equal(map.valid.length, golden.fields);
  assert.deepEqual({ ...map.hottest, r: undefined }, { ...golden.hottest, r: undefined });
  for (const f of golden.sample) assert.deepEqual(countCircle(index, f.x, f.y, 250), { n: f.n, k: f.k });
});

test("same fields as Python at the other two sizes", () => {
  for (const s of golden.sizes) {
    const m = fieldMap(index, s.radius);
    assert.equal(m.valid.length, s.fields);
    assert.deepEqual([m.hottest.n, m.hottest.k], [s.n, s.k]);
  }
});

test("same intervals as Python", () => {
  for (const g of golden.intervals) {
    wilson(pool(g.fields)).forEach((v, i) => near(v, g.cells[i]));
    betweenFields(g.fields).forEach((v, i) => near(v, g.between[i], 0.01));
  }
});

test("same groups as Python", () => { for (const [v, g] of golden.groups) assert.equal(category(v), g); });

test("a circle visits exactly the cells inside it, also at the edge of the slide", () => {
  for (const [x, y, r] of [[100, 100, 180], [2600, 1900, 90], [1300, 1000, 5000], [-900, 0, 100]]) {
    let n = 0, k = 0;
    const seen = [];
    for (let i = 0; i < cells.n; i++) if (cells.counted[i] && (cells.x[i] - x) ** 2 + (cells.y[i] - y) ** 2 <= r * r) { n++; k += cells.positive[i]; }
    assert.deepEqual(countCircle(index, x, y, r, (i) => seen.push(i)), { n, k });
    assert.equal(new Set(seen).size, n);
  }
});

test("random fields keep apart from each other and from those already there", () => {
  const first = pickApart(map, 2), more = pickApart(map, 2, Math.random, first), all = [...first, ...more];
  assert.equal(all.length, 4);
  for (let i = 0; i < 4; i++) for (let j = 0; j < i; j++) assert.ok(Math.hypot(all[i].x - all[j].x, all[i].y - all[j].y) >= 500);
  // The made-up slide has no room for fifty of them: fewer come back, none overlap.
  const many = pickApart(map, 50);
  assert.ok(many.length > 4 && many.length < 50);
});

test("no cells, no crash", () => {
  const none = indexCells(readCells(new ArrayBuffer(0))), m = fieldMap(none, 250);
  assert.equal(m.hottest, null);
  assert.deepEqual(pickApart(m, 3), []);
  assert.deepEqual(wilson({ n: 0, k: 0 }), [0, 100]);
  assert.equal(betweenFields([{ n: 100, k: 3 }]), null);
});
