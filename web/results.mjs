// The second section: what was measured on all slides. Text is filled in from the results file, so page and data agree.
import { axis, el, scale, svg, ticksFor, tip } from "./charts.mjs";

const pct = (v) => `${Math.round(100 * v)}%`;
const one = (v) => v.toFixed(1);

function article(root, title, lead, ...parts) {
  const a = document.createElement("article"), h = document.createElement("h2"), p = document.createElement("p");
  h.textContent = title;
  p.textContent = lead;
  a.append(h, p, ...parts);
  root.append(a);
}

const note = (text) => Object.assign(document.createElement("p"), { className: "muted", textContent: text });

function legend(items) {
  const u = document.createElement("ul");
  u.className = "legend";
  for (const [cls, text] of items) {
    const li = document.createElement("li"), i = document.createElement("i");
    i.className = cls;
    li.append(i, text);
    u.append(li);
  }
  return u;
}

function table(head, rows, summary = "Show as a table") {
  const d = document.createElement("details"), s = document.createElement("summary"), box = document.createElement("div"), t = document.createElement("table");
  s.textContent = summary;
  box.className = "scroll";
  const line = (cells, tag) => { const tr = document.createElement("tr"); for (const c of cells) tr.append(Object.assign(document.createElement(tag), { textContent: c })); return tr; };
  const th = document.createElement("thead"), tb = document.createElement("tbody");
  th.append(line(head, "th"));
  tb.append(...rows.map((r) => line(r, "td")));
  t.append(th, tb);
  box.append(t);
  d.append(s, box);
  return d;
}

const box = () => Object.assign(document.createElement("div"), { className: "chart" });

function slidesChart(slides) {
  const b = box(), step = 20, W = 860, left = 62, H = 34 + slides.length * step + 24, base = H - 24, max = Math.min(100, 10 * Math.ceil(Math.max(...slides.map((s) => Math.max(s.high, s.hottest))) / 10));
  const x = scale(0, max, left, W - 16), s = svg(W, H, `Whole slide index, hottest field and the range of single fields for ${slides.length} slides`);
  axis(s, x, ticksFor(max), 24, base);
  for (const c of [5, 30]) if (c < max) {
    s.append(el("line", { x1: x(c), x2: x(c), y1: 20, y2: base, class: "ref" }));
    s.append(el("text", { x: x(c), y: 13, "text-anchor": "middle" }, `cut-off ${c}%`));
  }
  slides.forEach((r, i) => {
    const y = 34 + i * step, g = el("g", { tabindex: 0, "aria-label": `${r.slide}: whole slide ${one(r.index)}%, hottest field ${one(r.hottest)}%, single fields ${one(r.low)} to ${one(r.high)}%` });
    g.append(el("rect", { x: 0, y: y - step / 2, width: W, height: step, fill: "transparent" }));
    g.append(el("text", { x: 0, y: y + 4 }, r.slide));
    g.append(el("line", { x1: x(r.low), x2: x(Math.max(r.high, r.low + 0.3)), y1: y, y2: y, class: "range" }));
    g.append(el("circle", { cx: x(r.hottest), cy: y, r: 5, class: "dot m-hot" }));
    g.append(el("circle", { cx: x(r.index), cy: y, r: 5, class: "dot m-whole" }));
    s.append(g);
    tip(b, g, `${r.slide}\nWhole slide ${one(r.index)}%\nHottest field ${one(r.hottest)}%\nHottest if the tissue were even ${one(r.luck)}%\nSingle fields ${one(r.low)} to ${one(r.high)}%`);
  });
  b.append(s);
  return b;
}

