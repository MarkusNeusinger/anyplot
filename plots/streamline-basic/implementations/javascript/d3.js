// anyplot.ai
// streamline-basic: Basic Streamline Plot
// Library: d3 7.9.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-09

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const X = "X Position (R)"; // role: x
const Y = "Y Position (R)"; // role: y
const U = "Horizontal velocity u"; // role: u
const V = "Vertical velocity v"; // role: v

// Data: potential flow past a circular cylinder on a regular grid.
// Uniform stream (speed 1) plus a doublet of strength 1 at the origin; the
// cylinder radius is R = 1, and the grid cells inside it hold no velocity.
const gridStep = 0.05;
const data = d3
  .range(-4, 4 + gridStep / 2, gridStep)
  .flatMap((gx) =>
    d3.range(-2.5, 2.5 + gridStep / 2, gridStep).map((gy) => {
      const x = Math.round(gx * 1e6) / 1e6;
      const y = Math.round(gy * 1e6) / 1e6;
      const r2 = x * x + y * y;
      const inside = r2 < 1;
      return {
        [X]: x,
        [Y]: y,
        [U]: inside ? null : 1 + (y * y - x * x) / (r2 * r2),
        [V]: inside ? null : (-2 * x * y) / (r2 * r2),
      };
    }),
  );

// Plot: reads only data and the constants above
const xs = Array.from(new Set(data.map((d) => d[X]))).sort(d3.ascending);
const ys = Array.from(new Set(data.map((d) => d[Y]))).sort(d3.ascending);
const cell = new Map(data.map((d) => [`${d[X]}|${d[Y]}`, d]));

// Bilinear interpolation of the grid; null outside the grid or next to a masked cell.
const fieldAt = (x, y) => {
  const i = d3.bisectRight(xs, x) - 1;
  const j = d3.bisectRight(ys, y) - 1;
  if (i < 0 || j < 0 || i >= xs.length - 1 || j >= ys.length - 1) return null;
  const corners = [
    cell.get(`${xs[i]}|${ys[j]}`),
    cell.get(`${xs[i + 1]}|${ys[j]}`),
    cell.get(`${xs[i]}|${ys[j + 1]}`),
    cell.get(`${xs[i + 1]}|${ys[j + 1]}`),
  ];
  if (corners.some((c) => c == null || c[U] == null || c[V] == null)) return null;
  const fx = (x - xs[i]) / (xs[i + 1] - xs[i]);
  const fy = (y - ys[j]) / (ys[j + 1] - ys[j]);
  const mix = (key) =>
    (1 - fy) * ((1 - fx) * corners[0][key] + fx * corners[1][key]) +
    fy * ((1 - fx) * corners[2][key] + fx * corners[3][key]);
  const u = mix(U);
  const v = mix(V);
  return { u, v, speed: Math.sqrt(u * u + v * v) };
};

const rk4Step = (x, y, dt) => {
  const k1 = fieldAt(x, y);
  const k2 = k1 && fieldAt(x + (dt / 2) * k1.u, y + (dt / 2) * k1.v);
  const k3 = k2 && fieldAt(x + (dt / 2) * k2.u, y + (dt / 2) * k2.v);
  const k4 = k3 && fieldAt(x + dt * k3.u, y + dt * k3.v);
  if (!k4) return null;
  return {
    x: x + (dt / 6) * (k1.u + 2 * k2.u + 2 * k3.u + k4.u),
    y: y + (dt / 6) * (k1.v + 2 * k2.v + 2 * k3.v + k4.v),
  };
};

// Trace streamlines from seeds spread along the left inflow edge.
const [xMin, xMax] = d3.extent(xs);
const [yMin, yMax] = d3.extent(ys);
const seedCount = 20;
const stepSize = 0.08;
const maxSteps = 400;

const streamlines = d3.range(seedCount).map((s) => {
  const points = [];
  let x = xMin + 1e-6;
  let y = yMin + ((s + 0.5) * (yMax - yMin)) / seedCount;
  for (let i = 0; i < maxSteps; i += 1) {
    const f = fieldAt(x, y);
    if (!f) break;
    points.push({ x, y, speed: f.speed });
    const next = rk4Step(x, y, stepSize);
    if (!next) break;
    x = next.x;
    y = next.y;
  }
  return points;
});

const segments = streamlines.flatMap((points) =>
  points.slice(1).map((p1, i) => {
    const p0 = points[i];
    return { x1: p0.x, y1: p0.y, x2: p1.x, y2: p1.y, speed: (p0.speed + p1.speed) / 2 };
  }),
);
const speedExtent = d3.extent(streamlines.flat(), (p) => p.speed);

