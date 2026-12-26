// anyplot.ai
// polar-basic: Basic Polar Chart
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Constants — spokes every 30°
const SPOKE_STEP = 30;

// Columns: set these to your data's column names
const ANGLE = "True wind angle (°)"; // role: theta
const SPEED = "Boat speed (knots)"; // role: radius

// Data: boat speed of an invented sailing boat in 12 knots of wind, one reading
// every 10° from 40° (closest to the wind it can sail) to 180° (straight downwind)
const speeds = [5.3, 6.0, 6.6, 7.0, 7.3, 7.5, 7.6, 7.7, 7.6, 7.4, 7.0, 6.5, 6.0, 5.4, 5.0];
const data = speeds.map((speed, i) => ({ [ANGLE]: 40 + i * 10, [SPEED]: speed }));

// Plot: reads only data and the constants above
// The angle runs clockwise from the top; a table that stays within 180° gets the
// right half circle, a table beyond 180° gets the full circle.
const known = data.filter((d) => d[ANGLE] != null && d[SPEED] != null);
const span = d3.max(known, (d) => d[ANGLE]) > 180 ? 360 : 180;
const rad = (deg) => (deg * Math.PI) / 180;

// Layout — the circle's center sits on the vertical edge of the half circle; the
// drawing is shifted so the half circle is centered on the canvas
const outerRadius = Math.min(440, width / 2 - 90);
const cx = span === 180 ? width / 2 - outerRadius / 2 : width / 2;
const cy = 640;

// Zero stands in the center: twice the speed lies twice as far out
// Rings: a round step from the data's range (2 knots for the sample, four rings)
const ringStep = d3.tickStep(0, d3.max(known, (d) => d[SPEED]), 4);
const topValue = Math.ceil(d3.max(known, (d) => d[SPEED]) / ringStep) * ringStep;
const radiusScale = d3.scaleLinear().domain([0, topValue]).range([0, outerRadius]);
const pointAt = (deg, r) => [r * Math.sin(rad(deg)), -r * Math.cos(rad(deg))];
const anchorFor = (deg) => {
  const s = Math.sin(rad(deg));
  return Math.abs(s) < 0.01 ? "middle" : s > 0 ? "start" : "end";
};
const baselineFor = (deg) => {
  const c = Math.cos(rad(deg));
  return Math.abs(c) < 0.01 ? "middle" : c > 0 ? "hanging" : "auto";
};

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const plot = svg.append("g").attr("transform", `translate(${cx},${cy})`);

// Rings: arcs from 0° to the end of the span, with their numbers just left of the upright edge
const rings = d3.range(1, Math.round(topValue / ringStep) + 1).map((i) => i * ringStep);
const ringPath = d3
  .lineRadial()
  .angle((deg) => rad(deg))
  .radius((r) => r);
plot
  .selectAll(".radial-grid")
  .data(rings)
  .join("path")
  .attr("class", "radial-grid")
  .attr("d", (v) => ringPath.radius(radiusScale(v))(d3.range(0, span + 1)))
  .attr("fill", "none")
  .attr("stroke", t.grid)
  .attr("stroke-width", 1.5);

plot
  .selectAll(".radial-tick-label")
  .data(rings)
  .join("text")
  .attr("class", "radial-tick-label")
  .attr("x", -10)
  .attr("y", (v) => -radiusScale(v) + 6)
  .attr("text-anchor", "end")
  .attr("fill", t.inkSoft)
  .style("font-size", "17px")
  .text((v) => v);

// Spokes every 30°, with the angle labels outside the rim
const spokes = d3.range(0, span + 1, SPOKE_STEP);
plot
  .selectAll(".angular-grid")
  .data(spokes)
  .join("line")
  .attr("class", "angular-grid")
  .attr("x1", 0)
  .attr("y1", 0)
  .attr("x2", (deg) => pointAt(deg, outerRadius)[0])
  .attr("y2", (deg) => pointAt(deg, outerRadius)[1])
  .attr("stroke", t.grid)
  .attr("stroke-width", 1.5);

plot
  .selectAll(".angular-label")
  .data(spokes)
  .join("text")
  .attr("class", "angular-label")
  .attr("x", (deg) => pointAt(deg, outerRadius + 36)[0])
  .attr("y", (deg) => pointAt(deg, outerRadius + 36)[1])
  .attr("text-anchor", anchorFor)
  .attr("dominant-baseline", baselineFor)
  .attr("fill", t.inkSoft)
  .style("font-size", "20px")
  .text((deg) => `${deg}°`);

// Marks — one open line in angle order, with a marker and a hover label per reading
const ordered = [...known].sort((a, b) => a[ANGLE] - b[ANGLE]);
const radialLine = d3
  .lineRadial()
  .angle((d) => rad(d[ANGLE]))
  .radius((d) => radiusScale(d[SPEED]))
  .curve(d3.curveLinear);

plot
  .append("path")
  .datum(ordered)
  .attr("d", radialLine)
  .attr("fill", "none")
  .attr("stroke", t.palette[0])
  .attr("stroke-width", 4)
  .attr("stroke-linejoin", "round");

plot
  .selectAll(".data-point")
  .data(ordered)
  .join("circle")
  .attr("class", "data-point")
  .attr("cx", (d) => pointAt(d[ANGLE], radiusScale(d[SPEED]))[0])
  .attr("cy", (d) => pointAt(d[ANGLE], radiusScale(d[SPEED]))[1])
  .attr("r", 8)
  .attr("fill", t.palette[0])
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 2)
  .append("title")
  .text((d) => `${d[ANGLE]}°: ${d[SPEED]} knots`);

// Angle axis title, centered under the drawing
svg
  .append("text")
  .attr("x", span === 180 ? cx + outerRadius / 2 : cx)
  .attr("y", cy + outerRadius + 90)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .text(ANGLE);

// Title and subtitle
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 60)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "28px")
  .style("font-weight", "600")
  .text("Sailing Speed by Wind Angle · polar-basic · javascript · d3 · anyplot.ai");

svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 104)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "22px")
  .text("Boat speed (knots) in 12 knots of wind, 0° = into the wind");