function lines(rows, xs, { max, unit, label, xlabel, target, log = false, height = 250 }) {
  const b = box(), W = 860, left = 44, right = 150, base = height - 40, at = log ? Math.log : (v) => v, x = (i) => scale(at(xs[0]), at(xs.at(-1)), left + 20, W - right)(at(xs[i])), y = scale(0, max, base, 14);
  const s = svg(W, height, label);
  for (const t of ticksFor(max)) {
    s.append(el("line", { x1: left, x2: W - right, y1: y(t), y2: y(t), class: "grid" }));
    s.append(el("text", { x: left - 6, y: y(t) + 4, "text-anchor": "end" }, `${t}${unit}`));
  }
  xs.forEach((v, i) => s.append(el("text", { x: x(i), y: base + 16, "text-anchor": "middle" }, String(v))));
  s.append(el("text", { x: (left + W - right) / 2, y: base + 33, "text-anchor": "middle" }, xlabel));
  if (target != null) {
    s.append(el("line", { x1: left, x2: W - right, y1: y(target), y2: y(target), class: "ref" }));
    s.append(el("text", { x: W - right + 8, y: y(target) + 4 }, `promised ${target}${unit}`));
  }
  for (const r of rows) {
    s.append(el("path", { d: r.values.map((v, i) => `${i ? "L" : "M"}${x(i).toFixed(1)} ${y(Math.min(v, max)).toFixed(1)}`).join(""), class: `line ${r.cls}` }));
    if (!r.name) continue;
    r.values.forEach((v, i) => {
      const c = el("circle", { cx: x(i), cy: y(Math.min(v, max)), r: 5, class: `dot ${r.cls}`, tabindex: 0, "aria-label": `${r.name}, ${xs[i]}: ${one(v)}${unit}` });
      s.append(c);
      tip(b, c, `${r.name}\n${xs[i]} ${xlabel}: ${one(v)}${unit}`);
    });
    s.append(el("text", { x: W - right + 8, y: y(Math.min(r.values.at(-1), max)) + 4 + (r.nudge ?? 0), class: "strong" }, r.name));
  }
  b.append(s);
  return b;
}

