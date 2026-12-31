// anyplot.ai
// star-chart-constellation: Star Chart with Constellations
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Constants
// Azimuthal-equidistant map centred on the north celestial pole: declination
// maps linearly to radius (pole at the centre) and right ascension to angle, so
// the sky boundary is a true circle. Showing the northern sky down to dec -35
// keeps Orion and the winter stars in frame.
const DEC_LIMIT = -35;
const R_MAX = 90 - DEC_LIMIT; // radius of the visible boundary
const EXTENT = R_MAX + 20; // half-width of the square plot area
const GRID_DEC = [60, 30, 0, -30]; // declination circles
const GRID_RA_STEP = 3; // right-ascension radials and tick labels, in hours
const DEC_TICK_RA = 9; // dec tick labels sit on this radial, clear of the figures
const ECLIPTIC_TILT = 23.4393; // obliquity of the ecliptic, degrees

function project(raHours, decDeg) {
  const r = 90 - decDeg; // 0 at the pole, R_MAX at the boundary
  const theta = (raHours / 24) * 2 * Math.PI; // RA 0h points up, increases clockwise
  return [r * Math.sin(theta), r * Math.cos(theta)];
}

// The Imprint ramp as [position, hex] stops, sampled at 256 even steps because
// visualMap takes evenly spaced colors only.
function rampAt(stops, v) {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
}

// Columns: set these to your data's column names
const STAR_ID = "Star";  // role: star_id
const RA = "Right ascension (h)";  // role: ra
const DEC = "Declination (°)";  // role: dec
const MAG = "Apparent magnitude";  // role: magnitude
const CONSTELLATION = "Constellation";  // role: constellation
const LINKS = "Links";  // role: links

