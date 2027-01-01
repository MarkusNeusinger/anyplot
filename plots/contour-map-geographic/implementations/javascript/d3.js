// anyplot.ai
// contour-map-geographic: Contour Lines on Geographic Map
// Library: d3 7.9.2 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-22

//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
// Hawai'i Island's bbox is nearly square (lon range 1.35 deg x cos(19.6 deg)
// = 1.27 deg vs. lat range 1.3 deg), so a square canvas lets the map fill the
// frame instead of being stranded inside a 16:9 landscape with dead margins.
const margin = { top: 90, right: 150, bottom: 90, left: 90 };

// Columns: set these to your grid's column names
const LON = "Longitude (°)"; // role: lon
const LAT = "Latitude (°)"; // role: lat
const ELEVATION = "Elevation (m)"; // role: value

// Constants
const STEP = 500; // contour interval in the variable's unit
const LABEL_STEP = 1000; // every second level carries a value label

// Data: replace this block with your own grid, one record per grid point,
// rows ordered south to north and, within a row, west to east
// Coastline of Hawai'i Island (lon, lat, clockwise): the island's ring from the
// Natural Earth 10 m land polygons (public domain), rounded to 4 decimals.
const coast = [
  [-154.9005, 19.5678], [-154.8465, 19.5442], [-154.8249, 19.5273], [-154.8141, 19.507], [-154.8177, 19.48],
  [-154.8285, 19.4648], [-154.8753, 19.4124], [-154.9185, 19.3972], [-154.9833, 19.3398], [-155.0266, 19.328],
  [-155.0266, 19.3162], [-155.0626, 19.3077], [-155.0914, 19.2858], [-155.1526, 19.2689], [-155.203, 19.2554],
  [-155.2462, 19.2655], [-155.2678, 19.2655], [-155.2894, 19.2588], [-155.3146, 19.2453], [-155.347, 19.225],
  [-155.365, 19.2031], [-155.383, 19.2014], [-155.401, 19.1929], [-155.4226, 19.1794], [-155.437, 19.1693],
  [-155.4874, 19.1423], [-155.5018, 19.1372], [-155.545, 19.0984], [-155.5522, 19.0815], [-155.5522, 19.046],
  [-155.5702, 19.0274], [-155.6026, 18.9971], [-155.617, 18.9548], [-155.6314, 18.9396], [-155.653, 18.9261],
  [-155.6746, 18.9059], [-155.6818, 18.9109], [-155.6818, 18.9329], [-155.7034, 18.9498], [-155.743, 18.97],
  [-155.7934, 18.9971], [-155.8186, 19.0139], [-155.8582, 19.0241], [-155.8798, 19.0291], [-155.8834, 19.0477],
  [-155.8906, 19.0663], [-155.905, 19.0697], [-155.9122, 19.0967], [-155.9194, 19.1389], [-155.9086, 19.1895],
  [-155.887, 19.3348], [-155.887, 19.3601], [-155.9014, 19.382], [-155.9122, 19.4141], [-155.9302, 19.4614],
  [-155.9374, 19.4817], [-155.9482, 19.4935], [-155.9554, 19.5138], [-155.9554, 19.5357], [-155.9662, 19.556],
  [-155.9698, 19.5796], [-155.9806, 19.6083], [-155.9986, 19.632], [-156.0166, 19.6438], [-156.0346, 19.6674],
  [-156.0598, 19.7316], [-156.049, 19.7603], [-156.0382, 19.7839], [-156.0166, 19.8008], [-155.9986, 19.8143],
  [-155.9878, 19.8245], [-155.9806, 19.843], [-155.9698, 19.8548], [-155.9266, 19.8684], [-155.905, 19.9021],
  [-155.8942, 19.9139], [-155.8726, 19.9511], [-155.851, 19.9747], [-155.8366, 19.9764], [-155.8294, 20.0068],
  [-155.8258, 20.0203], [-155.8294, 20.0389], [-155.8474, 20.0541], [-155.8834, 20.1048], [-155.8978, 20.1487],
  [-155.8978, 20.1841], [-155.8978, 20.2162], [-155.8798, 20.2517], [-155.869, 20.2635], [-155.8294, 20.2635],
  [-155.7646, 20.25], [-155.7394, 20.2432], [-155.7322, 20.2382], [-155.7286, 20.2314], [-155.7286, 20.2213],
  [-155.7106, 20.1959], [-155.6746, 20.1824], [-155.6494, 20.1672], [-155.6314, 20.1487], [-155.6062, 20.1385],
  [-155.5882, 20.1233], [-155.563, 20.1284], [-155.527, 20.1267], [-155.491, 20.1132], [-155.419, 20.0896],
  [-155.3326, 20.0473], [-155.2138, 19.9764], [-155.167, 19.946], [-155.1166, 19.8971], [-155.0878, 19.8599],
  [-155.0878, 19.8211], [-155.0878, 19.7687], [-155.0842, 19.7282], [-155.059, 19.7282], [-155.0194, 19.7451],
  [-154.9905, 19.7265], [-154.9761, 19.7063], [-154.9797, 19.6624], [-154.9653, 19.637], [-154.9509, 19.6117],
  [-154.9005, 19.5678],
];
// Elevation model: the five volcanoes of the island at their real places and
// heights, each a smooth dome (the highest dome wins where two meet), with a
// deterministic ridge texture. The field is 0 m in the sea and falls to 0 m
// exactly at the coast; the grid is padded so every isoline closes inside it.
const data = [];
{
  const peaks = [
    { lon: -155.4681, lat: 19.8207, elevation: 4207, spread: 0.11 }, // Mauna Kea
    { lon: -155.6025, lat: 19.4721, elevation: 4169, spread: 0.13 }, // Mauna Loa
    { lon: -155.8667, lat: 19.6893, elevation: 2521, spread: 0.09 }, // Hualālai
    { lon: -155.7, lat: 20.0856, elevation: 1670, spread: 0.09 }, // Kohala
    { lon: -155.2834, lat: 19.4069, elevation: 1247, spread: 0.09 }, // Kīlauea
  ];
  const RAMP = 0.06; // distance from the coast (deg) over which the land rises to full height
  const nx = 130;
  const ny = 140;
  for (let j = 0; j < ny; j++) {
    const lat = 18.75 + (j / (ny - 1)) * 1.65;
    for (let i = 0; i < nx; i++) {
      const lon = -156.25 + (i / (nx - 1)) * 1.6;
      let elevation = 0;
      if (d3.polygonContains(coast, [lon, lat])) {
        let dome = 0;
        for (const p of peaks) {
          const d2 = (lon - p.lon) ** 2 + (lat - p.lat) ** 2;
          dome = Math.max(dome, p.elevation * Math.exp(-d2 / (2 * p.spread * p.spread)));
        }
        let nearest = Infinity;
        for (let k = 0; k < coast.length - 1; k++) {
          const [x0, y0] = coast[k];
          const [x1, y1] = coast[k + 1];
          const dx = x1 - x0;
          const dy = y1 - y0;
          const u = Math.max(0, Math.min(1, ((lon - x0) * dx + (lat - y0) * dy) / (dx * dx + dy * dy)));
          nearest = Math.min(nearest, Math.hypot(lon - x0 - u * dx, lat - y0 - u * dy));
        }
        const s = Math.min(1, nearest / RAMP);
        const ridgeTexture = 25 * Math.sin(lon * 90) * Math.cos(lat * 70) * Math.min(1, dome / 600);
        elevation = Math.max(0, (dome + ridgeTexture) * s * s * (3 - 2 * s));
      }
      data.push({ [LON]: lon, [LAT]: lat, [ELEVATION]: elevation });
    }
  }
}

