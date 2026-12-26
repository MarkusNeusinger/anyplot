// anyplot.ai
// network-weighted: Weighted Network Graph with Edge Thickness
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15
//# anyplot-orientation: square

// Only the core Highcharts bundle is loaded (no `networkgraph` module), so
// node positions come from a Fruchterman-Reingold force-directed layout
// written out below: edge weight feeds the attractive force, so villages with
// heavy commuter flows sit close together. Several seeded starts are tried and
// the layout where no edge runs behind a foreign node and every label stands
// clear of edges is kept. Every edge is its own two-point `line` series so
// width and opacity can scale continuously with weight.
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const SOURCE = "Village A"; // role: source
const TARGET = "Village B"; // role: target
const WEIGHT = "Commuters per workday"; // role: weight
const SOURCE_GROUP = "Part of valley A"; // role: source_group
const TARGET_GROUP = "Part of valley B"; // role: target_group

// Data: commuters between 14 invented villages, both ways together
// One row per pair of villages; nodes are the distinct values of A and B.
const data = [
  { [SOURCE]: "Aldermere", [TARGET]: "Brackenfell", [WEIGHT]: 120, [SOURCE_GROUP]: "Upper valley", [TARGET_GROUP]: "Upper valley" },
  { [SOURCE]: "Aldermere", [TARGET]: "Elderwick", [WEIGHT]: 330, [SOURCE_GROUP]: "Upper valley", [TARGET_GROUP]: "Middle valley" },
  { [SOURCE]: "Brackenfell", [TARGET]: "Cindergate", [WEIGHT]: 60, [SOURCE_GROUP]: "Upper valley", [TARGET_GROUP]: "Upper valley" },
  { [SOURCE]: "Brackenfell", [TARGET]: "Elderwick", [WEIGHT]: 210, [SOURCE_GROUP]: "Upper valley", [TARGET_GROUP]: "Middle valley" },
  { [SOURCE]: "Cindergate", [TARGET]: "Dunmoor", [WEIGHT]: 40, [SOURCE_GROUP]: "Upper valley", [TARGET_GROUP]: "Upper valley" },
  { [SOURCE]: "Cindergate", [TARGET]: "Fernhollow", [WEIGHT]: 150, [SOURCE_GROUP]: "Upper valley", [TARGET_GROUP]: "Middle valley" },
  { [SOURCE]: "Dunmoor", [TARGET]: "Fernhollow", [WEIGHT]: 20, [SOURCE_GROUP]: "Upper valley", [TARGET_GROUP]: "Middle valley" },
  { [SOURCE]: "Elderwick", [TARGET]: "Fernhollow", [WEIGHT]: 640, [SOURCE_GROUP]: "Middle valley", [TARGET_GROUP]: "Middle valley" },
  { [SOURCE]: "Elderwick", [TARGET]: "Gullbrook", [WEIGHT]: 470, [SOURCE_GROUP]: "Middle valley", [TARGET_GROUP]: "Middle valley" },
  { [SOURCE]: "Fernhollow", [TARGET]: "Gullbrook", [WEIGHT]: 180, [SOURCE_GROUP]: "Middle valley", [TARGET_GROUP]: "Middle valley" },
  { [SOURCE]: "Gullbrook", [TARGET]: "Hartwell", [WEIGHT]: 280, [SOURCE_GROUP]: "Middle valley", [TARGET_GROUP]: "Middle valley" },
  { [SOURCE]: "Elderwick", [TARGET]: "Hartwell", [WEIGHT]: 90, [SOURCE_GROUP]: "Middle valley", [TARGET_GROUP]: "Middle valley" },
  { [SOURCE]: "Gullbrook", [TARGET]: "Ironfold", [WEIGHT]: 580, [SOURCE_GROUP]: "Middle valley", [TARGET_GROUP]: "Lower valley" },
  { [SOURCE]: "Hartwell", [TARGET]: "Juniper Cross", [WEIGHT]: 230, [SOURCE_GROUP]: "Middle valley", [TARGET_GROUP]: "Lower valley" },
  { [SOURCE]: "Hartwell", [TARGET]: "Ironfold", [WEIGHT]: 70, [SOURCE_GROUP]: "Middle valley", [TARGET_GROUP]: "Lower valley" },
  { [SOURCE]: "Ironfold", [TARGET]: "Juniper Cross", [WEIGHT]: 410, [SOURCE_GROUP]: "Lower valley", [TARGET_GROUP]: "Lower valley" },
  { [SOURCE]: "Ironfold", [TARGET]: "Kestrelmouth", [WEIGHT]: 160, [SOURCE_GROUP]: "Lower valley", [TARGET_GROUP]: "Lower valley" },
  { [SOURCE]: "Juniper Cross", [TARGET]: "Larkhaven", [WEIGHT]: 130, [SOURCE_GROUP]: "Lower valley", [TARGET_GROUP]: "Lower valley" },
  { [SOURCE]: "Kestrelmouth", [TARGET]: "Larkhaven", [WEIGHT]: 300, [SOURCE_GROUP]: "Lower valley", [TARGET_GROUP]: "Lower valley" },
  { [SOURCE]: "Juniper Cross", [TARGET]: "Kestrelmouth", [WEIGHT]: 50, [SOURCE_GROUP]: "Lower valley", [TARGET_GROUP]: "Lower valley" },
  { [SOURCE]: "Mossgill", [TARGET]: "Elderwick", [WEIGHT]: 110, [SOURCE_GROUP]: "Side valley", [TARGET_GROUP]: "Middle valley" },
  { [SOURCE]: "Mossgill", [TARGET]: "Nettlecombe", [WEIGHT]: 200, [SOURCE_GROUP]: "Side valley", [TARGET_GROUP]: "Side valley" },
  { [SOURCE]: "Nettlecombe", [TARGET]: "Gullbrook", [WEIGHT]: 30, [SOURCE_GROUP]: "Side valley", [TARGET_GROUP]: "Middle valley" },
  { [SOURCE]: "Nettlecombe", [TARGET]: "Larkhaven", [WEIGHT]: 25, [SOURCE_GROUP]: "Side valley", [TARGET_GROUP]: "Lower valley" },
  { [SOURCE]: "Mossgill", [TARGET]: "Fernhollow", [WEIGHT]: 85, [SOURCE_GROUP]: "Side valley", [TARGET_GROUP]: "Middle valley" },
];

