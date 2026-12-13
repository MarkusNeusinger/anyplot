// anyplot.ai
// heatmap-risk-matrix: Risk Assessment Matrix (Probability vs Impact)
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const isDark = window.ANYPLOT_THEME === "dark";

const margin = { top: 100, right: 40, bottom: 290, left: 175 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;
const cellSize = Math.floor(Math.min(iw, ih) / 5);
const gridSide = cellSize * 5;
// Center the grid and its legend block horizontally on the canvas
margin.left = Math.floor((width - gridSide) / 2);

// Semantic risk zone colors — traffic-light domain convention (semantic exception of the Imprint palette)
const ZONE = [
  { color: "#009E73", label: "Low (1–4)", opacity: 0.32, opacityDark: 0.5 },
  { color: "#DDCC77", label: "Medium (5–9)", opacity: 0.62, opacityDark: 0.62 },
  { color: "#BD8233", label: "High (10–16)", opacity: 0.8, opacityDark: 0.8 },
  { color: "#AE3030", label: "Critical (20–25)", opacity: 0.9, opacityDark: 0.9 },
];

const xLabels = ["Rare", "Unlikely", "Possible", "Likely", "Almost Certain"];
const yLabels = ["Negligible", "Minor", "Moderate", "Major", "Catastrophic"];

function zoneIdx(score) {
  return score <= 4 ? 0 : score <= 9 ? 1 : score <= 16 ? 2 : 3;
}

// Columns: set these to your data's column names
const RISK = "risk_name"; // role: risk_name
const LIKELIHOOD = "likelihood"; // role: likelihood
const IMPACT = "impact"; // role: impact

// Data: project management risk register, one object per risk
const data = [
  { [RISK]: "Budget Overrun", [LIKELIHOOD]: 4, [IMPACT]: 4 },
  { [RISK]: "Scope Creep", [LIKELIHOOD]: 5, [IMPACT]: 3 },
  { [RISK]: "Staff Turnover", [LIKELIHOOD]: 2, [IMPACT]: 5 },
  { [RISK]: "Tech Failure", [LIKELIHOOD]: 2, [IMPACT]: 4 },
  { [RISK]: "Regulatory Change", [LIKELIHOOD]: 2, [IMPACT]: 3 },
  { [RISK]: "Vendor Delay", [LIKELIHOOD]: 4, [IMPACT]: 2 },
  { [RISK]: "Data Breach", [LIKELIHOOD]: 1, [IMPACT]: 5 },
  { [RISK]: "Market Shift", [LIKELIHOOD]: 3, [IMPACT]: 3 },
  { [RISK]: "Integration Issues", [LIKELIHOOD]: 3, [IMPACT]: 2 },
  { [RISK]: "Comms Gap", [LIKELIHOOD]: 5, [IMPACT]: 1 },
  { [RISK]: "Resource Shortage", [LIKELIHOOD]: 3, [IMPACT]: 4 },
  { [RISK]: "Compliance Fail", [LIKELIHOOD]: 1, [IMPACT]: 4 },
];

// Plot: reads only data and the constants above
const svg = d3.select("#container").append("svg")
  .attr("width", width).attr("height", height);
const g = svg.append("g")
  .attr("transform", `translate(${margin.left},${margin.top})`);

// Band scales place the 5x5 grid; the impact domain is descending so Catastrophic sits on top
const x = d3.scaleBand().domain(d3.range(1, 6)).range([0, gridSide]);
const y = d3.scaleBand().domain(d3.range(5, 0, -1)).range([0, gridSide]);

// All 25 grid cells as the Cartesian product of the two ratings
const cells = d3.cross(d3.range(1, 6), d3.range(1, 6), (l, i) => ({
  l, i, score: l * i, zi: zoneIdx(l * i),
}));

g.selectAll("rect.cell")
  .data(cells)
  .join("rect")
  .attr("class", "cell")
  .attr("x", (d) => x(d.l))
  .attr("y", (d) => y(d.i))
  .attr("width", x.bandwidth())
  .attr("height", y.bandwidth())
  .attr("fill", (d) => ZONE[d.zi].color)
  .attr("fill-opacity", (d) => (isDark ? ZONE[d.zi].opacityDark : ZONE[d.zi].opacity))
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 1.5)
  .attr("stroke-opacity", 0.45);

// Score watermarks (top-right corner of each cell)
g.selectAll("text.score")
  .data(cells)
  .join("text")
  .attr("class", "score")
  .attr("x", (d) => x(d.l) + x.bandwidth() - 9)
  .attr("y", (d) => y(d.i) + 22)
  .attr("text-anchor", "end")
  .attr("fill", t.ink)
  .attr("fill-opacity", 0.65)
  .style("font-size", "14px")
  .text((d) => d.score);

// Outer grid border
g.append("rect")
  .attr("width", gridSide).attr("height", gridSide)
  .attr("fill", "none")
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 2)
  .attr("stroke-opacity", 0.55);

// X axis with band-centered ticks
const xAxisG = g.append("g")
  .attr("transform", `translate(0,${gridSide})`)
  .call(d3.axisBottom(x).tickFormat((d) => xLabels[d - 1]).tickSize(0).tickPadding(12));