// Plot: reads only data and the constants above
const lons = Array.from(new Set(data.map((d) => d[LON])));
const lats = Array.from(new Set(data.map((d) => d[LAT])));
const NX = lons.length;
const NY = lats.length;
const [LON_MIN, LON_MAX] = d3.extent(lons);
const [LAT_MIN, LAT_MAX] = d3.extent(lats);
const grid = Float64Array.from(data, (d) => d[ELEVATION] ?? NaN);
const maxElevation = d3.max(grid);

// --- Contours (grid-index space -> lon/lat) ---------------------------------
const maxBand = Math.ceil(maxElevation / STEP) * STEP;
const thresholds = [0];
for (let v = STEP; v <= maxBand; v += STEP) thresholds.push(v);

// The 0 m level is the real coastline; the levels above it are traced from the grid.
const contoursGeo = [{ type: "Polygon", value: 0, coordinates: [coast] }].concat(
  d3
    .contours()
    .size([NX, NY])
    .thresholds(thresholds.slice(1))(grid)
    .map((c) => ({
      type: "MultiPolygon",
      value: c.value,
      coordinates: c.coordinates.map((poly) =>
        poly.map((ring) =>
          ring.map(([x, y]) => [
            LON_MIN + (x / (NX - 1)) * (LON_MAX - LON_MIN),
            LAT_MIN + (y / (NY - 1)) * (LAT_MAX - LAT_MIN),
          ]),
        ),
      ),
    })),
);