// Plot: reads only data and the constants above
// Rows without a weight draw no edge. The two directions of a pair (and
// repeated rows) become one edge with the summed weight. Nodes come from the
// remaining rows in order of first appearance, with the part their first row names.
const NODES = [];
const nodeGroup = {};
const edgeByPair = {};
data
  .filter((d) => d[WEIGHT] != null && d[SOURCE] != null && d[TARGET] != null)
  .forEach((d) => {
    [[d[SOURCE], d[SOURCE_GROUP]], [d[TARGET], d[TARGET_GROUP]]].forEach(([id, group]) => {
      if (!(id in nodeGroup)) {
        nodeGroup[id] = group;
        NODES.push({ id, region: group });
      }
    });
    const key = [d[SOURCE], d[TARGET]].sort().join("\u0000");
    if (key in edgeByPair) edgeByPair[key][2] += d[WEIGHT];
    else edgeByPair[key] = [d[SOURCE], d[TARGET], d[WEIGHT]];
  });
const EDGES = Object.values(edgeByPair);

// Weighted degree (sum of commuters on a village's links) drives node size
const weightedDegree = {};
NODES.forEach((node) => { weightedDegree[node.id] = 0; });
EDGES.forEach(([a, b, w]) => {
  weightedDegree[a] += w;
  weightedDegree[b] += w;
});
const degreeValues = Object.values(weightedDegree);
const minDegree = Math.min(...degreeValues);
const maxDegree = Math.max(...degreeValues);
const radius = {};
NODES.forEach((node) => {
  const norm = maxDegree > minDegree ? (weightedDegree[node.id] - minDegree) / (maxDegree - minDegree) : 0.5;
  radius[node.id] = 12 + Math.sqrt(norm) * (32 - 12);
});
const NODE_LABEL_SIZE = 16;

