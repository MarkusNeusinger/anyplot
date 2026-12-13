// anyplot.ai
// spirometry-flow-volume: Spirometry Flow-Volume Loop
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 86, right: 64, bottom: 78, left: 92 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Deterministic generator (the browser has no seeded RNG).
let seed = 20260617;
function rand() {
  seed = (seed * 1664525 + 1013904223) % 4294967296;
  return seed / 4294967296;
}

// One forced expiration/inspiration test as rows on a shared volume grid: the
// expiratory limb rises sharply to PEF then declines roughly linearly; the
// inspiratory limb is a symmetric U below the zero-flow line.
function flowVolumeLimbs(fvc, pef, pif, vPef, jitter) {
  const N = 180;
  const exp = [];
  const insp = [];
  for (let i = 0; i <= N; i++) {
    const v = (fvc * i) / N;
    let f;
    if (v < vPef) f = pef * (v / vPef);
    else f = pef * Math.pow(1 - (v - vPef) / (fvc - vPef), 1.15);
    f += (rand() - 0.5) * jitter;
    exp.push([v, Math.max(f, 0)]);
  }
  for (let i = 1; i <= N; i++) {
    const v = fvc - (fvc * i) / N;
    let f = -pif * Math.sin((Math.PI * v) / fvc);
    f += (rand() - 0.5) * jitter;
    insp[N - i] = Math.min(f, 0);
  }
  insp[N] = 0;
  return exp.map(([v, f], j) => [v, f, insp[j]]);
}

// Columns: set these to your data's column names
const VOLUME = "Volume (L)"; // role: volume
const FLOW_EXP = "Expiratory flow (L/s)"; // role: flow_expiratory
const FLOW_INSP = "Inspiratory flow (L/s)"; // role: flow_inspiratory
const VOLUME_PRED = "Predicted volume (L)"; // role: volume_predicted
const FLOW_PRED_EXP = "Predicted expiratory flow (L/s)"; // role: flow_predicted_expiratory
const FLOW_PRED_INSP = "Predicted inspiratory flow (L/s)"; // role: flow_predicted_inspiratory
const FLOW_AXIS = "Flow (L/s)"; // role: extra
const FEV1_TEXT = "3.9 L"; // role: extra

// Data: replace this block with your own records, one object per row
const measuredLimbs = flowVolumeLimbs(4.8, 9.4, 8.2, 0.42, 0.22);
const predictedLimbs =flowVolumeLimbs(5.3, 10.4, 9.0, 0.4, 0.0);
const data = measuredLimbs.map(([v, fe, fi], j) => ({
  [VOLUME]: v,
  [FLOW_EXP]: fe,
  [FLOW_INSP]: fi,
  [VOLUME_PRED]: predictedLimbs[j][0],
  [FLOW_PRED_EXP]: predictedLimbs[j][1],
  [FLOW_PRED_INSP]: predictedLimbs[j][2],
}));

// Plot: reads only data and the constants above
// A closed loop: expiratory limb out to FVC, inspiratory limb back to zero.
const loopOf = (vol, fe, fi) => {
  const rows = data.filter((d) => d[vol] != null);
  return [
    ...rows.filter((d) => d[fe] != null).map((d) => ({ v: d[vol], f: d[fe] })),
    ...rows
      .filter((d) => d[fi] != null)
      .reverse()
      .map((d) => ({ v: d[vol], f: d[fi] })),
  ];
};
const loops = [
  { name: "Predicted normal", pts: loopOf(VOLUME_PRED, FLOW_PRED_EXP, FLOW_PRED_INSP), measured: false },
  { name: "Measured", pts: loopOf(VOLUME, FLOW_EXP, FLOW_INSP), measured: true },
];
const measured = loops[1].pts;
const allPts = loops.flatMap((l) => l.pts);
const pefPoint = measured.reduce((a, b) => (b.f > a.f ? b : a));
const fvc = d3.max(measured, (d) => d.v);
const clinical = [
  { label: "PEF", value: `${pefPoint.f.toFixed(1)} L/s` },
  { label: "FVC", value: `${fvc.toFixed(1)} L` },
  { label: "FEV₁", value: FEV1_TEXT },
  { label: "FEV₁/FVC", value: `${Math.round((parseFloat(FEV1_TEXT) / fvc) * 100)}%` },
];

const svg = d3
  .select("#container")
  .append("svg")
  .attr("width", width)
  .attr("height", height);
const g = svg
  .append("g")
  .attr("transform", `translate(${margin.left},${margin.top})`);

// Scales
const x = d3
  .scaleLinear()
  .domain([0, d3.max(allPts, (d) => d.v) * 1.057])
  .range([0, iw]);
const y = d3
  .scaleLinear()
  .domain([d3.min(allPts, (d) => d.f) * 1.1, d3.max(allPts, (d) => d.f) * 1.15])
  .nice()
  .range([ih, 0]);

const line = d3
  .line()
  .x((d) => x(d.v))
  .y((d) => y(d.f))
  .curve(d3.curveCatmullRom.alpha(0.5));

