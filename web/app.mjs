import { betweenFields, category, countCircle, fieldMap, indexCells, percent, pickApart, pool, readCells, wilson } from "./fields.mjs";
import { Viewer } from "./viewer.mjs";
import { intervals, strip } from "./charts.mjs";
import { showResults } from "./results.mjs";

const $ = (id) => document.getElementById(id);
const num = (v, d = 1) => `${v.toFixed(d)}%`;
const WORDS = ["5% or less", "between 5% and 30%", "30% or more"];
const HEAT = [181, 23, 138];

const state = { slide: null, index: null, map: null, fields: [], blind: false, radius: 250 };
let slides = [], loading = 0;

const get = async (url, kind) => {
  const r = await fetch(url);
  if (!r.ok) throw new Error(`${url} did not load (${r.status})`);
  return r[kind]();
};
const fail = (e) => { $("fail").textContent = `Something did not load: ${e.message}. Reload the page to try again.`; $("fail").hidden = false; };

const viewer = globalThis.slideViewer = new Viewer($("canvas"), { overlay: draw, pick: drop });

// ---------- drawing on the slide ----------

function heatPicture(map, top) {
  const c = document.createElement("canvas");
  c.width = map.cols;
  c.height = map.rows;
  const g = c.getContext("2d"), im = g.createImageData(map.cols, map.rows);
  for (const j of map.valid) {
    const v = Math.min(1, (100 * map.k[j]) / map.n[j] / top);
    im.data.set([...HEAT, Math.round(20 + 190 * v)], j * 4);
  }
  g.putImageData(im, 0, 0);
  return c;
}

function draw(g, v, w, h) {
  const { map, index, fields, blind, heat } = state;
  if (!map) return;
  if ($("heat").checked && !blind) {
    const [x, y] = v.toScreen(0, 0), s = map.step * v.view.scale;
    g.imageSmoothingEnabled = true;
    // Fade the map out when single cells become visible.
    g.globalAlpha = Math.max(0.25, Math.min(1, 1.25 - v.view.scale));
    g.drawImage(heat, x, y, map.cols * s, map.rows * s);
    g.globalAlpha = 1;
  }
  if ($("dots").checked && v.view.scale >= 0.35) {
    const [x, y] = v.toSlide(w / 2, h / 2), reach = Math.hypot(w, h) / 2 / v.view.scale, seen = [[], []];
    countCircle(index, x, y, reach, (i) => seen[index.cells.positive[i]].push(i));
    seen.forEach((list, brown) => {
      g.strokeStyle = brown ? "#c2184f" : "#0b57c4";
      g.lineWidth = brown ? 2 : 1.25;
      g.beginPath();
      for (const i of list) {
        const [px, py] = v.toScreen(index.cells.x[i], index.cells.y[i]), r = Math.max(2, 4.5 * v.view.scale);
        g.moveTo(px + r, py);
        g.arc(px, py, r, 0, 7);
      }
      g.stroke();
    });
  }
  const ring = (f, name, colour) => {
    const [x, y] = v.toScreen(f.x, f.y), r = f.r * v.view.scale;
    g.beginPath(); g.arc(x, y, r, 0, 7);
    g.lineWidth = 5; g.strokeStyle = "rgba(255,255,255,.9)"; g.stroke();
    g.lineWidth = 2.5; g.strokeStyle = colour; g.stroke();
    if (!name) return;
    g.font = "600 13px system-ui, sans-serif";
    const t = g.measureText(name).width;
    g.fillStyle = colour;
    g.fillRect(x - t / 2 - 5, y - r - 11, t + 10, 20);
    g.fillStyle = "#fff";
    g.fillText(name, x - t / 2, y - r + 4);
  };
  if (!blind && map.hottest) ring(map.hottest, "hottest", "#8f1270");
  fields.forEach((f, i) => ring(f, String(i + 1), "#191919"));
}

// ---------- fields ----------

function drop(x, y) {
  const f = countCircle(state.index, x, y, state.radius);
  const near = state.fields.findIndex((o) => Math.hypot(o.x - x, o.y - y) < 2 * state.radius);
  if (near >= 0) return say(`That overlaps field ${near + 1}, so some cells would count twice. Pick a place farther away.`);
  if (f.n < 20) return say(f.n ? `Only ${f.n} tumour-like cells there. Pick a place with more tissue.` : "No tumour-like cells there. Pick a place on the tissue.");
  state.fields.push({ x, y, r: state.radius, ...f });
  update();
}

const say = (t) => { $("say").textContent = t; };