// Edge weight -> line width / opacity, scaled continuously. The samples above
// the legend use the same two functions, so they match the edges exactly.
const edgeWeights = EDGES.map(([, , w]) => w);
const minWeight = Math.min(...edgeWeights);
const maxWeight = Math.max(...edgeWeights);
function weightNorm(w) {
  return maxWeight > minWeight ? (w - minWeight) / (maxWeight - minWeight) : 0.5;
}
function edgeWidth(w) {
  return 1.5 + weightNorm(w) * (10 - 1.5);
}
function edgeAlpha(w) {
  return 0.3 + weightNorm(w) * (0.8 - 0.3);
}
function edgeColor(w) {
  return t.grid.replace(/[\d.]+\)$/, `${edgeAlpha(w)})`);
}

// Frame: the chart margins make the plot area exactly PW x PH CSS px, and the
// axes run 0..PW / 0..PH (y downward), so layout units are screen pixels.
const CANVAS = 1200;
const MARGIN = { top: 76, right: 16, bottom: 150, left: 16 };
const PW = CANVAS - MARGIN.left - MARGIN.right;
const PH = CANVAS - MARGIN.top - MARGIN.bottom;
const EDGE_GAP = 8; // clear space between an edge's border and a foreign node
const LABEL_H = NODE_LABEL_SIZE * 1.25;
const LABEL_GAP = 5;
const CHAR_W = NODE_LABEL_SIZE * 0.6; // generous average glyph width

// --- geometry helpers --------------------------------------------------------
function makeLcg(seed) {
  let s = (seed * 2654435761 + 12345) >>> 0;
  return () => {
    s = (s * 1664525 + 1013904223) >>> 0;
    return s / 4294967296;
  };
}
function segmentDistance(px, py, ax, ay, bx, by) {
  const dx = bx - ax;
  const dy = by - ay;
  const len2 = dx * dx + dy * dy || 1;
  const f = Math.max(0, Math.min(1, ((px - ax) * dx + (py - ay) * dy) / len2));
  return Math.hypot(px - (ax + f * dx), py - (ay + f * dy));
}
// does a segment, thickened by `pad`, touch the rectangle? (sampled every 4 px)
function segmentHitsRect(ax, ay, bx, by, rect, pad) {
  const steps = Math.max(2, Math.ceil(Math.hypot(bx - ax, by - ay) / 4));
  for (let i = 0; i <= steps; i += 1) {
    const x = ax + ((bx - ax) * i) / steps;
    const y = ay + ((by - ay) * i) / steps;
    if (x >= rect.x - pad && x <= rect.x + rect.w + pad && y >= rect.y - pad && y <= rect.y + rect.h + pad) return true;
  }
  return false;
}
function circleHitsRect(cx, cy, r, rect) {
  const nx = Math.max(rect.x, Math.min(cx, rect.x + rect.w));
  const ny = Math.max(rect.y, Math.min(cy, rect.y + rect.h));
  return Math.hypot(cx - nx, cy - ny) < r;
}
function segmentsCross(p, q, r, s) {
  const orient = (a, b, c) => (b.x - a.x) * (c.y - a.y) - (b.y - a.y) * (c.x - a.x);
  return orient(p, q, r) * orient(p, q, s) < 0 && orient(r, s, p) * orient(r, s, q) < 0;
}

