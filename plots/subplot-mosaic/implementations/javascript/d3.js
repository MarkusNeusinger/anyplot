// anyplot.ai
// subplot-mosaic: Mosaic Subplot Layout with Varying Sizes
// Library: d3 7.9.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-09

const t = window.ANYPLOT_TOKENS;

// Constants
// Mosaic layout as an ASCII pattern: repeated letters span cells, "." leaves a gap.
// "AAAAAA" x2 rows = wide overview on top; "BBBCCC" = two medium detail
// charts; "DDEEFF" = three small metric panels.
const PATTERN = ["AAAAAA", "AAAAAA", "BBBCCC", "DDEEFF"];
const GUTTER = 24;
const MARGIN = { top: 90, right: 40, bottom: 40, left: 40 };

// Columns: set these to your data's column names
const PANEL = "Panel"; // role: extra
const X = "X"; // role: x
const LABEL = "Label"; // role: extra
const Y = "Y"; // role: y

// Data: replace this block with your own records, one object per row (the panel letter picks the cell)
const data = (() => {
  // Fixed-seed LCG: the browser has no seeded Math.random
  let seed = 42;
  const rand = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  // A: daily page views over a quarter, wide overview
  const pageViews = d3.range(90).map((day) => {
    const trendline = 8000 + day * 35;
    const weeklyCycle = 1200 * Math.sin((day / 7) * 2 * Math.PI);
    const noise = (rand() - 0.5) * 1000;
    return { [PANEL]: "A", [X]: day, [LABEL]: null,[Y]: Math.max(0, trendline + weeklyCycle + noise) };
  });
  // B: traffic by acquisition channel, medium detail
  const channels = [
    ["Organic", 18200],
    ["Direct", 12400],
    ["Social", 8300],
    ["Referral", 5100],
    ["Email", 3600],
  ].map(([x, y]) => ({ [PANEL]: "B", [X]: null, [LABEL]: x, [Y]: y }));
  // C: session duration (min) vs. pages viewed, medium detail
  const sessions = d3.range(60).map(() => {
    const duration = 1 + rand() * 9;
    const pages = Math.max(1, 1 + duration * 0.8 + (rand() - 0.5) * 2);
    return { [PANEL]: "C", [X]: duration, [LABEL]: null,[Y]: pages };
  });
  // D: bounce rate (%) by device, small metric panel
  const devices = [
    ["Desktop", 38],
    ["Mobile", 54],
    ["Tablet", 47],
  ].map(([x, y]) => ({ [PANEL]: "D", [X]: null, [LABEL]: x, [Y]: y }));
  // E: conversion rate (%), 14-day trend, small metric panel
  const conversion = d3.range(14).map((i) => ({
    [PANEL]: "E",
    [X]: i,
    [LABEL]: null,
    [Y]: 2.4 + Math.sin(i / 2) * 0.4 + (rand() - 0.5) * 0.3,
  }));
  // F: top referral sources (visits), small metric panel
  const referrers = [
    ["google.com", 420],
    ["news-example.com", 310],
    ["socialhub.io", 260],
    ["partner.co", 180],
  ].map(([x, y]) => ({ [PANEL]: "F", [X]: null, [LABEL]: x, [Y]: y }));
  return [...pageViews, ...channels, ...sessions, ...devices, ...conversion, ...referrers];
})();

// Plot: reads only data and the constants above
const { width, height } = window.ANYPLOT_SIZE;
const rowsOf = (key, field = LABEL) => data.filter((d) => d[PANEL] === key && d[field] != null && d[Y] != null);

// Layout: ASCII pattern -> per-letter bounding box in grid cells
const nRows = PATTERN.length;
const nCols = PATTERN[0].length;
const cells = {};
PATTERN.forEach((rowStr, r) => {
  [...rowStr].forEach((key, c) => {
    if (key === ".") return;
    const cell = (cells[key] ??= { r0: r, r1: r, c0: c, c1: c });
    cell.r0 = Math.min(cell.r0, r);
    cell.r1 = Math.max(cell.r1, r);
    cell.c0 = Math.min(cell.c0, c);
    cell.c1 = Math.max(cell.c1, c);
  });
});

const gridW = width - MARGIN.left - MARGIN.right;
const gridH = height - MARGIN.top - MARGIN.bottom;
const colW = (gridW - GUTTER * (nCols - 1)) / nCols;
const rowH = (gridH - GUTTER * (nRows - 1)) / nRows;

