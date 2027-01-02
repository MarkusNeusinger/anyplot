// anyplot.ai
// area-stacked-confidence: Stacked Area Chart with Confidence Bands
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const X = "Fiscal Quarter"; // role: x
const Y = ["Hardware", "Software", "Services", "Subscriptions"]; // role: y
const Y_LOWER = ["Hardware (lower)", "Software (lower)", "Services (lower)", "Subscriptions (lower)"]; // role: y_lower
const Y_UPPER = ["Hardware (upper)", "Software (upper)", "Services (upper)", "Subscriptions (upper)"]; // role: y_upper
const Y_TITLE = "Stacked Revenue ($M)"; // role: extra

// Data: quarterly revenue forecast by product line, with 90% prediction
// intervals that widen further into the forecast horizon. Replace this block
// with your own records, one object per quarter.
const data = (() => {
  // Fixed-seed LCG: there is no seeded RNG in the browser
  let seed = 42;
  const rand = () => {
    seed = (seed * 1103515245 + 12345) & 0x7fffffff;
    return seed / 0x7fffffff;
  };
  // Newer, faster-growing lines (Subscriptions) are harder to forecast than
  // mature ones (Hardware), so each series has its own band-growth rate
  const baseRevenue = [18, 10, 7, 4];
  const growthPerQuarter = [0.012, 0.045, 0.028, 0.065];
  const bandBaseFrac = [0.03, 0.05, 0.04, 0.06];
  const bandGrowthFrac = [0.1, 0.2, 0.16, 0.3];
  const nQuarters = 20;
  return Array.from({ length: nQuarters }, (_, i) => {
    const row = { [X]: new Date(Date.UTC(2024, i * 3, 1)).toISOString().slice(0, 10) };
    Y.forEach((name, s) => {
      const wobble = 1 + (rand() - 0.5) * 0.05;
      const central = baseRevenue[s] * Math.pow(1 + growthPerQuarter[s], i) * wobble;
      const frac = bandBaseFrac[s] + (i / (nQuarters - 1)) * bandGrowthFrac[s];
      row[name] = central;
      row[Y_LOWER[s]] = central * (1 - frac);
      row[Y_UPPER[s]] = central * (1 + frac);
    });
    return row;
  });
})();

// Plot: reads only data and the constants above
const dates = data.map((d) => new Date(d[X]));

// --- Stack central values; each band sits on its own series' cumulative
//     baseline, so stack order is shared by values and bands -------------------
const stacked = d3.stack().keys(Y).value((d, key) => d[key] ?? 0)(data);

const bands = stacked.map((layer, s) =>
  layer.map((point, j) => ({
    date: dates[j],
    low: point[0] + (data[j][Y_LOWER[s]] ?? 0),
    high: point[0] + (data[j][Y_UPPER[s]] ?? 0),
  })),
);

