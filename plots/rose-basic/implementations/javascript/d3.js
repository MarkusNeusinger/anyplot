// anyplot.ai
// rose-basic: Basic Rose Chart
// Library: d3 7.9.0 | JavaScript 22.23.1
// Quality: pending | Created: 2026-07-25
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const MONTH = "Month";  // role: category
const RAINFALL = "Rainfall (mm)";  // role: value

// Data: replace this block with your own records, one object per row
// Monthly rainfall for a temperate coastal city (mm), first row at 12 o'clock
const data = [
  { [MONTH]: "Jan", [RAINFALL]: 142 },
  { [MONTH]: "Feb", [RAINFALL]: 118 },
  { [MONTH]: "Mar", [RAINFALL]: 98 },
  { [MONTH]: "Apr", [RAINFALL]: 68 },
  { [MONTH]: "May", [RAINFALL]: 47 },
  { [MONTH]: "Jun", [RAINFALL]: 38 },
  { [MONTH]: "Jul", [RAINFALL]: 19 },
  { [MONTH]: "Aug", [RAINFALL]: 24 },
  { [MONTH]: "Sep", [RAINFALL]: 52 },
  { [MONTH]: "Oct", [RAINFALL]: 96 },
  { [MONTH]: "Nov", [RAINFALL]: 151 },
  { [MONTH]: "Dec", [RAINFALL]: 158 },
];

// Plot: reads only data and the constants above
const marginTop = 110;
const cx = width / 2;
const cy = marginTop + (height - marginTop) / 2;
const maxRadius = Math.min(width, height - marginTop) / 2 - 110;

// Scales
const rows = data.filter((d) => d[RAINFALL] != null);
const angleStep = (2 * Math.PI) / data.length;
const wedgeAngle = angleStep * 0.82;
const maxRainfall = d3.max(rows, (d) => d[RAINFALL]);
const radius = d3.scaleLinear().domain([0, maxRainfall]).nice().range([0, maxRadius]);

const angles = data.map((d, i) => ({
  row: d,
  centerAngle: i * angleStep,
  startAngle: i * angleStep - wedgeAngle / 2,
  endAngle: i * angleStep + wedgeAngle / 2,
}));

// --- SVG mount --------------------------------------------------------------------
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const plot = svg.append("g").attr("transform", `translate(${cx},${cy})`);

// --- Radial gridlines (aid value estimation) ---------------------------------------
const gridTicks = radius.ticks(4).filter((v) => v > 0);

plot
  .selectAll("circle.grid-ring")
  .data(gridTicks)
  .join("circle")
  .attr("class", "grid-ring")
  .attr("r", (d) => radius(d))
  .attr("fill", "none")
  .attr("stroke", t.grid)
  .attr("stroke-width", 1.5);

// Placed along the bottom (Jul) spoke, where the shortest wedges leave the
// rings clear — every other spoke direction is crossed by a tall wedge.
plot
  .selectAll("text.grid-label")
  .data(gridTicks)
  .join("text")
  .attr("class", "grid-label")
  .attr("x", 8)
  .attr("y", (d) => radius(d) - 8)
  .attr("fill", t.inkSoft)
  .style("font-size", "16px")
  .text((d) => `${d} mm`);

// --- Wedges (radius proportional to value) --------------------------------------------
const wedge = d3
  .arc()
  .innerRadius(0)
  .outerRadius((d) => radius(d.row[RAINFALL]))
  .startAngle((d) => d.startAngle)
  .endAngle((d) => d.endAngle);

plot
  .selectAll("path.wedge")
  .data(angles.filter((d) => d.row[RAINFALL] != null))
  .join("path")
  .attr("class", "wedge")
  .attr("d", wedge)
  .attr("fill", t.palette[0])
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 2);

// --- Month labels -----------------------------------------------------------------
const labelRadius = maxRadius + 46;

plot
  .selectAll("text.month-label")
  .data(angles)
  .join("text")
  .attr("class", "month-label")
  .attr("x", (d) => labelRadius * Math.sin(d.centerAngle))
  .attr("y", (d) => -labelRadius * Math.cos(d.centerAngle) + 5)
  .attr("text-anchor", (d) => {
    const s = Math.sin(d.centerAngle);
    if (s > 0.15) return "start";
    if (s < -0.15) return "end";
    return "middle";
  })
  .attr("fill", t.inkSoft)
  .style("font-size", "16px")
  .text((d) => d.row[MONTH]);

// --- Title --------------------------------------------------------------------------
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 52)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "26px")
  .style("font-weight", "600")
  .text("rose-basic · javascript · d3 · anyplot.ai");
