// anyplot.ai
// spc-xbar-r: Statistical Process Control Chart (X-bar/R)
// Library: d3 7.9.0 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-20

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Constants: control chart factors for subgroup size n=5 (D3 = 0, so the R chart has no LCL)
const A2 = 0.577, D4 = 2.114;

// Columns: set these to your data's column names
const SAMPLE = "Sample Number";  // role: sample_id
const XBAR = "X̄ (mm)";  // role: sample_mean
const RANGE = "R (mm)";  // role: sample_range
const UCL = "UCL";  // role: ucl
const LCL = "LCL";  // role: lcl
const CENTER = "CL";  // role: center_line

// Data: replace this block with your own records, one object per sample
const data = (() => {
  // Park-Miller LCG for deterministic, reproducible data
  let seed = 42;
  const rng = () => {
    seed = (seed * 16807) % 2147483647;
    return seed / 2147483647;
  };
  const randn = () => Math.sqrt(-2 * Math.log(rng())) * Math.cos(2 * Math.PI * rng());

  // 30 subgroups of n=5 shaft diameter measurements (mm) from a CNC process
  const rows = Array.from({ length: 30 }, (_, i) => {
    const vals = Array.from({ length: 5 }, () => 25.0 + 0.012 * randn());
    return {
      [SAMPLE]: i + 1,
      [XBAR]: vals.reduce((a, b) => a + b) / 5,
      [RANGE]: Math.max(...vals) - Math.min(...vals),
    };
  });

  // Inject three out-of-control signals beyond the baseline 3σ limits
  const xb = rows.reduce((a, d) => a + d[XBAR], 0) / rows.length;
  const rb = rows.reduce((a, d) => a + d[RANGE], 0) / rows.length;
  rows[7][XBAR] = xb + A2 * rb + 0.003;
  rows[18][XBAR] = xb - A2 * rb - 0.004;
  rows[24][RANGE] = D4 * rb + 0.002;
  return rows;
})();

// Plot: reads only data and the constants above
const xbarBar = d3.mean(data, (d) => d[XBAR]);
const rBar = d3.mean(data, (d) => d[RANGE]);

// Panels: X̄ chart on top, R chart below (LCL of the R chart is 0 for n=5 and not drawn)
const panels = [
  {
    col: XBAR, title: "X̄ Chart", cl: xbarBar,
    ucl: xbarBar + A2 * rBar, lcl: xbarBar - A2 * rBar,
    uwl: xbarBar + A2 * rBar * (2 / 3), lwl: xbarBar - A2 * rBar * (2 / 3),
  },
  {
    col: RANGE, title: "R Chart", cl: rBar,
    ucl: D4 * rBar, lcl: null,
    uwl: rBar + (D4 - 1) * rBar * (2 / 3), lwl: null,
  },
];

// Layout
const margin = { top: 108, right: 90, bottom: 52, left: 90 };
const gap = 32;
const panelH = Math.floor((height - margin.top - margin.bottom - gap) / 2);
const iw = width - margin.left - margin.right;

// Imprint palette colors
const DATA_COLOR = t.palette[0];   // brand green — in-control data
const OOC_COLOR = t.palette[4];    // matte red — out-of-control (semantic)
const LIMIT_COLOR = t.palette[2];  // blue — UCL/LCL
const WARN_COLOR = t.palette[3];   // ochre — ±2σ warning limits

const svg = d3.select("#container").append("svg")
  .attr("width", width).attr("height", height);

svg.append("text")
  .attr("x", width / 2).attr("y", 46)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", "22px").style("font-weight", "600")
  .text("spc-xbar-r · javascript · d3 · anyplot.ai");

// Shared x-scale across both panels (discrete sample numbers)
const xScale = d3.scalePoint()
  .domain(data.map((d) => d[SAMPLE]))
  .range([0, iw])
  .padding(0.5);