export function showResults(root, d) {
  const m = d.summary, f = m.random_fields, last = f["10"];
  article(root, "One slide, many possible scores",
    `Each row is one biopsy. Across biopsies the hottest field sits a median of ${one(m.hottest_minus_whole.median)} points above the whole slide, and it puts ${m.hottest_changes_group} of ${m.slides_used} into another group.`,
    legend([["k-whole", "Whole slide"], ["k-hot", "Hottest field"], ["k-bar", "Where 95% of single fields fall"]]),
    slidesChart(d.slides),
    table(["Slide", "Whole slide", "Hottest", "Hottest if even", "Single fields", "Cells counted", "Tissue"],
      d.slides.map((s) => [s.slide, `${one(s.index)}%`, `${one(s.hottest)}%`, `${one(s.luck)}%`, `${one(s.low)} to ${one(s.high)}%`, s.cells.toLocaleString("en"), `${s.tissue} mm²`])),
    note(`${m.slides_used} biopsies, ${m.nuclei_counted.toLocaleString("en")} tumour-like nuclei. A field is 0.5 mm across, at least half tissue, and holds at least 100 of them.`));

  article(root, "Even a perfectly even slide has a hotspot",
    `Deal the brown labels out at random and some field still comes out highest, a median of ${one(m.even_slide_hottest_minus_whole.median)} points above the slide. So a hotspot alone does not prove an uneven tumour. The real hottest field was higher than luck allows in ${m.hottest_above_luck} of ${m.slides_used} biopsies.`,
    note(`Picking the highest of many fields also flatters the winner. We estimate that the hottest field overstates its own spot by a median of ${one(m.luck_inside_the_hottest.median)} points.`));

  article(root, "How many fields to come close?",
    `With one random field the typical biopsy is ${one(f["1"].typical_error.median)} points off. With five it is ${one(f["5"].typical_error.median)}, with ten ${one(last.typical_error.median)}.`,
    lines([...d.error_by_fields.filter((r) => !r.values.includes(null)).map((r) => ({ values: r.values, cls: "faint" })), { name: "median", values: d.ks.map((k) => f[k].typical_error.median), cls: "m-you" }],
      d.ks, { max: Math.min(40, 5 * Math.ceil(Math.max(...d.error_by_fields.map((r) => r.values[0])) / 5)), unit: "", label: "Typical error in points by number of random fields", xlabel: "random fields" }),
    table(["Random fields", "Biopsies", "Typical error, points (median)", "Within 5 points of the slide (median)", "In another group (mean)"],
      d.ks.map((k) => [k, f[k].slides, one(f[k].typical_error.median), pct(f[k].within_5_points.median), pct(f[k].other_group.mean)])),
    note(`Grey lines are single biopsies. Only biopsies with room for that many separate fields are counted, ${last.slides} for ten fields. Part of the last error is not chance: thin edges never hold a full field, so fields and slide do not average exactly the same cells.`));

  const iv = d.field_intervals, h = (v) => Math.round(100 * v);
  const fieldsSay = `With four random fields like yours, that interval held the slide's score ${h(iv["4"].fields)} times in 100, against ${h(iv["4"].cells)} when every cell was trusted. On the hardest slide it was only ${h(iv["4"].lowest_slide)}. With ten fields it was ${h(iv["10"].fields)}, and ${h(iv["10"].lowest_slide)} on the hardest slide.`;
  const cov = (n) => 100 * m.coverage[n].mean, sd = (n) => one(m.one_spot_sd[n].median);
  article(root, "More cells in one place make you surer than you should be",
    `A 95% interval should hold the slide's score 95 times in 100. From 500 neighbouring cells it did so ${Math.round(cov("one spot 500"))} times in 100. From 500 cells scattered over the slide, ${Math.round(cov("scattered 500"))}.`,
    lines([
      { name: "scattered", values: d.cells.map((n) => cov(`scattered ${n}`)), cls: "m-third", nudge: 14 },
      { name: "five spots", values: d.cells.map((n) => cov(`five spots ${n}`)), cls: "m-you" },
      { name: "one spot", values: d.cells.map((n) => cov(`one spot ${n}`)), cls: "m-hot" },
    ], d.cells, { max: 100, unit: "%", label: "How often the 95% interval holds the score of the slide", xlabel: "cells counted", target: 95, log: true }),
    table(["Cells", "Scattered", "Five spots", "One spot", "Spread of one spot, points", "Design effect, one spot"],
      d.cells.map((n) => [n, `${Math.round(cov(`scattered ${n}`))}%`, `${Math.round(cov(`five spots ${n}`))}%`, `${Math.round(cov(`one spot ${n}`))}%`, sd(n), one(m.design_effect[n].median)])),
    note(`The score from one spot does get steadier with more cells, from ${sd(100)} to ${sd(1000)} points of spread, but the interval shrinks much faster than the error. Letting each field count as one piece of evidence repairs most of it. ${fieldsSay}`));

  const v = d.variants, names = { main: "As shown: tumour-like nuclei, any brown", every_nucleus: "Every nucleus, tumour or not", stricter_brown: "Only clearly brown nuclei", more_slides: "As shown, plus the biopsies left out for too little brown inside the nuclei", without_near_empty: "As shown, without the biopsy that has almost no brown" };
  article(root, "Do the findings depend on how we count?",
    "The percentages move a lot. What the choice of region does to them moves less.",
    (() => { const t = table(["Way of counting", "Biopsies", "Slide index (median)", "Hottest minus slide (median)", "Another group", "Error of one field (median)", "One spot of 500 cells holds the score"],
      Object.keys(names).filter((k) => v[k]).map((k) => [names[k], v[k].slides, `${one(v[k].index)}%`, `${one(v[k].hottest_minus_whole)} points`, `${v[k].changes_group} of ${v[k].slides}`, `${one(v[k].one_field_error)} points`, pct(v[k].one_spot_500)]), "Compare the ways of counting"); t.open = true; return t; })());

  if (d.counter && d.filter) {
    const c = d.counter.validation, k = d.filter.kept_test;
    article(root, "How good is the counter itself?",
      "The slides have no labels, so the parts were checked on other images.",
      table(["Check", "Result", "On"], [
        ["Brown nuclei found", pct(c.recall_brown), `${c.labelled_nuclei} nuclei on ${c.tiles} breast tiles`],
        ["Blue nuclei found", pct(c.recall_blue), "same tiles"],
        ["Right colour call, among those found", pct(c.colour_call_right), "same tiles"],
        ["Index too high by", `${one(c.index_error_mean)} points`, "same tiles, because more blue nuclei are missed than brown ones"],
        ["Tumour nuclei the shape filter keeps", pct(k.tumour.kept), `${d.filter.test.slides} other slides, in another stain`],
        ["Lymphocytes it keeps", pct(k["lymphocytes and plasma cells"].kept), "same slides"],
        ["Fibroblasts it keeps", pct(k["fibroblasts and other stroma"].kept), "same slides"],
      ], "Show the checks"),
      note("So the percentages on this page can be off, and by different amounts in different places. Read them as this counter's scores, not as the patient's."));
  }
}