// --- Force-directed layout (Fruchterman-Reingold, weight-aware attraction) --
const avgWeight = edgeWeights.reduce((sum, w) => sum + w, 0) / edgeWeights.length;
const idealDistance = Math.sqrt((PW * PH) / NODES.length) * 0.75;
function layoutFor(seed) {
  const rand = makeLcg(seed);
  const p = {};
  NODES.forEach((node) => {
    p[node.id] = { x: PW * (0.15 + 0.7 * rand()), y: PH * (0.15 + 0.7 * rand()) };
  });
  let temperature = Math.min(PW, PH) / 8;
  for (let iter = 0; iter < 400; iter += 1) {
    const disp = {};
    NODES.forEach((node) => { disp[node.id] = { x: 0, y: 0 }; });
    for (let i = 0; i < NODES.length; i += 1) {
      for (let j = i + 1; j < NODES.length; j += 1) {
        const a = NODES[i].id;
        const b = NODES[j].id;
        const dx = p[a].x - p[b].x;
        const dy = p[a].y - p[b].y;
        const dist = Math.max(Math.hypot(dx, dy), 0.01);
        let force = (idealDistance * idealDistance) / dist;
        // nodes keep a clear gap that grows with their size
        const minGap = radius[a] + radius[b] + 40;
        if (dist < minGap) force += (minGap - dist) * 6;
        disp[a].x += (dx / dist) * force;
        disp[a].y += (dy / dist) * force;
        disp[b].x -= (dx / dist) * force;
        disp[b].y -= (dy / dist) * force;
      }
    }
    EDGES.forEach(([a, b, w]) => {
      const dx = p[a].x - p[b].x;
      const dy = p[a].y - p[b].y;
      const dist = Math.max(Math.hypot(dx, dy), 0.01);
      const force = ((dist * dist) / idealDistance) * (0.25 + w / avgWeight);
      disp[a].x -= (dx / dist) * force;
      disp[a].y -= (dy / dist) * force;
      disp[b].x += (dx / dist) * force;
      disp[b].y += (dy / dist) * force;
    });
    NODES.forEach((node) => {
      const d = disp[node.id];
      const dist = Math.max(Math.hypot(d.x, d.y), 0.01);
      const capped = Math.min(dist, temperature);
      p[node.id].x += (d.x / dist) * capped;
      p[node.id].y += (d.y / dist) * capped;
    });
    temperature *= 0.985;
  }
  // stretch the result over the frame, leaving room for node and label
  const xs = NODES.map((node) => p[node.id].x);
  const ys = NODES.map((node) => p[node.id].y);
  const [x0, x1, y0, y1] = [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)];
  const edgeRoom = 56;
  NODES.forEach((node) => {
    const q = p[node.id];
    q.x = x1 > x0 ? edgeRoom + ((q.x - x0) / (x1 - x0)) * (PW - 2 * edgeRoom) : PW / 2;
    q.y = y1 > y0 ? edgeRoom + ((q.y - y0) / (y1 - y0)) * (PH - 2 * edgeRoom) : PH / 2;
  });
  return p;
}

// Label sides to try, in order of preference: right, left, above, below
function labelCandidates(node, p) {
  const { x, y } = p[node.id];
  const r = radius[node.id];
  const w = node.id.length * CHAR_W;
  return [
    { rect: { x: x + r + LABEL_GAP, y: y - LABEL_H / 2, w, h: LABEL_H }, align: "left", dx: r + LABEL_GAP, dy: 0 },
    { rect: { x: x - r - LABEL_GAP - w, y: y - LABEL_H / 2, w, h: LABEL_H }, align: "right", dx: -(r + LABEL_GAP), dy: 0 },
    { rect: { x: x - w / 2, y: y - r - LABEL_GAP - LABEL_H, w, h: LABEL_H }, align: "center", dx: 0, dy: -(r + LABEL_GAP + LABEL_H / 2) },
    { rect: { x: x - w / 2, y: y + r + LABEL_GAP, w, h: LABEL_H }, align: "center", dx: 0, dy: r + LABEL_GAP + LABEL_H / 2 },
    { rect: { x: x - r * 0.7 - w, y: y - r * 0.7 - LABEL_H - 2, w, h: LABEL_H }, align: "right", dx: -r * 0.7, dy: -(r * 0.7 + LABEL_H / 2 + 2) },
    { rect: { x: x + r * 0.7, y: y - r * 0.7 - LABEL_H - 2, w, h: LABEL_H }, align: "left", dx: r * 0.7, dy: -(r * 0.7 + LABEL_H / 2 + 2) },
    { rect: { x: x - r * 0.7 - w, y: y + r * 0.7 + 2, w, h: LABEL_H }, align: "right", dx: -r * 0.7, dy: r * 0.7 + LABEL_H / 2 + 2 },
    { rect: { x: x + r * 0.7, y: y + r * 0.7 + 2, w, h: LABEL_H }, align: "left", dx: r * 0.7, dy: r * 0.7 + LABEL_H / 2 + 2 },
  ];
}

