// anyplot.ai
// sankey-basic: Basic Sankey Diagram
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: pending | Created: 2026-12-21
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
const isDark = window.ANYPLOT_THEME === "dark";

// Columns: set these to your data's column names
const SOURCE = "Source";  // role: source
const TARGET = "Target";  // role: target
const FLOW = "Energy flow (quadrillion BTU)";  // role: value

// Data: replace this block with your own records, one object per row
const data = [
  { [SOURCE]: "Renewables", [TARGET]: "Electricity", [FLOW]: 6.5 },
  { [SOURCE]: "Renewables", [TARGET]: "Industrial", [FLOW]: 2.5 },
  { [SOURCE]: "Renewables", [TARGET]: "Transportation", [FLOW]: 1.5 },
  { [SOURCE]: "Renewables", [TARGET]: "Residential", [FLOW]: 1.0 },
  { [SOURCE]: "Natural Gas", [TARGET]: "Electricity", [FLOW]: 12.0 },
  { [SOURCE]: "Natural Gas", [TARGET]: "Residential", [FLOW]: 5.0 },
  { [SOURCE]: "Natural Gas", [TARGET]: "Commercial", [FLOW]: 3.5 },
  { [SOURCE]: "Natural Gas", [TARGET]: "Industrial", [FLOW]: 10.0 },
  { [SOURCE]: "Natural Gas", [TARGET]: "Transportation", [FLOW]: 1.0 },
  { [SOURCE]: "Nuclear", [TARGET]: "Electricity", [FLOW]: 8.0 },
  { [SOURCE]: "Coal", [TARGET]: "Electricity", [FLOW]: 9.0 },
  { [SOURCE]: "Coal", [TARGET]: "Industrial", [FLOW]: 0.9 },
  { [SOURCE]: "Petroleum", [TARGET]: "Transportation", [FLOW]: 24.0 },
  { [SOURCE]: "Petroleum", [TARGET]: "Industrial", [FLOW]: 9.0 },
  { [SOURCE]: "Petroleum", [TARGET]: "Residential", [FLOW]: 1.0 },
  { [SOURCE]: "Petroleum", [TARGET]: "Commercial", [FLOW]: 0.8 },
  { [SOURCE]: "Petroleum", [TARGET]: "Electricity", [FLOW]: 0.2 },
  { [SOURCE]: "Electricity", [TARGET]: "Residential", [FLOW]: 5.0 },
  { [SOURCE]: "Electricity", [TARGET]: "Commercial", [FLOW]: 4.6 },
  { [SOURCE]: "Electricity", [TARGET]: "Industrial", [FLOW]: 3.3 },
  { [SOURCE]: "Electricity", [TARGET]: "Conversion Losses", [FLOW]: 22.8 },
];

// Plot: reads only data and the constants above
// Layout: drop absent, non-positive and self-referencing flows, then stage each node by its longest path from a root
const links = data
  .filter((d) => d[SOURCE] != null && d[TARGET] != null && d[FLOW] != null && d[FLOW] > 0 && d[SOURCE] !== d[TARGET])
  .map((d) => ({ source: String(d[SOURCE]), target: String(d[TARGET]), value: d[FLOW] }));
const names = [...new Set(links.flatMap((l) => [l.source, l.target]))];
const nodes = new Map(names.map((name) => [name, { name, inSum: 0, outSum: 0, stage: 0, ins: [], outs: [] }]));
links.forEach((l) => {
  nodes.get(l.source).outSum += l.value;
  nodes.get(l.target).inSum += l.value;
});
for (let pass = 0; pass < names.length; pass++) {
  links.forEach((l) => {
    nodes.get(l.target).stage = Math.max(nodes.get(l.target).stage, nodes.get(l.source).stage + 1);
  });
}
// Pure sinks sit in the last stage, so every end use lines up on the right
const level = new Map([...nodes.values()].map((n) => [n.name, n.stage]));
const lastStage = Math.max(...[...nodes.values()].map((n) => n.stage));
nodes.forEach((n) => {
  if (n.outSum === 0) n.stage = lastStage;
});

