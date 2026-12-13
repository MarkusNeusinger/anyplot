// anyplot.ai
// windrose-basic: Wind Rose Chart
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const DIRECTION = "Direction"; // role: direction
const SPEED_BIN = "Wind speed"; // role: speed
const FREQUENCY = "Frequency (% of observations)"; // role: frequency

// Data: replace this block with your own records, one object per row
// Hourly wind observations from an offshore wind-farm site-assessment study
// (one year), aggregated into 8 compass sectors x 4 speed bins. Values are
// percent of all observations; direction totals show a prevailing SW/W
// pattern typical of Northern Hemisphere mid-latitude sites.
const compass = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"];
const bins = ["0-5 m/s", "5-10 m/s", "10-15 m/s", "15+ m/s"];
const frequency = [
  [3.93, 2.14, 0.86, 0.21], // N
  [3.43, 1.6, 0.57, 0.11], // NE
  [2.79, 1.07, 0.34, 0.09], // E
  [3.31, 1.71, 0.57, 0.11], // SE
  [4.5, 3.2, 1.8, 0.5], // S
  [6.0, 7.5, 5.79, 2.14], // SW
  [6.29, 9.71, 8.57, 4.0], // W
  [6.0, 5.83, 3.94, 1.37], // NW
];
const data = compass.flatMap((dir, i) =>
  bins.map((bin, b) => ({ [DIRECTION]: dir, [SPEED_BIN]: bin, [FREQUENCY]: frequency[i][b] })),
);

// Plot: reads only data and the constants above
const directions = Array.from(new Set(data.map((d) => d[DIRECTION])));
const speedBins = Array.from(new Set(data.map((d) => d[SPEED_BIN])));
const stackRows = directions.map((dir, i) => {
  const row = { dir, i };
  speedBins.forEach((bin, b) => {
    row[b] = d3.sum(data.filter((d) => d[DIRECTION] === dir && d[SPEED_BIN] === bin && d[FREQUENCY] != null), (d) => d[FREQUENCY]);
  });
  return row;
});
const segments = d3
  .stack()
  .keys(d3.range(speedBins.length))(stackRows)
  .flatMap((series, b) => series.map((d) => ({ i: d.data.i, b, seg: [d[0], d[1]] })));

// --- Scales --------------------------------------------------------------
const cx = width / 2;
const cy = height / 2 + 20;
const outerR = 440;
const maxTotal = d3.max(stackRows, (row) => d3.sum(speedBins, (_, b) => row[b]));
const gridMax = Math.ceil(maxTotal / 10) * 10;
const gridTicks = d3.range(10, gridMax + 1, 10);

const radius = d3.scaleLinear().domain([0, gridMax]).range([0, outerR]);
const angleStep = (2 * Math.PI) / directions.length;
const padAngle = 0.05;
// Ordered speed bins: evenly spaced steps along the Imprint marks ramp, calm to strong
const ramp = d3
  .scaleLinear()
  .domain(t.seqMarks.map(([p]) => p))
  .range(t.seqMarks.map(([, c]) => c))
  .clamp(true);
const color = d3
  .scaleOrdinal()
  .domain(speedBins)
  .range(speedBins.map((_, b) => ramp(b / Math.max(1, speedBins.length - 1))));

// --- SVG mount -------------------------------------------------------------
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${cx},${cy})`);

// --- Radial grid circles + percentage labels --------------------------------
const gridGroup = g.append("g");
gridGroup
  .selectAll("circle")
  .data(gridTicks)
  .join("circle")
  .attr("r", (d) => radius(d))
  .attr("fill", "none")
  .attr("stroke", t.grid)
  .attr("stroke-width", 1.5);

const tickAngle = angleStep / 2;
gridGroup
  .selectAll("text")
  .data(gridTicks)
  .join("text")
  .attr("x", (d) => radius(d) * Math.sin(tickAngle) + 8)
  .attr("y", (d) => -radius(d) * Math.cos(tickAngle))
  .attr("fill", t.inkSoft)
  .style("font-size", "15px")
  .text((d) => `${d}%`);

// --- Angular spokes ----------------------------------------------------------
g.append("g")
  .selectAll("line")
  .data(directions)
  .join("line")
  .attr("x1", 0)
  .attr("y1", 0)
  .attr("x2", (_, i) => outerR * Math.sin(i * angleStep))
  .attr("y2", (_, i) => -outerR * Math.cos(i * angleStep))
  .attr("stroke", t.grid)
  .attr("stroke-width", 1.5);

// --- Stacked direction sectors ------------------------------------------------
const arcGen = d3
  .arc()
  .innerRadius((d) => radius(d.seg[0]))
  .outerRadius((d) => radius(d.seg[1]))
  .startAngle((d) => d.i * angleStep - angleStep / 2 + padAngle / 2)
  .endAngle((d) => d.i * angleStep + angleStep / 2 - padAngle / 2);

g.append("g")
  .selectAll("path")
  .data(segments)
  .join("path")
  .attr("d", arcGen)
  .attr("fill", (d) => color(speedBins[d.b]))
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 1.5);

// --- Compass direction labels --------------------------------------------------
const labelR = outerR + 38;
g.append("g")
  .selectAll("text")
  .data(directions)
  .join("text")
  .attr("x", (_, i) => labelR * Math.sin(i * angleStep))
  .attr("y", (_, i) => -labelR * Math.cos(i * angleStep))
  .attr("text-anchor", "middle")
  .attr("dominant-baseline", "middle")
  .attr("fill", t.ink)
  .style("font-size", "20px")
  .style("font-weight", "600")
  .text((d) => d);

// --- Title ---------------------------------------------------------------------
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 58)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "32px")
  .style("font-weight", "600")
  .text("windrose-basic · javascript · d3 · anyplot.ai");

// --- Legend (speed-bin swatches) --------------------------------------------
const legendY = height - 56;
const slotWidth = 250;
const legendStartX = width / 2 - (slotWidth * speedBins.length) / 2;

const legend = svg.append("g");
legend
  .selectAll("rect")
  .data(speedBins)
  .join("rect")
  .attr("x", (_, i) => legendStartX + i * slotWidth)
  .attr("y", legendY - 13)
  .attr("width", 22)
  .attr("height", 22)
  .attr("fill", (d) => color(d));

legend
  .selectAll("text")
  .data(speedBins)
  .join("text")
  .attr("x", (_, i) => legendStartX + i * slotWidth + 30)
  .attr("y", legendY + 4)
  .attr("fill", t.inkSoft)
  .style("font-size", "17px")
  .text((d) => d);
