// anyplot.ai
// heatmap-loss-triangle: Actuarial Loss Development Triangle
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const ACCIDENT_YEAR = "Accident year";  // role: accident_year
const DEV_PERIOD = "Development period (years)";  // role: development_period
const CUMULATIVE = "Cumulative paid claims (USD thousands)";  // role: cumulative_amount
const IS_PROJECTED = "Projected";  // role: is_projected
const DEV_FACTOR = "Age-to-age factor";  // role: development_factor

// Data: replace this block with your own records, one object per row
const data = (() => {
  const years = [2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024];
  // Typical development pattern linking period 1→2, 2→3, ..., 9→10
  const pattern = [2.85, 1.72, 1.38, 1.21, 1.12, 1.07, 1.04, 1.02, 1.01];
  // Paid claims at development period 1 (USD thousands)
  const initialPaid = [845, 912, 978, 1048, 1115, 1074, 1196, 1348, 1420, 1494];
  const nYears = years.length;
  // Fixed-seed LCG so every year deviates a little from the pattern
  let seed = 20240607;
  const rand = () => (seed = (seed * 1664525 + 1013904223) % 4294967296) / 4294967296;
  // Observed triangle: year i has nYears - i observed periods
  const observed = years.map((_, i) => {
    const row = [initialPaid[i]];
    for (let j = 1; j < nYears - i; j++) {
      row.push(row[j - 1] * (1 + (pattern[j - 1] - 1) * (1 + 0.16 * (2 * rand() - 1))));
    }
    return row;
  });
  // Volume-weighted age-to-age factors from the observed cells
  const factors = pattern.map((_, j) => {
    const rowsWithBoth = observed.filter((row) => row.length > j + 1);
    return d3.sum(rowsWithBoth, (row) => row[j + 1]) / d3.sum(rowsWithBoth, (row) => row[j]);
  });
  const rows = [];
  years.forEach((year, i) => {
    let cumulative = initialPaid[i];
    for (let j = 0; j < nYears; j++) {
      const isProjected = j >= observed[i].length;
      if (j > 0) cumulative = isProjected ? cumulative * factors[j - 1] : observed[i][j];
      rows.push({
        [ACCIDENT_YEAR]: year,
        [DEV_PERIOD]: j + 1,
        [CUMULATIVE]: cumulative,
        // Upper-left triangle is observed, lower-right is projected
        [IS_PROJECTED]: isProjected,
        [DEV_FACTOR]: j === 0 ? null : factors[j - 1],
      });
    }
  });
  return rows;
})();

// Plot: reads only data and the constants above
const cells = data.filter((d) => d[CUMULATIVE] != null);
const years = Array.from(new Set(cells.map((d) => d[ACCIDENT_YEAR])));
const periods = Array.from(new Set(cells.map((d) => d[DEV_PERIOD])));
const [vMin, vMax] = d3.extent(cells, (d) => d[CUMULATIVE]);