// Score a layout: foreign nodes under edges, labels touching edges / nodes /
// each other / the frame, and (as a tie-break) edge crossings. Picks the labels.
function evaluate(p) {
  let behind = 0;
  EDGES.forEach(([a, b, w]) => {
    NODES.forEach((node) => {
      if (node.id === a || node.id === b) return;
      const d = segmentDistance(p[node.id].x, p[node.id].y, p[a].x, p[a].y, p[b].x, p[b].y);
      if (d < radius[node.id] + edgeWidth(w) / 2 + EDGE_GAP) behind += 1;
    });
  });
  const labels = {};
  const placed = [];
  let conflicts = 0;
  NODES.forEach((node) => {
    let best = null;
    labelCandidates(node, p).forEach((cand) => {
      const { rect } = cand;
      let bad = 0;
      EDGES.forEach(([a, b, w]) => {
        if (segmentHitsRect(p[a].x, p[a].y, p[b].x, p[b].y, rect, edgeWidth(w) / 2 + 3)) bad += 1;
      });
      NODES.forEach((other) => {
        if (other.id !== node.id && circleHitsRect(p[other.id].x, p[other.id].y, radius[other.id] + 3, rect)) bad += 1;
      });
      placed.forEach((q) => {
        if (rect.x < q.x + q.w + 4 && q.x < rect.x + rect.w + 4 && rect.y < q.y + q.h + 2 && q.y < rect.y + rect.h + 2) bad += 1;
      });
      if (rect.x < 0 || rect.y < 0 || rect.x + rect.w > PW || rect.y + rect.h > PH) bad += 3;
      if (best === null || bad < best.bad) best = { ...cand, bad };
    });
    labels[node.id] = best;
    placed.push(best.rect);
    conflicts += best.bad;
  });
  let crossings = 0;
  for (let i = 0; i < EDGES.length; i += 1) {
    for (let j = i + 1; j < EDGES.length; j += 1) {
      const [a, b] = EDGES[i];
      const [c, d] = EDGES[j];
      if (a !== c && a !== d && b !== c && b !== d && segmentsCross(p[a], p[b], p[c], p[d])) crossings += 1;
    }
  }
  return { score: behind * 1000 + conflicts * 100 + crossings, labels };
}

let pos = null;
let labelPlan = null;
let bestScore = Infinity;
// the number of tries shrinks as the network grows, to keep the run time flat
const SEED_TRIES = Math.max(4, Math.min(300, Math.floor(3e7 / (NODES.length * NODES.length * 400))));
for (let seed = 1; seed <= SEED_TRIES; seed += 1) {
  const candidate = layoutFor(seed);
  const result = evaluate(candidate);
  if (result.score < bestScore) {
    bestScore = result.score;
    pos = candidate;
    labelPlan = result.labels;
  }
}

// Parts and their colors come from the data, in order of appearance
const REGIONS = [...new Set(NODES.map((node) => node.region))];

const edgeSeries = EDGES.map(([a, b, w]) => ({
  type: "line",
  name: `${a} ↔ ${b}`,
  data: [[pos[a].x, pos[a].y], [pos[b].x, pos[b].y]],
  color: edgeColor(w),
  lineWidth: edgeWidth(w),
  marker: { enabled: false },
  enableMouseTracking: true,
  stickyTracking: false,
  showInLegend: false,
  custom: { source: a, target: b, weight: w, parts: [nodeGroup[a], nodeGroup[b]] },
  zIndex: 0,
}));

