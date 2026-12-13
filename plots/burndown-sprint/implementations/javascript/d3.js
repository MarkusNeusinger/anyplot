// anyplot.ai
// burndown-sprint: Agile Sprint Burndown Chart
// Library: d3 7.9.0 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-14

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 98, right: 165, bottom: 85, left: 92 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const DAY = "Day";  // role: day
const REMAINING = "Remaining story points";  // role: remaining
const IDEAL = "Ideal story points";  // role: ideal
const SCOPE_CHANGE = "Scope change (story points)";  // role: scope_change

// Data: 10-working-day sprint Jun 1-12 2026 (weekend Jun 6-7), 40 points committed, +8 added on Jun 4
const data = [
  { [DAY]: "2026-06-01", [REMAINING]: 40, [IDEAL]: 40.0, [SCOPE_CHANGE]: null },
  { [DAY]: "2026-06-02", [REMAINING]: 34, [IDEAL]: 36.4, [SCOPE_CHANGE]: null },
  { [DAY]: "2026-06-03", [REMAINING]: 28, [IDEAL]: 32.7, [SCOPE_CHANGE]: null },
  { [DAY]: "2026-06-04", [REMAINING]: 31, [IDEAL]: 29.1, [SCOPE_CHANGE]: 8 },
  { [DAY]: "2026-06-05", [REMAINING]: 25, [IDEAL]: 25.5, [SCOPE_CHANGE]: null },
  { [DAY]: "2026-06-08", [REMAINING]: 17, [IDEAL]: 16.4, [SCOPE_CHANGE]: null },
  { [DAY]: "2026-06-09", [REMAINING]: 11, [IDEAL]: 12.7, [SCOPE_CHANGE]: null },
  { [DAY]: "2026-06-10", [REMAINING]: 6, [IDEAL]: 9.1, [SCOPE_CHANGE]: null },
  { [DAY]: "2026-06-11", [REMAINING]: 2, [IDEAL]: 5.5, [SCOPE_CHANGE]: null },
  { [DAY]: "2026-06-12", [REMAINING]: 0, [IDEAL]: 0.0, [SCOPE_CHANGE]: null },
];

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[DAY] != null).map((d) => ({ ...d, date: new Date(d[DAY]) }));
const firstDay = rows[0].date;
const lastDay = rows[rows.length - 1].date;
const dayMs = 86400000;
const fmtDay = d3.utcFormat("%b %-d");
const scopeRows = rows.filter((d) => d[SCOPE_CHANGE] != null);
const idealLine = [rows[0], rows[rows.length - 1]].map((d) => ({ date: d.date, value: rows[0][REMAINING] * (lastDay - d.date) / (lastDay - firstDay) }));

// --- SVG mount ---
const svg = d3.select("#container").append("svg")
  .attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// --- Scales ---
const x = d3.scaleUtc()
  .domain([firstDay, lastDay])
  .range([0, iw]);
const yMax = d3.max(rows, (d) => Math.max(d[REMAINING], d[IDEAL])) * 1.2;
const y = d3.scaleLinear()
  .domain([0, yMax])
  .range([ih, 0]);

// --- Weekend band ---
const isLight = window.ANYPLOT_THEME === "light";
const weekendDays = d3.utcDays(firstDay, new Date(+lastDay + dayMs)).filter((d) => d.getUTCDay() % 6 === 0);
const weekendBands = [];
for (const d of weekendDays) {
  const last = weekendBands[weekendBands.length - 1];
  if (last && +last[1] === +d) last[1] = new Date(+d + dayMs);
  else weekendBands.push([d, new Date(+d + dayMs)]);
}
for (const [start, end] of weekendBands) {
  g.append("rect")
    .attr("x", x(start))
    .attr("y", 0)
    .attr("width", x(end) - x(start))
    .attr("height", ih)
    .attr("fill", isLight ? "rgba(0,0,0,0.045)" : "rgba(255,255,255,0.07)");

  g.append("text")
    .attr("x", (x(start) + x(end)) / 2)
    .attr("y", y(yMax / 6))
    .attr("text-anchor", "middle")
    .attr("fill", t.inkSoft)
    .style("font-size", "14px")
    .text("Weekend");
}

// --- Horizontal gridlines ---
g.append("g")
  .call(d3.axisLeft(y).tickSize(-iw).tickFormat("").ticks(6))
  .call(ax => ax.select(".domain").remove())
  .call(ax => ax.selectAll("line")
    .attr("stroke", t.grid)
    .attr("stroke-width", 1));

// --- Ideal burndown line (dashed, muted) ---
g.append("path")
  .datum(idealLine)
  .attr("fill", "none")
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 2.5)
  .attr("stroke-dasharray", "10,7")
  .attr("d", d3.line().x(d => x(d.date)).y(d => y(d.value)));

// --- Actual remaining (step-after curve, brand green) ---
g.append("path")
  .datum(rows.filter((d) => d[REMAINING] != null))
  .attr("fill", "none")
  .attr("stroke", t.palette[0])
  .attr("stroke-width", 3.5)
  .attr("d", d3.line()
    .x(d => x(d.date))
    .y(d => y(d[REMAINING]))
    .curve(d3.curveStepAfter));

