// anyplot.ai
// histogram-stepwise: Step Histogram
// Library: d3 7.9.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 110, right: 170, bottom: 100, left: 120 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const VALUES = ["Bus", "Train"]; // role: values

// Data: commute times in minutes, one column per transit mode; replace with your own records
// Fixed-seed LCG; Irwin-Hall sum of 12 uniforms approximates a normal draw
const PARAMS = [[42, 32, 8], [1337, 24, 6]]; // seed, mean, sd per column
const states = PARAMS.map(([seed]) => seed >>> 0);
const data = Array.from({ length: 1500 }, () => {
  const row = {};
  VALUES.forEach((name, j) => {
    let sum = 0;
    for (let k = 0; k < 12; k += 1) {
      states[j] = (states[j] * 1664525 + 1013904223) >>> 0;
      sum += states[j] / 4294967296;
    }
    row[name] = Math.max(2, PARAMS[j][1] + PARAMS[j][2] * (sum - 6));
  });
  return row;
});

// Plot: reads only data and the constants above
const columns = VALUES.map((name) => data.map((d) => d[name]).filter((v) => v != null));

// Shared bin thresholds so every step outline is directly comparable
const [domainMin, domainMax] = d3.extent(columns.flat());
const thresholds = d3.range(20).map((i) => domainMin + ((domainMax - domainMin) * i) / 19);
const bin = d3.bin().domain([domainMin, domainMax]).thresholds(thresholds);
const series = VALUES.map((name, i) => ({
  label: name,
  bins: bin(columns[i]),
  color: t.palette[i % t.palette.length],
}));

// Scales
const x = d3.scaleLinear().domain([domainMin, domainMax]).nice().range([0, iw]);
const maxCount = d3.max(series, (s) => d3.max(s.bins, (b) => b.length));
const y = d3.scaleLinear().domain([0, maxCount]).nice().range([ih, 0]);

// Step outline: horizontal segment per bin, vertical connector between bins,
// and a drop to zero at both ends (matplotlib histtype='step' style)
function stepPoints(bins) {
  const points = [[bins[0].x0, 0]];
  for (const b of bins) {
    points.push([b.x0, b.length]);
    points.push([b.x1, b.length]);
  }
  points.push([bins[bins.length - 1].x1, 0]);
  return points;
}

const stepLine = d3
  .line()
  .x((d) => x(d[0]))
  .y((d) => y(d[1]));

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Gridlines (y-axis only, subtle)
g.append("g")
  .attr("class", "grid")
  .call(d3.axisLeft(y).ticks(6).tickSize(-iw).tickFormat(""))
  .selectAll("line")
  .attr("stroke", t.grid);
g.select(".grid .domain").remove();

// Axes
const xAxis = g
  .append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).ticks(8).tickSizeOuter(0));
const yAxis = g.append("g").call(d3.axisLeft(y).ticks(6).tickSizeOuter(0));
for (const ax of [xAxis, yAxis]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
  ax.selectAll("line").attr("stroke", t.inkSoft);
  ax.select(".domain").attr("stroke", t.inkSoft);
}

// Step outlines (no fill, as the spec asks)
for (const s of series) {
  g.append("path")
    .datum(stepPoints(s.bins))
    .attr("fill", "none")
    .attr("stroke", s.color)
    .attr("stroke-width", 3.5)
    .attr("stroke-linejoin", "round")
    .attr("d", stepLine);
}

// Axis labels
g.append("text")
  .attr("x", iw / 2)
  .attr("y", ih + 66)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text("Commute Time (minutes)");

g.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -ih / 2)
  .attr("y", -76)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text("Number of Commuters");

// Legend
const legend = svg
  .append("g")
  .attr("transform", `translate(${margin.left + iw + 30},${margin.top + 20})`);
series.forEach((s, i) => {
  const row = legend.append("g").attr("transform", `translate(0,${i * 32})`);
  row.append("line").attr("x1", 0).attr("x2", 28).attr("y1", 0).attr("y2", 0)
    .attr("stroke", s.color).attr("stroke-width", 3.5);
  row.append("text").attr("x", 38).attr("y", 5).attr("fill", t.ink)
    .style("font-size", "16px").text(s.label);
});

// Title
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 56)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("Commute Times by Transit Mode · histogram-stepwise · javascript · d3 · anyplot.ai");