// Vertical order key, in units of the first column's slots: first-stage nodes by appearance, later nodes by the mean
// key of the flows feeding them (taken in order of their original level, so every source is keyed before its targets)
[...nodes.values()]
  .sort((a, b) => level.get(a.name) - level.get(b.name))
  .forEach((n, i, all) => {
    if (level.get(n.name) === 0) {
      n.key = all.filter((o) => level.get(o.name) === 0).indexOf(n);
    } else {
      const feeding = links.filter((l) => l.target === n.name);
      n.key = feeding.reduce((a, l) => a + l.value * nodes.get(l.source).key, 0) / n.inSum;
    }
  });

// A flow that skips stages passes through one pass-through lane per skipped stage, so it runs clear of the bars there
links.forEach((l) => {
  const from = nodes.get(l.source);
  const to = nodes.get(l.target);
  l.chain = [from];
  for (let s = from.stage + 1; s < to.stage; s++) {
    l.chain.push({ lane: true, stage: s, size: l.value, key: to.key + from.key * 1e-3, tie: from.key, ins: [], outs: [] });
  }
  l.chain.push(to);
  l.chain.slice(1).forEach((b, k) => {
    const seg = { from: l.chain[k], to: b, value: l.value, link: l };
    l.chain[k].outs.push(seg);
    b.ins.push(seg);
  });
});
nodes.forEach((n) => (n.size = Math.max(n.inSum, n.outSum)));

// Each stage is a column of bars and lanes, ordered by key; a gap separates any two neighbours where one is a bar
const NODE_GAP = 0.035;
const NODE_WIDTH = 0.014;
const items = [...nodes.values(), ...links.flatMap((l) => l.chain.filter((c) => c.lane))];
const columns = [...Array(lastStage + 1)].map((_, s) => items.filter((n) => n.stage === s));
columns.forEach((col, s) => {
  if (s > 0) col.sort((a, b) => a.key - b.key || (a.tie ?? a.key) - (b.tie ?? b.key));
});
const LABEL_GAP = 0.085;
const gapBetween = (a, b) => (a.lane && b.lane ? 0 : a.lane || b.lane ? LABEL_GAP : NODE_GAP);
const gapsOf = (col) => col.reduce((a, n, i) => a + (i > 0 ? gapBetween(col[i - 1], n) : 0), 0);
const scale = Math.min(...columns.map((c) => (1 - gapsOf(c)) / c.reduce((a, n) => a + n.size, 0)));

// Stack each column centered; a lane has no width, so its ribbon runs straight through
columns.forEach((col, s) => {
  let top = 1 - (1 - col.reduce((a, n) => a + n.size * scale, 0) - gapsOf(col)) / 2;
  col.forEach((n, i) => {
    n.x = lastStage === 0 ? 0 : s / lastStage;
    n.top = top;
    n.bottom = top - n.size * scale;
    n.mid = (n.top + n.bottom) / 2;
    top = n.bottom - (i + 1 < col.length ? gapBetween(n, col[i + 1]) : 0);
  });
});

// Link ports: outgoing flows stack by the height of what they go to, incoming flows by the height of what they come from
items.forEach((n) => {
  let y = n.top;
  [...n.outs].sort((a, b) => b.to.mid - a.to.mid).forEach((seg) => {
    seg.y0 = y;
    y -= seg.value * scale;
  });
  y = n.top;
  [...n.ins].sort((a, b) => b.from.mid - a.from.mid).forEach((seg) => {
    seg.y1 = y;
    y -= seg.value * scale;
  });
});