function cellRect(key) {
  const c = cells[key];
  return {
    x: MARGIN.left + c.c0 * (colW + GUTTER),
    y: MARGIN.top + c.r0 * (rowH + GUTTER),
    w: (c.c1 - c.c0 + 1) * colW + (c.c1 - c.c0) * GUTTER,
    h: (c.r1 - c.r0 + 1) * rowH + (c.r1 - c.r0) * GUTTER,
  };
}

// --- SVG mount ----------------------------------------------------------------
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);

function stylePanelAxis(sel) {
  sel.selectAll(".tick text").attr("fill", t.inkSoft).style("font-size", "12px");
  sel.selectAll(".tick line").attr("stroke", t.grid);
  sel.select(".domain").remove();
}

// Small axis-unit label, rotated for the y axis, so panels where the panel
// title alone doesn't convey units (e.g. duration, visits) stay unambiguous.
function axisTitle(cg, text, axis, iw, ih, offset) {
  const label = cg.append("text").attr("text-anchor", "middle").attr("fill", t.inkSoft);
  if (axis === "y") {
    label.attr("transform", "rotate(-90)").attr("x", -(ih / 2)).attr("y", -offset);
  } else {
    label.attr("x", iw / 2).attr("y", ih + offset);
  }
  label.style("font-size", "12px").style("font-weight", "600").text(text);
}

function panel(key, title, titleSize = "16px") {
  const { x, y, w, h } = cellRect(key);
  const g = svg.append("g").attr("transform", `translate(${x},${y})`);
  g.append("rect").attr("width", w).attr("height", h).attr("rx", 10).attr("fill", t.elevatedBg);
  g.append("text")
    .attr("x", 18)
    .attr("y", 28)
    .attr("fill", t.ink)
    .style("font-size", titleSize)
    .style("font-weight", "600")
    .text(title);
  return { g, w, h };
}

// --- Panel A: wide overview area+line chart ----------------------------------
{
  const rows = rowsOf("A", X);
  const { g, w, h } = panel("A", "Daily Page Views — Last 90 Days", "18px");
  const m = { top: 48, right: 24, bottom: 34, left: 86 };
  const iw = w - m.left - m.right;
  const ih = h - m.top - m.bottom;
  const cg = g.append("g").attr("transform", `translate(${m.left},${m.top})`);

  const x = d3.scaleLinear().domain(d3.extent(rows, (d) => d[X])).range([0, iw]);
  const y = d3
    .scaleLinear()
    .domain([0, d3.max(rows, (d) => d[Y])])
    .nice()
    .range([ih, 0]);

  cg.append("g")
    .call(d3.axisLeft(y).ticks(5).tickSize(-iw).tickFormat(d3.format("~s")))
    .call((sel) => sel.selectAll("line").attr("stroke", t.grid))
    .call(stylePanelAxis);
  axisTitle(cg, "Page Views", "y", iw, ih, 60);

  const area = d3
    .area()
    .x((d) => x(d[X]))
    .y0(ih)
    .y1((d) => y(d[Y]))
    .curve(d3.curveMonotoneX);
  const line = d3
    .line()
    .x((d) => x(d[X]))
    .y((d) => y(d[Y]))
    .curve(d3.curveMonotoneX);

  cg.append("path").datum(rows).attr("d", area).attr("fill", t.palette[0]).attr("opacity", 0.18);
  cg.append("path")
    .datum(rows)
    .attr("d", line)
    .attr("fill", "none")
    .attr("stroke", t.palette[0])
    .attr("stroke-width", 3.5);

  const xAxis = cg
    .append("g")
    .attr("transform", `translate(0,${ih})`)
    .call(
      d3
        .axisBottom(x)
        .ticks(9)
        .tickFormat((d) => `Day ${d}`)
    );
  stylePanelAxis(xAxis);
}

