// anyplot.ai
// dumbbell-basic: Basic Dumbbell Chart
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-26

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

const margin = { top: 95, right: 130, bottom: 90, left: 175 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const BAND = "Age band";  // role: category
const WORKDAYS = "Workdays";  // role: start_value
const FREE = "Free days";  // role: end_value

// Data: invented sleep survey, hours of sleep per night by age band (table order)
const data = [
  { [BAND]: "14 to 17 years", [WORKDAYS]: 7.3, [FREE]: 9.2 },
  { [BAND]: "18 to 24 years", [WORKDAYS]: 7.0, [FREE]: 9.3 },
  { [BAND]: "25 to 34 years", [WORKDAYS]: 6.6, [FREE]: 8.5 },
  { [BAND]: "35 to 44 years", [WORKDAYS]: 6.5, [FREE]: 7.9 },
  { [BAND]: "45 to 54 years", [WORKDAYS]: 6.3, [FREE]: 7.4 },
  { [BAND]: "55 to 64 years", [WORKDAYS]: 6.5, [FREE]: 7.3 },
  { [BAND]: "65 to 74 years", [WORKDAYS]: 7.1, [FREE]: 7.5 },
  { [BAND]: "75 years and over", [WORKDAYS]: 7.0, [FREE]: 6.9 },
];

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[WORKDAYS] != null && d[FREE] != null);

const svg = d3.select("#container").append("svg")
  .attr("width", width)
  .attr("height", height);

const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Scales
const x = d3.scaleLinear()
  .domain(d3.extent(rows.flatMap((d) => [d[WORKDAYS], d[FREE]])))
  .nice(6)
  .range([0, iw]);
const y = d3.scaleBand()
  .domain(rows.map((d) => d[BAND]))
  .range([0, ih])
  .padding(0.4);

// Vertical gridlines
g.selectAll(".vgrid")
  .data(x.ticks(6))
  .join("line")
  .attr("x1", (d) => x(d))
  .attr("x2", (d) => x(d))
  .attr("y1", 0)
  .attr("y2", ih)
  .attr("stroke", t.grid)
  .attr("stroke-width", 1);

// X-axis
const xAxisG = g.append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).ticks(6).tickSize(0).tickFormat(d3.format(".1f")));
xAxisG.select(".domain").attr("stroke", t.inkSoft);
xAxisG.selectAll(".tick text")
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .attr("dy", "1.3em");

// Y-axis (no domain line, categories self-label)
const yAxisG = g.append("g").call(d3.axisLeft(y).tickSize(0));
yAxisG.select(".domain").remove();
yAxisG.selectAll(".tick text")
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .attr("dx", "-0.6em");

// Connecting lines
g.selectAll(".dumbbell-line")
  .data(rows)
  .join("line")
  .attr("x1", (d) => x(d[WORKDAYS]))
  .attr("x2", (d) => x(d[FREE]))
  .attr("y1", (d) => y(d[BAND]) + y.bandwidth() / 2)
  .attr("y2", (d) => y(d[BAND]) + y.bandwidth() / 2)
  .attr("stroke", t.inkSoft)
  .attr("stroke-opacity", 0.6)
  .attr("stroke-width", 2.5);

// Start and end dots
const dotSeries = [{ key: WORKDAYS, color: t.palette[0] }, { key: FREE, color: t.palette[1] }];
for (const s of dotSeries) {
  g.selectAll(null)
    .data(rows)
    .join("circle")
    .attr("cx", (d) => x(d[s.key]))
    .attr("cy", (d) => y(d[BAND]) + y.bandwidth() / 2)
    .attr("r", 10)
    .attr("fill", s.color)
    .attr("stroke", t.pageBg)
    .attr("stroke-width", 2)
    .append("title")
    .text((d) => `${d[BAND]}\n${s.key}: ${d[s.key].toFixed(1)} h`);
}

// Difference labels
const deltaFmt = d3.format("+.1f");
g.selectAll(".delta-label")
  .data(rows)
  .join("text")
  .attr("x", iw + 14)
  .attr("y", (d) => y(d[BAND]) + y.bandwidth() / 2 + 5)
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .text((d) => deltaFmt(d[FREE] - d[WORKDAYS]) + " h");

// X-axis label
g.append("text")
  .attr("x", iw / 2)
  .attr("y", ih + 62)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "16px")
  .text("Sleep per night (hours)");

// Legend (horizontal, centered below the title)
const legendSpacing = 170;
const legendStartX = (width - dotSeries.length * legendSpacing) / 2;
const legendY = 72;
dotSeries.forEach((s, i) => {
  const lx = legendStartX + i * legendSpacing;
  svg.append("circle")
    .attr("cx", lx + 10).attr("cy", legendY)
    .attr("r", 10)
    .attr("fill", s.color)
    .attr("stroke", t.pageBg)
    .attr("stroke-width", 1.5);
  svg.append("text")
    .attr("x", lx + 26).attr("y", legendY + 5)
    .attr("fill", t.inkSoft)
    .style("font-size", "14px")
    .text(s.key);
});

// Title, font-size scaled for the long descriptive title
const title = "Sleep on Workdays and Free Days · dumbbell-basic · javascript · d3 · anyplot.ai";
const titleFontSize = title.length > 67 ? Math.round(22 * 67 / title.length) : 22;
svg.append("text")
  .attr("x", width / 2)
  .attr("y", 42)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", `${titleFontSize}px`)
  .style("font-weight", "600")
  .text(title);