// Imprint palette: one position per sending node, in order of appearance; pure sinks take the soft ink
const senders = names.filter((name) => nodes.get(name).outs.length > 0);
const colorOf = (name) => (nodes.get(name).outs.length > 0 ? t.palette[senders.indexOf(name)] : t.inkSoft);
const alpha = (hex, a) => hex + Math.round(a * 255).toString(16).padStart(2, "0");

// Each link is a ribbon: an upper and a lower smoothstep curve through all its segments, the lower filled to the upper
const STEPS = 48;
const datasets = [];
links.forEach((l) => {
  const w = l.value * scale;
  l.upper = l.chain.slice(1).flatMap((b, k) => {
    const a = l.chain[k];
    const seg = a.outs.find((o) => o.link === l);
    const xa = a.x + (a.lane ? 0 : NODE_WIDTH / 2);
    const xb = b.x - (b.lane ? 0 : NODE_WIDTH / 2);
    return [...Array(STEPS + 1)]
      .map((_, j) => {
        const u = j / STEPS;
        return { x: xa + (xb - xa) * u, y: seg.y0 + (seg.y1 - seg.y0) * u * u * (3 - 2 * u) };
      })
      .slice(k === 0 ? 0 : 1);
  });
  const label = `${l.source} → ${l.target}: ${l.value}`;
  datasets.push({ label, data: l.upper, borderWidth: 0, pointRadius: 0, fill: false, order: 2 });
  l.ds = datasets.length;
  datasets.push({
    label,
    data: l.upper.map((p) => ({ x: p.x, y: p.y - w })),
    borderWidth: 0,
    pointRadius: 0,
    backgroundColor: alpha(colorOf(l.source), isDark ? 0.7 : 0.5),
    fill: "-1",
    order: 2,
  });
});

// Each node is a bar as tall as its larger side, drawn as a filled band between its top and bottom edges
nodes.forEach((n) => {
  const xs = [n.x - NODE_WIDTH / 2, n.x + NODE_WIDTH / 2];
  const label = `${n.name}: ${n.size.toFixed(1)}`;
  datasets.push({ label, data: xs.map((x) => ({ x, y: n.top })), borderWidth: 0, pointRadius: 0, fill: false, order: 1 });
  n.ds = datasets.length;
  datasets.push({
    label,
    data: xs.map((x) => ({ x, y: n.bottom })),
    borderWidth: 0,
    pointRadius: 0,
    backgroundColor: colorOf(n.name),
    fill: "-1",
    order: 1,
  });
});

// The vertical span [bottom, top] a ribbon covers at x, or null where it does not pass
const ribbonAt = (l, x) => {
  const p = l.upper;
  const k = p.findIndex((q) => q.x >= x);
  if (k < 0 || (k === 0 && p[0].x > x)) return null;
  const top = k === 0 || p[k].x === x ? p[k].y : p[k - 1].y + ((p[k].y - p[k - 1].y) * (x - p[k - 1].x)) / (p[k].x - p[k - 1].x);
  return [top - l.value * scale, top];
};

// A middle node's label goes above or below its bar, into the nearest gap no ribbon crosses
const clearSlot = (n, x0, x1, h, pad) => {
  const xs = [...Array(9)].map((_, k) => x0 + ((x1 - x0) * k) / 8);
  const spans = xs.flatMap((x) => links.map((l) => ribbonAt(l, x)).filter(Boolean));
  const hit = (lo, hi) => spans.filter(([b, tp]) => b < hi && tp > lo);
  let below = n.bottom - pad;
  for (let h0 = hit(below - h, below); h0.length && below > h; h0 = hit(below - h, below)) {
    below = Math.min(...h0.map(([b]) => b)) - pad;
  }
  let above = n.top + pad;
  for (let h0 = hit(above, above + h); h0.length && above + h < 1; h0 = hit(above, above + h)) {
    above = Math.max(...h0.map(([, tp]) => tp)) + pad;
  }
  const options = [];
  if (below - h >= 0) options.push({ mid: below - h / 2, dist: n.bottom - below });
  if (above + h <= 1) options.push({ mid: above + h / 2, dist: above - n.top });
  options.sort((a, b) => a.dist - b.dist);
  return options.length ? options[0].mid : n.mid;
};