// Data: replace this block with your own records, one object per row
const data = (() => {
  // Real bright stars (approx. J2000): [name, RA hours, Dec degrees, magnitude].
  // Edges index into the constellation's own star list and form its stick figure.
  const CATALOGUE = [
    { abbr: "UMa", stars: [["Dubhe", 11.06, 61.75, 1.79], ["Merak", 11.03, 56.38, 2.37], ["Phecda", 11.90, 53.69, 2.44], ["Megrez", 12.26, 57.03, 3.31], ["Alioth", 12.90, 55.96, 1.77], ["Mizar", 13.40, 54.93, 2.04], ["Alkaid", 13.79, 49.31, 1.86]],
      edges: [[0, 1], [1, 2], [2, 3], [3, 0], [3, 4], [4, 5], [5, 6]] },
    { abbr: "UMi", stars: [["Polaris", 2.53, 89.26, 1.98], ["Yildun", 17.54, 86.59, 4.36], ["Eps UMi", 16.77, 82.04, 4.21], ["Zeta UMi", 15.73, 77.79, 4.32], ["Eta UMi", 16.29, 75.76, 4.95], ["Pherkad", 15.35, 71.83, 3.05], ["Kochab", 14.85, 74.16, 2.08]],
      edges: [[0, 1], [1, 2], [2, 3], [3, 4], [4, 5], [5, 6], [6, 3]] },
    { abbr: "Cas", stars: [["Caph", 0.15, 59.15, 2.28], ["Schedar", 0.68, 56.54, 2.24], ["Gamma Cas", 0.95, 60.72, 2.47], ["Ruchbah", 1.43, 60.24, 2.68], ["Segin", 1.91, 63.67, 3.38]],
      edges: [[0, 1], [1, 2], [2, 3], [3, 4]] },
    { abbr: "Cyg", stars: [["Deneb", 20.69, 45.28, 1.25], ["Sadr", 20.37, 40.26, 2.23], ["Gienah", 20.77, 33.97, 2.48], ["Delta Cyg", 19.75, 45.13, 2.87], ["Albireo", 19.51, 27.96, 3.18]],
      edges: [[0, 1], [1, 4], [2, 1], [1, 3]] },
    { abbr: "Lyr", stars: [["Vega", 18.62, 38.78, 0.03], ["Zeta Lyr", 18.75, 37.60, 4.36], ["Delta Lyr", 18.90, 36.90, 4.30], ["Sulafat", 18.98, 32.69, 3.26], ["Sheliak", 18.83, 33.36, 3.52]],
      edges: [[0, 1], [1, 2], [2, 3], [3, 4], [4, 1]] },
    { abbr: "Boo", stars: [["Arcturus", 14.26, 19.18, -0.05], ["Muphrid", 13.91, 18.40, 2.68], ["Izar", 14.75, 27.07, 2.35], ["Delta Boo", 15.26, 33.31, 3.46], ["Nekkar", 15.03, 40.39, 3.49], ["Seginus", 14.53, 38.31, 3.03]],
      edges: [[0, 1], [0, 2], [2, 3], [3, 4], [4, 5], [5, 0]] },
    { abbr: "CrB", stars: [["Theta CrB", 15.55, 31.36, 4.14], ["Nusakan", 15.46, 29.11, 3.66], ["Alphecca", 15.58, 26.71, 2.22], ["Gamma CrB", 15.71, 26.30, 3.81], ["Delta CrB", 15.82, 26.07, 4.59], ["Eps CrB", 15.96, 26.88, 4.13]],
      edges: [[0, 1], [1, 2], [2, 3], [3, 4], [4, 5]] },
    { abbr: "Leo", stars: [["Regulus", 10.14, 11.97, 1.36], ["Eta Leo", 10.12, 16.76, 3.48], ["Algieba", 10.33, 19.84, 2.08], ["Adhafera", 10.28, 23.42, 3.43], ["Eps Leo", 9.76, 23.77, 2.98], ["Zosma", 11.24, 20.52, 2.56], ["Chort", 11.24, 15.43, 3.33], ["Denebola", 11.82, 14.57, 2.14]],
      edges: [[0, 1], [1, 2], [2, 3], [3, 4], [2, 5], [5, 6], [6, 0], [5, 7], [7, 6]] },
    { abbr: "Gem", stars: [["Pollux", 7.76, 28.03, 1.14], ["Castor", 7.58, 31.89, 1.58], ["Mebsuta", 6.73, 25.13, 3.06], ["Propus", 6.25, 22.51, 3.30], ["Wasat", 7.34, 21.98, 3.53], ["Mekbuda", 7.07, 20.57, 3.90], ["Alhena", 6.63, 16.40, 1.92], ["Tejat", 6.38, 22.51, 2.87]],
      edges: [[1, 0], [1, 2], [2, 3], [0, 4], [4, 5], [5, 6], [2, 7]] },
    { abbr: "Aur", stars: [["Capella", 5.28, 45.99, 0.08], ["Menkalinan", 5.99, 44.95, 1.90], ["Mahasim", 5.99, 37.21, 2.62], ["Elnath", 5.44, 28.61, 1.65], ["Hassaleh", 4.95, 33.17, 2.69], ["Almaaz", 5.03, 43.82, 2.99]],
      edges: [[0, 1], [1, 2], [2, 3], [3, 4], [4, 5], [5, 0]] },
    { abbr: "Per", stars: [["Mirfak", 3.41, 49.86, 1.79], ["Gamma Per", 3.08, 53.51, 2.91], ["Delta Per", 3.72, 47.79, 3.01], ["Eps Per", 3.96, 40.01, 2.89], ["Zeta Per", 3.90, 31.88, 2.85], ["Algol", 3.14, 40.96, 2.12]],
      edges: [[1, 0], [0, 2], [2, 3], [3, 4], [0, 5]] },
    { abbr: "And", stars: [["Alpheratz", 0.14, 29.09, 2.06], ["Delta And", 0.66, 30.86, 3.27], ["Mirach", 1.16, 35.62, 2.05], ["Almach", 2.06, 42.33, 2.10]],
      edges: [[0, 1], [1, 2], [2, 3]] },
    { abbr: "Peg", stars: [["Markab", 23.08, 15.21, 2.49], ["Scheat", 23.06, 28.08, 2.42], ["Alpheratz", 0.14, 29.09, 2.06], ["Algenib", 0.22, 15.18, 2.83], ["Enif", 21.74, 9.88, 2.39]],
      edges: [[0, 1], [1, 2], [2, 3], [3, 0], [0, 4]] },
    { abbr: "Dra", stars: [["Eltanin", 17.94, 51.49, 2.36], ["Grumium", 17.89, 56.87, 3.73], ["Rastaban", 17.51, 52.30, 2.79], ["Altais", 19.21, 67.66, 3.07], ["Aldhibah", 17.15, 65.71, 3.17], ["Edasich", 15.42, 58.97, 3.29], ["Thuban", 14.07, 64.38, 3.65]],
      edges: [[0, 1], [2, 0], [1, 3], [3, 4], [4, 5], [5, 6]] },
    { abbr: "Cep", stars: [["Alderamin", 21.31, 62.59, 2.45], ["Alfirk", 21.48, 70.56, 3.23], ["Errai", 23.66, 77.63, 3.21], ["Iota Cep", 22.83, 66.20, 3.52], ["Zeta Cep", 22.18, 58.20, 3.39]],
      edges: [[0, 1], [1, 2], [2, 3], [3, 4], [4, 0]] },
    { abbr: "Ori", stars: [["Betelgeuse", 5.92, 7.41, 0.45], ["Bellatrix", 5.42, 6.35, 1.64], ["Meissa", 5.59, 9.93, 3.39], ["Mintaka", 5.53, -0.30, 2.23], ["Alnilam", 5.60, -1.20, 1.69], ["Alnitak", 5.68, -1.94, 1.74], ["Saiph", 5.80, -9.67, 2.07], ["Rigel", 5.24, -8.20, 0.18]],
      edges: [[1, 0], [0, 2], [2, 1], [1, 3], [3, 4], [4, 5], [5, 0], [5, 6], [6, 7], [7, 3]] },
    { abbr: "Tau", stars: [["Aldebaran", 4.60, 16.51, 0.87], ["Ain", 4.48, 19.18, 3.53], ["Elnath", 5.44, 28.61, 1.65], ["Hyadum", 4.33, 15.63, 3.65], ["Lambda Tau", 4.01, 12.49, 3.41], ["Zeta Tau", 5.63, 21.14, 3.00]],
      edges: [[4, 3], [3, 0], [0, 1], [1, 2], [0, 5]] },
    { abbr: "Ari", stars: [["Hamal", 2.12, 23.46, 2.00], ["Sheratan", 1.91, 20.81, 2.64], ["Mesarthim", 1.89, 19.29, 3.86], ["41 Ari", 2.83, 27.26, 3.61]],
      edges: [[0, 1], [1, 2], [0, 3]] },
    { abbr: "Tri", stars: [["Beta Tri", 2.16, 34.99, 3.00], ["Mothallah", 1.88, 29.59, 3.42], ["Gamma Tri", 2.29, 33.85, 4.01]],
      edges: [[1, 0], [0, 2], [2, 1]] },
    { abbr: "CMi", stars: [["Procyon", 7.66, 5.22, 0.34], ["Gomeisa", 7.45, 8.29, 2.89]],
      edges: [[0, 1]] },
    { abbr: "CVn", stars: [["Cor Caroli", 12.93, 38.32, 2.89], ["Chara", 12.56, 41.36, 4.24]],
      edges: [[0, 1]] },
  ];

  // One row per star. A star shared by two figures (Alpheratz, Elnath) gets one
  // row under the first constellation; each edge is listed at its first star.
  const rows = new Map();
  for (const c of CATALOGUE) {
    for (const [name, ra, dec, mag] of c.stars) {
      if (!rows.has(name)) rows.set(name, { [STAR_ID]: name, [RA]: ra, [DEC]: dec, [MAG]: mag, [CONSTELLATION]: c.abbr, links: [] });
    }
    for (const [a, b] of c.edges) rows.get(c.stars[a][0]).links.push(c.stars[b][0]);
  }
  const stars = [...rows.values()].map(({ links, ...row }) => ({ ...row, [LINKS]: links.length ? links.join(";") : null }));

  // Bright stars outside the figures: real catalogue positions, no links.
  const UNLINKED = [["Sirius", 6.75, -16.72, -1.46], ["Altair", 19.85, 8.87, 0.76], ["Spica", 13.42, -11.16, 0.98], ["Antares", 16.49, -26.43, 1.06], ["Fomalhaut", 22.96, -29.62, 1.17], ["Adhara", 6.98, -28.97, 1.50], ["Wezen", 7.14, -26.39, 1.83], ["Mirzam", 6.38, -17.96, 1.98], ["Alphard", 9.46, -8.66, 1.98], ["Diphda", 0.73, -17.99, 2.04], ["Nunki", 18.92, -26.30, 2.05], ["Rasalhague", 17.58, 12.56, 2.08]];
  const loose = UNLINKED.map(([name, ra, dec, mag]) => ({ [STAR_ID]: name, [RA]: ra, [DEC]: dec, [MAG]: mag, [CONSTELLATION]: null, [LINKS]: null }));
  return [...stars, ...loose];
})();

