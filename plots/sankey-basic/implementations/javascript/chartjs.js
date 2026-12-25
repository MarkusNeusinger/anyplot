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
const nodes = new Map(names.map((name) => [name, { name, stage: 0, ins: [], outs: [] }]));
for (let pass = 0; pass < names.length; pass++) {
  links.forEach((l) => {
    nodes.get(l.target).stage = Math.max(nodes.get(l.target).stage, nodes.get(l.source).stage + 1);
  });
}
// Pure sinks sit in the last stage, so every end use lines up on the right
const lastStage = Math.max(...[...nodes.values()].map((n) => n.stage));
const senders = new Set(links.map((l) => l.source));
nodes.forEach((n) => {
  if (!senders.has(n.name)) n.stage = lastStage;
});

// A flow that skips stages travels through a pass-through item in each stage it crosses,
// which takes its own place in the column and so keeps the flow clear of the nodes there
links.forEach((l) => {
  const from = nodes.get(l.source);
  const to = nodes.get(l.target);
  const passing = [];
  for (let s = from.stage + 1; s < to.stage; s++) passing.push({ stage: s, size: l.value, dummy: true, ins: [], outs: [] });
  l.chain = [from, ...passing, to];
  l.segs = l.chain.slice(1).map((b, i) => ({ from: l.chain[i], to: b, value: l.value }));
  l.segs.forEach((sg) => {
    sg.from.outs.push(sg);
    sg.to.ins.push(sg);
  });
});
const sumOf = (segs) => segs.reduce((a, sg) => a + sg.value, 0);
nodes.forEach((n) => (n.size = Math.max(sumOf(n.ins), sumOf(n.outs))));
const items = [...nodes.values(), ...links.flatMap((l) => l.chain.filter((i) => i.dummy))];
const columns = [...Array(lastStage + 1)].map((_, s) => items.filter((i) => i.stage === s));

// Vertical scale: the fullest column (nodes plus the flows passing through) fills the height minus its gaps;
// middle columns leave room beside each node for its label
const NODE_GAP = 0.035;
const LABEL_GAP = 0.11;
const FLOW_GAP = 0.004;
const NODE_WIDTH = 0.014;
const gapOf = (a, b, s) => (a.dummy && b.dummy ? FLOW_GAP : s > 0 && s < lastStage ? LABEL_GAP : NODE_GAP);
const gapBudget = (col, s) => {
  const wide = Math.min(col.length - 1, 2 * col.filter((i) => !i.dummy).length);
  return wide * gapOf({}, {}, s) + (col.length - 1 - wide) * FLOW_GAP;
};
const scale = Math.min(...columns.map((c, s) => (1 - gapBudget(c, s)) / c.reduce((a, n) => a + n.size, 0)));

// Order each later column by the mean height of the flows feeding it (ties by where they go), then stack it centered;
// a second pass uses the first pass's heights for those ties
for (let pass = 0; pass < 2; pass++) {
  columns.forEach((col, s) => {
    if (s > 0) {
      col.forEach((n) => {
        n.rank = n.ins.reduce((a, sg) => a + sg.value * sg.from.mid, 0) / sumOf(n.ins);
        n.down = n.outs.length ? n.outs.reduce((a, sg) => a + sg.value * (sg.to.mid ?? 0.5), 0) / sumOf(n.outs) : 0;
      });
      col.sort((a, b) => b.rank - a.rank || b.down - a.down);
    }
    const height = col.reduce((a, n, i) => a + n.size * scale + (i > 0 ? gapOf(col[i - 1], n, s) : 0), 0);
    let top = 1 - (1 - height) / 2;
    col.forEach((n, i) => {
      if (i > 0) top -= gapOf(col[i - 1], n, s);
      n.x = lastStage === 0 ? 0 : s / lastStage;
      n.top = top;
      n.bottom = top - n.size * scale;
      n.mid = (n.top + n.bottom) / 2;
      top = n.bottom;
    });
  });
}

// Link ports: outgoing flows stack by target height, incoming flows by source height
items.forEach((n) => {
  let y = n.top;
  [...n.outs].sort((a, b) => b.to.mid - a.to.mid).forEach((sg) => {
    sg.y0 = y;
    y -= sg.value * scale;
  });
  y = n.top;
  [...n.ins].sort((a, b) => b.from.mid - a.from.mid).forEach((sg) => {
    sg.y1 = y;
    y -= sg.value * scale;
  });
});

