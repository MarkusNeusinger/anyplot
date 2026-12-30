// anyplot.ai
// scatter-matrix: Scatter Plot Matrix
// Library: d3 7.9.2 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-30
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const VARIABLES = ["Density (kg/m³)", "Stiffness (GPa)", "Sound Speed (km/s)", "Damping (%)"]; // role: variable_
const MILL = "Mill"; // role: group

// Data: replace this block with your own records, one object per row
// (invented guitar-top spruce blanks from a seeded LCG; stiffness rises with density,
// sound speed is the square root of stiffness over density, damping falls as it rises)
const data = (() => {
  let s = 42;
  const rand = () => {
    s = (Math.imul(s, 1103515245) + 12345) >>> 0;
    return s / 4294967296;
  };
  const gaussian = () => {
    const u1 = Math.max(rand(), 1e-9);
    const u2 = rand();
    return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
  };
  const clamp = (v, lo, hi) => Math.min(Math.max(v, lo), hi);
  const mills = [
    { name: "North Mill", density: [405, 22], speed: [5.3, 0.17] },
    { name: "East Mill", density: [435, 22], speed: [5.15, 0.17] },
    { name: "West Mill", density: [470, 22], speed: [5.0, 0.17] },
  ];
  const rows = [];
  mills.forEach((m) => {
    for (let i = 0; i < 50; i++) {
      const density = Math.round(clamp(m.density[0] + m.density[1] * gaussian(), 362, 508));
      const targetSpeed = clamp(m.speed[0] + m.speed[1] * gaussian(), 4.7, 5.6);
      const stiffness = Math.round(clamp((targetSpeed * targetSpeed * density) / 1000, 8.1, 15.9) * 100) / 100;
      const soundSpeed = Math.sqrt((stiffness * 1e9) / density) / 1000;
      const damping = clamp(0.8 - ((soundSpeed - 4.6) / 1.1) * 0.2 + 0.012 * gaussian(), 0.61, 0.79);
      rows.push({
        [MILL]: m.name,
        [VARIABLES[0]]: density,
        [VARIABLES[1]]: stiffness,
        [VARIABLES[2]]: soundSpeed,
        [VARIABLES[3]]: damping,
      });
    }
  });
  return rows;
})();

// Plot: reads only data and the constants above
const n = VARIABLES.length;
const groups = [...new Set(data.map((d) => d[MILL]))];

// Layout (square grid, centered, room for title/legend/axis labels)
const margin = { top: 160, right: 60, bottom: 150, left: 200 };
const gridBoxW = width - margin.left - margin.right;
const gridBoxH = height - margin.top - margin.bottom;
const cell = Math.min(gridBoxW, gridBoxH) / n;
const offsetX = margin.left + (gridBoxW - cell * n) / 2;
const offsetY = margin.top + (gridBoxH - cell * n) / 2;
const inset = cell * 0.12;

// Scales: shared per-column (x) and per-row (y) so points align
const paddedExtent = (values) => {
  const [lo, hi] = d3.extent(values);
  const pad = (hi - lo) * 0.1 || 1;
  return [lo - pad, hi + pad];
};
const colScales = VARIABLES.map((v) =>
  d3.scaleLinear().domain(paddedExtent(data.map((d) => d[v]))).range([inset, cell - inset])
);
const rowScales = VARIABLES.map((v) =>
  d3.scaleLinear().domain(paddedExtent(data.map((d) => d[v]))).range([cell - inset, inset])
);
const color = d3.scaleOrdinal().domain(groups).range(t.palette);

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);

