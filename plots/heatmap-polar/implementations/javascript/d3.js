// anyplot.ai
// heatmap-polar: Polar Heatmap for Cyclic Two-Dimensional Data
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const HOUR = "Hour of day";  // role: angular
const DAY = "Day of week";  // role: radial
const VISITS = "Visits";  // role: value

const formatHour = (h) => `${h % 12 === 0 ? 12 : h % 12}${h < 12 ? "am" : "pm"}`;

// Data: hourly website visits by day of week (Mon innermost ring, Sun outermost)
// Tiny fixed-seed LCG for reproducible jitter; Math.random() is not seedable.
let seed = 42;
const lcg = () => {
  seed = (seed * 1103515245 + 12345) & 0x7fffffff;
  return seed / 0x7fffffff;
};
const bump = (h, mu, sd) => Math.exp(-((h - mu) ** 2) / (2 * sd ** 2));
const data = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"].flatMap((day, i) =>
  d3.range(24).map((hour) => {
    const weekend = i >= 5;
    const shape = weekend ? bump(hour, 14, 5) : bump(hour, 9, 2.5) * 0.9 + bump(hour, 20, 3);
    const visits = Math.round(shape * (weekend ? 0.55 : 1) * 820 + lcg() * 60 + 20);
    return { [HOUR]: hour, [DAY]: day, [VISITS]: visits };
  })
);

// Plot: reads only data and the constants above
const days = Array.from(new Set(data.map((d) => d[DAY])));
const hours = Array.from(new Set(data.map((d) => d[HOUR]))).sort((a, b) => a - b);
const hourIndex = new Map(hours.map((h, i) => [h, i]));
const dayIndex = new Map(days.map((day, i) => [day, i]));
const rows = data.filter((d) => d[VISITS] != null);
const [minVisits, maxVisits] = d3.extent(rows, (d) => d[VISITS]);

const angle = d3.scaleLinear().domain([0, hours.length]).range([0, 2 * Math.PI]);
const color = d3
  .scaleLinear()
  .domain(t.seqFields.map(([p]) => minVisits + p * (maxVisits - minVisits)))
  .range(t.seqFields.map(([, c]) => c))
  .clamp(true);

const cx = width / 2;
const cy = height / 2 - 40;
const outerRadius = Math.min(width, height) / 2 - 190;
const innerRadius0 = 90;
const ringWidth = (outerRadius - innerRadius0) / days.length;
const ringInner = (dayIndex) => innerRadius0 + dayIndex * ringWidth;
const ringOuter = (dayIndex) => innerRadius0 + (dayIndex + 1) * ringWidth;