// --- Projection fitted to the region, inside the margin box -----------------
// Ring wound so d3-geo's spherical right-hand rule reads this as the small
// interior bbox (not its complement covering the rest of the globe).
const bboxFeature = {
  type: "Polygon",
  coordinates: [
    [
      [LON_MIN, LAT_MIN],
      [LON_MIN, LAT_MAX],
      [LON_MAX, LAT_MAX],
      [LON_MAX, LAT_MIN],
      [LON_MIN, LAT_MIN],
    ],
  ],
};
const projection = d3
  .geoMercator()
  .fitExtent(
    [
      [margin.left, margin.top],
      [width - margin.right, height - margin.bottom],
    ],
    bboxFeature,
  );
const geoPath = d3.geoPath(projection);

const corners = bboxFeature.coordinates[0].map(projection);
const mapX0 = d3.min(corners, (d) => d[0]);
const mapX1 = d3.max(corners, (d) => d[0]);
const mapY0 = d3.min(corners, (d) => d[1]);
const mapY1 = d3.max(corners, (d) => d[1]);

// --- Color: single-polarity elevation -> imprint_seq -------------------------
// Filled bands are fields: the theme's fields stops, at their positions.
const colorScale = d3
  .scaleLinear()
  .domain(t.seqFields.map(([p]) => p * maxBand))
  .range(t.seqFields.map(([, c]) => c))
  .clamp(true);

// --- SVG mount ----------------------------------------------------------------
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);

// Lon/lat graticule (drawn first, visible over the ocean background)
const graticule = d3.geoGraticule().extent([
  [LON_MIN, LAT_MIN],
  [LON_MAX, LAT_MAX],
]).step([0.2, 0.2]);
svg
  .append("path")
  .datum(graticule())
  .attr("d", geoPath)
  .attr("fill", "none")
  .attr("stroke", t.grid)
  .attr("stroke-width", 1);

// Filled elevation bands, painted ascending so each nested level overwrites
// the wider band beneath it — turns the "value >= threshold" isoband stack
// from d3-contour into a proper stepped hypsometric fill.
const bandGroup = svg.append("g");
for (const c of contoursGeo) {
  bandGroup
    .append("path")
    .datum(c)
    .attr("d", geoPath)
    .attr("fill", colorScale(c.value))
    .attr("stroke", t.pageBg)
    .attr("stroke-width", 0.5)
    .append("title")
    .text(`${ELEVATION}: ${c.value} m and above`);
}

// Isoline strokes on top of the fills (line-only contour detail)
for (const c of contoursGeo.slice(1)) {
  svg
    .append("path")
    .datum(c)
    .attr("d", geoPath)
    .attr("fill", "none")
    .attr("stroke", t.inkSoft)
    .attr("stroke-width", 1.5)
    .attr("stroke-opacity", 0.6);
}

// Coastline (0 m isoline) emphasized as the map's geographic anchor
svg
  .append("path")
  .datum(contoursGeo[0])
  .attr("d", geoPath)
  .attr("fill", "none")
  .attr("stroke", t.ink)
  .attr("stroke-width", 2);

// Contour value labels at meaningful elevation intervals. Some bands merge
// into one ring around both summits, others split into two disjoint rings —
// so each label reads off the ring's extreme point in a distinct compass
// direction (E/W/S/N) rather than an arc fraction, which keeps callouts
// spread around the island's open flanks instead of stacking near a peak.
const LABEL_VALUES = thresholds.filter((v) => v > 0 && v % LABEL_STEP === 0);
const LABEL_DIRECTIONS = [
  [0, 1], // 1000 m -> easternmost point (max lon)
  [0, -1], // 2000 m -> westernmost point (min lon)
  [1, -1], // 3000 m -> southernmost point (min lat)
  [1, 1], // 4000 m -> northernmost point (max lat)
];
LABEL_VALUES.forEach((val, i) => {
  const c = contoursGeo.find((d) => d.value === val);
  if (!c) return;
  const [axis, dir] = LABEL_DIRECTIONS[i % LABEL_DIRECTIONS.length];
  let best = null;
  for (const poly of c.coordinates) {
    for (const ring of poly) {
      for (const pt of ring) {
        if (!best || pt[axis] * dir > best[axis] * dir) best = pt;
      }
    }
  }
  const [lon, lat] = best;
  const [px, py] = projection([lon, lat]);
  svg
    .append("text")
    .attr("x", px)
    .attr("y", py)
    .attr("text-anchor", "middle")
    .attr("dy", "0.35em")
    .style("font-size", "15px")
    .style("font-weight", "600")
    .style("paint-order", "stroke")
    .style("stroke", t.pageBg)
    .style("stroke-width", "4px")
    .attr("fill", t.ink)
    .text(`${val} m`);
});

