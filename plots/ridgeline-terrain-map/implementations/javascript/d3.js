// anyplot.ai
// ridgeline-terrain-map: Ridge Map of Terrain from Stacked Elevation Profiles
// Library: d3 7.9.2 | JavaScript 22.24.0
// Quality: 87/100 | Created: 2026-12-24
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 84, right: 50, bottom: 76, left: 50 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Constants
const RIDGE_SHARE = 0.34; // the highest point rises this share of the plot height above its baseline

// Columns: set these to your data's column names
const X_KM = "Distance east (km)"; // role: x_km
const Y_KM = "Distance north (km)"; // role: y_km
const ELEVATION = "Elevation (m)"; // role: elevation_m

// Data: replace this block with your own records, one object per row
// An invented volcanic ocean island with a crater lake, from Gaussian peaks plus smooth noise
let seed = 20261224;
const rand = () => {
  seed = (seed * 1664525 + 1013904223) % 4294967296;
  return seed / 4294967296;
};
const waves = Array.from({ length: 7 }, () => ({
  kx: 0.15 + rand() * 0.45,
  ky: 0.15 + rand() * 0.45,
  phase: rand() * 2 * Math.PI,
  amp: 12 + rand() * 22,
}));
const peaks = [
  { cx: 36, cy: 21, h: 1650, s: 6.5 }, // central volcano
  { cx: 19, cy: 15, h: 950, s: 4.5 },
  { cx: 50, cy: 27, h: 820, s: 5.0 },
  { cx: 24, cy: 29, h: 620, s: 3.8 },
  { cx: 46, cy: 12, h: 480, s: 3.5 },
];
const crater = { cx: 36, cy: 21, depth: 620, s: 2.0, lakeRadius: 2.6 };
const terrain = (x, y) => {
  const island = 320 * Math.exp(-((((x - 33) / 29.5) ** 2 + ((y - 20) / 18) ** 2) ** 2));
  const hills = peaks.reduce((sum, p) => sum + p.h * Math.exp(-(((x - p.cx) ** 2 + (y - p.cy) ** 2) / (2 * p.s ** 2))), 0);
  const pit = crater.depth * Math.exp(-((x - crater.cx) ** 2 + (y - crater.cy) ** 2) / crater.s ** 2);
  const noise = waves.reduce((sum, w) => sum + w.amp * Math.sin(w.kx * x + w.ky * y + w.phase), 0);
  return island + hills - pit + noise - 230;
};
const lakeLevel = Math.round(terrain(crater.cx, crater.cy) + 0.35 * crater.depth);
const data = Array.from({ length: 64 }, (_, j) => (j * 40) / 63).flatMap((y) =>
  Array.from({ length: 260 }, (_, i) => {
    const x = (i * 66) / 259;
    const nearCrater = Math.hypot(x - crater.cx, y - crater.cy) < crater.lakeRadius;
    const z = Math.round(nearCrater ? Math.max(terrain(x, y), lakeLevel) : terrain(x, y));
    return { [X_KM]: +x.toFixed(2), [Y_KM]: +y.toFixed(2), [ELEVATION]: z > 0 ? z : null };
  })
);

// Plot: reads only data and the constants above
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

const profiles = d3
  .groups(data, (d) => d[Y_KM])
  .map(([y, rows]) => [y, rows.slice().sort((a, b) => a[X_KM] - b[X_KM])])
  .sort((a, b) => b[0] - a[0]); // north first, so each southern ridge is painted over the ones behind it

const maxElevation = d3.max(data, (d) => d[ELEVATION]);
const rise = RIDGE_SHARE * ih;
const x = d3.scaleLinear().domain(d3.extent(data, (d) => d[X_KM])).range([0, iw]);
const h = d3.scaleLinear().domain([0, maxElevation]).range([0, rise]); // one height scale for every profile
// Place the northernmost baseline as high as the tallest ridge behind it still allows, so the land fills the plot
const [yMin, yMax] = d3.extent(data, (d) => d[Y_KM]);
const yTop = d3.max(profiles, ([base, rows]) => {
  const share = (base - yMin) / (yMax - yMin || 1);
  const peak = h(d3.max(rows, (d) => d[ELEVATION]) ?? 0);
  return share > 0 ? ih - (ih - peak) / share : 0;
});
const y = d3.scaleLinear().domain([yMin, yMax]).range([ih, Math.min(yTop, rise)]);

// Vertical exaggeration: page length of 1 km of height over page length of 1 km west to east
const pxPerKmUp = h(1000);
const pxPerKmEast = Math.abs(x(x.domain()[0] + 1) - x(x.domain()[0]));
const exaggeration = pxPerKmUp / pxPerKmEast;

const defined = (d) => d[ELEVATION] != null;
const lineWidth = Math.max(1, Math.min(2.4, 110 / profiles.length));

const ridge = g
  .selectAll("g.profile")
  .data(profiles)
  .join("g")
  .attr("class", "profile");

ridge
  .append("path")
  .attr("fill", t.pageBg)
  .attr("stroke", "none")
  .attr("d", ([base, rows]) =>
    d3
      .area()
      .defined(defined)
      .x((d) => x(d[X_KM]))
      .y0(y(base))
      .y1((d) => y(base) - h(d[ELEVATION]))(rows)
  );

ridge
  .append("path")
  .attr("fill", "none")
  .attr("stroke", t.palette[0])
  .attr("stroke-width", lineWidth)
  .attr("stroke-linejoin", "round")
  .attr("stroke-linecap", "round")
  .attr("d", ([base, rows]) =>
    d3
      .line()
      .defined(defined)
      .x((d) => x(d[X_KM]))
      .y((d) => y(base) - h(d[ELEVATION]))(rows)
  );

// Title
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 50)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "24px")
  .style("font-weight", "600")
  .text("ridgeline-terrain-map · javascript · d3 · anyplot.ai");

// Notes: the invented landscape and the vertical exaggeration
svg
  .append("text")
  .attr("x", margin.left)
  .attr("y", height - 30)
  .attr("fill", t.inkSoft)
  .style("font-size", "16px")
  .style("font-style", "italic")
  .text("An invented volcanic island with a crater lake, computed from Gaussian peaks and smooth noise. Not a real place.");

svg
  .append("text")
  .attr("x", width - margin.right)
  .attr("y", height - 30)
  .attr("text-anchor", "end")
  .attr("fill", t.inkSoft)
  .style("font-size", "16px")
  .text(`Vertical exaggeration ×${exaggeration.toFixed(1)}`);