// Horizontal legend row between title and panels
const legendItems = [
  { color: DATA_COLOR, type: "circle", label: "In-control" },
  { color: OOC_COLOR, type: "circle-lg", label: "Out-of-control" },
  { color: t.ink, type: "solid", label: "Center line" },
  { color: LIMIT_COLOR, type: "dash", label: "Control limits (±3σ)" },
  { color: WARN_COLOR, type: "warn", label: "Warning limits (±2σ)" },
];
const legStep = 205;
const legStart = (width - legendItems.length * legStep) / 2;
const legY = 70;

svg.append("rect")
  .attr("x", legStart - 14).attr("y", legY - 18)
  .attr("width", legendItems.length * legStep + 28).attr("height", 36)
  .attr("fill", t.elevatedBg).attr("rx", 4);

legendItems.forEach((item, i) => {
  const lx = legStart + i * legStep;
  if (item.type === "circle") {
    svg.append("circle").attr("cx", lx + 8).attr("cy", legY)
      .attr("r", 5).attr("fill", item.color).attr("stroke", t.pageBg).attr("stroke-width", 1.5);
  } else if (item.type === "circle-lg") {
    svg.append("circle").attr("cx", lx + 8).attr("cy", legY)
      .attr("r", 7.5).attr("fill", item.color).attr("stroke", t.pageBg).attr("stroke-width", 2);
  } else {
    const line = svg.append("line").attr("x1", lx).attr("x2", lx + 22)
      .attr("y1", legY).attr("y2", legY).attr("stroke", item.color);
    if (item.type === "solid") line.attr("stroke-width", 2).attr("opacity", 0.8);
    if (item.type === "dash") line.attr("stroke-width", 2.2).attr("stroke-dasharray", "7,4");
    if (item.type === "warn") {
      line.attr("stroke-width", 1.5).attr("stroke-dasharray", "5,3").attr("opacity", 0.65);
    }
  }
  svg.append("text").attr("x", lx + 28).attr("y", legY + 5)
    .attr("fill", t.inkSoft).style("font-size", "14px").text(item.label);
});