// --- Panel B: traffic by channel (vertical bar) ------------------------------
{
  const rows = rowsOf("B");
  const { g, w, h } = panel("B", "Traffic by Channel");
  const m = { top: 44, right: 20, bottom: 32, left: 76 };
  const iw = w - m.left - m.right;
  const ih = h - m.top - m.bottom;
  const cg = g.append("g").attr("transform", `translate(${m.left},${m.top})`);

  const x = d3
    .scaleBand()
    .domain(new Set(rows.map((d) => d[LABEL])))
    .range([0, iw])
    .padding(0.3);
  const y = d3
    .scaleLinear()
    .domain([0, d3.max(rows, (d) => d[Y])])
    .nice()
    .range([ih, 0]);
  const color = d3.scaleOrdinal().domain(x.domain()).range(t.palette);

  cg.append("g")
    .call(d3.axisLeft(y).ticks(4).tickSize(-iw).tickFormat(d3.format("~s")))
    .call((sel) => sel.selectAll("line").attr("stroke", t.grid))
    .call(stylePanelAxis);
  axisTitle(cg, "Visits", "y", iw, ih, 54);

  cg.selectAll("rect.bar")
    .data(rows)
    .join("rect")
    .attr("class", "bar")
    .attr("x", (d) => x(d[LABEL]))
    .attr("y", (d) => y(d[Y]))
    .attr("width", x.bandwidth())
    .attr("height", (d) => ih - y(d[Y]))
    .attr("fill", (d) => color(d[LABEL]));

  const xAxis = cg.append("g").attr("transform", `translate(0,${ih})`).call(d3.axisBottom(x));
  stylePanelAxis(xAxis);
  xAxis.selectAll("text").style("font-size", "11px");
}

// --- Panel C: session duration vs. pages viewed (scatter) --------------------
{
  const rows = rowsOf("C", X);
  const { g, w, h } = panel("C", "Session Duration vs. Pages Viewed");
  const m = { top: 44, right: 24, bottom: 50, left: 76 };
  const iw = w - m.left - m.right;
  const ih = h - m.top - m.bottom;
  const cg = g.append("g").attr("transform", `translate(${m.left},${m.top})`);

  const x = d3
    .scaleLinear()
    .domain([0, d3.max(rows, (d) => d[X])])
    .nice()
    .range([0, iw]);
  const y = d3
    .scaleLinear()
    .domain([0, d3.max(rows, (d) => d[Y])])
    .nice()
    .range([ih, 0]);

  cg.append("g")
    .call(d3.axisLeft(y).ticks(4).tickSize(-iw))
    .call((sel) => sel.selectAll("line").attr("stroke", t.grid))
    .call(stylePanelAxis);
  cg.append("g")
    .call(d3.axisBottom(x).ticks(4).tickSize(-ih))
    .attr("transform", `translate(0,${ih})`)
    .call((sel) => sel.selectAll("line").attr("stroke", t.grid))
    .call(stylePanelAxis);
  axisTitle(cg, "Pages", "y", iw, ih, 54);
  axisTitle(cg, "Duration (min)", "x", iw, ih, 40);

  cg.selectAll("circle")
    .data(rows)
    .join("circle")
    .attr("cx", (d) => x(d[X]))
    .attr("cy", (d) => y(d[Y]))
    .attr("r", 6)
    .attr("fill", t.palette[0])
    .attr("fill-opacity", 0.75)
    .attr("stroke", t.elevatedBg)
    .attr("stroke-width", 1);
}

// --- Panel D: bounce rate by device (small horizontal bar) -------------------
{
  const rows = rowsOf("D");
  const { g, w, h } = panel("D", "Bounce Rate by Device");
  const m = { top: 44, right: 44, bottom: 16, left: 78 };
  const iw = w - m.left - m.right;
  const ih = h - m.top - m.bottom;
  const cg = g.append("g").attr("transform", `translate(${m.left},${m.top})`);

  const y = d3
    .scaleBand()
    .domain(new Set(rows.map((d) => d[LABEL])))
    .range([0, ih])
    .padding(0.35);
  const x = d3.scaleLinear().domain([0, 100]).range([0, iw]);
  const color = d3.scaleOrdinal().domain(y.domain()).range(t.palette);

  cg.selectAll("rect.bar")
    .data(rows)
    .join("rect")
    .attr("class", "bar")
    .attr("x", 0)
    .attr("y", (d) => y(d[LABEL]))
    .attr("width", (d) => x(d[Y]))
    .attr("height", y.bandwidth())
    .attr("fill", (d) => color(d[LABEL]));

  cg.selectAll("text.label")
    .data(rows)
    .join("text")
    .attr("class", "label")
    .attr("x", -10)
    .attr("y", (d) => y(d[LABEL]) + y.bandwidth() / 2)
    .attr("dy", "0.35em")
    .attr("text-anchor", "end")
    .attr("fill", t.inkSoft)
    .style("font-size", "12px")
    .text((d) => d[LABEL]);

  cg.selectAll("text.value")
    .data(rows)
    .join("text")
    .attr("class", "value")
    .attr("x", (d) => x(d[Y]) + 8)
    .attr("y", (d) => y(d[LABEL]) + y.bandwidth() / 2)
    .attr("dy", "0.35em")
    .attr("fill", t.ink)
    .style("font-size", "12px")
    .style("font-weight", "600")
    .text((d) => `${d[Y]}%`);
}

