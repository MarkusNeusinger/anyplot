// anyplot.ai
// polar-scatter: Polar Scatter Plot
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const THETA = "Wind direction (°)"; // role: theta
const RADIUS = "Wind speed (m/s)"; // role: radius
const PERIOD = "Time of day"; // role: category
const GUST = "Outlier gust"; // role: extra

// Data: replace this block with your own records, one object per row
const data = (() => {
  let seed = 42;
  const rand = () => {
    seed = (seed * 1103515245 + 12345) & 0x7fffffff;
    return seed / 0x7fffffff;
  };
  // roughly bell-shaped in [-1, 1]
  const noise = () => (rand() + rand() + rand() - 1.5) / 1.5;
  const config = [
    { category: "morning", angle: 65, angleSpread: 38, speedBase: 8, speedSpread: 4 },
    { category: "afternoon", angle: 205, angleSpread: 34, speedBase: 15, speedSpread: 5 },
    { category: "evening", angle: 245, angleSpread: 30, speedBase: 10, speedSpread: 4 },
    { category: "night", angle: 350, angleSpread: 42, speedBase: 5, speedSpread: 3 },
  ];
  const rows = [];
  for (const cfg of config) {
    for (let i = 0; i < 30; i++) {
      const isOutlier = i % 10 === 9; // every 10th observation is a gust
      const spreadMul = isOutlier ? 1.7 : 1;
      rows.push({
        [THETA]: (cfg.angle + noise() * cfg.angleSpread * spreadMul + 360) % 360,
        [RADIUS]: Math.max(0.5, cfg.speedBase + noise() * cfg.speedSpread * spreadMul),
        [PERIOD]: cfg.category,
        [GUST]: isOutlier,
      });
    }
  }
  return rows;
})();

// Plot: reads only data and the constants above
const categories = [...new Set(data.map((d) => d[PERIOD]).filter((c) => c != null))];
const color = d3.scaleOrdinal().domain(categories).range(t.palette);

// --- Layout -------------------------------------------------------------
const margin = { top: 130, bottom: 110, left: 100, right: 100 };
const availableWidth = width - margin.left - margin.right;
const availableHeight = height - margin.top - margin.bottom;
const plotRadius = Math.min(availableWidth, availableHeight) / 2 - 40;
const cx = margin.left + availableWidth / 2;
const cy = margin.top + availableHeight / 2;

// A nice domain keeps the four rings on round values (5, 10, 15, 20 m/s)
const radialScale = d3
  .scaleLinear()
  .domain([0, d3.max(data, (d) => d[RADIUS])])
  .nice(4)
  .range([0, plotRadius]);
const domainMax = radialScale.domain()[1];
const radialTicks = radialScale.ticks(4).filter((v) => v > 0);
const markerRadius = d3.scaleLinear().domain([0, domainMax]).range([5, 10]).clamp(true);

// d3.pointRadial takes radians (clockwise from north); the plot group sits at the center
const toXY = (thetaDeg, r) => d3.pointRadial((thetaDeg * Math.PI) / 180, r);

// --- SVG mount ------------------------------------------------------------
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const plot = svg.append("g").attr("transform", `translate(${cx},${cy})`);

// --- Radial bands (subtle depth cue, outermost ring first) -----------------
const bandGroup = plot.append("g");
bandGroup
  .selectAll("circle.radial-band")
  .data([...radialTicks].reverse())
  .join("circle")
  .attr("class", "radial-band")
  .attr("r", (d) => radialScale(d))
  .attr("fill", (d, i) => (i % 2 === 0 ? t.grid : t.pageBg))
  .attr("fill-opacity", (d, i) => (i % 2 === 0 ? 0.08 : 1));

// --- Radial gridlines + tick labels ----------------------------------------
const gridGroup = plot.append("g");
gridGroup
  .selectAll("circle.grid-ring")
  .data(radialTicks)
  .join("circle")
  .attr("class", "grid-ring")
  .attr("r", (d) => radialScale(d))
  .attr("fill", "none")
  .attr("stroke", t.grid)
  .attr("stroke-width", 1);