panels.forEach((p, k) => {
  const col = p.col;
  const isOOC = (d) => d[col] > p.ucl || (p.lcl !== null && d[col] < p.lcl);
  const values = data.map((d) => d[col]).filter((v) => v != null);
  const lo = p.lcl !== null ? p.lcl : 0;
  const pad = (p.ucl - lo) * (p.lcl !== null ? 0.35 : 0.28);
  const yScale = d3.scaleLinear()
    .domain([
      p.lcl !== null ? Math.min(lo, d3.min(values)) - pad : 0,
      Math.max(p.ucl, d3.max(values)) + pad,
    ]).nice()
    .range([panelH, 0]);

  const top = margin.top + k * (panelH + gap);
  const g = svg.append("g").attr("transform", `translate(${margin.left},${top})`);

  // Y gridlines
  yScale.ticks(5).forEach((tick) => {
    g.append("line").attr("x1", 0).attr("x2", iw)
      .attr("y1", yScale(tick)).attr("y2", yScale(tick))
      .attr("stroke", t.grid).attr("stroke-width", 1);
  });

  // Warning limits (lighter dashed), control limits (dashed), center line (solid)
  [["+2σ", p.uwl], ["-2σ", p.lwl]].forEach(([label, v]) => {
    if (v === null) return;
    g.append("line").attr("x1", 0).attr("x2", iw).attr("y1", yScale(v)).attr("y2", yScale(v))
      .attr("stroke", WARN_COLOR).attr("stroke-width", 1.5)
      .attr("stroke-dasharray", "5,4").attr("opacity", 0.65);
    g.append("text").attr("x", iw + 6).attr("y", yScale(v) + 5)
      .attr("fill", WARN_COLOR).style("font-size", "14px").text(label);
  });
  [[UCL, p.ucl], [LCL, p.lcl]].forEach(([label, v]) => {
    if (v === null) return;
    g.append("line").attr("x1", 0).attr("x2", iw).attr("y1", yScale(v)).attr("y2", yScale(v))
      .attr("stroke", LIMIT_COLOR).attr("stroke-width", 2.2).attr("stroke-dasharray", "8,5");
    g.append("text").attr("x", iw + 6).attr("y", yScale(v) + 5)
      .attr("fill", LIMIT_COLOR).style("font-size", "14px").style("font-weight", "600").text(label);
  });
  g.append("line").attr("x1", 0).attr("x2", iw).attr("y1", yScale(p.cl)).attr("y2", yScale(p.cl))
    .attr("stroke", t.ink).attr("stroke-width", 2).attr("opacity", 0.8);
  g.append("text").attr("x", iw + 6).attr("y", yScale(p.cl) + 5)
    .attr("fill", t.inkSoft).style("font-size", "14px").text(CENTER);

  // Data line and points
  const present = data.filter((d) => d[col] != null);
  g.append("path").datum(present)
    .attr("fill", "none").attr("stroke", DATA_COLOR).attr("stroke-width", 2.5)
    .attr("d", d3.line().x((d) => xScale(d[SAMPLE])).y((d) => yScale(d[col])));

  g.selectAll(".ic").data(present.filter((d) => !isOOC(d))).join("circle")
    .attr("class", "ic")
    .attr("cx", (d) => xScale(d[SAMPLE])).attr("cy", (d) => yScale(d[col]))
    .attr("r", 5).attr("fill", DATA_COLOR)
    .attr("stroke", t.pageBg).attr("stroke-width", 1.5);

  const ooc = present.filter(isOOC);
  g.selectAll(".oc").data(ooc).join("circle")
    .attr("class", "oc")
    .attr("cx", (d) => xScale(d[SAMPLE])).attr("cy", (d) => yScale(d[col]))
    .attr("r", 7.5).attr("fill", OOC_COLOR)
    .attr("stroke", t.pageBg).attr("stroke-width", 2);

  // Label which limit each signal breached
  g.selectAll(".ooc-label").data(ooc).join("text")
    .attr("class", "ooc-label")
    .attr("x", (d) => xScale(d[SAMPLE]))
    .attr("y", (d) => (d[col] > p.cl ? yScale(d[col]) - 14 : yScale(d[col]) + 24))
    .attr("text-anchor", "middle")
    .attr("fill", OOC_COLOR).style("font-size", "14px").style("font-weight", "700")
    .text((d) => (d[col] > p.cl ? `▲ ${UCL}` : `▼ ${LCL}`));

  // Y axis
  const ax = g.append("g").call(d3.axisLeft(yScale).ticks(5).tickFormat(d3.format(".4f")));
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
  ax.selectAll("line").attr("stroke", t.grid);
  ax.select(".domain").attr("stroke", t.inkSoft);

  g.append("text")
    .attr("transform", "rotate(-90)")
    .attr("x", -panelH / 2).attr("y", -72)
    .attr("text-anchor", "middle")
    .attr("fill", t.ink).style("font-size", "16px").style("font-weight", "500")
    .text(col);

  g.append("text")
    .attr("x", 10).attr("y", -12)
    .attr("fill", t.inkSoft).style("font-size", "16px").style("font-weight", "600")
    .text(p.title);
});

// Shared X axis at the bottom of the R panel
const bottomTop = margin.top + (panels.length - 1) * (panelH + gap);
const xTickVals = data.filter((_, i) => i % 3 === 0 || i === data.length - 1).map((d) => d[SAMPLE]);
const xAxisG = svg.append("g")
  .attr("transform", `translate(${margin.left},${bottomTop + panelH})`)
  .call(d3.axisBottom(xScale).tickValues(xTickVals));
xAxisG.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
xAxisG.selectAll("line").attr("stroke", t.grid);
xAxisG.select(".domain").attr("stroke", t.inkSoft);

svg.append("text")
  .attr("x", margin.left + iw / 2)
  .attr("y", bottomTop + panelH + 46)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", "16px").style("font-weight", "500")
  .text(SAMPLE);
