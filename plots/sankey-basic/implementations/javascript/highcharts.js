// anyplot.ai
// sankey-basic: Basic Sankey Diagram
// Library: highcharts 12.6.0 | JavaScript 22.23.1
// Quality: pending | Created: 2026-07-25

// Only the core Highcharts bundle is loaded (no `sankey` module), so the
// diagram is drawn natively with `chart.renderer`: node rectangles plus
// cubic-bezier ribbons (width ∝ flow). Labels sit in the outer margins, clear
// of every ribbon, so they never overlap a flow.

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const SOURCE = "Source"; // role: source
const TARGET = "Target"; // role: target
const VALUE = "Flow (TWh)"; // role: value

// Data: primary energy sources routed to end-use sectors, one row per flow
const data = [
  { [SOURCE]: "Solar & Wind", [TARGET]: "Residential", [VALUE]: 90 },
  { [SOURCE]: "Solar & Wind", [TARGET]: "Commercial", [VALUE]: 50 },
  { [SOURCE]: "Solar & Wind", [TARGET]: "Industrial", [VALUE]: 30 },
  { [SOURCE]: "Solar & Wind", [TARGET]: "Transportation", [VALUE]: 20 },
  { [SOURCE]: "Coal", [TARGET]: "Residential", [VALUE]: 40 },
  { [SOURCE]: "Coal", [TARGET]: "Commercial", [VALUE]: 30 },
  { [SOURCE]: "Coal", [TARGET]: "Industrial", [VALUE]: 120 },
  { [SOURCE]: "Natural Gas", [TARGET]: "Residential", [VALUE]: 90 },
  { [SOURCE]: "Natural Gas", [TARGET]: "Commercial", [VALUE]: 60 },
  { [SOURCE]: "Natural Gas", [TARGET]: "Industrial", [VALUE]: 70 },
  { [SOURCE]: "Natural Gas", [TARGET]: "Transportation", [VALUE]: 20 },
  { [SOURCE]: "Nuclear", [TARGET]: "Residential", [VALUE]: 60 },
  { [SOURCE]: "Nuclear", [TARGET]: "Commercial", [VALUE]: 40 },
  { [SOURCE]: "Nuclear", [TARGET]: "Industrial", [VALUE]: 40 },
];

// Plot: reads only data and the constants above
// Rows without a value or that loop back to their own node draw nothing.
const links = data.filter((d) => d[VALUE] != null && d[VALUE] > 0 && d[SOURCE] !== d[TARGET]);
const sources = [...new Set(links.map((d) => d[SOURCE]))];
const sinks = [...new Set(links.map((d) => d[TARGET]))];

// Sources get distinct Imprint hues (also the color of every link leaving
// them); sinks stay neutral ink since they aggregate several source colors.
const sourceColor = Object.fromEntries(sources.map((id, i) => [id, t.palette[i % t.palette.length]]));

const chart = Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    marginTop: 110,
    marginBottom: 40,
    marginLeft: 175,
    marginRight: 175,
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "sankey-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: `Primary energy sources routed to end-use sectors (TWh) — ribbon width ∝ flow, coloured by source`,
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: { visible: false },
  yAxis: { visible: false },
  legend: { enabled: false },
  plotOptions: { series: { animation: false } },
  series: [],
});

// Layout: two node columns, values in the plot's own pixel space
const nodeWidth = 22;
const gapPx = 18;
const x0Col = { source: chart.plotLeft, sink: chart.plotLeft + chart.plotWidth - nodeWidth };

const totalFor = (id) =>
  Math.max(
    links.filter((d) => d[SOURCE] === id).reduce((sum, d) => sum + d[VALUE], 0),
    links.filter((d) => d[TARGET] === id).reduce((sum, d) => sum + d[VALUE], 0),
  );

const columns = { source: sources, sink: sinks };
const unitScale = Math.min(
  ...Object.values(columns).map((ids) => {
    const colTotal = ids.reduce((sum, id) => sum + totalFor(id), 0);
    return (chart.plotHeight - (ids.length - 1) * gapPx) / colTotal;
  }),
);

const nodeById = {};
Object.entries(columns).forEach(([side, ids]) => {
  let cursor = chart.plotTop;
  ids.forEach((id) => {
    const value = totalFor(id);
    nodeById[id] = {
      id,
      side,
      value,
      x0: x0Col[side],
      y0: cursor,
      y1: cursor + value * unitScale,
      outCursor: cursor,
      inCursor: cursor,
    };
    cursor += value * unitScale + gapPx;
  });
});

const g = chart.renderer.g("sankey").add();
const f = (v) => v.toFixed(2);

// Ribbons first so the node rectangles sit cleanly on top of their ends. A thin
// ink stroke on every ribbon keeps flows traceable where translucent fills
// overlap in the crossing zone.
const ribbons = links.map((d) => {
  const src = nodeById[d[SOURCE]];
  const tgt = nodeById[d[TARGET]];
  const h = d[VALUE] * unitScale;
  const sy0 = src.outCursor;
  const sy1 = sy0 + h;
  const ty0 = tgt.inCursor;
  const ty1 = ty0 + h;
  src.outCursor = sy1;
  tgt.inCursor = ty1;

  const srcX = src.x0 + nodeWidth;
  const midX = (srcX + tgt.x0) / 2;
  const path = chart.renderer
    .path()
    .attr({
      fill: sourceColor[d[SOURCE]],
      "fill-opacity": 0.55,
      stroke: t.ink,
      "stroke-width": 0.75,
      "stroke-opacity": 0.18,
    })
    .css({ cursor: "pointer" })
    .add(g);
  path.element.setAttribute(
    "d",
    `M ${f(srcX)} ${f(sy0)} C ${f(midX)} ${f(sy0)} ${f(midX)} ${f(ty0)} ${f(tgt.x0)} ${f(ty0)} ` +
      `L ${f(tgt.x0)} ${f(ty1)} C ${f(midX)} ${f(ty1)} ${f(midX)} ${f(sy1)} ${f(srcX)} ${f(sy1)} Z`,
  );

  // Native tooltip for the interactive HTML view (absent from the PNG).
  const titleEl = document.createElementNS("http://www.w3.org/2000/svg", "title");
  titleEl.textContent = `${d[SOURCE]} → ${d[TARGET]}: ${d[VALUE]} TWh`;
  path.element.appendChild(titleEl);

  return path;
});

// Hover highlight for the HTML view: dim every other ribbon while one is hovered.
ribbons.forEach((path) => {
  path.on("mouseover", () => ribbons.forEach((other) => other.attr({ "fill-opacity": other === path ? 1 : 0.12 })));
  path.on("mouseout", () => ribbons.forEach((other) => other.attr({ "fill-opacity": 0.55 })));
});

Object.values(nodeById).forEach((node) => {
  const isSource = sources.includes(node.id);
  chart.renderer
    .rect(node.x0, node.y0, nodeWidth, node.y1 - node.y0, 2)
    .attr({ fill: isSource ? sourceColor[node.id] : t.ink, "fill-opacity": isSource ? 1 : 0.85 })
    .add(g);

  chart.renderer
    .text(`${node.id} · ${node.value} TWh`, isSource ? node.x0 - 12 : node.x0 + nodeWidth + 12, (node.y0 + node.y1) / 2 + 5)
    .attr({ align: isSource ? "right" : "left" })
    .css({ color: t.ink, fontSize: "14px", fontWeight: "500" })
    .add(g);
});

// Static-frame timing signal for the harness.
window.__anyplotReady = true;