// Matrix cells: scatter off-diagonal, stacked per-group histogram on the diagonal
for (let r = 0; r < n; r++) {
  for (let c = 0; c < n; c++) {
    const g = svg
      .append("g")
      .attr("transform", `translate(${offsetX + c * cell},${offsetY + r * cell})`);
    g.append("rect")
      .attr("width", cell)
      .attr("height", cell)
      .attr("fill", "none")
      .attr("stroke", t.grid)
      .attr("stroke-width", 1)
      .attr("stroke-opacity", 0.35);

    if (r === c) {
      // Shared bin boundaries across groups so the diagonal carries the same
      // categorical story as the off-diagonal scatters.
      const domain = colScales[c].domain();
      const overallBins = d3.bin().domain(domain).thresholds(10)(data.map((d) => d[VARIABLES[c]]));
      const thresholds = overallBins.slice(1).map((b) => b.x0);
      const perGroupBins = groups.map((name) => {
        const values = data.filter((d) => d[MILL] === name).map((d) => d[VARIABLES[c]]);
        return d3.bin().domain(domain).thresholds(thresholds)(values);
      });
      const binRows = overallBins.map((b, i) => ({
        x0: b.x0,
        x1: b.x1,
        ...Object.fromEntries(groups.map((name, gi) => [name, perGroupBins[gi][i].length])),
      }));
      const segments = d3
        .stack()
        .keys(groups)(binRows)
        .flatMap((series) =>
          series
            .filter((seg) => seg[1] > seg[0])
            .map((seg) => ({ x0: seg.data.x0, x1: seg.data.x1, y0: seg[0], y1: seg[1], name: series.key }))
        );
      const yCount = d3
        .scaleLinear()
        .domain([0, d3.max(segments, (s) => s.y1) || 1])
        .nice()
        .range([cell - inset, inset]);
      g.selectAll("rect.bar")
        .data(segments)
        .join("rect")
        .attr("class", "bar")
        .attr("x", (s) => colScales[c](s.x0) + 1)
        .attr("y", (s) => yCount(s.y1))
        .attr("width", (s) => Math.max(colScales[c](s.x1) - colScales[c](s.x0) - 2, 0))
        .attr("height", (s) => yCount(s.y0) - yCount(s.y1))
        .attr("fill", (s) => color(s.name))
        .attr("fill-opacity", 0.75);
    } else {
      g.selectAll("circle")
        .data(data.filter((d) => d[VARIABLES[c]] != null && d[VARIABLES[r]] != null))
        .join("circle")
        .attr("cx", (d) => colScales[c](d[VARIABLES[c]]))
        .attr("cy", (d) => rowScales[r](d[VARIABLES[r]]))
        .attr("r", 2.3)
        .attr("fill", (d) => color(d[MILL]))
        .attr("fill-opacity", 0.55);
    }

    // Scale values sit outside the frame: below every column, left of every row
    // (the top row included, whose first cell holds a histogram).
    if (r === n - 1) {
      const axis = g
        .append("g")
        .attr("transform", `translate(0,${cell})`)
        .call(d3.axisBottom(colScales[c]).ticks(3).tickSize(6));
      axis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
      axis.selectAll("line").attr("stroke", t.grid);
      axis.select(".domain").remove();
    }
    if (c === 0) {
      const axis = g.append("g").call(d3.axisLeft(rowScales[r]).ticks(3).tickSize(6));
      axis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
      axis.selectAll("line").attr("stroke", t.grid);
      axis.select(".domain").remove();
    }
  }
}

// Outer boundary: single crisp frame around the whole matrix
svg
  .append("rect")
  .attr("x", offsetX)
  .attr("y", offsetY)
  .attr("width", cell * n)
  .attr("height", cell * n)
  .attr("fill", "none")
  .attr("stroke", t.grid)
  .attr("stroke-width", 1.5);

// Edge labels: variable names along the bottom row and left column
VARIABLES.forEach((v, c) => {
  svg
    .append("text")
    .attr("x", offsetX + c * cell + cell / 2)
    .attr("y", offsetY + n * cell + 78)
    .attr("text-anchor", "middle")
    .attr("fill", t.ink)
    .style("font-size", "18px")
    .text(v);
});
VARIABLES.forEach((v, r) => {
  svg
    .append("text")
    .attr("transform", `translate(${offsetX - 100},${offsetY + r * cell + cell / 2}) rotate(-90)`)
    .attr("text-anchor", "middle")
    .attr("fill", t.ink)
    .style("font-size", "18px")
    .text(v);
});

// Legend (one entry per mill)
const legendY = 96;
const itemWidth = 200;
const legendStartX = width / 2 - (groups.length * itemWidth) / 2 + itemWidth / 2;
groups.forEach((name, i) => {
  const lx = legendStartX + i * itemWidth;
  svg.append("circle").attr("cx", lx).attr("cy", legendY).attr("r", 7).attr("fill", color(name));
  svg
    .append("text")
    .attr("x", lx + 16)
    .attr("y", legendY + 6)
    .attr("fill", t.inkSoft)
    .style("font-size", "18px")
    .text(name);
});

// Title
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 50)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "24px")
  .style("font-weight", "600")
  .text("Guitar Top Wood · scatter-matrix · javascript · d3 · anyplot.ai");
