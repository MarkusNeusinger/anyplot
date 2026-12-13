// anyplot.ai
// area-stacked-percent: 100% Stacked Area Chart
// Library: d3 7.9.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-02

const t = window.ANYPLOT_TOKENS;
const inkMuted = t.theme === "light" ? "#6B6A63" : "#A8A79F";
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 140, right: 50, bottom: 70, left: 90 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const YEAR = "Year"; // role: time
const BROWSER = "Browser"; // role: category
const SHARE = "Share (%)"; // role: value

// Data: illustrative global desktop browser market share, 2015-2024 (yearly)
const shares = {
  2015: { Chrome: 47, Safari: 7, "Edge / IE": 21, Firefox: 17, Other: 8 },
  2016: { Chrome: 52, Safari: 7, "Edge / IE": 18, Firefox: 15, Other: 8 },
  2017: { Chrome: 57, Safari: 8, "Edge / IE": 14, Firefox: 13, Other: 8 },
  2018: { Chrome: 63, Safari: 8, "Edge / IE": 11, Firefox: 10, Other: 8 },
  2019: { Chrome: 66, Safari: 9, "Edge / IE": 8, Firefox: 9, Other: 8 },
  2020: { Chrome: 68, Safari: 9, "Edge / IE": 7, Firefox: 8, Other: 8 },
  2021: { Chrome: 68, Safari: 10, "Edge / IE": 7, Firefox: 7, Other: 8 },
  2022: { Chrome: 69, Safari: 10, "Edge / IE": 7, Firefox: 6, Other: 8 },
  2023: { Chrome: 69, Safari: 11, "Edge / IE": 7, Firefox: 5, Other: 8 },
  2024: { Chrome: 68, Safari: 12, "Edge / IE": 7, Firefox: 5, Other: 8 },
};
const data = Object.entries(shares).flatMap(([year, row]) =>
  Object.entries(row).map(([browser, share]) => ({ [YEAR]: +year, [BROWSER]: browser, [SHARE]: share })),
);

// Plot: reads only data and the constants above
const names = Array.from(new Set(data.map((d) => d[BROWSER]).filter((v) => v != null)));
const years = Array.from(new Set(data.map((d) => d[YEAR]).filter(Number.isFinite))).sort((a, b) => a - b);
const wide = years.map((year) => {
  const row = { year, ...Object.fromEntries(names.map((name) => [name, 0])) };
  for (const d of data) if (d[YEAR] === year) row[d[BROWSER]] = Number.isFinite(d[SHARE]) ? d[SHARE] : 0;
  return row;
});

// "Other" reads as the semantic muted anchor; the named series keep canonical order.
const colorFor = (name) => (name === "Other" ? inkMuted : t.palette[names.indexOf(name) % t.palette.length]);

// --- SVG mount ---------------------------------------------------------------
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// --- Scales --------------------------------------------------------------
const x = d3.scaleLinear().domain(d3.extent(years)).range([0, iw]);
const y = d3.scaleLinear().domain([0, 1]).range([ih, 0]);

// --- Stack (normalized to 100%) -----------------------------------------
const stack = d3.stack().keys(names).offset(d3.stackOffsetExpand);
const layers = stack(wide);

// --- Areas -----------------------------------------------------------------
const area = d3
  .area()
  .x((d) => x(d.data.year))
  .y0((d) => y(d[0]))
  .y1((d) => y(d[1]))
  .curve(d3.curveMonotoneX);

g.selectAll("path.layer")
  .data(layers)
  .join("path")
  .attr("class", "layer")
  .attr("fill", (d) => colorFor(d.key))
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 1.5)
  .attr("d", area);

// --- Gridlines (y-axis only, drawn above the opaque stack at low opacity) --
g.append("g")
  .selectAll("line")
  .data(y.ticks(4))
  .join("line")
  .attr("x1", 0)
  .attr("x2", iw)
  .attr("y1", (d) => y(d))
  .attr("y2", (d) => y(d))
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 1)
  .attr("opacity", 0.35);

// --- Crossover annotation (first year Safari is larger than Edge / IE) -----
// Among the series pairs that swap rank, the one whose overtaker is largest at the swap.
let crossover = null;
for (const a of names) {
  for (const b of names) {
    if (a === b) continue;
    for (let k = 1; k < wide.length; k++) {
      if (wide[k - 1][a] < wide[k - 1][b] && wide[k][a] > wide[k][b]) {
        if (!crossover || wide[k][a] > crossover.share) crossover = { a, b, k, share: wide[k][a] };
        break;
      }
    }
  }
}

if (crossover) {
  const layer = layers.find((l) => l.key === crossover.a)[crossover.k];
  const crossoverX = x(years[crossover.k]);
  const crossoverY = y((layer[0] + layer[1]) / 2);

  g.append("circle")
    .attr("cx", crossoverX)
    .attr("cy", crossoverY)
    .attr("r", 4)
    .attr("fill", t.pageBg)
    .attr("stroke", t.ink)
    .attr("stroke-width", 1.5);

  for (const [stroke, fill] of [
    [t.pageBg, "none"],
    ["none", t.ink],
  ]) {
    g.append("text")
      .attr("x", crossoverX)
      .attr("y", crossoverY - 14)
      .attr("text-anchor", "middle")
      .attr("stroke", stroke)
      .attr("stroke-width", 3)
      .attr("fill", fill)
      .style("font-size", "13px")
      .style("font-weight", "600")
      .text(`${crossover.a} overtakes ${crossover.b}`);
  }
}

// --- Axes --------------------------------------------------------------
const xAxis = g
  .append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).tickValues(years).tickFormat(d3.format("d")).tickSizeOuter(0));

const yAxis = g.append("g").call(d3.axisLeft(y).ticks(4).tickFormat(d3.format(".0%")).tickSizeOuter(0));

for (const ax of [xAxis, yAxis]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
  ax.selectAll("line").attr("stroke", t.inkSoft);
  ax.select(".domain").attr("stroke", t.inkSoft);
}
xAxis.selectAll("line").remove();
yAxis.selectAll("line").remove();

g.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -ih / 2)
  .attr("y", -64)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text("Share of Total (%)");

g.append("text")
  .attr("x", iw / 2)
  .attr("y", ih + 48)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text(YEAR);

// --- Legend (measured in-browser, then centered) ----------------------------
const legendG = svg.append("g");
const swatch = 16;
const swatchGap = 8;
const itemGap = 28;
let cursorX = 0;
const items = [];

for (const name of names) {
  const item = legendG.append("g");
  item
    .append("rect")
    .attr("width", swatch)
    .attr("height", swatch)
    .attr("rx", 3)
    .attr("fill", colorFor(name));
  const label = item
    .append("text")
    .attr("x", swatch + swatchGap)
    .attr("y", swatch - 3)
    .attr("fill", t.inkSoft)
    .style("font-size", "15px")
    .text(name);
  const itemWidth = swatch + swatchGap + label.node().getBBox().width;
  items.push({ item, x: cursorX });
  cursorX += itemWidth + itemGap;
}

const legendWidth = cursorX - itemGap;
const legendStartX = (width - legendWidth) / 2;
for (const { item, x: itemX } of items) {
  item.attr("transform", `translate(${legendStartX + itemX},${92})`);
}

// --- Title -------------------------------------------------------------
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 44)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("area-stacked-percent · javascript · d3 · anyplot.ai");
