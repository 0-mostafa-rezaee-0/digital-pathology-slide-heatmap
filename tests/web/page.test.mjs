import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { tilesInView } from "../../web/viewer.mjs";
import { openPage } from "./harness.mjs";

const data = (f) => JSON.parse(readFileSync(new URL(`../../web/data/${f}`, import.meta.url)));
const slides = data("slides.json").slides, number = (t) => parseFloat(t);

test("the page opens on the first slide with its scores", async () => {
  const p = await openPage();
  assert.equal(p.$("fail").hidden, true);
  assert.equal(p.$("slide").options.length, slides.length);
  assert.ok(Math.abs(number(p.text("whole")) - slides[0].index) < 0.15, `${p.text("whole")} against ${slides[0].index}`);
  assert.ok(Math.abs(number(p.text("hot")) - slides[0].hottest) < 1, `${p.text("hot")} against ${slides[0].hottest}`);
  assert.equal(p.text("you"), "–");
  assert.deepEqual(p.missing, []);
  assert.ok(p.loaded.length > 0);
});

test("every slide opens and agrees with the measured results", async () => {
  const p = await openPage();
  for (const s of slides) {
    p.choose("slide", s.id);
    await p.tick(250);
    assert.equal(p.$("fail").hidden, true);
    assert.ok(Math.abs(number(p.text("whole")) - s.index) < 0.15);
    assert.ok(Math.abs(number(p.text("hot")) - s.hottest) < 1.5, `${s.id}: ${p.text("hot")} against ${s.hottest}`);
  }
  assert.deepEqual(p.missing, []);
});

test("random fields add up, can be removed, undone and cleared", async () => {
  const p = await openPage();
  p.click("add-five");
  const rows = [...p.$("list").rows].map((r) => [...r.cells].slice(1, 3).map((c) => number(c.textContent)));
  assert.equal(rows.length, 5);
  const n = rows.reduce((a, r) => a + r[0], 0), k = rows.reduce((a, r) => a + r[1], 0);
  assert.equal(p.text("you"), `${((100 * k) / n).toFixed(1)}%`);
  assert.equal(p.$("interval-chart").querySelectorAll(".band").length, 2);
  p.$("list").rows[0].querySelectorAll("button")[1].click();
  assert.equal(p.$("list").rows.length, 4);
  p.click("undo");
  assert.equal(p.$("list").rows.length, 3);
  p.click("clear");
  assert.equal(p.$("list-box").hidden, true);
  assert.equal(p.$("undo").disabled, true);
});

test("a tap drops a field, a drag does not, and empty glass is refused", async () => {
  const p = await openPage();
  p.click("add-hot"); // the view is now centred on tissue
  await p.tick(50);
  p.tap(450, 320);
  assert.equal(p.$("list").rows.length, 1);
  p.drag(450, 320, 500, 380);
  assert.equal(p.$("list").rows.length, 1);
  p.click("zoom-fit");
  p.tap(1, 1);
  assert.equal(p.$("list").rows.length, 1);
  assert.match(p.text("say"), /Pick a place/);
});

test("the same place cannot be counted twice, and only the main button drops", async () => {
  const p = await openPage();
  p.click("add-hot");
  await p.tick(50);
  p.tap(450, 320);
  p.tap(455, 322);
  p.press("ArrowRight"); // still overlaps, though the centre is well away
  p.press("ArrowRight");
  p.press("Enter");
  assert.equal(p.$("list").rows.length, 1);
  assert.match(p.text("say"), /count twice/);
});

test("a slide that loads behind another tab still opens in full view", async () => {
  const p = await openPage({ width: 1, height: 1 });
  p.resize(900, 640);
  p.click("tab-slide");
  await p.tick(200);
  p.press("Enter");
  assert.ok(p.view() > 0.02, String(p.view()));
});

test("keyboard alone can move, zoom and drop a field", async () => {
  const p = await openPage();
  p.click("add-hot");
  for (const k of ["ArrowLeft", "ArrowRight", "+", "-", "Enter"]) p.press(k);
  assert.equal(p.$("list").rows.length, 1);
});