function add(count) {
  const got = pickApart(state.map, count, Math.random, state.fields);
  if (!got.length) return say("No room for another separate field of this size. Try a smaller field, or clear yours first.");
  state.fields.push(...got);
  update();
  if (got.length < count) say(`Only ${got.length} more separate ${got.length === 1 ? "field" : "fields"} fitted. ${$("say").textContent}`);
}

function setRadius() {
  state.radius = Number($("radius").value);
  state.map = fieldMap(state.index, state.radius);
  const values = state.map.valid.map((j) => (100 * state.map.k[j]) / state.map.n[j]);
  state.values = values;
  state.top = Math.max(10, Math.ceil(Math.max(0, ...values) / 10) * 10);
  state.heat = heatPicture(state.map, state.top);
  $("ramp-hi").textContent = `${state.top}%`;
}

// ---------- words and numbers beside the slide ----------

function message() {
  const { fields, index, values, blind } = state, whole = percent(index);
  if (!fields.length) {
    if (blind) return "The answers are hidden. Pick the fields you would trust, then show the answers.";
    if (!values.length) return "This slide has no field of this size with 100 tumour-like cells.";
    const near = values.filter((v) => Math.abs(v - whole) <= 5).length / values.length;
    return `One field of this size lands within 5 points of the whole slide in ${Math.round(100 * near)}% of the places you could put it.`;
  }
  if (blind) return `${fields.length === 1 ? "One field" : `${fields.length} fields`} so far. Show the answers when you are done.`;
  const mine = percent(pool(fields)), gap = mine - whole, size = Math.abs(gap).toFixed(1);
  const first = Math.abs(gap) < 0.05 ? "Your score matches the whole slide." : `Your score is ${size} points ${gap > 0 ? "above" : "below"} the whole slide.`;
  const a = category(mine), b = category(whole);
  return a === b ? `${first} Both fall in the same group: ${WORDS[a]}.` : `${first} That changes the group: yours is ${WORDS[a]}, the slide's is ${WORDS[b]}.`;
}

function update() {
  if (!state.map) return;
  const { fields, index, map, blind, values, top } = state, whole = percent(index), mine = pool(fields);
  $("you").textContent = fields.length ? num(percent(mine)) : "–";
  $("you-sub").textContent = fields.length ? `${mine.n.toLocaleString("en")} cells in ${fields.length} ${fields.length === 1 ? "field" : "fields"}` : "No field yet";
  $("whole").textContent = blind ? "?" : num(whole);
  $("whole-sub").textContent = blind ? "Hidden" : `${index.n.toLocaleString("en")} cells`;
  $("hot").textContent = blind ? "?" : map.hottest ? num(percent(map.hottest)) : "–";
  $("hot-sub").textContent = blind ? "Hidden" : map.hottest ? `best of ${map.valid.length.toLocaleString("en")} places` : "no field is large enough";
  say(message());
  for (const id of ["zoom-in", "zoom-out", "zoom-fit", "radius"]) $(id).disabled = false;
  $("add-one").disabled = $("add-five").disabled = !map.valid.length;
  $("blind").disabled = false;
  $("undo").disabled = $("clear").disabled = !fields.length;
  $("add-hot").disabled = blind || !map.hottest;
  $("ramp").hidden = blind || !$("heat").checked;
  $("blind").setAttribute("aria-pressed", String(blind));
  $("blind").textContent = blind ? "Show the answers" : "Try it blind";

  const markers = [];
  if (!blind) markers.push({ name: "whole slide", value: whole, cls: "m-whole" });
  if (!blind && map.hottest) markers.push({ name: "hottest", value: percent(map.hottest), cls: "m-hot" });
  if (fields.length) markers.push({ name: "you", value: percent(mine), cls: "m-you" });
  if (blind) $("strip").textContent = "Hidden while you try it blind.";
  else strip($("strip"), values, { max: top, markers, cuts: [5, 30] });

  $("intervals").hidden = !fields.length;
  if (fields.length) {
    const [lo, hi] = wilson(mine), rows = [{ name: "Cells as evidence", sub: `${mine.n.toLocaleString("en")} cells`, lo, hi, mid: percent(mine), cls: "m-you" }];
    const wide = betweenFields(fields);
    if (wide) rows.push({ name: "Fields as evidence", sub: `${fields.length} fields`, lo: wide[0], hi: wide[1], mid: percent(mine), cls: "m-you" });
    intervals($("interval-chart"), rows, { max: Math.min(100, Math.max(blind ? 10 : top, 10 * Math.ceil(Math.max(...rows.map((r) => r.hi)) / 10))), reference: blind ? null : whole, name: "whole slide" });
  }

  $("list-box").hidden = !fields.length;
  $("list").replaceChildren(...fields.map((f, i) => {
    const tr = document.createElement("tr"), cell = (t) => Object.assign(document.createElement("td"), { textContent: t });
    const go = Object.assign(document.createElement("button"), { className: "small", textContent: "Look" });
    const del = Object.assign(document.createElement("button"), { className: "small", textContent: "Remove" });
    go.setAttribute("aria-label", `Look at field ${i + 1}`);
    del.setAttribute("aria-label", `Remove field ${i + 1}`);
    go.onclick = () => look(f);
    del.onclick = () => {
      fields.splice(i, 1);
      update();
      // The table was rebuilt: keep the keyboard where it was.
      ($("list").rows[Math.min(i, fields.length - 1)]?.querySelectorAll("button")[1] ?? $("add-one")).focus();
    };
    const last = cell("");
    last.append(go, " ", del);
    tr.append(cell(i + 1), cell(f.n), cell(f.k), cell(num(percent(f))), last);
    return tr;
  }));
  viewer.paint();
}

