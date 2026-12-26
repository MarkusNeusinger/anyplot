// anyplot.ai
// heatmap-calendar: Basic Calendar Heatmap
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Tiny fixed-seed LCG (no seeded RNG in the browser)
let seed = 42;
const rand = () => {
  seed = (seed * 1664525 + 1013904223) % 4294967296;
  return seed / 4294967296;
};

// Columns: set these to your data's column names
const DATE = "Date"; // role: date
const STEPS = "Daily steps (thousands)"; // role: value

// Data: daily step count (thousands) for 2025, with gaps where the tracker wasn't worn
const data = d3.utcDays(new Date(Date.UTC(2025, 0, 1)), new Date(Date.UTC(2026, 0, 1))).map((date, dayOfYear) => {
  const month = date.getUTCMonth();
  const day = date.getUTCDate();
  const weekend = date.getUTCDay() === 0 || date.getUTCDay() === 6;
  const missing = (month === 3 && day >= 14 && day <= 20) || (month === 0 && day === 15) || (month === 8 && day === 7) || (month === 10 && day === 11);
  const seasonal = 1.7 * Math.sin((2 * Math.PI * (dayOfYear - 105)) / 365);
  const noise = (rand() - 0.5) * (weekend ? 4.2 : 3.0);
  const value = Math.max(0.6, 7.0 + seasonal + (weekend ? -0.6 : 1.1) + noise);
  return { [DATE]: date.toISOString().slice(0, 10), [STEPS]: missing ? null : Math.round(value * 10) / 10 };
});

// Plot: reads only data and the constants above
const monthName = d3.utcFormat("%b");
const days = data
  .filter((d) => d[DATE] != null)
  .map((d) => ({ date: new Date(d[DATE]), value: d[STEPS] }))
  .sort((a, b) => a.date - b.date);
const firstMonday = d3.utcMonday.floor(days[0].date); // each column is one Monday-to-Sunday week
const years = [...new Set(days.map((d) => d.date.getUTCFullYear()))];
const yearLabel = years.length > 1 ? `${years[0]}–${years[years.length - 1]}` : `${years[0]}`;
for (const d of days) {
  d.row = (d.date.getUTCDay() + 6) % 7; // 0=Mon .. 6=Sun
  d.col = d3.utcMonday.count(firstMonday, d.date);
}
const numWeeks = d3.max(days, (d) => d.col) + 1;
const [minVal, maxVal] = d3.extent(days, (d) => d.value);

// Monthly averages (summary panel below the grid)
const monthly = d3
  .rollups(
    days.filter((d) => d.value != null),
    (v) => ({ date: v[0].date, avg: d3.mean(v, (d) => d.value) }),
    (d) => d.date.getUTCFullYear() * 12 + d.date.getUTCMonth(),
  )
  .map(([key, v]) => ({ key, date: v.date, avg: v.avg }))
  .sort((a, b) => a.key - b.key);
const peak = monthly.reduce((a, b) => (b.avg > a.avg ? b : a));

// Layout
const margin = { left: 90, right: 90 };
const iw = width - margin.left - margin.right;
const step = iw / numWeeks;
const cellSize = step * 0.78;

const titleY = 60;
const subtitleY = 98;
const monthLabelY = subtitleY + 60;
const gridTop = monthLabelY + 22;
const gridBottom = gridTop + 7 * step;

const legendY = gridBottom + 56;
const swatchSize = 24;
const legendBottom = legendY + swatchSize;

const sectionTitleY = legendBottom + 70; // room for the color bar's tick labels
const chartTop = sectionTitleY + 30;
const chartBottom = chartTop + 22 + 3.5 * step; // bars about half as tall as the calendar
const chartInnerTop = chartTop + 22; // top gridline; the "Peak" label sits above it
const xAxisLabelY = chartBottom + 22;

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);

// Imprint sequential ramp (fields stops) for the filled cells
const rampDomain = (stops) => stops.map(([p]) => minVal + p * (maxVal - minVal));
const barGray = t.divMarks[1][1]; // one plain gray for the monthly bars
const colorScale = d3.scaleLinear().domain(rampDomain(t.seqFields)).range(t.seqFields.map(([, c]) => c)).clamp(true);

