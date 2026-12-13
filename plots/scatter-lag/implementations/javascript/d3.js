// anyplot.ai
// scatter-lag: Lag Plot for Time Series Autocorrelation Diagnosis
// Library: d3 7.9.0 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-24

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 90, right: 80, bottom: 100, left: 110 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const VALUE = "Temperature (°C)";  // role: value
const LAG = "Lag order k";  // role: lag

// Data: replace this block with your own records, one row per observation in time order
const data = (() => {
  // Park-Miller LCG: deterministic, no Date/Math.random
  let seed = 42;
  const rand = () => {
    seed = (seed * 16807) % 2147483647;
    return (seed - 1) / 2147483646;
  };
  const randn = () => Math.sqrt(-2 * Math.log(rand() + 1e-12)) * Math.cos(2 * Math.PI * rand());
  // AR(1) hourly temperature: phi = 0.88 gives strong lag-1 autocorrelation
  const n = 280;
  const phi = 0.88;
  const mu = 14.5;
  const sigma = 1.8;
  const series = [mu];
  for (let i = 1; i < n; i++) series.push(mu + phi * (series[i - 1] - mu) + randn() * sigma);
  return series.map((v) => ({ [VALUE]: v, [LAG]: 1 }));
})();

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[VALUE] != null);
const lag = rows[0][LAG];
const pairs = d3.range(rows.length - lag).map((i) => ({ xt: rows[i][VALUE], xt1: rows[i + lag][VALUE], idx: i }));

const svg = d3.select("#container").append("svg")
  .attr("width", width)
  .attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Same range on both axes so the y = x diagonal runs at 45°
const [lo, hi] = d3.extent(pairs.flatMap((d) => [d.xt, d.xt1]));
const pad = (hi - lo) * 0.06;
const domMin = lo - pad;
const domMax = hi + pad;

const xScale = d3.scaleLinear().domain([domMin, domMax]).range([0, iw]);
const yScale = d3.scaleLinear().domain([domMin, domMax]).range([ih, 0]);

// Imprint sequential ramp (marks stops) over the time index
const last = pairs.length - 1;
const colorSeq = d3.scaleLinear()
  .domain(t.seqMarks.map(([p]) => p * last))
  .range(t.seqMarks.map(([, c]) => c))
  .clamp(true);

// Gridlines
g.append("g").selectAll("line").data(yScale.ticks(6)).join("line")
  .attr("x1", 0).attr("x2", iw)
  .attr("y1", (d) => yScale(d)).attr("y2", (d) => yScale(d))
  .attr("stroke", t.grid).attr("stroke-width", 1);

g.append("g").selectAll("line").data(xScale.ticks(6)).join("line")
  .attr("x1", (d) => xScale(d)).attr("x2", (d) => xScale(d))
  .attr("y1", 0).attr("y2", ih)
  .attr("stroke", t.grid).attr("stroke-width", 1);

// Diagonal reference line y = x
g.append("line")
  .attr("x1", xScale(domMin)).attr("y1", yScale(domMin))
  .attr("x2", xScale(domMax)).attr("y2", yScale(domMax))
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 1.8)
  .attr("stroke-dasharray", "7,5")
  .attr("opacity", 0.55);

// Scatter points colored by time index
g.selectAll("circle").data(pairs).join("circle")
  .attr("cx", (d) => xScale(d.xt))
  .attr("cy", (d) => yScale(d.xt1))
  .attr("r", 5.5)
  .attr("fill", (d) => colorSeq(d.idx))
  .attr("opacity", 0.78)
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 0.9);

// Axes
const xAxis = g.append("g").attr("transform", `translate(0,${ih})`).call(d3.axisBottom(xScale).ticks(6));
const yAxis = g.append("g").call(d3.axisLeft(yScale).ticks(6));
for (const ax of [xAxis, yAxis]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
  ax.selectAll(".tick line").attr("stroke", t.grid);
  ax.select(".domain").attr("stroke", t.inkSoft);
}

// Axis labels
g.append("text")
  .attr("x", iw / 2).attr("y", ih + 68)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text(`${VALUE}, time t`);

g.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -ih / 2).attr("y", -85)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text(`${VALUE}, time t + ${lag}`);

// Pearson r computed from the pairs
const xMean = d3.mean(pairs, (d) => d.xt);
const yMean = d3.mean(pairs, (d) => d.xt1);
const num = d3.sum(pairs, (d) => (d.xt - xMean) * (d.xt1 - yMean));
const denX = Math.sqrt(d3.sum(pairs, (d) => (d.xt - xMean) ** 2));
const denY = Math.sqrt(d3.sum(pairs, (d) => (d.xt1 - yMean) ** 2));
const r = num / (denX * denY);

// r annotation, top-left of plot area
g.append("text")
  .attr("x", 16).attr("y", 28)
  .attr("fill", t.ink)
  .style("font-size", "15px")
  .style("font-weight", "500")
  .text(`r = ${r.toFixed(3)}  (lag ${lag})`);

// Colorbar legend, bottom-right of plot area (clear of the diagonal and the points)
const lgW = 180;
const lgH = 16;
const lgX = iw - lgW - 10;
const lgY = ih - 70;

const defs = svg.append("defs");
const grad = defs.append("linearGradient").attr("id", "seq-grad")
  .attr("x1", "0%").attr("x2", "100%");
for (const [p, c] of t.seqMarks) {
  grad.append("stop").attr("offset", `${p * 100}%`).attr("stop-color", c);
}

g.append("text")
  .attr("x", lgX + lgW / 2).attr("y", lgY - 6)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .text("time index");

g.append("rect")
  .attr("x", lgX).attr("y", lgY)
  .attr("width", lgW).attr("height", lgH)
  .attr("fill", "url(#seq-grad)")
  .attr("rx", 3);

g.append("text")
  .attr("x", lgX).attr("y", lgY + lgH + 18)
  .attr("fill", t.inkSoft).style("font-size", "14px")
  .text("t = 1");

g.append("text")
  .attr("x", lgX + lgW).attr("y", lgY + lgH + 18)
  .attr("text-anchor", "end")
  .attr("fill", t.inkSoft).style("font-size", "14px")
  .text(`t = ${rows.length}`);

// Title
svg.append("text")
  .attr("x", width / 2).attr("y", 52)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("scatter-lag · javascript · d3 · anyplot.ai");

// Subtitle: surfaces the lag and the interpretation anchor
svg.append("text")
  .attr("x", width / 2).attr("y", 78)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "16px")
  .text(`AR(1) hourly temperature  ·  lag k = ${lag}  ·  tight cluster = strong autocorrelation`);
