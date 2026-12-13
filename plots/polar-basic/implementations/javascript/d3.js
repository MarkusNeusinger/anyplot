// anyplot.ai
// polar-basic: Basic Polar Chart
// Library: d3 7.9.0 | JavaScript 22.23.1
// Quality: pending | Updated: 2026-07-25

//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Constants — the cycle is one day; spokes every 3 hours
const CYCLE = 24;
const SPOKE_STEP = 3;

// Columns: set these to your data's column names
const HOUR = "Hour of day"; // role: theta
const USE = "Energy use (kWh)"; // role: radius

// Data: household energy consumption by hour of day, a cyclical pattern
const consumption = [
  0.42, 0.38, 0.35, 0.33, 0.36, 0.48, 0.72, 1.15, 1.28, 0.95, 0.78, 0.71, 0.68,
  0.65, 0.62, 0.66, 0.74, 0.98, 1.42, 1.85, 1.76, 1.34, 0.89, 0.58,
];
const data = consumption.map((value, hour) => ({ [HOUR]: hour, [USE]: value }));

// Plot: reads only data and the constants above
const formatHour = d3.utcFormat("%-I%p");
const hourLabel = (h) => formatHour(new Date(Date.UTC(2000, 0, 1, h))).toLowerCase();

// Layout — circle centered in the square mount, room reserved for the title
// and the hour labels ringed just outside the plot circle
const margin = { top: 170, right: 110, bottom: 110, left: 110 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;
const cx = margin.left + iw / 2;
const cy = margin.top + ih / 2;
const outerRadius = Math.min(iw, ih) / 2 - 50;
const innerRadius = outerRadius * 0.13;

// Scales — angle 0 at top (12 o'clock), increasing clockwise through the day.
// A small inner-radius offset keeps low overnight values from the exact center.
const angle = (hour) => (hour / CYCLE) * 2 * Math.PI;
const radiusScale = d3
  .scaleLinear()
  .domain([0, d3.max(data, (d) => d[USE]) * 1.1])
  .range([innerRadius, outerRadius]);
const pointAt = (rad, r) => [r * Math.sin(rad), -r * Math.cos(rad)];
const anchorFor = (rad) => {
  const s = Math.sin(rad);
  return Math.abs(s) < 0.01 ? "middle" : s > 0 ? "start" : "end";
};
const baselineFor = (rad) => {
  const c = Math.cos(rad);
  return Math.abs(c) < 0.01 ? "middle" : c > 0 ? "hanging" : "auto";
};

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const plot = svg.append("g").attr("transform", `translate(${cx},${cy})`);

// Radial gradient — subtle depth cue, fill grows denser toward the outer edge
const gradient = svg
  .append("defs")
  .append("radialGradient")
  .attr("id", "areaFill")
  .attr("gradientUnits", "userSpaceOnUse")
  .attr("cx", cx)
  .attr("cy", cy)
  .attr("r", outerRadius);
gradient.append("stop").attr("offset", "0%").attr("stop-color", t.palette[0]).attr("stop-opacity", 0.05);
gradient.append("stop").attr("offset", "100%").attr("stop-color", t.palette[0]).attr("stop-opacity", 0.28);

// Radial gridlines (concentric circles) with value labels along the top spoke
const radiusTicks = radiusScale.ticks(4).filter((v) => v > 0);
plot
  .selectAll(".radial-grid")
  .data(radiusTicks)
  .join("circle")
  .attr("class", "radial-grid")
  .attr("r", (d) => radiusScale(d))
  .attr("fill", "none")
  .attr("stroke", t.grid)
  .attr("stroke-width", 1);

plot
  .selectAll(".radial-tick-label")
  .data(radiusTicks)
  .join("text")
  .attr("class", "radial-tick-label")
  .attr("x", 10)
  .attr("y", (d) => -radiusScale(d) - 6)
  .attr("fill", t.inkSoft)
  .style("font-size", "15px")
  .text((d, i) => (i === radiusTicks.length - 1 ? `${d.toFixed(1)} kWh` : d.toFixed(1)));

// Angular gridlines (spokes) every 3 hours, drawn from the inner-radius hole
// out to the rim, with hour labels ringed outside
const spokeHours = d3.range(0, CYCLE, SPOKE_STEP);
plot
  .selectAll(".angular-grid")
  .data(spokeHours)
  .join("line")
  .attr("class", "angular-grid")
  .attr("x1", (h) => pointAt(angle(h), innerRadius)[0])
  .attr("y1", (h) => pointAt(angle(h), innerRadius)[1])
  .attr("x2", (h) => pointAt(angle(h), outerRadius)[0])
  .attr("y2", (h) => pointAt(angle(h), outerRadius)[1])
  .attr("stroke", t.grid)
  .attr("stroke-width", 1);

plot
  .selectAll(".angular-label")
  .data(spokeHours)
  .join("text")
  .attr("class", "angular-label")
  .attr("x", (h) => pointAt(angle(h), outerRadius + 28)[0])
  .attr("y", (h) => pointAt(angle(h), outerRadius + 28)[1])
  .attr("text-anchor", (h) => anchorFor(angle(h)))
  .attr("dominant-baseline", (h) => baselineFor(angle(h)))
  .attr("fill", t.inkSoft)
  .style("font-size", "18px")
  .text(hourLabel);

// Marks — closed radial line with a gradient fill and marker dots
const known = data.filter((d) => d[USE] != null);
const radialLine = d3
  .lineRadial()
  .angle((d) => angle(d[HOUR]))
  .radius((d) => radiusScale(d[USE]))
  .curve(d3.curveLinearClosed);

plot
  .append("path")
  .datum(known)
  .attr("d", radialLine)
  .attr("fill", "url(#areaFill)")
  .attr("stroke", t.palette[0])
  .attr("stroke-width", 3);

plot
  .selectAll(".data-point")
  .data(known)
  .join("circle")
  .attr("class", "data-point")
  .attr("cx", (d) => pointAt(angle(d[HOUR]), radiusScale(d[USE]))[0])
  .attr("cy", (d) => pointAt(angle(d[HOUR]), radiusScale(d[USE]))[1])
  .attr("r", 6)
  .attr("fill", t.palette[0])
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 1.5);

// Title
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 64)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "26px")
  .style("font-weight", "600")
  .text("Household Energy Use by Hour · polar-basic · javascript · d3 · anyplot.ai");
