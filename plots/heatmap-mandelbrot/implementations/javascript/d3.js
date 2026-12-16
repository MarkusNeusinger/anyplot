// anyplot.ai
// heatmap-mandelbrot: Mandelbrot Set Fractal Visualization
// Library: d3 7.9.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-08-25

const tok = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Columns: the parameters of the complex-plane window
const X_MIN = "x_min"; // role: x_min
const X_MAX = "x_max"; // role: x_max
const Y_MIN = "y_min"; // role: y_min
const Y_MAX = "y_max"; // role: y_max
const MAX_ITER = "max_iterations"; // role: max_iterations

// Data: spec defaults, one record describing the window and the iteration limit
const data = [{ [X_MIN]: -2.5, [X_MAX]: 1.0, [Y_MIN]: -1.25, [Y_MAX]: 1.25, [MAX_ITER]: 100 }];

// Plot: derived from data only
const win = data[0];
const xMin = win[X_MIN];
const xMax = win[X_MAX];
const yMin = win[Y_MIN];
const yMax = win[Y_MAX];
const maxIterations = win[MAX_ITER];
// Large escape radius keeps the renormalized count continuous across |c| = 2
const bailoutSq = 1e6;

// Contrast curve applied to the normalized escape count before it hits the ramp
const COLOR_GAMMA = 0.3;
const LEVELS = 96;

// --- Layout: aspect-locked plot area, colorbar on the right -------------------
const margin = { top: 90, right: 190, bottom: 90, left: 110 };
const availW = width - margin.left - margin.right;
const availH = height - margin.top - margin.bottom;
const dataAspect = (xMax - xMin) / (yMax - yMin);
let plotW = availW;
let plotH = plotW / dataAspect;
if (plotH > availH) {
  plotH = availH;
  plotW = plotH * dataAspect;
}
const plotX = margin.left + (availW - plotW) / 2;
const plotY = margin.top + (availH - plotH) / 2;

const x = d3.scaleLinear().domain([xMin, xMax]).range([0, plotW]);
const y = d3.scaleLinear().domain([yMin, yMax]).range([plotH, 0]);

// Imprint sequential ramp for filled cells, positions from the theme's stops
const ramp = d3
  .scaleLinear()
  .domain(tok.seqFields.map(([p]) => p))
  .range(tok.seqFields.map(([, c]) => c))
  .clamp(true);
const insideColor = "#0A0A08";

// --- Escape-time grid (one value per cell, 1000 columns) ----------------------
const gridW = 1000;
const gridH = Math.round((gridW * plotH) / plotW);
const gx = d3.scaleLinear().domain([0, gridW]).range([xMin, xMax]);
const gy = d3.scaleLinear().domain([0, gridH]).range([yMax, yMin]);
const INSIDE = 2; // above every colour level
const grid = new Float64Array(gridW * gridH);
for (let j = 0; j < gridH; j++) {
  const ci = gy(j + 0.5);
  for (let i = 0; i < gridW; i++) {
    const cr = gx(i + 0.5);
    let zr = 0;
    let zi = 0;
    let zr2 = 0;
    let zi2 = 0;
    let n = 0;
    while (zr2 + zi2 <= bailoutSq && n < maxIterations) {
      zi = 2 * zr * zi + ci;
      zr = zr2 - zi2 + cr;
      zr2 = zr * zr;
      zi2 = zi * zi;
      n++;
    }
    // Renormalized escape count; points that never escape sit above all levels
    const smoothed = n + 1 - Math.log2(Math.log(zr2 + zi2) / 2 / Math.LN2);
    grid[j * gridW + i] = n >= maxIterations ? INSIDE : Math.pow(Math.min(1, Math.max(0, smoothed / maxIterations)), COLOR_GAMMA);
  }
}

// Nested filled contours: each level paints everything at or above its threshold
const thresholds = [...d3.range(LEVELS).map((k) => k / LEVELS), 1.5];
const bands = d3.contours().size([gridW, gridH]).thresholds(thresholds)(grid);

// --- SVG mount ----------------------------------------------------------------
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const plot = svg.append("g").attr("transform", `translate(${plotX},${plotY})`);

plot.append("rect").attr("width", plotW).attr("height", plotH).attr("fill", ramp(0));
plot
  .append("g")
  .attr("transform", `scale(${plotW / gridW},${plotH / gridH})`)
  .selectAll("path")
  .data(bands)
  .join("path")
  .attr("d", d3.geoPath().digits(1))
  .attr("fill", (d, k) => (k === LEVELS ? insideColor : ramp((k + 0.5) / LEVELS)))
  .attr("stroke", (d, k) => (k === LEVELS ? insideColor : ramp((k + 0.5) / LEVELS)))
  .attr("stroke-width", 0.6);