// --- SVG mount -----------------------------------------------------------------
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${cx},${cy})`);

// --- Cells (arc wedges) --------------------------------------------------------
const arc = d3
  .arc()
  .startAngle((d) => angle(hourIndex.get(d[HOUR])))
  .endAngle((d) => angle(hourIndex.get(d[HOUR]) + 1))
  .innerRadius((d) => ringInner(dayIndex.get(d[DAY])))
  .outerRadius((d) => ringOuter(dayIndex.get(d[DAY])));

g.selectAll("path.cell")
  .data(rows)
  .join("path")
  .attr("class", "cell")
  .attr("d", arc)
  .attr("fill", (d) => color(d[VISITS]))
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 1.5);

// --- Angular axis: labels + spokes at readable hour intervals -----------------
const majorHours = [0, 1, 2, 3].map((q) => (q * hours.length) / 4);

g.selectAll("line.spoke")
  .data(majorHours)
  .join("line")
  .attr("class", "spoke")
  .attr("x1", (h) => Math.sin(angle(h)) * innerRadius0)
  .attr("y1", (h) => -Math.cos(angle(h)) * innerRadius0)
  .attr("x2", (h) => Math.sin(angle(h)) * outerRadius)
  .attr("y2", (h) => -Math.cos(angle(h)) * outerRadius)
  .attr("stroke", t.grid)
  .attr("stroke-width", 1);

g.selectAll("text.hour-label")
  .data(majorHours)
  .join("text")
  .attr("class", "hour-label")
  .attr("x", (h) => Math.sin(angle(h)) * (outerRadius + 34))
  .attr("y", (h) => -Math.cos(angle(h)) * (outerRadius + 34))
  .attr("text-anchor", "middle")
  .attr("dominant-baseline", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "18px")
  .text((h) => formatHour(hours[h]));

// --- Radial axis: day labels along an empty 45-degree spoke -------------------
const labelAngle = angle(hours.length / 8);
g.selectAll("text.day-label")
  .data(days)
  .join("text")
  .attr("class", "day-label")
  .attr("x", (d, i) => Math.sin(labelAngle) * (ringInner(i) + ringWidth / 2))
  .attr("y", (d, i) => -Math.cos(labelAngle) * (ringInner(i) + ringWidth / 2))
  .attr("text-anchor", "middle")
  .attr("dominant-baseline", "middle")
  .style("font-size", "15px")
  .style("font-weight", "600")
  .style("paint-order", "stroke")
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 4)
  .attr("stroke-linejoin", "round")
  .attr("fill", t.ink)
  .text((d) => d);

// --- Peak-cell highlight & story annotation ------------------------------------
// Calls out the single highest-traffic cell so the chart states its insight
// (morning-commute/evening-peak pattern) instead of relying on color alone.
const peak = rows.reduce((best, d) => (d[VISITS] > best[VISITS] ? d : best), rows[0]);
const peakHourIdx = hourIndex.get(peak[HOUR]);
const peakDayIdx = dayIndex.get(peak[DAY]);
const peakMidAngle = angle(peakHourIdx + 0.5);
const peakOuterR = ringOuter(peakDayIdx);
const peakPoint = {
  x: Math.sin(peakMidAngle) * peakOuterR,
  y: -Math.cos(peakMidAngle) * peakOuterR,
};
const peakLabelX = -outerRadius - 40;
const peakLabelY = -outerRadius * 0.65;

g.append("path")
  .attr("d", arc(peak))
  .attr("fill", "none")
  .attr("stroke", t.ink)
  .attr("stroke-width", 3);

g.append("line")
  .attr("x1", peakPoint.x)
  .attr("y1", peakPoint.y)
  .attr("x2", peakLabelX + 120)
  .attr("y2", peakLabelY + 34)
  .attr("stroke", t.ink)
  .attr("stroke-width", 1.25);

g.append("circle")
  .attr("cx", peakPoint.x)
  .attr("cy", peakPoint.y)
  .attr("r", 4.5)
  .attr("fill", t.ink);

const peakLabel = g.append("text").attr("text-anchor", "start");
peakLabel
  .append("tspan")
  .attr("x", peakLabelX)
  .attr("y", peakLabelY)
  .style("font-size", "16px")
  .style("font-weight", "700")
  .attr("fill", t.ink)
  .text("Peak traffic");
peakLabel
  .append("tspan")
  .attr("x", peakLabelX)
  .attr("dy", "1.3em")
  .style("font-size", "14px")
  .attr("fill", t.inkSoft)
  .text(`${peak[DAY]} ${formatHour(peak[HOUR])} · ${peak[VISITS]} ${VISITS.toLowerCase()}`);

// --- Title ---------------------------------------------------------------------
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 50)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "26px")
  .style("font-weight", "600")
  .text("heatmap-polar · javascript · d3 · anyplot.ai");

// --- Legend: sequential colorbar -------------------------------------------
const legendWidth = 420;
const legendHeight = 18;
const legendX = width / 2 - legendWidth / 2;
const legendY = height - 110;

const gradient = svg
  .append("defs")
  .append("linearGradient")
  .attr("id", "imprint-seq-gradient")
  .attr("x1", "0%")
  .attr("x2", "100%")
  .attr("y1", "0%")
  .attr("y2", "0%");

d3.range(0, 1.01, 0.1).forEach((stop) => {
  gradient
    .append("stop")
    .attr("offset", `${stop * 100}%`)
    .attr("stop-color", color(minVisits + stop * (maxVisits - minVisits)));
});

svg
  .append("rect")
  .attr("x", legendX)
  .attr("y", legendY)
  .attr("width", legendWidth)
  .attr("height", legendHeight)
  .attr("rx", legendHeight / 2)
  .attr("ry", legendHeight / 2)
  .attr("fill", "url(#imprint-seq-gradient)")
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 1);

// Intermediate tick marks give the colorbar a graduated feel beyond bare min/max
svg
  .selectAll("line.legend-tick")
  .data([0.25, 0.5, 0.75])
  .join("line")
  .attr("class", "legend-tick")
  .attr("x1", (frac) => legendX + frac * legendWidth)
  .attr("x2", (frac) => legendX + frac * legendWidth)
  .attr("y1", legendY + legendHeight)
  .attr("y2", legendY + legendHeight + 6)
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 1);

svg
  .selectAll("text.legend-tick-label")
  .data([0.25, 0.5, 0.75])
  .join("text")
  .attr("class", "legend-tick-label")
  .attr("x", (frac) => legendX + frac * legendWidth)
  .attr("y", legendY + legendHeight + 26)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .text((frac) => Math.round(minVisits + frac * (maxVisits - minVisits)));

svg
  .append("text")
  .attr("x", legendX)
  .attr("y", legendY - 12)
  .attr("text-anchor", "start")
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .text(`${Math.round(minVisits)} ${VISITS.toLowerCase()}`);

svg
  .append("text")
  .attr("x", legendX + legendWidth)
  .attr("y", legendY - 12)
  .attr("text-anchor", "end")
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .text(`${Math.round(maxVisits)} ${VISITS.toLowerCase()}`);

svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", legendY + legendHeight + 56)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .text(`Hourly website ${VISITS.toLowerCase()} by ${DAY.toLowerCase()}`);