// Data point markers
g.selectAll(".dot")
  .data(rows.filter((d) => d[REMAINING] != null))
  .join("circle")
  .attr("class", "dot")
  .attr("cx", d => x(d.date))
  .attr("cy", d => y(d[REMAINING]))
  .attr("r", 5)
  .attr("fill", t.palette[0])
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 2.5);

// --- Scope change marker (matte red vertical dashed line + D3 triangle tip) ---
for (const s of scopeRows) {
  g.append("line")
    .attr("x1", x(s.date)).attr("x2", x(s.date))
    .attr("y1", 0).attr("y2", ih)
    .attr("stroke", t.palette[4])
    .attr("stroke-width", 2)
    .attr("stroke-dasharray", "6,4");

  // Triangle arrowhead at the top of the line (pointing down = event occurred here)
  g.append("path")
    .attr("d", d3.symbol().type(d3.symbolTriangle).size(80)())
    .attr("transform", `translate(${x(s.date)}, 8) rotate(180)`)
    .attr("fill", t.palette[4]);

  g.append("text")
    .attr("x", x(s.date) + 8).attr("y", y(yMax * 0.92))
    .attr("fill", t.palette[4])
    .style("font-size", "14px")
    .style("font-weight", "600")
    .text(`${s[SCOPE_CHANGE] > 0 ? "+" : ""}${s[SCOPE_CHANGE]} pts ${s[SCOPE_CHANGE] > 0 ? "added" : "removed"}`);
}

// --- X axis ---
const xAxis = g.append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(
    d3.axisBottom(x)
      .tickValues(rows.map(d => d.date))
      .tickFormat(fmtDay)
  );
xAxis.selectAll("text")
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .attr("transform", "rotate(-35)")
  .attr("text-anchor", "end")
  .attr("dx", "-0.4em")
  .attr("dy", "0.2em");
xAxis.selectAll("line").attr("stroke", t.grid);
xAxis.select(".domain").attr("stroke", t.inkSoft);

// --- Y axis ---
const yAxis = g.append("g")
  .call(d3.axisLeft(y).ticks(6));
yAxis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
yAxis.selectAll("line").attr("stroke", t.grid);
yAxis.select(".domain").attr("stroke", t.inkSoft);

// --- Axis labels ---
svg.append("text")
  .attr("x", margin.left + iw / 2)
  .attr("y", height - 10)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "15px")
  .text("Sprint day");

svg.append("text")
  .attr("transform", `translate(20,${margin.top + ih / 2}) rotate(-90)`)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "15px")
  .text(REMAINING);

// --- Legend (top-right of plot area) ---
const lx = iw - 210;
const ly = 8;

// Elevated-bg legend frame
g.append("rect")
  .attr("x", lx - 10).attr("y", ly - 10)
  .attr("width", 220).attr("height", 92)
  .attr("rx", 4)
  .attr("fill", t.elevatedBg)
  .attr("stroke", t.grid)
  .attr("stroke-width", 1);

g.append("line")
  .attr("x1", lx).attr("y1", ly + 8).attr("x2", lx + 40).attr("y2", ly + 8)
  .attr("stroke", t.palette[0]).attr("stroke-width", 3.5);
g.append("circle")
  .attr("cx", lx + 20).attr("cy", ly + 8).attr("r", 4)
  .attr("fill", t.palette[0]).attr("stroke", t.pageBg).attr("stroke-width", 2);
g.append("text")
  .attr("x", lx + 48).attr("y", ly + 13)
  .attr("fill", t.ink).style("font-size", "14px").text("Actual remaining");

g.append("line")
  .attr("x1", lx).attr("y1", ly + 36).attr("x2", lx + 40).attr("y2", ly + 36)
  .attr("stroke", t.inkSoft).attr("stroke-width", 2.5).attr("stroke-dasharray", "10,7");
g.append("text")
  .attr("x", lx + 48).attr("y", ly + 41)
  .attr("fill", t.ink).style("font-size", "14px").text("Ideal burndown");

g.append("line")
  .attr("x1", lx).attr("y1", ly + 63).attr("x2", lx + 40).attr("y2", ly + 63)
  .attr("stroke", t.palette[4]).attr("stroke-width", 2).attr("stroke-dasharray", "6,4");
g.append("text")
  .attr("x", lx + 48).attr("y", ly + 68)
  .attr("fill", t.ink).style("font-size", "14px").text("Scope change");

// --- Title and subtitle ---
svg.append("text")
  .attr("x", width / 2).attr("y", 48)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("burndown-sprint · javascript · d3 · anyplot.ai");

svg.append("text")
  .attr("x", width / 2).attr("y", 72)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .text(`Below ideal = ahead of schedule · 10-day sprint, ${fmtDay(firstDay)}–${fmtDay(lastDay)} ${firstDay.getUTCFullYear()}`);
