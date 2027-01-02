// anyplot.ai
// polar-bar: Polar Bar Chart (Wind Rose)
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const DIRECTION = "Wind direction"; // role: direction
const FREQUENCY = "Observations (count)"; // role: frequency
const SPEED = "Wind speed"; // role: extra

// Data: replace this block with your own records, one object per row
// A small LCG stands in for a seeded RNG (the browser has no Math.random seed).
const lcg = (seed) => {
  let state = seed;
  return () => {
    state = (state * 1664525 + 1013904223) % 4294967296;
    return state / 4294967296;
  };
};
const random = lcg(42);
const compass = [
  "N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE",
  "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW",
];
const speedBins = ["0-5 kt", "5-10 kt", "10-15 kt", "15-20 kt", "20+ kt"];
const prevailing = compass.indexOf("SW"); // prevailing wind direction
const spread = 3; // concentration of frequency around the prevailing direction
const data = compass.flatMap((direction, i) => {
  const rawDist = Math.abs(i - prevailing);
  const circularDist = Math.min(rawDist, compass.length - rawDist);
  const intensity = Math.exp(-(circularDist ** 2) / (2 * spread * spread));
  const observations = Math.round(16 + 68 * intensity + random() * 8);
  // Calm directions skew toward the lowest speed bins; the prevailing
  // direction skews toward the highest, a realistic wind-rose shape.
  const lowWeights = [0.38, 0.3, 0.18, 0.09, 0.05];
  const highWeights = [0.08, 0.14, 0.24, 0.3, 0.24];
  const weights = lowWeights.map((w, k) => w + (highWeights[k] - w) * intensity);
  const weightSum = weights.reduce((a, b) => a + b, 0);
  return speedBins.map((bin, k) => ({
    [DIRECTION]: direction,
    [SPEED]: bin,
    [FREQUENCY]: Math.round((observations * weights[k]) / weightSum),
  }));
});

// Plot: reads only data and the constants above
const DIRECTIONS = Array.from(new Set(data.map((d) => d[DIRECTION])));
const SPEED_BINS = Array.from(new Set(data.map((d) => d[SPEED])));
// One wide row per direction, one field per speed bin, for d3.stack.
const windData = DIRECTIONS.map((direction) => {
  const row = { direction };
  for (const d of data) {
    if (d[DIRECTION] === direction && d[FREQUENCY] != null) row[d[SPEED]] = d[FREQUENCY];
  }
  return row;
});

// --- Layout ------------------------------------------------------------------
const margin = { top: 150, bottom: 130 };
const plotHeight = height - margin.top - margin.bottom;
const cx = width / 2;
const cy = margin.top + plotHeight / 2;
const outerRadius = Math.min(width / 2, plotHeight / 2) - 70;

const rowTotal = (row) => d3.sum(SPEED_BINS, (bin) => row[bin] ?? 0);
const domainMax = Math.ceil(d3.max(windData, rowTotal) / 20) * 20;

// Outer padding is half the inner padding, so the step is exactly 2π/n; the range
// starts half a sector early so each bar is centered on its compass bearing (N at top).
const PAD = 0.18;
const halfSector = Math.PI / DIRECTIONS.length;
const angle = d3
  .scaleBand()
  .domain(DIRECTIONS)
  .range([-halfSector, 2 * Math.PI - halfSector])
  .paddingInner(PAD)
  .paddingOuter(PAD / 2);
// Linear from the exact center: bar length is proportional to the count.
const radius = d3.scaleLinear().domain([0, domainMax]).range([0, outerRadius]);
// Ordered speed bins step through the marks ramp (bars sit on the page), at its theme stops.
const seqColor = d3
  .scaleLinear()
  .domain(t.seqMarks.map(([p]) => p))
  .range(t.seqMarks.map(([, c]) => c));
const binColor = (k) => seqColor(k / Math.max(1, SPEED_BINS.length - 1));

function toPoint(theta, r) {
  return [cx + r * Math.sin(theta), cy - r * Math.cos(theta)];
}

// --- SVG mount ----------------------------------------------------------------
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);

// --- Radial grid --------------------------------------------------------------
const tickValues = d3.range(1, 5).map((k) => Math.round((domainMax * k) / 4));
const gapAngle = angle.step() - angle.bandwidth();
// Label in the gap between the two adjacent bars with the smallest combined total,
// so no ring label sits on a bar.
const totals = windData.map(rowTotal);
const quietIndex = d3.least(d3.range(1, DIRECTIONS.length), (i) => totals[i - 1] + totals[i]);
const tickAngle = angle(DIRECTIONS[quietIndex]) - gapAngle / 2;