// Gridlines
g.append("g")
  .selectAll("line.gx")
  .data(x.ticks(8))
  .join("line")
  .attr("x1", (d) => x(d))
  .attr("x2", (d) => x(d))
  .attr("y1", 0)
  .attr("y2", ih)
  .attr("stroke", t.grid)
  .attr("stroke-width", 1);
g.append("g")
  .selectAll("line.gy")
  .data(y.ticks(8))
  .join("line")
  .attr("x1", 0)
  .attr("x2", iw)
  .attr("y1", (d) => y(d))
  .attr("y2", (d) => y(d))
  .attr("stroke", t.grid)
  .attr("stroke-width", 1);

// Zero-flow reference line (separates expiratory from inspiratory limb).
g.append("line")
  .attr("x1", 0)
  .attr("x2", iw)
  .attr("y1", y(0))
  .attr("y2", y(0))
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 1.5)
  .attr("stroke-dasharray", "2 6")
  .attr("opacity", 0.7);

// Axes
const xAxis = g
  .append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).ticks(8).tickSizeOuter(0));
const yAxis = g.append("g").call(d3.axisLeft(y).ticks(8).tickSizeOuter(0));
for (const ax of [xAxis, yAxis]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "15px");
  ax.selectAll("line").attr("stroke", t.grid);
  ax.select(".domain").attr("stroke", t.inkSoft);
}

// Loops: the predicted loop first and dashed, the measured loop last, solid and filled.
g.selectAll("path.loop")
  .data(loops)
  .join("path")
  .attr("class", "loop")
  .attr("fill", (l) => (l.measured ? t.palette[0] : "none"))
  .attr("fill-opacity", 0.08)
  .attr("stroke", (l) => (l.measured ? t.palette[0] : t.palette[2]))
  .attr("stroke-width", (l) => (l.measured ? 3.6 : 2.6))
  .attr("stroke-dasharray", (l) => (l.measured ? null : "10 8"))
  .attr("stroke-linejoin", "round")
  .attr("d", (l) => line(l.pts));

// PEF marker
g.append("circle")
  .attr("cx", x(pefPoint.v))
  .attr("cy", y(pefPoint.f))
  .attr("r", 7)
  .attr("fill", t.palette[0])
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 2.5);
// The label sits inside the loop, below the measured limb, clear of both curves.
g.append("line")
  .attr("x1", x(pefPoint.v))
  .attr("x2", x(pefPoint.v))
  .attr("y1", y(pefPoint.f) + 9)
  .attr("y2", y(pefPoint.f) + 44)
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 1.5);
g.append("text")
  .attr("x", x(pefPoint.v) - 6)
  .attr("y", y(pefPoint.f) + 62)
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .style("font-weight", "600")
  .text(`PEF ${clinical[0].value}`);

// Axis labels
svg
  .append("text")
  .attr("x", margin.left + iw / 2)
  .attr("y", height - 24)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "18px")
  .text(VOLUME);
svg
  .append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -(margin.top + ih / 2))
  .attr("y", 26)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "18px")
  .text(FLOW_AXIS);

// Expiration / Inspiration limb hints along the y-axis.
g.append("text")
  .attr("x", 10)
  .attr("y", 24)
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .style("font-style", "italic")
  .text("Expiration ↑");
g.append("text")
  .attr("x", 10)
  .attr("y", ih - 14)
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .style("font-style", "italic")
  .text("Inspiration ↓");

// Legend + clinical callout (upper-right, away from the curves)
const legend = g.append("g").attr("transform", `translate(${iw - 250},${8})`);
legend
  .append("rect")
  .attr("x", -16)
  .attr("y", -14)
  .attr("width", 266)
  .attr("height", 178)
  .attr("rx", 8)
  .attr("fill", t.elevatedBg)
  .attr("stroke", t.grid)
  .attr("stroke-width", 1);

[...loops].reverse().forEach((l, i) => {
  const yy = i * 28;
  legend
    .append("line")
    .attr("x1", 0)
    .attr("x2", 36)
    .attr("y1", yy)
    .attr("y2", yy)
    .attr("stroke", l.measured ? t.palette[0] : t.palette[2])
    .attr("stroke-width", 3.6)
    .attr("stroke-dasharray", l.measured ? null : "10 7");
  legend
    .append("text")
    .attr("x", 46)
    .attr("y", yy + 5)
    .attr("fill", t.ink)
    .style("font-size", "16px")
    .text(l.name);
});

legend
  .append("line")
  .attr("x1", 0)
  .attr("x2", 234)
  .attr("y1", 50)
  .attr("y2", 50)
  .attr("stroke", t.grid)
  .attr("stroke-width", 1);
clinical.forEach((c, i) => {
  const yy = 72 + i * 24;
  legend
    .append("text")
    .attr("x", 0)
    .attr("y", yy)
    .attr("fill", t.inkSoft)
    .style("font-size", "15px")
    .text(c.label);
  legend
    .append("text")
    .attr("x", 234)
    .attr("y", yy)
    .attr("text-anchor", "end")
    .attr("fill", t.ink)
    .style("font-size", "15px")
    .style("font-weight", "600")
    .text(c.value);
});

// Title
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 46)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("spirometry-flow-volume · javascript · d3 · anyplot.ai");