// Layout
const gridW = 900;
const gridH = 900;
const cellW = gridW / periods.length;
const cellH = gridH / years.length;
const marginLeft = (width - gridW) / 2 + 24;
const marginTop = 126;

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${marginLeft},${marginTop})`);

// Color scale: Imprint sequential ramp for fields, one domain value per stop
const colorScale = d3.scaleLinear()
  .domain(t.seqFields.map(([p]) => vMin + p * (vMax - vMin)))
  .range(t.seqFields.map(([, c]) => c))
  .clamp(true);

// Dark or light ink, whichever contrasts more with the fill (Lab lightness distance)
const DARK_INK = "#1A1A17";
const LIGHT_INK = "#F0EFE8";
const inkOn = (fill) => {
  const l = d3.lab(fill).l;
  return Math.abs(l - d3.lab(DARK_INK).l) >= Math.abs(l - d3.lab(LIGHT_INK).l) ? DARK_INK : LIGHT_INK;
};

// Defs: one hatch pattern per ink, gradient for the legend bar
const defs = svg.append("defs");
const hatchUrl = (ink) => `url(#hatch-${ink.slice(1)})`;
[DARK_INK, LIGHT_INK].forEach((ink) => {
  defs.append("pattern")
    .attr("id", hatchUrl(ink).slice(5, -1)).attr("patternUnits", "userSpaceOnUse")
    .attr("width", 10).attr("height", 10).attr("patternTransform", "rotate(45 0 0)")
    .append("line")
    .attr("x1", 0).attr("y1", 0).attr("x2", 0).attr("y2", 10)
    .attr("stroke", ink).attr("stroke-width", 1.6).attr("stroke-opacity", 0.4);
});
const grad = defs.append("linearGradient").attr("id", "seq-grad").attr("x1", "0%").attr("x2", "100%");
t.seqFields.forEach(([p, c]) => grad.append("stop").attr("offset", `${p * 100}%`).attr("stop-color", c));

// Every cell, observed or projected, takes its full ramp color
const shown = (d) => colorScale(d[CUMULATIVE]);
const textColor = (d) => inkOn(shown(d));

// Thousands with a separator: $2,424
const fmt = (v) => `$${d3.format(",.0f")(v)}`;

// Axis titles
svg.append("text")
  .attr("x", marginLeft + gridW / 2).attr("y", 78)
  .attr("text-anchor", "middle").attr("fill", t.inkSoft)
  .style("font-size", "17px").style("font-weight", "500")
  .text(DEV_PERIOD);
svg.append("text")
  .attr("transform", `translate(${marginLeft - 100},${marginTop + gridH / 2}) rotate(-90)`)
  .attr("text-anchor", "middle").attr("fill", t.inkSoft)
  .style("font-size", "17px").style("font-weight", "500")
  .text(ACCIDENT_YEAR);

// Column headers and row labels
g.selectAll(".col-hdr").data(periods).join("text")
  .attr("class", "col-hdr")
  .attr("x", (_, j) => j * cellW + cellW / 2).attr("y", -16)
  .attr("text-anchor", "middle").attr("fill", t.inkSoft)
  .style("font-size", "16px")
  .text((p) => p);
g.selectAll(".row-lbl").data(years).join("text")
  .attr("class", "row-lbl")
  .attr("x", -10).attr("y", (_, i) => i * cellH + cellH / 2)
  .attr("text-anchor", "end").attr("dominant-baseline", "middle").attr("fill", t.inkSoft)
  .style("font-size", "16px")
  .text((y) => y);

// Heatmap cells
const cellG = g.selectAll(".cell").data(cells).join("g")
  .attr("class", "cell")
  .attr("transform", (d) => `translate(${periods.indexOf(d[DEV_PERIOD]) * cellW},${years.indexOf(d[ACCIDENT_YEAR]) * cellH})`);
cellG.append("rect")
  .attr("width", cellW - 1).attr("height", cellH - 1)
  .attr("fill", shown);
cellG.filter((d) => d[IS_PROJECTED]).append("rect")
  .attr("width", cellW - 1).attr("height", cellH - 1)
  .attr("fill", (d) => hatchUrl(textColor(d)));
cellG.append("title")
  .text((d) => `Accident year ${d[ACCIDENT_YEAR]}, period ${d[DEV_PERIOD]}: ${fmt(d[CUMULATIVE])} thousand USD${d[IS_PROJECTED] ? " (projected)" : " (observed)"}`);
cellG.append("text")
  .attr("x", (cellW - 1) / 2).attr("y", (cellH - 1) / 2)
  .attr("text-anchor", "middle").attr("dominant-baseline", "middle")
  .attr("fill", textColor)
  .style("font-size", "15px").style("font-weight", "600")
  .text((d) => fmt(d[CUMULATIVE]));

// Boundary between observed and projected cells: a stair along the latest evaluation diagonal
const observedCount = years.map((y) => cells.filter((d) => d[ACCIDENT_YEAR] === y && !d[IS_PROJECTED]).length);
const boundary = [[observedCount[0] * cellW, cellH]];
observedCount.forEach((n, i) => {
  if (i > 0 && n < periods.length) boundary.push([n * cellW, i * cellH], [n * cellW, (i + 1) * cellH]);
});
g.append("path")
  .attr("d", d3.line()(boundary))
  .attr("fill", "none").attr("stroke", t.ink).attr("stroke-width", 3.5)
  .attr("stroke-linejoin", "miter").attr("pointer-events", "none");

// Age-to-age factors row, each centered on the boundary between the two periods it links
const factorY = gridH + 26;
g.append("text")
  .attr("x", -10).attr("y", factorY)
  .attr("text-anchor", "end").attr("dominant-baseline", "middle")
  .attr("fill", t.inkSoft).style("font-size", "15px")
  .text("Factor:");
g.selectAll(".factor").data(periods.map((p) => ({ p, d: cells.find((c) => c[DEV_PERIOD] === p && c[DEV_FACTOR] != null) })).filter((f) => f.d)).join("text")
  .attr("class", "factor")
  .attr("x", (f) => periods.indexOf(f.p) * cellW).attr("y", factorY)
  .attr("text-anchor", "middle").attr("dominant-baseline", "middle")
  .attr("fill", t.ink).style("font-size", "15px").style("font-weight", "600")
  .text((f) => `${f.d[DEV_FACTOR].toFixed(2)}×`);

// Color legend: gradient bar with value axis
const lgW = Math.round(gridW * 0.66);
const lgX = Math.round((gridW - lgW) / 2);
const lgY = gridH + 74;
const lgBarH = 16;
g.append("text")
  .attr("x", lgX + lgW / 2).attr("y", lgY - 10)
  .attr("text-anchor", "middle").attr("fill", t.inkSoft).style("font-size", "15px")
  .text(CUMULATIVE);
g.append("rect")
  .attr("x", lgX).attr("y", lgY).attr("width", lgW).attr("height", lgBarH)
  .attr("fill", "url(#seq-grad)");
g.append("g").attr("transform", `translate(0,${lgY + lgBarH})`)
  .call(d3.axisBottom(d3.scaleLinear().domain([vMin, vMax]).range([lgX, lgX + lgW])).ticks(5).tickFormat(fmt))
  .call((ax) => {
    ax.select(".domain").remove();
    ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
    ax.selectAll("line").attr("stroke", t.inkSoft);
  });

// Legend: observed vs projected swatches
const lgItemY = lgY + lgBarH + 48;
const swatchW = 24;
const swatchH = 18;
const mid = colorScale(d3.median(cells.filter((d) => !d[IS_PROJECTED]), (d) => d[CUMULATIVE]));
const legendItems = [
  { label: "Actual (observed)", x: lgX, projected: false },
  { label: "Projected (IBNR)", x: lgX + lgW / 2 + 10, projected: true },
];
legendItems.forEach((it) => {
  g.append("rect").attr("x", it.x).attr("y", lgItemY - swatchH / 2)
    .attr("width", swatchW).attr("height", swatchH)
    .attr("fill", mid);
  if (it.projected) {
    g.append("rect").attr("x", it.x).attr("y", lgItemY - swatchH / 2)
      .attr("width", swatchW).attr("height", swatchH)
      .attr("fill", hatchUrl(inkOn(mid)));
  }
  g.append("text").attr("x", it.x + swatchW + 8).attr("y", lgItemY)
    .attr("dominant-baseline", "middle").attr("fill", t.inkSoft).style("font-size", "15px")
    .text(it.label);
});

// Title
svg.append("text")
  .attr("x", width / 2).attr("y", 46)
  .attr("text-anchor", "middle").attr("fill", t.ink)
  .style("font-size", "22px").style("font-weight", "600")
  .text("heatmap-loss-triangle · javascript · d3 · anyplot.ai");