// Imprint palette: one position per sending node, in order of appearance; pure sinks take the soft ink
const sendersInOrder = names.filter((name) => senders.has(name));
const colorOf = (name) => (senders.has(name) ? t.palette[sendersInOrder.indexOf(name)] : t.inkSoft);
const alpha = (hex, a) => hex + Math.round(a * 255).toString(16).padStart(2, "0");

// Each link is a ribbon: an upper and a lower smoothstep curve through its pass-through items, the lower filled up to the upper
const STEPS = 48;
const xOut = (n) => n.x + (n.dummy ? 0 : NODE_WIDTH / 2);
const xIn = (n) => n.x - (n.dummy ? 0 : NODE_WIDTH / 2);
const datasets = [];
links.forEach((l) => {
  const w = l.value * scale;
  l.edge = l.segs.flatMap((sg, j) =>
    [...Array(STEPS + 1)].flatMap((_, k) => {
      if (j > 0 && k === 0) return [];
      const u = k / STEPS;
      const e = u * u * (3 - 2 * u);
      return [{ x: xOut(sg.from) + (xIn(sg.to) - xOut(sg.from)) * u, y: sg.y0 + (sg.y1 - sg.y0) * e }];
    })
  );
  const label = `${l.source} → ${l.target}: ${l.value}`;
  const color = colorOf(l.source);
  l.ds = datasets.length;
  datasets.push({ label, data: l.edge, borderWidth: 0, pointRadius: 0, fill: false, order: 2 });
  datasets.push({
    label,
    data: l.edge.map((p) => ({ x: p.x, y: p.y - w })),
    borderWidth: 0,
    pointRadius: 0,
    backgroundColor: alpha(color, isDark ? 0.7 : 0.5),
    fill: "-1",
    order: 2,
  });
});

// Each node is a bar as tall as its larger side, drawn as a filled band between its top and bottom edges
nodes.forEach((n) => {
  const xs = [n.x - NODE_WIDTH / 2, n.x + NODE_WIDTH / 2];
  const label = `${n.name}: ${n.size.toFixed(1)}`;
  n.ds = datasets.length;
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
  const i = l.edge.findIndex((p, k) => k < l.edge.length - 1 && x >= p.x && x <= l.edge[k + 1].x);
  if (i < 0) return null;
  const [p, q] = [l.edge[i], l.edge[i + 1]];
  const top = p.y + (q.y - p.y) * (q.x === p.x ? 0 : (x - p.x) / (q.x - p.x));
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

const title = `National Energy Flow · sankey-basic · javascript · chartjs · anyplot.ai`;
// Hover: a tooltip only over a bar or a ribbon, nothing over the empty page
Chart.Interaction.modes.sankeyHit = (chart, e) => {
  if (!e || e.x == null) return [];
  const px = chart.scales.x.getValueForPixel(e.x);
  const py = chart.scales.y.getValueForPixel(e.y);
  const pick = (ds) => {
    const pts = datasets[ds].data;
    const idx = pts.reduce((best, p, k) => (Math.abs(p.x - px) < Math.abs(pts[best].x - px) ? k : best), 0);
    return [{ element: chart.getDatasetMeta(ds).data[idx], datasetIndex: ds, index: idx }];
  };
  const bar = [...nodes.values()].find((n) => Math.abs(px - n.x) <= NODE_WIDTH / 2 && py >= n.bottom && py <= n.top);
  if (bar) return pick(bar.ds);
  const link = [...links].reverse().find((l) => {
    const r = ribbonAt(l, px);
    return r && py >= r[0] && py <= r[1];
  });
  return link ? pick(link.ds) : [];
};

// Leaving the plot area (title, margins) closes the tooltip too
const hoverReset = {
  id: "hoverReset",
  afterEvent(chart, args) {
    if (!args.inChartArea && chart.tooltip.getActiveElements().length) {
      chart.tooltip.setActiveElements([], { x: 0, y: 0 });
      args.changed = true;
    }
  },
};

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "line",
  data: { datasets },
  plugins: [nodeLabels, hoverReset],
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { left: 150, right: 190, top: 10, bottom: 10 } },
    interaction: { mode: "sankeyHit", intersect: false },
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
        callbacks: { title: () => "", label: (item) => item.dataset.label },
      },
    },
    scales: {
      x: { type: "linear", min: -NODE_WIDTH / 2, max: 1 + NODE_WIDTH / 2, display: false },
      y: { type: "linear", min: 0, max: 1, display: false },
    },
  },
});