// Scales: equal x/y pixel-per-unit so the geometry is not distorted.
const margin = { top: 100, right: 170, bottom: 80, left: 80 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;
const pxPerUnit = Math.min(iw / (xMax - xMin), ih / (yMax - yMin));
const plottedWidth = pxPerUnit * (xMax - xMin);
const plottedHeight = pxPerUnit * (yMax - yMin);
const offsetX = margin.left + (iw - plottedWidth) / 2;
const offsetY = margin.top + (ih - plottedHeight) / 2;

const xScale = d3.scaleLinear().domain([xMin, xMax]).range([offsetX, offsetX + plottedWidth]);
const yScale = d3.scaleLinear().domain([yMin, yMax]).range([offsetY + plottedHeight, offsetY]);

// Imprint sequential ramp for marks (lines on the page), stops placed by position.
const speedColor = d3
  .scaleLinear()
  .domain(t.seqMarks.map(([p]) => speedExtent[0] + p * (speedExtent[1] - speedExtent[0])))
  .range(t.seqMarks.map(([, c]) => c))
  .clamp(true);
const widthScale = d3.scaleLinear().domain(speedExtent).range([1.4, 3.6]).clamp(true);

// SVG mount
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);

// Axes
const xAxis = svg
  .append("g")
  .attr("transform", `translate(0,${offsetY + plottedHeight})`)
  .call(d3.axisBottom(xScale).ticks(8));
const yAxis = svg
  .append("g")
  .attr("transform", `translate(${offsetX},0)`)
  .call(d3.axisLeft(yScale).ticks(6));
for (const axis of [xAxis, yAxis]) {
  axis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
  axis.selectAll("line").attr("stroke", t.grid);
  axis.select(".domain").attr("stroke", t.inkSoft);
}

svg
  .append("text")
  .attr("x", offsetX + plottedWidth / 2)
  .attr("y", offsetY + plottedHeight + 56)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text(X);

svg
  .append("text")
  .attr("transform", `translate(${margin.left - 48}, ${offsetY + plottedHeight / 2}) rotate(-90)`)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text(Y);

// Streamlines, colored and widened by local speed
svg
  .append("defs")
  .append("clipPath")
  .attr("id", "plotClip")
  .append("rect")
  .attr("x", offsetX)
  .attr("y", offsetY)
  .attr("width", plottedWidth)
  .attr("height", plottedHeight);

svg
  .append("g")
  .attr("clip-path", "url(#plotClip)")
  .selectAll("line")
  .data(segments)
  .join("line")
  .attr("x1", (d) => xScale(d.x1))
  .attr("y1", (d) => yScale(d.y1))
  .attr("x2", (d) => xScale(d.x2))
  .attr("y2", (d) => yScale(d.y2))
  .attr("stroke", (d) => speedColor(d.speed))
  .attr("stroke-width", (d) => widthScale(d.speed))
  .attr("stroke-linecap", "round");

// Colorbar legend (speed)
const legendWidth = 24;
const legendHeight = 400;
const legendX = width - margin.right + 55;
const legendY = margin.top + (ih - legendHeight) / 2;

const gradient = svg
  .select("defs")
  .append("linearGradient")
  .attr("id", "speedGradient")
  .attr("x1", "0")
  .attr("x2", "0")
  .attr("y1", "1")
  .attr("y2", "0");
for (const [p, c] of t.seqMarks) {
  gradient.append("stop").attr("offset", `${p * 100}%`).attr("stop-color", c);
}

svg
  .append("rect")
  .attr("x", legendX)
  .attr("y", legendY)
  .attr("width", legendWidth)
  .attr("height", legendHeight)
  .attr("rx", 3)
  .attr("ry", 3)
  .attr("fill", "url(#speedGradient)")
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 1);

svg
  .append("text")
  .attr("x", legendX + legendWidth / 2)
  .attr("y", legendY - 20)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text("Speed |v|");

const legendTicks = [
  { y: legendY, value: speedExtent[1] },
  { y: legendY + legendHeight, value: speedExtent[0] },
];
for (const tick of legendTicks) {
  svg
    .append("line")
    .attr("x1", legendX + legendWidth)
    .attr("x2", legendX + legendWidth + 6)
    .attr("y1", tick.y)
    .attr("y2", tick.y)
    .attr("stroke", t.inkSoft)
    .attr("stroke-width", 1);
  svg
    .append("text")
    .attr("x", legendX + legendWidth + 10)
    .attr("y", tick.y)
    .attr("dominant-baseline", "middle")
    .attr("fill", t.inkSoft)
    .style("font-size", "14px")
    .text(tick.value.toFixed(2));
}

// Title
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 44)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("streamline-basic · javascript · d3 · anyplot.ai");