const nodeSeries = REGIONS.map((region, i) => ({
  type: "scatter",
  name: region,
  color: t.palette[i % t.palette.length],
  marker: { symbol: "circle", lineColor: t.pageBg, lineWidth: 1.5 },
  data: NODES.filter((node) => node.region === region).map((node) => {
    const plan = labelPlan[node.id];
    return {
      x: pos[node.id].x,
      y: pos[node.id].y,
      name: node.id,
      custom: { weightedDegree: weightedDegree[node.id] },
      marker: { radius: radius[node.id] },
      dataLabels: { align: plan.align, verticalAlign: "middle", x: plan.dx, y: plan.dy },
    };
  }),
  dataLabels: {
    enabled: true,
    format: "{point.name}",
    allowOverlap: true,
    crop: false,
    overflow: "allow",
    style: { color: t.ink, fontSize: `${NODE_LABEL_SIZE}px`, fontWeight: "normal", textOutline: `3px ${t.pageBg}` },
  },
  events: {
    // A click on a part's legend entry also hides (or shows) every edge that
    // touches that part; the default action toggles the part's nodes.
    legendItemClick: function toggleEdges() {
      const clicked = this;
      const nodeVisible = (part) =>
        part === clicked.name
          ? !clicked.visible
          : clicked.chart.series.find((s) => s.type === "scatter" && s.name === part).visible;
      clicked.chart.series.forEach((s) => {
        const custom = s.userOptions.custom;
        if (custom && custom.parts) s.setVisible(custom.parts.every(nodeVisible), false);
      });
    },
  },
  zIndex: 1,
}));

// Weight samples above the legend, drawn with the edges' own width and color
const SAMPLE_WEIGHTS = [20, 330, 640];
const SAMPLE_LEN = 90;
const SAMPLE_Y = CANVAS - MARGIN.bottom + 56;
const SAMPLE_X0 = 230;
const SAMPLE_STEP = 290;

Highcharts.chart(
  "container",
  {
    palette: { colorScheme: t.theme },
    chart: {
      backgroundColor: "transparent",
      animation: false,
      style: { fontFamily: "inherit" },
      margin: [MARGIN.top, MARGIN.right, MARGIN.bottom, MARGIN.left],
      events: {
        load: function drawSamples() {
          const r = this.renderer;
          SAMPLE_WEIGHTS.forEach((w, i) => {
            const x = SAMPLE_X0 + i * SAMPLE_STEP;
            r.path(["M", x, SAMPLE_Y, "L", x + SAMPLE_LEN, SAMPLE_Y])
              .attr({ stroke: edgeColor(w), "stroke-width": edgeWidth(w), "stroke-linecap": "round" })
              .add();
            r.text(`${w} commuters`, x + SAMPLE_LEN + 12, SAMPLE_Y + 5)
              .css({ color: t.inkSoft, fontSize: "14px" })
              .add();
          });
        },
      },
    },
    credits: { enabled: false },
    title: {
      text: "network-weighted · javascript · highcharts · anyplot.ai",
      style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
    },
    subtitle: {
      text: `Line thickness and darkness = ${WEIGHT.toLowerCase()} (both ways together); node size = sum of commuters on a village's links`,
      style: { color: t.inkSoft, fontSize: "14px" },
    },
    xAxis: { visible: false, min: 0, max: PW, startOnTick: false, endOnTick: false },
    yAxis: { visible: false, min: 0, max: PH, reversed: true, startOnTick: false, endOnTick: false, title: { text: null } },
    legend: {
      enabled: true,
      title: { text: "Part of valley", style: { color: t.inkSoft, fontSize: "14px", fontWeight: "normal" } },
      itemStyle: { color: t.inkSoft, fontSize: "14px", fontWeight: "normal" },
      itemHoverStyle: { color: t.ink },
      symbolRadius: 7,
      symbolHeight: 14,
      symbolWidth: 14,
    },
    tooltip: {
      backgroundColor: t.elevatedBg,
      borderColor: t.grid,
      style: { color: t.ink, fontSize: "13px" },
      formatter: function formatTooltip() {
        const seriesCustom = this.series.userOptions.custom;
        if (seriesCustom && seriesCustom.weight !== undefined) {
          return `<b>${seriesCustom.source} ↔ ${seriesCustom.target}</b><br/>${WEIGHT}: ${seriesCustom.weight}`;
        }
        return `<b>${this.point.name}</b><br/>Sum of commuters: ${this.point.custom.weightedDegree}`;
      },
    },
    plotOptions: {
      series: { animation: false },
      scatter: { states: { hover: { enabled: false } } },
      line: { states: { hover: { enabled: false } } },
    },
    series: [...edgeSeries, ...nodeSeries],
  },
);