plot
  .append("rect")
  .attr("width", plotW)
  .attr("height", plotH)
  .attr("fill", "none")
  .attr("stroke", tok.inkSoft)
  .attr("stroke-width", 1);

// --- Axes (real / imaginary parts of c) ---------------------------------------
const xAxis = plot.append("g").attr("transform", `translate(0,${plotH})`).call(d3.axisBottom(x).ticks(7));
const yAxis = plot.append("g").call(d3.axisLeft(y).ticks(7));
for (const axisG of [xAxis, yAxis]) {
  axisG.selectAll("text").attr("fill", tok.inkSoft).style("font-size", "14px");
  axisG.selectAll("line").attr("stroke", tok.grid);
  axisG.select(".domain").attr("stroke", tok.inkSoft);
}

plot
  .append("text")
  .attr("x", plotW / 2)
  .attr("y", plotH + 60)
  .attr("text-anchor", "middle")
  .attr("fill", tok.ink)
  .style("font-size", "16px")
  .text("Real Axis — Re(c)");

plot
  .append("text")
  .attr("transform", `translate(-70,${plotH / 2}) rotate(-90)`)
  .attr("text-anchor", "middle")
  .attr("fill", tok.ink)
  .style("font-size", "16px")
  .text("Imaginary Axis — Im(c)");

// --- Landmark callouts: the main cardioid and the period-2 bulb ---------------
const landmarks = [
  { re: -0.3, targetIm: 0.45, labelIm: 0.95, text: "Main cardioid" },
  { re: -1.0, targetIm: 0.15, labelIm: 0.75, text: "Period-2 bulb" },
];
for (const m of landmarks) {
  const lx = x(m.re);
  plot
    .append("line")
    .attr("x1", lx)
    .attr("y1", y(m.targetIm))
    .attr("x2", lx)
    .attr("y2", y(m.labelIm))
    .attr("stroke", tok.inkSoft)
    .attr("stroke-width", 1);
  plot
    .append("circle")
    .attr("cx", lx)
    .attr("cy", y(m.targetIm))
    .attr("r", 3)
    .attr("fill", tok.elevatedBg)
    .attr("stroke", tok.inkSoft)
    .attr("stroke-width", 1.5);
  const label = plot
    .append("text")
    .attr("x", lx)
    .attr("y", y(m.labelIm))
    .attr("text-anchor", "middle")
    .attr("dominant-baseline", "middle")
    .attr("fill", tok.ink)
    .style("font-size", "14px")
    .style("font-weight", "500")
    .text(m.text);
  const bb = label.node().getBBox();
  plot
    .insert("rect", () => label.node())
    .attr("x", bb.x - 8)
    .attr("y", bb.y - 5)
    .attr("width", bb.width + 16)
    .attr("height", bb.height + 10)
    .attr("rx", 4)
    .attr("fill", tok.elevatedBg)
    .attr("stroke", tok.inkSoft)
    .attr("stroke-width", 1)
    .attr("opacity", 0.94);
}

// --- Colorbar (escape-iteration scale, same contrast curve as the raster) -----
const legendW = 22;
const legendX = plotW + 60;
const gradient = svg
  .append("defs")
  .append("linearGradient")
  .attr("id", "mandelbrot-escape-gradient")
  .attr("x1", "0%")
  .attr("y1", "100%")
  .attr("x2", "0%")
  .attr("y2", "0%");
for (const frac of d3.range(0, 1.0001, 1 / 40)) {
  gradient
    .append("stop")
    .attr("offset", `${frac * 100}%`)
    .attr("stop-color", ramp(Math.pow(frac, COLOR_GAMMA)));
}

plot
  .append("rect")
  .attr("x", legendX)
  .attr("width", legendW)
  .attr("height", plotH)
  .attr("fill", "url(#mandelbrot-escape-gradient)")
  .attr("stroke", tok.inkSoft)
  .attr("stroke-width", 1);

const legendScale = d3.scaleLinear().domain([0, maxIterations]).range([plotH, 0]);
const legendAxis = plot
  .append("g")
  .attr("transform", `translate(${legendX + legendW},0)`)
  .call(d3.axisRight(legendScale).ticks(5));
legendAxis.selectAll("text").attr("fill", tok.inkSoft).style("font-size", "14px");
legendAxis.selectAll("line").attr("stroke", tok.grid);
legendAxis.select(".domain").attr("stroke", tok.inkSoft);

plot
  .append("text")
  .attr("transform", `translate(${legendX + legendW + 55},${plotH / 2}) rotate(-90)`)
  .attr("text-anchor", "middle")
  .attr("fill", tok.inkSoft)
  .style("font-size", "15px")
  .text("Escape iterations");

// --- Title ----------------------------------------------------------------
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 44)
  .attr("text-anchor", "middle")
  .attr("fill", tok.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("heatmap-mandelbrot · javascript · d3 · anyplot.ai");