const gridCircles = svg.append("g");
gridCircles
  .selectAll("circle")
  .data(tickValues)
  .join("circle")
  .attr("cx", cx)
  .attr("cy", cy)
  .attr("r", (d) => radius(d))
  .attr("fill", "none")
  .attr("stroke", t.grid)
  .attr("stroke-width", 1);

// --- Stacked radial bars --------------------------------------------------------
const stacked = d3.stack().keys(SPEED_BINS)(windData);
const arcGen = d3
  .arc()
  .innerRadius((d) => radius(d[0]))
  .outerRadius((d) => radius(d[1]))
  .startAngle((d) => angle(d.data.direction))
  .endAngle((d) => angle(d.data.direction) + angle.bandwidth())
  .cornerRadius(2);

svg
  .append("g")
  .selectAll("g")
  .data(stacked)
  .join("g")
  .attr("fill", (d, i) => binColor(i))
  .selectAll("path")
  .data((d) => d)
  .join("path")
  .attr("transform", `translate(${cx},${cy})`)
  .attr("d", arcGen)
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 1.5)
  .append("title")
  .text(function (d) {
    const bin = d3.select(this.parentNode.parentNode).datum().key;
    return `${d.data.direction}, ${bin}: ${d[1] - d[0]} obs`;
  });

// Grid tick labels are drawn after the bars (and with a page-background halo)
// so they stay legible even where the angular gap at small radii is narrower
// than the label text.
const gridLabels = svg.append("g");
gridLabels
  .selectAll("text")
  .data(tickValues)
  .join("text")
  .attr("x", (d) => toPoint(tickAngle, radius(d) + 12)[0])
  .attr("y", (d) => toPoint(tickAngle, radius(d) + 12)[1])
  .attr("text-anchor", "middle")
  .attr("dy", "0.35em")
  .style("font-size", "14px")
  .style("paint-order", "stroke")
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 3)
  .attr("stroke-linejoin", "round")
  .attr("fill", t.inkSoft)
  .text((d) => `${d} obs`);

// --- Compass direction labels -----------------------------------------------
const compassLabels = svg.append("g");
DIRECTIONS.forEach((direction, i) => {
  const theta = angle(direction) + angle.bandwidth() / 2;
  const [x, y] = toPoint(theta, outerRadius + 26);
  const sinT = Math.sin(theta);
  const cosT = Math.cos(theta);

  let textAnchor = "middle";
  if (sinT > 0.35) textAnchor = "start";
  else if (sinT < -0.35) textAnchor = "end";

  let dy = "0.35em";
  if (cosT > 0.85) dy = "-0.2em";
  else if (cosT < -0.85) dy = "1em";

  const isCardinal = i % Math.max(1, Math.round(DIRECTIONS.length / 4)) === 0; // N, E, S, W

  compassLabels
    .append("text")
    .attr("x", x)
    .attr("y", y)
    .attr("text-anchor", textAnchor)
    .attr("dy", dy)
    .style("font-size", "15px")
    .style("font-weight", isCardinal ? "600" : "400")
    .attr("fill", isCardinal ? t.ink : t.inkSoft)
    .text(direction);
});

// --- Legend --------------------------------------------------------------------
const legendY = height - 60;
const itemWidth = 190;
const legendStart = cx - (SPEED_BINS.length * itemWidth) / 2;

const legend = svg.append("g");
SPEED_BINS.forEach((bin, i) => {
  const itemX = legendStart + i * itemWidth;
  legend
    .append("rect")
    .attr("x", itemX)
    .attr("y", legendY - 13)
    .attr("width", 26)
    .attr("height", 26)
    .attr("rx", 4)
    .attr("fill", binColor(i));
  legend
    .append("text")
    .attr("x", itemX + 36)
    .attr("y", legendY)
    .attr("dy", "0.35em")
    .style("font-size", "15px")
    .attr("fill", t.inkSoft)
    .text(bin);
});

// --- Title -----------------------------------------------------------------
svg
  .append("text")
  .attr("x", cx)
  .attr("y", 70)
  .attr("text-anchor", "middle")
  .style("font-size", "22px")
  .style("font-weight", "600")
  .attr("fill", t.ink)
  .text("Wind Rose · polar-bar · javascript · d3 · anyplot.ai");