// "Almost Certain" splits into two tspan lines so it stays inside its band
xAxisG.selectAll(".tick")
  .filter((d) => d === 5)
  .select("text")
  .each(function () {
    const el = d3.select(this);
    el.text("");
    el.append("tspan").attr("x", 0).attr("dy", "0.71em").text("Almost");
    el.append("tspan").attr("x", 0).attr("dy", 18).text("Certain");
  });

xAxisG.selectAll(".tick text").attr("fill", t.inkSoft).style("font-size", "15px");
xAxisG.select(".domain").remove();

g.append("text")
  .attr("x", gridSide / 2).attr("y", gridSide + 90)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", "17px").style("font-weight", "600")
  .text("Likelihood →");

// Y axis with band-centered ticks
const yAxisG = g.append("g").call(
  d3.axisLeft(y).tickFormat((d) => yLabels[d - 1]).tickSize(0).tickPadding(10),
);
yAxisG.selectAll(".tick text").attr("fill", t.inkSoft).style("font-size", "15px");
yAxisG.select(".domain").remove();

g.append("text")
  .attr("transform", `translate(${-148},${gridSide / 2}) rotate(-90)`)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", "17px").style("font-weight", "600")
  .text("Impact →");

// Risk markers: numbered circles, jittered within the cell when several risks share one
// Ratings are snapped onto the 1-5 grid; rows without a rating are not drawn
const rating = (v) => Math.min(5, Math.max(1, Math.round(v)));
const rated = data.filter((d) => d[LIKELIHOOD] != null && d[IMPACT] != null);
const cellCount = d3.rollup(rated, (v) => v.length, (d) => rating(d[LIKELIHOOD]), (d) => rating(d[IMPACT]));
const seen = new Map();
const markerData = rated.map((r, idx) => {
  const l = rating(r[LIKELIHOOD]);
  const i = rating(r[IMPACT]);
  const k = seen.get(`${l}-${i}`) ?? 0;
  seen.set(`${l}-${i}`, k + 1);
  const n = cellCount.get(l).get(i);
  const angle = (2 * Math.PI * k) / n;
  const spread = n > 1 ? cellSize * Math.min(0.3, 0.12 + 0.04 * n) : 0;
  return {
    ...r,
    idx,
    score: l * i,
    cx: x(l) + x.bandwidth() / 2 + spread * Math.cos(angle),
    cy: y(i) + y.bandwidth() / 2 + spread * Math.sin(angle),
  };
});

g.selectAll("circle.marker")
  .data(markerData)
  .join("circle")
  .attr("class", "marker")
  .attr("cx", (d) => d.cx)
  .attr("cy", (d) => d.cy)
  .attr("r", (d) => (d.score >= 20 ? 18 : 15))
  .attr("fill", t.ink)
  .attr("fill-opacity", 0.84)
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 2.5);

g.selectAll("text.marker-num")
  .data(markerData)
  .join("text")
  .attr("class", "marker-num")
  .attr("x", (d) => d.cx)
  .attr("y", (d) => d.cy)
  .attr("text-anchor", "middle")
  .attr("dominant-baseline", "central")
  .attr("fill", t.pageBg)
  .style("font-size", (d) => (d.score >= 20 ? "14px" : "13px"))
  .style("font-weight", "700")
  .text((d) => d.idx + 1);

// Zone legend strip
const zoneY = gridSide + 120;
const zoneBoxW = Math.floor((gridSide - 9) / 4);

g.append("text")
  .attr("x", 0).attr("y", zoneY - 9)
  .attr("fill", t.ink).style("font-size", "15px").style("font-weight", "600")
  .text("Risk Zones");

g.selectAll("rect.zone-box")
  .data(ZONE)
  .join("rect")
  .attr("class", "zone-box")
  .attr("x", (d, i) => i * (zoneBoxW + 3))
  .attr("y", zoneY)
  .attr("width", zoneBoxW)
  .attr("height", 16)
  .attr("fill", (d) => d.color)
  .attr("fill-opacity", (d) => (isDark ? d.opacityDark : d.opacity))
  .attr("rx", 3);

g.selectAll("text.zone-label")
  .data(ZONE)
  .join("text")
  .attr("class", "zone-label")
  .attr("x", (d, i) => i * (zoneBoxW + 3) + zoneBoxW / 2)
  .attr("y", zoneY + 34)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .text((d) => d.label);

// Risk item index (3-column layout)
const itemY = zoneY + 66;

g.append("text")
  .attr("x", 0).attr("y", itemY - 9)
  .attr("fill", t.ink).style("font-size", "15px").style("font-weight", "600")
  .text("Risk Items");

const colW = Math.floor(gridSide / 3);

g.selectAll("text.risk-item")
  .data(rated)
  .join("text")
  .attr("class", "risk-item")
  .attr("x", (d, i) => (i % 3) * colW)
  .attr("y", (d, i) => itemY + 14 + Math.floor(i / 3) * 24)
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .text((d, i) => `${i + 1}. ${d[RISK]}`);

// Title
svg.append("text")
  .attr("x", margin.left + gridSide / 2).attr("y", 54)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", "22px").style("font-weight", "600")
  .text("heatmap-risk-matrix · javascript · d3 · anyplot.ai");