// Plot: reads only data and the constants above
const placed = data.filter((d) => d[RA] != null && d[DEC] != null && d[MAG] != null);
const figureStars = placed.filter((d) => d[CONSTELLATION] != null);
const byId = new Map(placed.map((d) => [d[STAR_ID], d]));
const pos = (d) => project(d[RA], d[DEC]);

// Stick figures: every link joins the listed star to the star it names.
const constLines = [];
for (const d of placed) {
  for (const id of (d[LINKS] ?? "").split(";")) {
    if (byId.has(id)) constLines.push({ coords: [pos(d), pos(byId.get(id))] });
  }
}

// Coordinate grid: declination circles, right-ascension radials and the boundary.
const decCircle = (dec) => {
  const pts = [];
  for (let ra = 0; ra <= 24.0001; ra += 0.2) pts.push(project(ra, dec));
  return { coords: pts };
};
const gridLines = GRID_DEC.map(decCircle);
for (let ra = 0; ra < 24; ra += GRID_RA_STEP) gridLines.push({ coords: [project(ra, 86), project(ra, DEC_LIMIT)] });

// Ecliptic (dashed): the sun's path, converted from ecliptic longitude to RA/Dec.
const eps = (ECLIPTIC_TILT * Math.PI) / 180;
const ecliptic = [];
for (let lam = 0; lam <= 360; lam += 2) {
  const L = (lam * Math.PI) / 180;
  let ra = Math.atan2(Math.cos(eps) * Math.sin(L), Math.cos(L));
  if (ra < 0) ra += 2 * Math.PI;
  const dec = (Math.asin(Math.sin(eps) * Math.sin(L)) * 180) / Math.PI;
  ecliptic.push(project((ra / (2 * Math.PI)) * 24, dec));
}

