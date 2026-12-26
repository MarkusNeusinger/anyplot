// anyplot.ai
// rose-basic: Basic Rose Chart
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const MONTH = "Month";  // role: category
const LAMBS = "Lambs born";  // role: value

// Data: replace this block with your own records, one object per row
// Lambs born per month on an invented farm region, first row at 12 o'clock
const data = [
  { [MONTH]: "Jan", [LAMBS]: 85 },
  { [MONTH]: "Feb", [LAMBS]: 205 },
  { [MONTH]: "Mar", [LAMBS]: 485 },
  { [MONTH]: "Apr", [LAMBS]: 430 },
  { [MONTH]: "May", [LAMBS]: 170 },
  { [MONTH]: "Jun", [LAMBS]: 60 },
  { [MONTH]: "Jul", [LAMBS]: 25 },
  { [MONTH]: "Aug", [LAMBS]: 15 },
  { [MONTH]: "Sep", [LAMBS]: 15 },
  { [MONTH]: "Oct", [LAMBS]: 20 },
  { [MONTH]: "Nov", [LAMBS]: 30 },
  { [MONTH]: "Dec", [LAMBS]: 50 },
];

// Plot: reads only data and the constants above
const cx = width / 2;
const cy = height / 2 + 20;
const maxRadius = width * 0.4; // outer ring spans 80% of the canvas width

// Scales
const rows = data.filter((d) => d[LAMBS] != null);
const angleStep = (2 * Math.PI) / data.length;
const maxLambs = d3.max(rows, (d) => d[LAMBS]);
const radius = d3.scaleLinear().domain([0, maxLambs]).nice().range([0, maxRadius]);

const angles = data.map((d, i) => ({
  row: d,
  centerAngle: i * angleStep,
  startAngle: i * angleStep - angleStep / 2,
  endAngle: i * angleStep + angleStep / 2,
}));

// --- SVG mount --------------------------------------------------------------------
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const plot = svg.append("g").attr("transform", `translate(${cx},${cy})`);

// --- Radial gridlines (aid value estimation) ---------------------------------------
const gridTicks = radius.ticks(5).filter((v) => v > 0);

plot
  .selectAll("circle.grid-ring")
  .data(gridTicks)
  .join("circle")
  .attr("class", "grid-ring")
  .attr("r", (d) => radius(d))
  .attr("fill", "none")
  .attr("stroke", t.grid)
  .attr("stroke-width", 1.5);

// Ring numbers sit beside July's line, just inside their rings, where the short
// summer wedges leave the page clear.
plot
  .selectAll("text.grid-label")
  .data(gridTicks)
  .join("text")
  .attr("class", "grid-label")
  .attr("x", 8)
  .attr("y", (d) => radius(d) - 8)
  .attr("fill", t.inkSoft)
  .style("font-size", "18px")
  .text((d) => d);

// --- Wedges (radius proportional to value) --------------------------------------------
const wedge = d3
  .arc()
  .innerRadius(0)
  .outerRadius((d) => radius(d.row[LAMBS]))
  .startAngle((d) => d.startAngle)
  .endAngle((d) => d.endAngle);

// Hover tooltip: hidden until the pointer is on a wedge
const tooltip = d3
  .select("body")
  .append("div")
  .style("position", "fixed")
  .style("display", "none")
  .style("pointer-events", "none")
  .style("padding", "6px 10px")
  .style("border-radius", "4px")
  .style("font-size", "14px")
  .style("background", t.elevatedBg)
  .style("color", t.ink)
  .style("border", `1px solid ${t.grid}`);

plot
  .selectAll("path.wedge")
  .data(angles.filter((d) => d.row[LAMBS] != null))
  .join("path")
  .attr("class", "wedge")
  .attr("d", wedge)
  .attr("fill", t.palette[0])
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 2)
  .on("mousemove", (event, d) => {
    tooltip
      .style("display", "block")
      .style("left", `${event.clientX + 14}px`)
      .style("top", `${event.clientY + 14}px`)
      .text(`${d.row[MONTH]}: ${d.row[LAMBS]} lambs`);
  })
  .on("mouseleave", () => tooltip.style("display", "none"));

// --- Month labels -----------------------------------------------------------------
const labelRadius = maxRadius + 34;

plot
  .selectAll("text.month-label")
  .data(angles)
  .join("text")
  .attr("class", "month-label")
  .attr("x", (d) => labelRadius * Math.sin(d.centerAngle))
  .attr("y", (d) => -labelRadius * Math.cos(d.centerAngle) + 6)
  .attr("text-anchor", (d) => {
    const s = Math.sin(d.centerAngle);
    if (s > 0.15) return "start";
    if (s < -0.15) return "end";
    return "middle";
  })
  .attr("fill", t.inkSoft)
  .style("font-size", "20px")
  .text((d) => d.row[MONTH]);

// --- Title --------------------------------------------------------------------------
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 48)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "26px")
  .style("font-weight", "600")
  .text("Lambs Born by Month · rose-basic · javascript · d3 · anyplot.ai");
