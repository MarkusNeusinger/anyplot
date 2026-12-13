// anyplot.ai
// curve-power-duration: Mean-Maximal Power Duration Curve
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 100, right: 120, bottom: 90, left: 120 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Constants
// Reference efforts of the plot type: 5 s sprint, 1 min, 5 min, 20 min (FTP proxy)
const REFERENCES = [
  { dur: 5, line1: "5 s", line2: null },
  { dur: 60, line1: "1 min", line2: null },
  { dur: 300, line1: "5 min", line2: null },
  { dur: 1200, line1: "20 min", line2: "(FTP)" },
];
// Human-readable tick candidates; only those inside the data's duration range are drawn
const TICK_DURATIONS = [1, 5, 15, 30, 60, 300, 600, 1200, 3600, 10800, 18000];

// Columns: set these to your data's column names
const DURATION = "Duration (log scale)";  // role: duration_s
const POWER = "Mean-Maximal Power (W)";  // role: power_w
const MODEL = "CP model fit";  // role: model_power_w

// Data: synthetic well-trained cyclist, CP = 280 W, W' = 20 000 J.
// Replace this block with your own records, one object per duration
const data = (() => {
  const CP = 280;
  const Wp = 20000;
  const n = 40;
  // Deterministic LCG for reproducible noise
  let lcgState = 42;
  const lcg = () => {
    lcgState = (lcgState * 1664525 + 1013904223) & 0xffffffff;
    return (lcgState >>> 0) / 4294967295;
  };
  const durations = Array.from({ length: n }, (_, i) => Math.pow(10, Math.log10(18000) * i / (n - 1)));
  // Neuromuscular ceiling (~1100 W at 1 s) fading into the CP model at long efforts
  const empiricalBase = (dur) => {
    const neuro = 1100 * Math.pow(dur, -0.08);
    const blend = 1 / (1 + Math.exp((dur - 45) / 7));
    return neuro * blend + (CP + Wp / dur) * (1 - blend);
  };
  let best = Infinity;
  return durations.map((dur) => {
    best = Math.min(best, empiricalBase(dur) * (1 + (lcg() - 0.5) * 0.04));
    return { [DURATION]: dur, [POWER]: best, [MODEL]: CP + Wp / dur };
  });
})();

// Plot: reads only data and the constants above
const svg = d3.select("#container")
  .append("svg")
  .attr("width", width)
  .attr("height", height);

const g = svg.append("g")
  .attr("transform", `translate(${margin.left},${margin.top})`);

// Scales
const xScale = d3.scaleLog().domain(d3.extent(data, (d) => d[DURATION])).range([0, iw]);
const yMax = Math.ceil(d3.max(data, (d) => d[POWER]) / 100) * 100 + 100;
const yScale = d3.scaleLinear().domain([0, yMax]).range([ih, 0]);

// Critical power: intercept of the model against 1/duration (least squares)
const modelRows = data.filter((d) => d[MODEL] != null && d[DURATION] != null);
const invDur = modelRows.map((d) => 1 / d[DURATION]);
const meanInv = d3.mean(invDur);
const meanModel = d3.mean(modelRows, (d) => d[MODEL]);
const slope = d3.sum(modelRows, (d, i) => (invDur[i] - meanInv) * (d[MODEL] - meanModel))
  / d3.sum(invDur, (v) => (v - meanInv) ** 2);
const cp = meanModel - slope * meanInv;

// Clip path so the diverging model line stays inside the plot area
svg.append("defs").append("clipPath").attr("id", "plot-clip")
  .append("rect").attr("width", iw).attr("height", ih);

// Y-axis grid
g.selectAll(".grid-y").data(yScale.ticks(6)).join("line")
  .attr("x1", 0).attr("x2", iw)
  .attr("y1", (d) => yScale(d)).attr("y2", (d) => yScale(d))
  .attr("stroke", t.grid).attr("stroke-width", 1);

// Reference duration markers
REFERENCES.forEach((ref) => {
  const rx = xScale(ref.dur);
  g.append("line")
    .attr("x1", rx).attr("x2", rx)
    .attr("y1", ref.line2 ? 44 : 28).attr("y2", ih)
    .attr("stroke", t.inkSoft)
    .attr("stroke-width", 1)
    .attr("stroke-dasharray", "4,4")
    .attr("opacity", 0.5);
  g.append("text")
    .attr("x", rx).attr("y", 18)
    .attr("text-anchor", "middle")
    .attr("fill", t.inkSoft)
    .style("font-size", "14px")
    .text(ref.line1);
  if (ref.line2) {
    g.append("text")
      .attr("x", rx).attr("y", 34)
      .attr("text-anchor", "middle")
      .attr("fill", t.inkSoft)
      .style("font-size", "14px")
      .text(ref.line2);
  }
});