// Map frame
svg
  .append("rect")
  .attr("x", mapX0)
  .attr("y", mapY0)
  .attr("width", mapX1 - mapX0)
  .attr("height", mapY1 - mapY0)
  .attr("fill", "none")
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 1.5);

// Longitude ticks (bottom) and latitude ticks (left)
const lonTicks = d3.range(Math.ceil(LON_MIN / 0.2) * 0.2, LON_MAX, 0.2);
const latTicks = d3.range(Math.ceil(LAT_MIN / 0.2) * 0.2, LAT_MAX, 0.2);

for (const lon of lonTicks) {
  const [px] = projection([lon, LAT_MIN]);
  svg
    .append("line")
    .attr("x1", px)
    .attr("x2", px)
    .attr("y1", mapY1)
    .attr("y2", mapY1 + 8)
    .attr("stroke", t.inkSoft)
    .attr("stroke-width", 1);
  svg
    .append("text")
    .attr("x", px)
    .attr("y", mapY1 + 28)
    .attr("text-anchor", "middle")
    .style("font-size", "14px")
    .attr("fill", t.inkSoft)
    .text(`${Math.abs(lon).toFixed(1)}°W`);
}

for (const lat of latTicks) {
  const [, py] = projection([LON_MIN, lat]);
  svg
    .append("line")
    .attr("x1", mapX0 - 8)
    .attr("x2", mapX0)
    .attr("y1", py)
    .attr("y2", py)
    .attr("stroke", t.inkSoft)
    .attr("stroke-width", 1);
  svg
    .append("text")
    .attr("x", mapX0 - 14)
    .attr("y", py)
    .attr("text-anchor", "end")
    .attr("dy", "0.32em")
    .style("font-size", "14px")
    .attr("fill", t.inkSoft)
    .text(`${lat.toFixed(1)}°N`);
}

// Colorbar legend — hugs the map's actual right edge instead of the margin
// box, so there's no dead gap on near-square geographic bboxes.
const barWidth = 26;
const barX = mapX1 + 34;
const barY0 = mapY0;
const barY1 = mapY1;

const gradientId = "elevationGradient";
const defs = svg.append("defs");
const gradient = defs
  .append("linearGradient")
  .attr("id", gradientId)
  .attr("x1", "0%")
  .attr("y1", "100%")
  .attr("x2", "0%")
  .attr("y2", "0%");
for (const [p, c] of t.seqFields) {
  gradient.append("stop").attr("offset", `${p * 100}%`).attr("stop-color", c);
}

svg
  .append("text")
  .attr("x", barX + barWidth / 2)
  .attr("y", barY0 - 16)
  .attr("text-anchor", "middle")
  .style("font-size", "14px")
  .attr("fill", t.ink)
  .text(ELEVATION);

svg
  .append("rect")
  .attr("x", barX)
  .attr("y", barY0)
  .attr("width", barWidth)
  .attr("height", barY1 - barY0)
  .attr("fill", `url(#${gradientId})`)
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 1);

// Includes maxBand itself so the top of the gradient always carries a label,
// even when it falls between the round 1000 m steps (e.g. 4500).
const colorbarTicks = d3.range(0, maxBand, 1000).concat(maxBand);
const barAxis = svg
  .append("g")
  .attr("transform", `translate(${barX + barWidth},0)`)
  .call(
    d3
      .axisRight(d3.scaleLinear().domain([0, maxBand]).range([barY1, barY0]))
      .tickValues(colorbarTicks)
      .tickSize(6),
  );
barAxis.select(".domain").remove();
barAxis.selectAll("line").attr("stroke", t.inkSoft);
barAxis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "13px");

// Title — scaled down from the 67-char baseline for this longer title
const titleText =
  "Hawai'i Island Elevation · contour-map-geographic · javascript · d3 · anyplot.ai";
const titleRatio = titleText.length > 67 ? 67 / titleText.length : 1;
const titleFontSize = Math.max(14, Math.round(22 * titleRatio));
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 44)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", `${titleFontSize}px`)
  .style("font-weight", "600")
  .text(titleText);