function look(f) {
  const [w, h] = viewer.size;
  viewer.goTo(f.x, f.y, (0.8 * Math.min(w, h)) / (2 * f.r));
  $("canvas").scrollIntoView?.({ block: "nearest" }); // on a phone the slide may be off screen
}

// ---------- opening a slide ----------

/** While a slide loads, show nothing that belongs to the last one. */
function blank(text) {
  state.map = state.index = null;
  state.fields = [];
  viewer.close();
  for (const b of document.querySelectorAll("#panel-slide button, #radius")) b.disabled = true;
  for (const id of ["you", "whole", "hot"]) $(id).textContent = "–";
  for (const id of ["you-sub", "whole-sub", "hot-sub", "strip", "slide-note"]) $(id).textContent = "";
  $("ramp").hidden = $("intervals").hidden = $("list-box").hidden = true;
  say(text);
}

async function openSlide(id) {
  const meta = slides.find((s) => s.id === id) ?? slides[0], turn = ++loading;
  $("slide").value = meta.id;
  $("fail").hidden = true;
  blank(`Loading ${meta.name}.`);
  try {
    const cells = readCells(await get(`data/${meta.id}/cells.bin`, "arrayBuffer"));
    if (turn !== loading) return; // another slide was chosen meanwhile
    state.slide = meta;
    state.index = indexCells(cells);
  } catch (e) {
    if (turn !== loading) return;
    blank(`${meta.name} is not available. Choose another slide.`);
    throw e;
  }
  setRadius();
  $("slide-note").textContent = meta.note;
  viewer.open(meta);
  update();
}

function showTab(name) {
  for (const t of ["slide", "results", "about"]) {
    const on = t === name;
    $(`tab-${t}`).setAttribute("aria-selected", String(on));
    $(`tab-${t}`).tabIndex = on ? 0 : -1;
    $(`panel-${t}`).hidden = !on;
  }
  if (name === "slide") viewer.paint();
}

const tabs = [...document.querySelectorAll("[role=tab]")];
tabs.forEach((t, i) => {
  t.onclick = () => showTab(t.id.slice(4));
  t.onkeydown = (e) => {
    const d = { ArrowRight: 1, ArrowLeft: -1 }[e.key];
    if (!d) return;
    const next = tabs[(i + d + tabs.length) % tabs.length];
    showTab(next.id.slice(4));
    next.focus();
  };
});

$("slide").onchange = () => openSlide($("slide").value).catch(fail);
$("radius").onchange = () => { state.fields = []; setRadius(); update(); };
$("heat").onchange = update;
$("dots").onchange = () => viewer.paint();
$("add-one").onclick = () => add(1);
$("add-five").onclick = () => add(5);
$("add-hot").onclick = () => look(state.map.hottest);
$("undo").onclick = () => { state.fields.pop(); update(); if (!state.fields.length) $("add-one").focus(); };
$("clear").onclick = () => { state.fields = []; update(); $("add-one").focus(); };
$("blind").onclick = () => { state.blind = !state.blind; if (state.blind) state.fields = []; update(); };
$("zoom-in").onclick = () => viewer.zoom(1.6);
$("zoom-out").onclick = () => viewer.zoom(1 / 1.6);
$("zoom-fit").onclick = () => viewer.fit();

try {
  slides = (await get("data/slides.json", "json")).slides;
  for (const s of slides) {
    for (const l of s.levels) l.has = new Set(l.tiles);
    $("slide").append(new Option(s.name, s.id));
  }
} catch (e) {
  fail(e);
}
// Apart from each other: one missing file must not take the other section down.
const results = get("data/results.json", "json").then((d) => showResults($("panel-results"), d)).catch(fail);
if (slides.length) await openSlide(slides[0].id).catch(fail);
await results;