// --- Panel E: conversion rate 14-day sparkline --------------------------------
{
  const rows = rowsOf("E", X);
  const { g, w, h } = panel("E", "Conversion Rate — 14 Days");
  const m = { top: 46, right: 60, bottom: 16, left: 20 };
  const iw = w - m.left - m.right;
  const ih = h - m.top - m.bottom;
  const cg = g.append("g").attr("transform", `translate(${m.left},${m.top})`);

  const x = d3.scaleLinear().domain(d3.extent(rows, (d) => d[X])).range([0, iw]);
  const y = d3
    .scaleLinear()
    .domain(d3.extent(rows, (d) => d[Y]))
    .nice()
    .range([ih, 0]);

  const line = d3
    .line()
    .x((d) => x(d[X]))
    .y((d) => y(d[Y]))
    .curve(d3.curveMonotoneX);

  cg.append("path")
    .datum(rows)
    .attr("d", line)
    .attr("fill", "none")
    .attr("stroke", t.palette[0])
    .attr("stroke-width", 3);

  const lastRows = rows.slice(-1);
  cg.selectAll("circle")
    .data(lastRows)
    .join("circle")
    .attr("cx", (d) => x(d[X]))
    .attr("cy", (d) => y(d[Y]))
    .attr("r", 5)
    .attr("fill", t.palette[0]);
  cg.selectAll("text.last")
    .data(lastRows)
    .join("text")
    .attr("class", "last")
    .attr("x", (d) => x(d[X]) + 10)
    .attr("y", (d) => y(d[Y]))
    .attr("dy", "0.35em")
    .attr("fill", t.ink)
    .style("font-size", "13px")
    .style("font-weight", "600")
    .text((d) => `${d[Y].toFixed(1)}%`);
}

// --- Panel F: top referral sources (dot plot) ---------------------------------
{
  const rows = rowsOf("F");
  const { g, w, h } = panel("F", "Top Referral Sources");
  const m = { top: 44, right: 20, bottom: 16, left: 130 };
  const iw = w - m.left - m.right;
  const ih = h - m.top - m.bottom;
  const cg = g.append("g").attr("transform", `translate(${m.left},${m.top})`);

  const y = d3
    .scaleBand()
    .domain(new Set(rows.map((d) => d[LABEL])))
    .range([0, ih])
    .padding(0.4);
  const x = d3
    .scaleLinear()
    .domain([0, d3.max(rows, (d) => d[Y])])
    .nice()
    .range([0, iw]);

  cg.selectAll("line.stem")
    .data(rows)
    .join("line")
    .attr("class", "stem")
    .attr("x1", 0)
    .attr("x2", (d) => x(d[Y]))
    .attr("y1", (d) => y(d[LABEL]) + y.bandwidth() / 2)
    .attr("y2", (d) => y(d[LABEL]) + y.bandwidth() / 2)
    .attr("stroke", t.grid)
    .attr("stroke-width", 2);

  cg.selectAll("circle.dot")
    .data(rows)
    .join("circle")
    .attr("class", "dot")
    .attr("cx", (d) => x(d[Y]))
    .attr("cy", (d) => y(d[LABEL]) + y.bandwidth() / 2)
    .attr("r", 7)
    .attr("fill", t.palette[0]);

  cg.selectAll("text.label")
    .data(rows)
    .join("text")
    .attr("class", "label")
    .attr("x", -10)
    .attr("y", (d) => y(d[LABEL]) + y.bandwidth() / 2)
    .attr("dy", "0.35em")
    .attr("text-anchor", "end")
    .attr("fill", t.inkSoft)
    .style("font-size", "12px")
    .text((d) => d[LABEL]);
}

// --- Title --------------------------------------------------------------------
// Measure the actual rendered width (real browser layout engine) instead of a
// char-count heuristic, so the title reliably fills ~60% of the canvas width
// without guessing at font metrics.
const title = "Website Analytics Dashboard · subplot-mosaic · javascript · d3 · anyplot.ai";
const baseFontSize = 28;
const titleEl = svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 44)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", `${baseFontSize}px`)
  .style("font-weight", "600")
  .text(title);
const measuredWidth = titleEl.node().getBBox().width;
const targetWidth = width * 0.62;
const scale = Math.max(0.55, Math.min(1.25, targetWidth / measuredWidth));
titleEl.style("font-size", `${Math.round(baseFontSize * scale)}px`);