// Calendar grid
const g = svg.append("g").attr("transform", `translate(${margin.left},${gridTop})`);

g.selectAll(".cell")
  .data(days)
  .join("rect")
  .attr("class", "cell")
  .attr("x", (d) => d.col * step)
  .attr("y", (d) => d.row * step)
  .attr("width", cellSize)
  .attr("height", cellSize)
  .attr("rx", 3)
  .attr("fill", (d) => (d.value == null ? t.elevatedBg : colorScale(d.value)))
  .attr("stroke", (d) => (d.value == null ? t.grid : "none"))
  .attr("stroke-width", (d) => (d.value == null ? 1.2 : 0))
  .attr("stroke-dasharray", (d) => (d.value == null ? "3,3" : null));

// Hover tooltip in the theme's colors
const dayFormat = d3.utcFormat("%a, %b %-d, %Y");
const tip = d3
  .select("body")
  .append("div")
  .style("position", "fixed")
  .style("display", "none")
  .style("pointer-events", "none")
  .style("padding", "6px 10px")
  .style("border-radius", "4px")
  .style("font", "14px sans-serif")
  .style("background", t.elevatedBg)
  .style("color", t.ink)
  .style("border", `1px solid ${t.inkSoft}`)
  .style("z-index", "10");
g.selectAll(".cell")
  .on("mousemove", (event, d) =>
    tip
      .style("display", "block")
      .style("left", `${event.clientX + 14}px`)
      .style("top", `${event.clientY + 14}px`)
      .text(`${dayFormat(d.date)}: ${d.value == null ? "no data" : `${d.value.toFixed(1)}k steps`}`),
  )
  .on("mouseleave", () => tip.style("display", "none"));

// Weekday labels (y-axis, Mon..Sun)
const weekdayNames = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];
g.selectAll(".weekday-label")
  .data(weekdayNames)
  .join("text")
  .attr("class", "weekday-label")
  .attr("x", -14)
  .attr("y", (d, i) => i * step + cellSize / 2)
  .attr("text-anchor", "end")
  .attr("dominant-baseline", "central")
  .attr("fill", t.inkSoft)
  .style("font-size", "15px")
  .text((d) => d);

// Month labels (above the grid), at the column where each month's first day sits
const monthStarts = d3
  .groups(days, (d) => d.date.getUTCFullYear() * 12 + d.date.getUTCMonth())
  .map(([, v]) => ({ name: monthName(v[0].date), col: v[0].col }));

svg
  .selectAll(".month-label")
  .data(monthStarts)
  .join("text")
  .attr("class", "month-label")
  .attr("x", (d) => margin.left + d.col * step)
  .attr("y", monthLabelY)
  .attr("text-anchor", "start")
  .attr("fill", t.inkSoft)
  .style("font-size", "15px")
  .style("font-weight", "500")
  .text((d) => d.name);

// Legend: "no data" swatch + sequential gradient bar
svg
  .append("rect")
  .attr("x", margin.left)
  .attr("y", legendY)
  .attr("width", swatchSize)
  .attr("height", swatchSize)
  .attr("rx", 3)
  .attr("fill", t.elevatedBg)
  .attr("stroke", t.grid)
  .attr("stroke-width", 1.2)
  .attr("stroke-dasharray", "3,3");

svg
  .append("text")
  .attr("x", margin.left + swatchSize + 10)
  .attr("y", legendY + swatchSize / 2)
  .attr("dominant-baseline", "central")
  .attr("fill", t.inkSoft)
  .style("font-size", "15px")
  .text("No data");

const barW = 280;
const barX = margin.left + iw - barW - 130; // leaves room for the "max · More" label

const grad = svg
  .append("defs")
  .append("linearGradient")
  .attr("id", "calendar-seq")
  .attr("x1", "0%")
  .attr("y1", "0%")
  .attr("x2", "100%")
  .attr("y2", "0%");
t.seqFields.forEach(([p, c]) => {
  grad.append("stop").attr("offset", `${p * 100}%`).attr("stop-color", c);
});

svg
  .append("rect")
  .attr("x", barX)
  .attr("y", legendY)
  .attr("width", barW)
  .attr("height", swatchSize)
  .attr("rx", 3)
  .attr("fill", "url(#calendar-seq)");