// --- Layout -----------------------------------------------------------------
const margin = { top: 130, right: 280, bottom: 80, left: 100 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

const x = d3.scaleUtc().domain(d3.extent(dates)).range([0, iw]);
const yMax = d3.max(bands, (band) => d3.max(band, (d) => d.high));
const y = d3.scaleLinear().domain([0, yMax]).nice().range([ih, 0]);

// --- SVG mount ----------------------------------------------------------------
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// --- Gridlines (y-axis only) -------------------------------------------------
g.append("g")
  .attr("class", "grid")
  .call(d3.axisLeft(y).ticks(6).tickSize(-iw).tickFormat(""))
  .call((gr) => gr.select(".domain").remove())
  .call((gr) => gr.selectAll("line").attr("stroke", t.grid));

// --- Areas: shape generators --------------------------------------------------
const areaCentral = d3
  .area()
  .x((d) => x(new Date(d.data[X])))
  .y0((d) => y(d[0]))
  .y1((d) => y(d[1]))
  .curve(d3.curveMonotoneX);

const areaBand = d3
  .area()
  .x((d) => x(d.date))
  .y0((d) => y(d.low))
  .y1((d) => y(d.high))
  .curve(d3.curveMonotoneX);

const lineTop = d3
  .line()
  .x((d) => x(new Date(d.data[X])))
  .y((d) => y(d[1]))
  .curve(d3.curveMonotoneX);

// Stacked central areas first at 0.55 opacity, so the half of a band below its
// edge line still shows against the layer under it. Translucent bands (flat
// 0.40 opacity, visible at every x) go on top, so a band bleeding past its
// series' own boundary blends into the neighbor, showing where the two
// series' uncertainty overlaps. Crisp boundary lines come last.
const LAYER_OPACITY = 0.55;
const BAND_OPACITY = 0.4;
stacked.forEach((layer, i) => {
  g.append("path").datum(layer).attr("fill", t.palette[i]).attr("fill-opacity", LAYER_OPACITY).attr("d", areaCentral);
});
bands.forEach((band, i) => {
  g.append("path").datum(band).attr("fill", t.palette[i]).attr("fill-opacity", BAND_OPACITY).attr("d", areaBand);
});
stacked.forEach((layer, i) => {
  g.append("path")
    .datum(layer)
    .attr("fill", "none")
    .attr("stroke", t.palette[i])
    .attr("stroke-width", 2.5)
    .attr("d", lineTop);
});

// --- Tooltip: nearest quarter, central value and interval of the hovered layer ---
const tip = d3
  .select("#container")
  .append("div")
  .style("position", "absolute")
  .style("pointer-events", "none")
  .style("display", "none")
  .style("padding", "6px 10px")
  .style("border-radius", "4px")
  .style("font-size", "14px")
  .style("background", t.bg)
  .style("color", t.ink)
  .style("border", `1px solid ${t.grid}`);
const fmtQuarter = d3.utcFormat("%b %Y");
g.selectAll("path")
  .filter((_, k) => k < 2 * Y.length)
  .style("pointer-events", "all")
  .on("mousemove", function (event) {
    const idx = Array.from(g.selectAll("path").nodes()).indexOf(this) % Y.length;
    const j = d3.bisector((d) => d).center(dates, x.invert(d3.pointer(event, g.node())[0]));
    const fmt = (v) => `$${v.toFixed(1)}M`;
    tip
      .style("display", "block")
      .style("left", `${event.offsetX + 16}px`)
      .style("top", `${event.offsetY + 16}px`)
      .html(
        `<b>${Y[idx]}</b> · ${fmtQuarter(dates[j])}<br>Revenue: ${fmt(data[j][Y[idx]])}<br>90% interval: ${fmt(data[j][Y_LOWER[idx]])} to ${fmt(data[j][Y_UPPER[idx]])}`,
      );
  })
  .on("mouseleave", () => tip.style("display", "none"));

// --- Axes ---------------------------------------------------------------------
const xAxis = g
  .append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).ticks(d3.utcYear.every(1)).tickFormat(d3.utcFormat("%Y")));
xAxis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
xAxis.selectAll("line").attr("stroke", t.grid);
xAxis.select(".domain").attr("stroke", t.inkSoft);

const yAxis = g.append("g").call(
  d3
    .axisLeft(y)
    .ticks(6)
    .tickFormat((d) => `$${d}M`),
);
yAxis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
yAxis.selectAll("line").attr("stroke", t.grid);
yAxis.select(".domain").attr("stroke", t.inkSoft);

// --- Axis titles ----------------------------------------------------------------
g.append("text")
  .attr("x", iw / 2)
  .attr("y", ih + 56)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text(X);

g.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -ih / 2)
  .attr("y", -70)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text(Y_TITLE);

// --- Legend ---------------------------------------------------------------------
const legend = svg.append("g").attr("transform", `translate(${width - margin.right + 40},${margin.top + 10})`);
Y.forEach((name, i) => {
  const row = legend.append("g").attr("transform", `translate(0,${i * 42})`);
  row.append("rect").attr("width", 22).attr("height", 22).attr("rx", 4).attr("fill", t.palette[i]).attr("fill-opacity", LAYER_OPACITY);
  row
    .append("text")
    .attr("x", 32)
    .attr("y", 17)
    .attr("fill", t.inkSoft)
    .style("font-size", "16px")
    .text(name);
});
legend
  .append("text")
  .attr("x", 0)
  .attr("y", Y.length * 42 + 16)
  .attr("fill", t.inkSoft)
  .style("font-size", "16px")
  .text("Shaded band: 90%")
  .append("tspan")
  .attr("x", 0)
  .attr("dy", 20)
  .text("prediction interval");

// --- Title ------------------------------------------------------------------
const title = "Product Line Forecast · area-stacked-confidence · javascript · d3 · anyplot.ai";
// Descriptive-prefixed titles run well past the 67-char mandated baseline; a
// strict linear shrink off the 22px default undershoots (reads at ~43% of
// canvas width). Scale off a taller 28px baseline instead, floored at 18px,
// so long titles stay prominent (~50-60% of width) without overflowing.
const titleFontSize = Math.max(18, Math.round(28 * (title.length > 67 ? 67 / title.length : 1)));
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 56)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", `${titleFontSize}px`)
  .style("font-weight", "600")
  .text(title);