// RA labels just outside the boundary, dec labels along one radial.
const raTicks = [];
for (let ra = 0; ra < 24; ra += GRID_RA_STEP) raTicks.push({ value: project(ra, DEC_LIMIT - 8), name: `${ra}h` });
const decTicks = GRID_DEC.map((dec) => ({ value: project(DEC_TICK_RA, dec), name: `${dec >= 0 ? "+" : ""}${dec}°` }));

// Magnitude drives point size and the Imprint sequential ramp (marks stops:
// stars are colored points on the page); bright = high end (pale on the dark
// page, dark on the light page), faint = low end.
const mags = placed.map((d) => d[MAG]);
const magMin = Math.min(...mags);
const magMax = Math.max(...mags);
// On the dark sky the ramp runs through its pale upper end only, so every named
// star reads white to pale blue; size still carries the magnitude.
const rampLow = window.ANYPLOT_THEME === "dark" ? 0.8 : 0;
const ramp = Array.from({ length: 256 }, (_, k) => rampAt(t.seqMarks, rampLow + (1 - rampLow) * (1 - k / 255)));
const starSize = (mag) => 4 + ((magMax - mag) / (magMax - magMin)) * 22;

// Constellation names start at the centroid of their stars; a name that would sit
// on a star, a stick line, the ecliptic or another name moves along rings around
// the centroid to the nearest spot clear of all of them (the stars never move).
const PX_PER_UNIT = 4.3; // approx. CSS pixels per projected unit
const LABEL_HALF = [4.4, 2.6]; // half width and height of a name, projected units
const sampled = (coords) => coords.slice(1).flatMap((q, i) => {
  const p = coords[i];
  const n = Math.max(1, Math.ceil(Math.hypot(q[0] - p[0], q[1] - p[1]) / 0.6));
  return Array.from({ length: n + 1 }, (_, k) => [p[0] + ((q[0] - p[0]) * k) / n, p[1] + ((q[1] - p[1]) * k) / n]);
});
const lineDots = [...constLines.flatMap((l) => sampled(l.coords)), ...sampled(ecliptic)];
const placedLabels = [];
const labelClear = (x, y) =>
  lineDots.every(([lx, ly]) => Math.abs(lx - x) > LABEL_HALF[0] || Math.abs(ly - y) > LABEL_HALF[1]) &&
  placedLabels.every(([px, py]) => Math.abs(px - x) > 2 * LABEL_HALF[0] || Math.abs(py - y) > 2 * LABEL_HALF[1]) &&
  placed.every((d) => {
    const [sx, sy] = pos(d);
    const gap = Math.hypot(Math.max(Math.abs(sx - x) - LABEL_HALF[0], 0), Math.max(Math.abs(sy - y) - LABEL_HALF[1], 0));
    return gap > starSize(d[MAG]) / 2 / PX_PER_UNIT + 1;
  });