svg
  .append("text")
  .attr("x", barX - 12)
  .attr("y", legendY + swatchSize / 2)
  .attr("text-anchor", "end")
  .attr("dominant-baseline", "central")
  .attr("fill", t.inkSoft)
  .style("font-size", "15px")
  .text("Fewer steps");

// Round tick values along the bar, so a cell color reads back as a value
const barScaleX = d3.scaleLinear().domain([minVal, maxVal]).range([barX, barX + barW]);
svg
  .selectAll(".legend-tick")
  .data(d3.ticks(minVal, maxVal, 4))
  .join("g")
  .attr("class", "legend-tick")
  .call((tick) =>
    tick
      .append("line")
      .attr("x1", (v) => barScaleX(v))
      .attr("x2", (v) => barScaleX(v))
      .attr("y1", legendY + swatchSize)
      .attr("y2", legendY + swatchSize + 6)
      .attr("stroke", t.inkSoft)
      .attr("stroke-width", 1.5),
  )
  .call((tick) =>
    tick
      .append("text")
      .attr("x", (v) => barScaleX(v))
      .attr("y", legendY + swatchSize + 22)
      .attr("text-anchor", "middle")
      .attr("fill", t.inkSoft)
      .style("font-size", "14px")
      .text((v) => `${v}k`),
  );

svg
  .append("text")
  .attr("x", barX + barW + 12)
  .attr("y", legendY + swatchSize / 2)
  .attr("text-anchor", "start")
  .attr("dominant-baseline", "central")
  .attr("fill", t.inkSoft)
  .style("font-size", "15px")
  .text("More steps");

// Monthly average summary panel (below the legend)
svg
  .append("text")
  .attr("x", margin.left)
  .attr("y", sectionTitleY)
  .attr("fill", t.ink)
  .style("font-size", "17px")
  .style("font-weight", "600")
  .text(`Monthly average — ${STEPS.toLowerCase()}`);

const monthX = d3.scaleBand().domain(monthly.map((d) => d.key)).range([0, iw]).padding(0.3);
const monthY = d3.scaleLinear().domain([0, d3.max(monthly, (d) => d.avg)]).nice().range([chartBottom, chartInnerTop]);

const chartG = svg.append("g").attr("transform", `translate(${margin.left},0)`);

chartG
  .append("g")
  .call(d3.axisLeft(monthY).ticks(3).tickSize(-iw))
  .call((axis) => axis.select(".domain").remove())
  .call((axis) => axis.selectAll(".tick line").attr("stroke", t.grid))
  .call((axis) => axis.selectAll(".tick text").attr("fill", t.inkSoft).style("font-size", "13px"));

chartG
  .selectAll(".month-bar")
  .data(monthly)
  .join("rect")
  .attr("class", "month-bar")
  .attr("x", (d) => monthX(d.key))
  .attr("y", (d) => monthY(d.avg))
  .attr("width", monthX.bandwidth())
  .attr("height", (d) => chartBottom - monthY(d.avg))
  .attr("rx", 2)
  .attr("fill", barGray)
  .attr("stroke", (d) => (d.key === peak.key ? t.ink : "none"))
  .attr("stroke-width", (d) => (d.key === peak.key ? 2 : 0));

chartG
  .selectAll(".month-tick")
  .data(monthly)
  .join("text")
  .attr("class", "month-tick")
  .attr("x", (d) => monthX(d.key) + monthX.bandwidth() / 2)
  .attr("y", xAxisLabelY)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "13px")
  .text((d) => monthName(d.date));

// Focal-point annotation: call out the seasonal peak month
chartG
  .append("text")
  .attr("x", monthX(peak.key) + monthX.bandwidth() / 2)
  .attr("y", chartInnerTop - 12)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "14px")
  .style("font-weight", "600")
  .text(`Peak · ${monthName(peak.date)} · ${peak.avg.toFixed(1)}k`);

// Title & subtitle
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", titleY)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "26px")
  .style("font-weight", "600")
  .text("heatmap-calendar · javascript · d3 · anyplot.ai");

svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", subtitleY)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "17px")
  .style("font-weight", "500")
  .text(`${STEPS} · ${yearLabel}`);