// Labels sit along a clear sector (between E and SE) so they never collide
// with a data cluster, unlike a fixed N-spoke placement.
const TICK_LABEL_ANGLE = 115;
gridGroup
  .selectAll("text.grid-label")
  .data(radialTicks)
  .join("text")
  .attr("class", "grid-label")
  .attr("x", (d) => toXY(TICK_LABEL_ANGLE, radialScale(d))[0] + 6)
  .attr("y", (d) => toXY(TICK_LABEL_ANGLE, radialScale(d))[1])
  .attr("text-anchor", "start")
  .attr("dominant-baseline", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .text((d) => `${d3.format(".0f")(d)} m/s`); // unit from RADIUS: "Wind speed (m/s)"

// Outer domain circle
plot
  .append("circle")
  .attr("r", plotRadius)
  .attr("fill", "none")
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 1.5);

// --- Angular spokes + compass labels -----------------------------------
const COMPASS = [
  { deg: 0, label: "N" },
  { deg: 45, label: "NE" },
  { deg: 90, label: "E" },
  { deg: 135, label: "SE" },
  { deg: 180, label: "S" },
  { deg: 225, label: "SW" },
  { deg: 270, label: "W" },
  { deg: 315, label: "NW" },
];

const spokeGroup = plot.append("g");
spokeGroup
  .selectAll("line.spoke")
  .data(COMPASS)
  .join("line")
  .attr("class", "spoke")
  .attr("x1", 0)
  .attr("y1", 0)
  .attr("x2", (d) => toXY(d.deg, plotRadius)[0])
  .attr("y2", (d) => toXY(d.deg, plotRadius)[1])
  .attr("stroke", t.grid)
  .attr("stroke-width", 1);

spokeGroup
  .selectAll("text.compass-label")
  .data(COMPASS)
  .join("text")
  .attr("class", "compass-label")
  .attr("x", (d) => toXY(d.deg, plotRadius + 34)[0])
  .attr("y", (d) => toXY(d.deg, plotRadius + 34)[1])
  .attr("text-anchor", "middle")
  .attr("dominant-baseline", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .style("font-weight", "600")
  .text((d) => d.label);

// --- Data points ---------------------------------------------------------
// Marker radius grows with speed and outlier gusts render slightly larger
// and more opaque, giving the cluster a subtle visual hierarchy instead of
// a flat wall of uniform dots.
plot
  .selectAll("circle.observation")
  .data(data.filter((d) => d[THETA] != null && d[RADIUS] != null))
  .join("circle")
  .attr("class", (d) => `observation${d[GUST] ? " outlier" : ""}`)
  .attr("cx", (d) => toXY(d[THETA], radialScale(d[RADIUS]))[0])
  .attr("cy", (d) => toXY(d[THETA], radialScale(d[RADIUS]))[1])
  .attr("r", (d) => markerRadius(d[RADIUS]) + (d[GUST] ? 2 : 0))
  .attr("fill", (d) => color(d[PERIOD]))
  .attr("fill-opacity", (d) => (d[GUST] ? 0.95 : 0.7))
  .attr("stroke", t.pageBg)
  .attr("stroke-width", (d) => (d[GUST] ? 1.5 : 1));

// --- Title + subtitle ----------------------------------------------------
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 52)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "26px")
  .style("font-weight", "600")
  .text("polar-scatter · javascript · d3 · anyplot.ai");

svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 84)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "16px")
  .text(`Wind observations — radius = ${RADIUS}, angle = ${THETA}`);

// --- Legend ----------------------------------------------------------------
const legendGroup = svg.append("g");
const swatch = 16;
const legendGap = 26;
const legendWidths = categories.map((c) => c.length * 9 + swatch + legendGap);
const legendTotalWidth = legendWidths.reduce((a, b) => a + b, 0);
const legendY = height - 48;

const legendEntries = (() => {
  let x = width / 2 - legendTotalWidth / 2;
  return categories.map((cat, i) => {
    const entry = { cat, x };
    x += legendWidths[i];
    return entry;
  });
})();

legendGroup
  .selectAll("rect.legend-swatch")
  .data(legendEntries)
  .join("rect")
  .attr("class", "legend-swatch")
  .attr("x", (d) => d.x)
  .attr("y", legendY - swatch / 2)
  .attr("width", swatch)
  .attr("height", swatch)
  .attr("fill", (d) => color(d.cat));

legendGroup
  .selectAll("text.legend-label")
  .data(legendEntries)
  .join("text")
  .attr("class", "legend-label")
  .attr("x", (d) => d.x + swatch + 8)
  .attr("y", legendY + swatch / 2 - 2)
  .attr("fill", t.inkSoft)
  .style("font-size", "15px")
  .text((d) => d.cat.charAt(0).toUpperCase() + d.cat.slice(1));