const constLabels = [...new Set(figureStars.map((d) => d[CONSTELLATION]))].map((abbr) => {
  const pts = figureStars.filter((d) => d[CONSTELLATION] === abbr).map(pos);
  const cx = pts.reduce((s, p) => s + p[0], 0) / pts.length;
  const cy = pts.reduce((s, p) => s + p[1], 0) / pts.length;
  let best = [cx, cy];
  search: for (let ring = 0; ring <= 24; ring += 1) {
    for (let a = 0; a < 360; a += 10) {
      const x = cx + ring * Math.cos((a * Math.PI) / 180);
      const y = cy + ring * Math.sin((a * Math.PI) / 180);
      if (Math.hypot(x, y) < R_MAX - 6 && labelClear(x, y)) { best = [x, y]; break search; }
    }
  }
  placedLabels.push(best);
  return { value: best, name: abbr };
});

const chart = echarts.init(document.getElementById("container"));
const glow = window.ANYPLOT_THEME === "dark" ? 7 : 0;
const labelShadow = { textShadowColor: t.pageBg, textShadowBlur: 6 };

const series = [
  { id: "grid", type: "lines", coordinateSystem: "cartesian2d", polyline: true, silent: true,
    lineStyle: { color: t.grid, width: 1 }, data: gridLines },
  { id: "boundary", type: "lines", coordinateSystem: "cartesian2d", polyline: true, silent: true,
    lineStyle: { color: t.inkSoft, width: 1.6, opacity: 0.55 }, data: [decCircle(DEC_LIMIT)] },
  { id: "ecliptic", type: "lines", coordinateSystem: "cartesian2d", polyline: true, silent: true,
    lineStyle: { color: t.inkSoft, width: 1.6, opacity: 0.55, type: "dashed" }, data: [{ coords: ecliptic }] },
  { id: "constlines", type: "lines", coordinateSystem: "cartesian2d", polyline: true, silent: true,
    lineStyle: { color: t.inkSoft, width: 1.2, opacity: 0.40 }, data: constLines },
  { id: "named-stars", type: "scatter", coordinateSystem: "cartesian2d",
    emphasis: { disabled: true }, symbolSize: (d) => starSize(d[2]),
    itemStyle: { borderColor: t.pageBg, borderWidth: 0.5, shadowBlur: glow, shadowColor: t.inkSoft },
    data: placed.map((d) => [...pos(d), d[MAG], d[STAR_ID]]) },
  { id: "const-labels", type: "scatter", coordinateSystem: "cartesian2d", silent: true,
    symbolSize: 6, itemStyle: { color: "transparent" },
    label: { show: true, formatter: "{b}", color: t.inkSoft, fontSize: 15, fontWeight: 500,
             fontStyle: "italic", ...labelShadow }, data: constLabels },
  { id: "ra-ticks", type: "scatter", coordinateSystem: "cartesian2d", silent: true,
    symbolSize: 6, itemStyle: { color: "transparent" },
    label: { show: true, formatter: "{b}", color: t.inkSoft, fontSize: 13, ...labelShadow }, data: raTicks },
  { id: "dec-ticks", type: "scatter", coordinateSystem: "cartesian2d", silent: true,
    symbolSize: 6, itemStyle: { color: "transparent" },
    label: { show: true, position: "right", formatter: "{b}", color: t.inkSoft, fontSize: 13, ...labelShadow }, data: decTicks },
];

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "star-chart-constellation · javascript · echarts · anyplot.ai",
    left: "center", top: 24, textStyle: { color: t.ink, fontSize: 22, fontWeight: 600 },
  },
  grid: { left: 60, right: 60, top: 100, bottom: 20 },
  visualMap: {
    type: "continuous", min: magMin, max: magMax, dimension: 2,
    seriesIndex: series.findIndex((s) => s.id === "named-stars"),
    calculable: false, orient: "vertical", left: 28, bottom: 36,
    itemWidth: 18, itemHeight: 150,
    text: [`faint\n${magMax.toFixed(1)}`, `bright\n${magMin.toFixed(1)}`], textGap: 10,
    textStyle: { color: t.inkSoft, fontSize: 13 },
    inRange: { color: ramp },
  },
  xAxis: { type: "value", min: -EXTENT, max: EXTENT, show: false },
  yAxis: { type: "value", min: -EXTENT, max: EXTENT, show: false },
  series,
});

chart.on("finished", () => { window.__anyplotReady = true; });