// Hover: the bar or ribbon whose shape contains the pointer, nothing over the empty page
Chart.Interaction.modes.shape = (chart, e) => {
  const x = chart.scales.x.getValueForPixel(e.x);
  const y = chart.scales.y.getValueForPixel(e.y);
  const bar = [...nodes.values()].find((n) => Math.abs(x - n.x) <= NODE_WIDTH / 2 && y >= n.bottom && y <= n.top);
  const link = bar ? null : links.find((l) => {
    const span = ribbonAt(l, x);
    return span && y >= span[0] && y <= span[1];
  });
  const ds = bar ? bar.ds : link ? link.ds : -1;
  return ds < 0 ? [] : [{ element: chart.getDatasetMeta(ds).data[0], datasetIndex: ds, index: 0 }];
};
Chart.Tooltip.positioners.pointer = (elements, position) => position;

// Node names beside the bars: first stage on the left, pure sinks on the right, middle nodes in clear space
const nodeLabels = {
  id: "nodeLabels",
  afterDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    ctx.save();
    ctx.textBaseline = "middle";
    nodes.forEach((n) => {
      const first = n.stage === 0;
      const middle = !first && n.outs.length > 0;
      let px = scales.x.getPixelForValue(first ? n.x - NODE_WIDTH / 2 : n.x + NODE_WIDTH / 2) + (first ? -10 : 10);
      let py = scales.y.getPixelForValue(n.mid);
      ctx.textAlign = first ? "right" : "left";
      if (middle) {
        ctx.font = "600 17px sans-serif";
        const half = Math.max(ctx.measureText(n.name).width, ctx.measureText(n.size.toFixed(1)).width) / 2 + 6;
        px = scales.x.getPixelForValue(n.x);
        const unitsPerPx = 1 / Math.abs(scales.y.getPixelForValue(0) - scales.y.getPixelForValue(1));
        const x0 = scales.x.getValueForPixel(px - half);
        const x1 = scales.x.getValueForPixel(px + half);
        py = scales.y.getPixelForValue(clearSlot(n, x0, x1, 44 * unitsPerPx, 6 * unitsPerPx));
        ctx.textAlign = "center";
      }
      ctx.fillStyle = t.ink;
      ctx.font = "600 17px sans-serif";
      ctx.fillText(n.name, px, py - 10);
      ctx.fillStyle = t.inkSoft;
      ctx.font = "15px sans-serif";
      ctx.fillText(n.size.toFixed(1), px, py + 10);
    });
    ctx.restore();
  },
};

const title = `National Energy Flow · sankey-basic · javascript · chartjs · anyplot.ai`;
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "line",
  data: { datasets },
  plugins: [nodeLabels],
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { left: 150, right: 190, top: 10, bottom: 10 } },
    interaction: { mode: "shape", intersect: false },
    plugins: {
      title: {
        display: true,
        text: title,
        color: t.ink,
        font: { size: Math.round(22 * Math.min(1, 67 / title.length)), weight: "600" },
        padding: { bottom: 4 },
      },
      subtitle: { display: true, text: FLOW, color: t.inkSoft, font: { size: 16 }, padding: { bottom: 18 } },
      legend: { display: false },
      tooltip: {
        mode: "shape",
        intersect: false,
        position: "pointer",
        backgroundColor: t.elevatedBg,
        titleColor: t.ink,
        bodyColor: t.ink,
        borderColor: t.grid,
        borderWidth: 1,
        callbacks: { title: () => "", label: (item) => item.dataset.label },
      },
    },
    scales: {
      x: { type: "linear", min: -NODE_WIDTH / 2, max: 1 + NODE_WIDTH / 2, display: false },
      y: { type: "linear", min: 0, max: 1, display: false },
    },
  },
});
