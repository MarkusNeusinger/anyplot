// anyplot.ai
// sankey-basic: Basic Sankey Diagram
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: 83/100 | Created: 2026-12-21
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
  const s = nodes.get(l.source);
  const g = nodes.get(l.target);
  s.outSum += l.value;
  g.inSum += l.value;
  s.outs.push(l);
  g.ins.push(l);
});
for (let pass = 0; pass < names.length; pass++) {
  links.forEach((l) => {
    nodes.get(l.target).stage = Math.max(nodes.get(l.target).stage, nodes.get(l.source).stage + 1);
  });
}
// Pure sinks sit in the last stage, so every end use lines up on the right
const lastStage = Math.max(...[...nodes.values()].map((n) => n.stage));
nodes.forEach((n) => {
  if (n.outs.length === 0) n.stage = lastStage;
});
const columns = [...Array(lastStage + 1)].map((_, s) => [...nodes.values()].filter((n) => n.stage === s));

// Vertical scale: the fullest column fills the height minus the gaps between its nodes
const NODE_GAP = 0.035;
const NODE_WIDTH = 0.014;
nodes.forEach((n) => (n.size = Math.max(n.inSum, n.outSum)));
const scale = Math.min(...columns.map((c) => (1 - NODE_GAP * (c.length - 1)) / c.reduce((a, n) => a + n.size, 0)));

// Order each later column by the mean height of the flows feeding it, then stack it centered
columns.forEach((col, s) => {
  if (s > 0) {
    col.forEach((n) => {
      n.rank = n.ins.reduce((a, l) => a + l.value * nodes.get(l.source).mid, 0) / n.inSum;
    });
    col.sort((a, b) => b.rank - a.rank);
  }
  const height = col.reduce((a, n) => a + n.size * scale, 0) + NODE_GAP * (col.length - 1);
  let top = 1 - (1 - height) / 2;
  col.forEach((n) => {
    n.x = lastStage === 0 ? 0 : s / lastStage;
    n.top = top;
    n.bottom = top - n.size * scale;
    n.mid = (n.top + n.bottom) / 2;
    top = n.bottom - NODE_GAP;
  });
});

// Link ports: outgoing flows stack by target height, incoming flows by source height
nodes.forEach((n) => {
  let y = n.top;
  [...n.outs].sort((a, b) => nodes.get(b.target).mid - nodes.get(a.target).mid).forEach((l) => {
    l.y0 = y;
    y -= l.value * scale;
  });
  y = n.top;
  [...n.ins].sort((a, b) => nodes.get(b.source).mid - nodes.get(a.source).mid).forEach((l) => {
    l.y1 = y;
    y -= l.value * scale;
  });
});

// Imprint palette: one position per sending node, in order of appearance; pure sinks take the soft ink
const senders = names.filter((name) => nodes.get(name).outs.length > 0);
const colorOf = (name) => (nodes.get(name).outs.length > 0 ? t.palette[senders.indexOf(name)] : t.inkSoft);
const alpha = (hex, a) => hex + Math.round(a * 255).toString(16).padStart(2, "0");

// Each link is a ribbon: an upper and a lower smoothstep curve, the lower filled up to the upper
const STEPS = 48;
const datasets = [];
links.forEach((l) => {
  const xa = nodes.get(l.source).x + NODE_WIDTH / 2;
  const xb = nodes.get(l.target).x - NODE_WIDTH / 2;
  const w = l.value * scale;
  const edge = (offset) =>
    [...Array(STEPS + 1)].map((_, k) => {
      const u = k / STEPS;
      const e = u * u * (3 - 2 * u);
      return { x: xa + (xb - xa) * u, y: l.y0 - offset + (l.y1 - l.y0) * e };
    });
  const label = `${l.source} → ${l.target}: ${l.value}`;
  const color = colorOf(l.source);
  datasets.push({ label, data: edge(0), borderWidth: 0, pointRadius: 0, pointHitRadius: 6, fill: false, order: 2 });
  datasets.push({
    label,
    data: edge(w),
    borderWidth: 0,
    pointRadius: 0,
    pointHitRadius: 6,
    backgroundColor: alpha(color, isDark ? 0.7 : 0.5),
    fill: "-1",
    order: 2,
  });
});

// Each node is a bar as tall as its larger side, drawn as a filled band between its top and bottom edges
nodes.forEach((n) => {
  const xs = [n.x - NODE_WIDTH / 2, n.x + NODE_WIDTH / 2];
  const label = `${n.name}: ${n.size.toFixed(1)}`;
  datasets.push({ label, data: xs.map((x) => ({ x, y: n.top })), borderWidth: 0, pointRadius: 0, fill: false, order: 1 });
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
  const xa = nodes.get(l.source).x + NODE_WIDTH / 2;
  const xb = nodes.get(l.target).x - NODE_WIDTH / 2;
  if (x < xa || x > xb) return null;
  const u = (x - xa) / (xb - xa);
  const top = l.y0 + (l.y1 - l.y0) * u * u * (3 - 2 * u);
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

const title = `U.S. Energy Flow · sankey-basic · javascript · chartjs · anyplot.ai`;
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
    interaction: { mode: "nearest", intersect: false },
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
        backgroundColor: t.elevatedBg,
        titleColor: t.ink,
        bodyColor: t.ink,
        borderColor: t.grid,
        borderWidth: 1,
        filter: (item, i, items) => items.findIndex((o) => o.dataset.label === item.dataset.label) === i,
        callbacks: { title: () => "", label: (item) => item.dataset.label },
      },
    },
    scales: {
      x: { type: "linear", min: -NODE_WIDTH / 2, max: 1 + NODE_WIDTH / 2, display: false },
      y: { type: "linear", min: 0, max: 1, display: false },
    },
  },
});