test("blind mode hides every answer until asked", async () => {
  const p = await openPage();
  p.click("blind");
  p.click("add-one");
  for (const id of ["whole", "hot"]) assert.equal(p.text(id), "?");
  assert.equal(p.$("ramp").hidden, true);
  assert.equal(p.$("strip").querySelector("svg"), null);
  assert.equal(p.$("interval-chart").querySelector(".ref"), null);
  // The end of the axis must not give the hottest field away.
  const label = p.$("interval-chart").querySelector("svg").getAttribute("aria-label"), top = Math.max(...label.match(/to ([\d.]+)%/g).map((t) => parseFloat(t.slice(3))));
  const ticks = [...p.$("interval-chart").querySelectorAll("text")].map((t) => parseFloat(t.textContent)).filter((v) => !Number.isNaN(v));
  assert.ok(Math.max(...ticks.filter((v) => v <= 100)) <= Math.max(10, Math.ceil(top / 10) * 10));
  assert.doesNotMatch(p.text("say"), /above|below|match/);
  p.click("blind");
  assert.notEqual(p.text("whole"), "?");
  assert.equal(p.$("list").rows.length, 1);
});

test("another field size starts a new count", async () => {
  const p = await openPage();
  p.click("add-one");
  const before = p.text("hot");
  p.choose("radius", "150");
  assert.equal(p.$("list-box").hidden, true);
  assert.notEqual(p.text("hot"), before);
});

test("the slide and the heat map are really drawn", async () => {
  const p = await openPage();
  await p.tick(300);
  const on = p.picture();
  p.check("heat", false);
  await p.tick(50);
  const off = p.picture();
  assert.ok(on.length > 20000);
  assert.notDeepEqual(on, off);
});

test("tabs switch and the results page fills from the data", async () => {
  const p = await openPage(), r = data("results.json");
  p.click("tab-results");
  assert.equal(p.$("panel-results").hidden, false);
  assert.equal(p.$("panel-slide").hidden, true);
  const text = p.text("panel-results");
  assert.match(text, new RegExp(`${r.summary.slides_used} biopsies`));
  assert.doesNotMatch(text, /NaN|undefined|null/);
  assert.equal(p.$("panel-results").querySelectorAll("svg").length, 3);
});

test("a missing file is told to the reader", async () => {
  const p = await openPage({ broken: "cells.bin" });
  assert.equal(p.$("fail").hidden, false);
  assert.match(p.text("fail"), /did not load/);
  assert.ok(p.$("zoom-in").disabled && p.$("add-one").disabled);
  p.press("Enter"); // nothing to act on, and nothing may break
  p.press("+");
  assert.ok(p.$("panel-results").querySelector("svg"), "the results do not depend on the slide");
});

test("a slide that fails never shows another slide's numbers, and the next one works", async () => {
  const p = await openPage({ broken: `${slides[1].id}/cells.bin` });
  p.click("add-one");
  p.choose("slide", slides[1].id);
  assert.equal(p.text("whole"), "–"); // while loading
  await p.tick(100);
  assert.equal(p.$("fail").hidden, false);
  assert.equal(p.text("whole"), "–");
  assert.equal(p.text("slide-note"), "");
  assert.ok(p.$("add-one").disabled && p.$("radius").disabled);
  p.choose("slide", slides[2].id);
  await p.tick(250);
  assert.equal(p.$("fail").hidden, true);
  assert.ok(!p.$("add-one").disabled && !p.$("zoom-in").disabled && !p.$("radius").disabled);
  assert.ok(Math.abs(number(p.text("whole")) - slides[2].index) < 0.15);
});

test("the viewer asks for the level that fits the zoom", () => {
  const all = (cols, rows) => new Set(Array.from({ length: cols * rows }, (_, i) => `${i % cols}_${Math.floor(i / cols)}`));
  const levels = [{ mpp: 0.5, cols: 8, rows: 8, has: all(8, 8) }, { mpp: 1, cols: 4, rows: 4, has: all(4, 4) }, { mpp: 2, cols: 2, rows: 2, has: all(2, 2) }];
  const z = (scale, d) => tilesInView(levels, { x: 1000, y: 1000, scale }, 400, 400, d)[0].z;
  assert.deepEqual([z(4), z(2), z(1), z(0.5), z(0.05)], [0, 0, 1, 2, 2]);
  assert.equal(z(1, 2), 0);
  const near = tilesInView(levels, { x: 128, y: 128, scale: 2 }, 256, 256);
  assert.deepEqual(near.map((t) => `${t.c}_${t.r}`), ["0_0"]);
});

test("no address outside the site is loaded, and the headers forbid it", () => {
  for (const f of ["index.html", "app.mjs", "viewer.mjs", "charts.mjs", "results.mjs", "fields.mjs", "style.css"]) {
    const s = readFileSync(new URL(`../../web/${f}`, import.meta.url), "utf8");
    assert.doesNotMatch(s, /(src|import|fetch|url)\s*[=(]\s*["']?https?:/, f);
  }
  const csp = JSON.parse(readFileSync(new URL("../../web/vercel.json", import.meta.url))).headers[0].headers[0].value;
  assert.match(csp, /default-src 'self'/);
});