// CP horizontal asymptote
g.append("line")
  .attr("x1", 0).attr("x2", iw)
  .attr("y1", yScale(cp)).attr("y2", yScale(cp))
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 1.5)
  .attr("stroke-dasharray", "6,4")
  .attr("opacity", 0.65);
g.append("text")
  .attr("x", iw + 6).attr("y", yScale(cp) + 5)
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .text(`CP = ${Math.round(cp)} W`);

// Model fit line (dashed, Imprint palette[1]), clipped to the plot area
const modelLine = d3.line()
  .x((d) => xScale(d[DURATION]))
  .y((d) => yScale(d[MODEL]))
  .defined((d) => d[MODEL] != null && d[DURATION] != null)
  .curve(d3.curveCatmullRom.alpha(0.5));

g.append("path")
  .datum(data)
  .attr("clip-path", "url(#plot-clip)")
  .attr("fill", "none")
  .attr("stroke", t.palette[1])
  .attr("stroke-width", 2.5)
  .attr("stroke-dasharray", "10,6")
  .attr("d", modelLine);

// Empirical MMP curve (solid, Imprint palette[0], always the first series)
const empirLine = d3.line()
  .x((d) => xScale(d[DURATION]))
  .y((d) => yScale(d[POWER]))
  .defined((d) => d[POWER] != null && d[DURATION] != null)
  .curve(d3.curveCatmullRom.alpha(0.5));

g.append("path")
  .datum(data)
  .attr("clip-path", "url(#plot-clip)")
  .attr("fill", "none")
  .attr("stroke", t.palette[0])
  .attr("stroke-width", 3.5)
  .attr("d", empirLine);

g.selectAll(".dot").data(data.filter((d) => d[POWER] != null && d[DURATION] != null)).join("circle")
  .attr("clip-path", "url(#plot-clip)")
  .attr("cx", (d) => xScale(d[DURATION]))
  .attr("cy", (d) => yScale(d[POWER]))
  .attr("r", 6)
  .attr("fill", t.palette[0])
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 1.5);

// X-axis (log scale, human-readable tick labels)
const [xMin, xMax] = xScale.domain();
const xTickVals = TICK_DURATIONS.filter((s) => s >= xMin && s <= xMax);
const xTickFmt = (s) => {
  if (s < 60) return `${s}s`;
  if (s < 3600) return `${s / 60}min`;
  return `${s / 3600}h`;
};

const xAxis = g.append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(xScale).tickValues(xTickVals).tickFormat(xTickFmt));
xAxis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
xAxis.selectAll("line").attr("stroke", t.grid);
xAxis.select(".domain").attr("stroke", t.inkSoft);

// Y-axis
const yAxis = g.append("g")
  .call(d3.axisLeft(yScale).ticks(6).tickFormat((d) => `${Math.round(d)} W`));
yAxis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
yAxis.selectAll("line").attr("stroke", t.grid);
yAxis.select(".domain").attr("stroke", t.inkSoft);

// Axis labels
svg.append("text")
  .attr("x", margin.left + iw / 2)
  .attr("y", height - 20)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text(DURATION);

svg.append("text")
  .attr("transform", `translate(28, ${margin.top + ih / 2}) rotate(-90)`)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text(POWER);

// Legend
const legX = iw - 188;
const legY = ih - 82;

g.append("rect")
  .attr("x", legX - 10).attr("y", legY - 10)
  .attr("width", 200).attr("height", 68)
  .attr("fill", t.elevatedBg).attr("rx", 4)
  .attr("opacity", 0.9);

g.append("line")
  .attr("x1", legX).attr("x2", legX + 28)
  .attr("y1", legY + 10).attr("y2", legY + 10)
  .attr("stroke", t.palette[0]).attr("stroke-width", 3.5);
g.append("circle")
  .attr("cx", legX + 14).attr("cy", legY + 10).attr("r", 6)
  .attr("fill", t.palette[0]).attr("stroke", t.pageBg).attr("stroke-width", 1.5);
g.append("text")
  .attr("x", legX + 36).attr("y", legY + 15)
  .attr("fill", t.ink).style("font-size", "14px")
  .text("Empirical MMP");

g.append("line")
  .attr("x1", legX).attr("x2", legX + 28)
  .attr("y1", legY + 40).attr("y2", legY + 40)
  .attr("stroke", t.palette[1]).attr("stroke-width", 2.5)
  .attr("stroke-dasharray", "8,5");
g.append("text")
  .attr("x", legX + 36).attr("y", legY + 45)
  .attr("fill", t.ink).style("font-size", "14px")
  .text(MODEL);

// Title
svg.append("text")
  .attr("x", width / 2).attr("y", 52)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("curve-power-duration · javascript · d3 · anyplot.ai");
