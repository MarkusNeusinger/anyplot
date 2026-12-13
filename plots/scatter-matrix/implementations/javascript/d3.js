// anyplot.ai
// scatter-matrix: Scatter Plot Matrix
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const VARIABLES = ["Sepal Length (cm)", "Sepal Width (cm)", "Petal Length (cm)", "Petal Width (cm)"]; // role: variable_
const SPECIES = "Species"; // role: group

// Data: replace this block with your own records, one object per row
// (deterministic Iris-like flower measurements from a seeded LCG)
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
  const profiles = [
    { name: "Setosa", sepalLength: [5.0, 0.35], sepalWidth: [3.4, 0.38], petalLength: [1.5, 0.17], widthRatio: 0.168 },
    { name: "Versicolor", sepalLength: [5.9, 0.52], sepalWidth: [2.77, 0.31], petalLength: [4.26, 0.47], widthRatio: 0.312 },
    { name: "Virginica", sepalLength: [6.59, 0.64], sepalWidth: [2.97, 0.32], petalLength: [5.55, 0.55], widthRatio: 0.366 },
  ];
  const rows = [];
  profiles.forEach((p) => {
    for (let i = 0; i < 50; i++) {
      const sepalLength = p.sepalLength[0] + p.sepalLength[1] * gaussian();
      const sepalWidth = p.sepalWidth[0] + p.sepalWidth[1] * gaussian();
      const petalLength = Math.max(p.petalLength[0] + p.petalLength[1] * gaussian(), 0.1);
      const petalWidth = Math.max(petalLength * p.widthRatio + 0.08 * gaussian(), 0.05);
      rows.push({
        [SPECIES]: p.name,
        [VARIABLES[0]]: sepalLength,
        [VARIABLES[1]]: sepalWidth,
        [VARIABLES[2]]: petalLength,
        [VARIABLES[3]]: petalWidth,
      });
    }
  });
  return rows;
})();

// Plot: reads only data and the constants above
const n = VARIABLES.length;
const groups = [...new Set(data.map((d) => d[SPECIES]))];

// Layout (square grid, centered, room for title/legend/axis labels)
const margin = { top: 160, right: 60, bottom: 110, left: 140 };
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
        const values = data.filter((d) => d[SPECIES] === name).map((d) => d[VARIABLES[c]]);
        return d3.bin().domain(domain).thresholds(thresholds)(values);
      });
      const segments = [];
      overallBins.forEach((b, i) => {
        let cum = 0;
        groups.forEach((name, gi) => {
          const count = perGroupBins[gi][i].length;
          if (count > 0) {
            segments.push({ x0: b.x0, x1: b.x1, y0: cum, y1: cum + count, name });
          }
          cum += count;
        });
      });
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
        .attr("fill", (d) => color(d[SPECIES]))
        .attr("fill-opacity", 0.55);
    }

    if (r === n - 1) {
      const axis = g
        .append("g")
        .attr("transform", `translate(0,${cell - inset})`)
        .call(d3.axisBottom(colScales[c]).ticks(3).tickSize(4));
      axis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
      axis.selectAll("line").attr("stroke", t.grid);
      axis.select(".domain").attr("stroke", t.grid);
    }
    // Left axis on the outer column; row 0 starts with a histogram (counts), so its
    // value axis sits on the first scatter cell instead.
    if (c === (r === 0 ? 1 : 0)) {
      const axis = g
        .append("g")
        .attr("transform", `translate(${inset},0)`)
        .call(d3.axisLeft(rowScales[r]).ticks(3).tickSize(4));
      axis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
      axis.selectAll("line").attr("stroke", t.grid);
      axis.select(".domain").attr("stroke", t.grid);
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
    .attr("y", offsetY + n * cell + 50)
    .attr("text-anchor", "middle")
    .attr("fill", t.ink)
    .style("font-size", "18px")
    .text(v);
});
VARIABLES.forEach((v, r) => {
  svg
    .append("text")
    .attr("transform", `translate(${offsetX - 90},${offsetY + r * cell + cell / 2}) rotate(-90)`)
    .attr("text-anchor", "middle")
    .attr("fill", t.ink)
    .style("font-size", "18px")
    .text(v);
});

// Legend (one entry per group)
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
  .text("scatter-matrix · javascript · d3 · anyplot.ai");
