// anyplot.ai
// horizon-basic: Horizon Chart
// Library: d3 7.9.2 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-16

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const STATION = "Station"; // role: series
const DAY = "Date"; // role: date
const ANOMALY = "Anomaly (°C)"; // role: value

// Data: replace this block with your own records, one row per station and day
function lcg(seed) {
  let state = seed;
  return function next() {
    state = (state * 1664525 + 1013904223) % 4294967296;
    return state / 4294967296;
  };
}

const stations = [
  "Berlin", "Madrid", "Oslo", "Cairo", "Tokyo",
  "Nairobi", "Lima", "Perth", "Toronto", "Mumbai",
];
const numPoints = 120;
const startMs = Date.UTC(2025, 5, 1);

const data = stations.flatMap((name, si) => {
  const rand = lcg(1000 + si * 37);
  let anomaly = 0;
  return Array.from({ length: numPoints }, (_, i) => {
    anomaly = anomaly * 0.9 + (rand() - 0.5) * 1.6;
    return {
      [STATION]: name,
      [DAY]: new Date(startMs + i * 86400000).toISOString().slice(0, 10),
      [ANOMALY]: anomaly,
    };
  });
});

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[DAY] != null && d[ANOMALY] != null);
const series = d3.group(rows, (d) => d[STATION]);
const maxAbs = d3.max(rows, (d) => Math.abs(d[ANOMALY]));
const bands = 3;

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);

const margin = { top: 110, right: 50, bottom: 60, left: 150 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

const laneGap = 6;
const laneHeight = (ih - laneGap * (series.size - 1)) / series.size;

const x = d3.scaleUtc().domain(d3.extent(rows, (d) => new Date(d[DAY]))).range([0, iw]);
// magnitude -> pixel distance folded across `bands` lanes of height laneHeight
const yBand = d3.scaleLinear().domain([0, maxAbs]).range([0, bands * laneHeight]);

// Signed anomaly: the ends of the Imprint diverging ramp (palette red and blue),
// red = warm (positive), blue = cold (negative), the NOAA/IPCC convention.
const positiveColor = t.palette[4];
const negativeColor = t.palette[2];

const root = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Horizon lanes
const areaFor = (sign) =>
  d3.area()
    .x((d) => x(new Date(d[DAY])))
    .y0(laneHeight)
    .y1((d) => laneHeight - yBand(Math.max(sign * d[ANOMALY], 0)));

const bandSpecs = d3.range(bands).flatMap((i) => [
  { i, area: areaFor(1), color: positiveColor },
  { i, area: areaFor(-1), color: negativeColor },
]);

const lanes = root.selectAll("g.lane")
  .data(Array.from(series, ([name, values]) => ({ name, values })))
  .join("g")
  .attr("class", "lane")
  .attr("transform", (_, si) => `translate(0,${si * (laneHeight + laneGap)})`);

lanes.append("clipPath")
  .attr("id", (_, si) => `horizon-clip-${si}`)
  .append("rect")
  .attr("width", iw)
  .attr("height", laneHeight);

// The clip sits on an untransformed group so its window stays fixed while each
// band path is shifted up by one lane height inside it.
lanes.append("g")
  .attr("clip-path", (_, si) => `url(#horizon-clip-${si})`)
  .selectAll("path")
  .data((lane) => bandSpecs.map((b) => ({ ...b, values: lane.values })))
  .join("path")
  .attr("transform", (b) => `translate(0,${b.i * laneHeight})`)
  .attr("d", (b) => b.area(b.values))
  .attr("fill", (b) => b.color)
  .attr("fill-opacity", (b) => (b.i + 1) / bands);

lanes.append("line")
  .attr("x1", 0).attr("x2", iw)
  .attr("y1", laneHeight).attr("y2", laneHeight)
  .attr("stroke", t.grid).attr("stroke-width", 1);

lanes.append("text")
  .attr("x", -12).attr("y", laneHeight / 2)
  .attr("text-anchor", "end").attr("dominant-baseline", "middle")
  .attr("fill", t.inkSoft).style("font-size", "15px")
  .text((lane) => lane.name);

// X axis (below the last lane)
const xAxisGroup = root.append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).ticks(6).tickFormat(d3.utcFormat("%b %d")));
xAxisGroup.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
xAxisGroup.selectAll("line").attr("stroke", t.grid);
xAxisGroup.select(".domain").attr("stroke", t.inkSoft);

// Intensity legend (top-right, explains the color-to-magnitude mapping)
const legend = svg.append("g").attr("transform", `translate(${width - margin.right - 300},34)`);
const swatchW = 34;
const swatchH = 16;

legend.append("text")
  .attr("x", 0).attr("y", -8)
  .attr("fill", t.inkSoft).style("font-size", "14px")
  .text(`${ANOMALY} · ${bands} bands per side`);

// Band k in a lane shows layers 0..k stacked, so its swatch carries their composite opacity.
const bandOpacity = (k) => 1 - d3.range(k + 1).reduce((rest, j) => rest * (1 - (j + 1) / bands), 1);

for (let i = 0; i < bands; i++) {
  legend.append("rect")
    .attr("x", i * swatchW).attr("y", 0)
    .attr("width", swatchW - 2).attr("height", swatchH)
    .attr("fill", negativeColor).attr("fill-opacity", bandOpacity(bands - 1 - i));
  legend.append("rect")
    .attr("x", (bands + 1 + i) * swatchW).attr("y", 0)
    .attr("width", swatchW - 2).attr("height", swatchH)
    .attr("fill", positiveColor).attr("fill-opacity", bandOpacity(i));
}
legend.append("text")
  .attr("x", 0).attr("y", swatchH + 18)
  .attr("fill", t.inkSoft).style("font-size", "14px")
  .text(`-${maxAbs.toFixed(1)}`);
legend.append("text")
  .attr("x", bands * swatchW).attr("y", swatchH + 18)
  .attr("fill", t.inkSoft).style("font-size", "14px")
  .text("0");
legend.append("text")
  .attr("x", (2 * bands + 1) * swatchW).attr("y", swatchH + 18)
  .attr("text-anchor", "end")
  .attr("fill", t.inkSoft).style("font-size", "14px")
  .text(`+${maxAbs.toFixed(1)}`);

// Title: fontsize scales off the 67-char mandated-title baseline (26px)
const titleText = "Regional Temperature Anomalies · horizon-basic · javascript · d3 · anyplot.ai";
const titleFontSize = Math.round(26 * Math.min(1, 67 / titleText.length));
svg.append("text")
  .attr("x", margin.left).attr("y", 44)
  .attr("fill", t.ink).style("font-size", `${titleFontSize}px`).style("font-weight", "600")
  .text(titleText);
