// anyplot.ai
// star-chart-constellation: Star Chart with Constellations
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15
//# anyplot-orientation: square

// A north-polar azimuthal-equidistant sky map. Stars are plotted by Right
// Ascension / Declination, sized by apparent magnitude (brighter = larger), with
// constellation stick-figure lines, an RA/Dec coordinate grid and the ecliptic.
//
// Imprint palette note: the spec asks for pale/white stars on a night sky, but
// anyplot's brand contract is stronger — the page surface is cream (#FAF8F1) on
// light and near-black (#1A1A17) on dark, and the first categorical series is
// ALWAYS brand green #009E73. Stars are brand green on the light page and pale ink
// on the dark sky; constellation lines, grid, ticks and labels use theme-adaptive
// chrome tokens.

const t = window.ANYPLOT_TOKENS;
// Stars: brand green #009E73 (Imprint position 1) on the light page; pale ink on
// the near-black dark sky, as the spec asks for white or pale stars at night.
const BRAND = t.theme === "dark" ? t.ink : t.palette[0];

// Soft theme-adaptive tone for the constellation stick-figures (structural).
const LINE_COL = t.theme === "dark" ? "rgba(184,183,176,0.55)" : "rgba(74,74,68,0.50)";

// Columns: set these to your data's column names
const STAR = "star_id"; // role: star_id
const RA = "ra"; // role: ra
const DEC = "dec"; // role: dec
const MAG = "magnitude"; // role: magnitude
const CON = "constellation"; // role: constellation
const LINKS = "links"; // role: links

// Constants
const R_SKY = 90; // radius of the sky disc: the celestial equator, dec 0
const AXIS_LIMIT = R_SKY * 1.14; // room around the disc for the RA tick labels

// Data: replace this block with your own records, one object per row.
// Real positions and magnitudes: stars of 21 northern constellations, then bright
// stars outside any figure (no constellation, no links). Every row is a real star.
const catalog = [
  { [STAR]: "Dubhe", [RA]: 11.062, [DEC]: 61.75, [MAG]: 1.79, [CON]: "UMa", [LINKS]: "Merak" },
  { [STAR]: "Merak", [RA]: 11.030, [DEC]: 56.38, [MAG]: 2.37, [CON]: "UMa", [LINKS]: "Phecda" },
  { [STAR]: "Phecda", [RA]: 11.897, [DEC]: 53.69, [MAG]: 2.44, [CON]: "UMa", [LINKS]: "Megrez" },
  { [STAR]: "Megrez", [RA]: 12.257, [DEC]: 57.03, [MAG]: 3.31, [CON]: "UMa", [LINKS]: "Dubhe;Alioth" },
  { [STAR]: "Alioth", [RA]: 12.900, [DEC]: 55.96, [MAG]: 1.77, [CON]: "UMa", [LINKS]: "Mizar" },
  { [STAR]: "Mizar", [RA]: 13.399, [DEC]: 54.93, [MAG]: 2.04, [CON]: "UMa", [LINKS]: "Alkaid" },
  { [STAR]: "Alkaid", [RA]: 13.792, [DEC]: 49.31, [MAG]: 1.86, [CON]: "UMa", [LINKS]: null },
  { [STAR]: "Polaris", [RA]: 2.530, [DEC]: 89.26, [MAG]: 1.98, [CON]: "UMi", [LINKS]: "Yildun" },
  { [STAR]: "Yildun", [RA]: 17.537, [DEC]: 86.59, [MAG]: 4.36, [CON]: "UMi", [LINKS]: "EpsUMi" },
  { [STAR]: "EpsUMi", [RA]: 16.766, [DEC]: 82.04, [MAG]: 4.21, [CON]: "UMi", [LINKS]: "ZetUMi" },
  { [STAR]: "ZetUMi", [RA]: 15.734, [DEC]: 77.79, [MAG]: 4.32, [CON]: "UMi", [LINKS]: "EtaUMi" },
  { [STAR]: "EtaUMi", [RA]: 16.291, [DEC]: 75.76, [MAG]: 4.95, [CON]: "UMi", [LINKS]: "Pherkad" },
  { [STAR]: "Pherkad", [RA]: 15.345, [DEC]: 71.83, [MAG]: 3.05, [CON]: "UMi", [LINKS]: "Kochab" },
  { [STAR]: "Kochab", [RA]: 14.845, [DEC]: 74.16, [MAG]: 2.08, [CON]: "UMi", [LINKS]: "ZetUMi" },
  { [STAR]: "Caph", [RA]: 0.153, [DEC]: 59.15, [MAG]: 2.27, [CON]: "Cas", [LINKS]: "Schedar" },
  { [STAR]: "Schedar", [RA]: 0.675, [DEC]: 56.54, [MAG]: 2.24, [CON]: "Cas", [LINKS]: "Cih" },
  { [STAR]: "Cih", [RA]: 0.945, [DEC]: 60.72, [MAG]: 2.47, [CON]: "Cas", [LINKS]: "Ruchbah" },
  { [STAR]: "Ruchbah", [RA]: 1.430, [DEC]: 60.24, [MAG]: 2.68, [CON]: "Cas", [LINKS]: "Segin" },
  { [STAR]: "Segin", [RA]: 1.907, [DEC]: 63.67, [MAG]: 3.38, [CON]: "Cas", [LINKS]: null },
  { [STAR]: "Alderamin", [RA]: 21.310, [DEC]: 62.59, [MAG]: 2.45, [CON]: "Cep", [LINKS]: "ZetCep" },
  { [STAR]: "ZetCep", [RA]: 22.181, [DEC]: 58.20, [MAG]: 3.35, [CON]: "Cep", [LINKS]: "DelCep" },
  { [STAR]: "DelCep", [RA]: 22.477, [DEC]: 58.42, [MAG]: 4.07, [CON]: "Cep", [LINKS]: "IotCep" },
  { [STAR]: "IotCep", [RA]: 22.828, [DEC]: 66.20, [MAG]: 3.52, [CON]: "Cep", [LINKS]: "Errai;Alfirk" },
  { [STAR]: "Errai", [RA]: 23.656, [DEC]: 77.63, [MAG]: 3.21, [CON]: "Cep", [LINKS]: "Alfirk" },
  { [STAR]: "Alfirk", [RA]: 21.477, [DEC]: 70.56, [MAG]: 3.23, [CON]: "Cep", [LINKS]: "Alderamin" },
  { [STAR]: "Deneb", [RA]: 20.690, [DEC]: 45.28, [MAG]: 1.25, [CON]: "Cyg", [LINKS]: "Sadr" },
  { [STAR]: "Sadr", [RA]: 20.370, [DEC]: 40.26, [MAG]: 2.23, [CON]: "Cyg", [LINKS]: "Albireo;Gienah" },
  { [STAR]: "Gienah", [RA]: 20.770, [DEC]: 33.97, [MAG]: 2.48, [CON]: "Cyg", [LINKS]: null },
  { [STAR]: "Fawaris", [RA]: 19.750, [DEC]: 45.13, [MAG]: 2.87, [CON]: "Cyg", [LINKS]: "Sadr" },
  { [STAR]: "Albireo", [RA]: 19.512, [DEC]: 27.96, [MAG]: 3.18, [CON]: "Cyg", [LINKS]: null },
  { [STAR]: "Vega", [RA]: 18.615, [DEC]: 38.78, [MAG]: 0.03, [CON]: "Lyr", [LINKS]: "ZetLyr" },
  { [STAR]: "Sheliak", [RA]: 18.835, [DEC]: 33.36, [MAG]: 3.52, [CON]: "Lyr", [LINKS]: "ZetLyr" },
  { [STAR]: "Sulafat", [RA]: 18.982, [DEC]: 32.69, [MAG]: 3.25, [CON]: "Lyr", [LINKS]: "Sheliak" },
  { [STAR]: "DelLyr", [RA]: 18.908, [DEC]: 36.90, [MAG]: 4.30, [CON]: "Lyr", [LINKS]: "Sulafat" },
  { [STAR]: "ZetLyr", [RA]: 18.746, [DEC]: 37.60, [MAG]: 4.36, [CON]: "Lyr", [LINKS]: "DelLyr" },
  { [STAR]: "Eltanin", [RA]: 17.943, [DEC]: 51.49, [MAG]: 2.23, [CON]: "Dra", [LINKS]: "Rastaban" },
  { [STAR]: "Rastaban", [RA]: 17.507, [DEC]: 52.30, [MAG]: 2.79, [CON]: "Dra", [LINKS]: "NuDra" },
  { [STAR]: "Grumium", [RA]: 17.892, [DEC]: 56.87, [MAG]: 3.75, [CON]: "Dra", [LINKS]: "Eltanin;Altais" },
  { [STAR]: "NuDra", [RA]: 17.538, [DEC]: 55.18, [MAG]: 4.88, [CON]: "Dra", [LINKS]: "Grumium" },
  { [STAR]: "Altais", [RA]: 19.209, [DEC]: 67.66, [MAG]: 3.07, [CON]: "Dra", [LINKS]: "ZetDra" },
  { [STAR]: "ZetDra", [RA]: 17.146, [DEC]: 65.71, [MAG]: 3.17, [CON]: "Dra", [LINKS]: "Edasich" },
  { [STAR]: "Edasich", [RA]: 15.415, [DEC]: 58.97, [MAG]: 3.29, [CON]: "Dra", [LINKS]: "Thuban" },
  { [STAR]: "Thuban", [RA]: 14.073, [DEC]: 64.38, [MAG]: 3.65, [CON]: "Dra", [LINKS]: "KapDra" },
  { [STAR]: "KapDra", [RA]: 12.558, [DEC]: 69.79, [MAG]: 3.82, [CON]: "Dra", [LINKS]: "LamDra" },
  { [STAR]: "LamDra", [RA]: 11.523, [DEC]: 69.33, [MAG]: 3.84, [CON]: "Dra", [LINKS]: null },
  { [STAR]: "Arcturus", [RA]: 14.261, [DEC]: 19.18, [MAG]: -0.05, [CON]: "Boo", [LINKS]: "Muphrid;Izar" },
  { [STAR]: "Nekkar", [RA]: 15.032, [DEC]: 40.39, [MAG]: 3.49, [CON]: "Boo", [LINKS]: "Seginus" },
  { [STAR]: "Seginus", [RA]: 14.535, [DEC]: 38.31, [MAG]: 3.03, [CON]: "Boo", [LINKS]: "Arcturus" },
  { [STAR]: "Izar", [RA]: 14.749, [DEC]: 27.07, [MAG]: 2.37, [CON]: "Boo", [LINKS]: "DelBoo" },
  { [STAR]: "DelBoo", [RA]: 15.258, [DEC]: 33.31, [MAG]: 3.46, [CON]: "Boo", [LINKS]: "Nekkar" },
  { [STAR]: "Muphrid", [RA]: 13.911, [DEC]: 18.40, [MAG]: 2.68, [CON]: "Boo", [LINKS]: null },
  { [STAR]: "Alphecca", [RA]: 15.578, [DEC]: 26.71, [MAG]: 2.22, [CON]: "CrB", [LINKS]: "GamCrB" },
  { [STAR]: "BetCrB", [RA]: 15.464, [DEC]: 29.10, [MAG]: 3.66, [CON]: "CrB", [LINKS]: "Alphecca" },
  { [STAR]: "GamCrB", [RA]: 15.713, [DEC]: 26.30, [MAG]: 3.81, [CON]: "CrB", [LINKS]: "DelCrB" },
  { [STAR]: "TheCrB", [RA]: 15.553, [DEC]: 31.36, [MAG]: 4.14, [CON]: "CrB", [LINKS]: "BetCrB" },
  { [STAR]: "DelCrB", [RA]: 15.827, [DEC]: 26.07, [MAG]: 4.59, [CON]: "CrB", [LINKS]: "EpsCrB" },
  { [STAR]: "EpsCrB", [RA]: 15.958, [DEC]: 26.88, [MAG]: 4.13, [CON]: "CrB", [LINKS]: null },
  { [STAR]: "ZetHer", [RA]: 16.688, [DEC]: 31.60, [MAG]: 2.81, [CON]: "Her", [LINKS]: "EtaHer;Korneph" },
  { [STAR]: "EtaHer", [RA]: 16.715, [DEC]: 38.92, [MAG]: 3.48, [CON]: "Her", [LINKS]: "PiHer" },
  { [STAR]: "PiHer", [RA]: 17.251, [DEC]: 36.81, [MAG]: 3.16, [CON]: "Her", [LINKS]: "EpsHer" },
  { [STAR]: "EpsHer", [RA]: 17.005, [DEC]: 30.93, [MAG]: 3.92, [CON]: "Her", [LINKS]: "ZetHer;DelHer" },
  { [STAR]: "Korneph", [RA]: 16.504, [DEC]: 21.49, [MAG]: 2.78, [CON]: "Her", [LINKS]: null },
  { [STAR]: "DelHer", [RA]: 17.250, [DEC]: 24.84, [MAG]: 3.12, [CON]: "Her", [LINKS]: null },
  { [STAR]: "Alpheratz", [RA]: 0.140, [DEC]: 29.09, [MAG]: 2.06, [CON]: "And", [LINKS]: "Scheat;DelAnd" },
  { [STAR]: "Scheat", [RA]: 23.063, [DEC]: 28.08, [MAG]: 2.42, [CON]: "Peg", [LINKS]: "Markab" },
  { [STAR]: "Markab", [RA]: 23.079, [DEC]: 15.21, [MAG]: 2.48, [CON]: "Peg", [LINKS]: "Algenib" },
  { [STAR]: "Algenib", [RA]: 0.221, [DEC]: 15.18, [MAG]: 2.83, [CON]: "Peg", [LINKS]: "Alpheratz" },
  { [STAR]: "Mirach", [RA]: 1.162, [DEC]: 35.62, [MAG]: 2.05, [CON]: "And", [LINKS]: "Almach" },
  { [STAR]: "Almach", [RA]: 2.065, [DEC]: 42.33, [MAG]: 2.10, [CON]: "And", [LINKS]: null },
  { [STAR]: "DelAnd", [RA]: 0.655, [DEC]: 30.86, [MAG]: 3.27, [CON]: "And", [LINKS]: "Mirach" },
  { [STAR]: "Mirfak", [RA]: 3.405, [DEC]: 49.86, [MAG]: 1.79, [CON]: "Per", [LINKS]: "DelPer;Algol" },
  { [STAR]: "Algol", [RA]: 3.136, [DEC]: 40.96, [MAG]: 2.12, [CON]: "Per", [LINKS]: null },
  { [STAR]: "GamPer", [RA]: 3.080, [DEC]: 53.51, [MAG]: 2.91, [CON]: "Per", [LINKS]: "Mirfak" },
  { [STAR]: "DelPer", [RA]: 3.715, [DEC]: 47.79, [MAG]: 3.01, [CON]: "Per", [LINKS]: "EpsPer" },
  { [STAR]: "EpsPer", [RA]: 3.964, [DEC]: 40.01, [MAG]: 2.90, [CON]: "Per", [LINKS]: "ZetPer" },
  { [STAR]: "ZetPer", [RA]: 3.902, [DEC]: 31.88, [MAG]: 2.85, [CON]: "Per", [LINKS]: null },
  { [STAR]: "Capella", [RA]: 5.278, [DEC]: 45.998, [MAG]: 0.08, [CON]: "Aur", [LINKS]: "Almaaz" },
  { [STAR]: "Menkalinan", [RA]: 5.992, [DEC]: 44.95, [MAG]: 1.90, [CON]: "Aur", [LINKS]: "Capella" },
  { [STAR]: "Mahasim", [RA]: 5.995, [DEC]: 37.21, [MAG]: 2.62, [CON]: "Aur", [LINKS]: "Menkalinan" },
  { [STAR]: "Hassaleh", [RA]: 4.950, [DEC]: 33.17, [MAG]: 2.69, [CON]: "Aur", [LINKS]: "Mahasim" },
  { [STAR]: "Almaaz", [RA]: 5.033, [DEC]: 43.82, [MAG]: 2.99, [CON]: "Aur", [LINKS]: "Hassaleh" },
  { [STAR]: "Castor", [RA]: 7.577, [DEC]: 31.89, [MAG]: 1.58, [CON]: "Gem", [LINKS]: "Pollux;Mebsuta" },
  { [STAR]: "Pollux", [RA]: 7.755, [DEC]: 28.03, [MAG]: 1.16, [CON]: "Gem", [LINKS]: "Wasat" },
  { [STAR]: "Alhena", [RA]: 6.629, [DEC]: 16.40, [MAG]: 1.92, [CON]: "Gem", [LINKS]: null },
  { [STAR]: "Wasat", [RA]: 7.335, [DEC]: 21.98, [MAG]: 3.53, [CON]: "Gem", [LINKS]: "Alhena" },
  { [STAR]: "Mebsuta", [RA]: 6.732, [DEC]: 25.13, [MAG]: 3.06, [CON]: "Gem", [LINKS]: "Tejat" },
  { [STAR]: "Tejat", [RA]: 6.383, [DEC]: 22.51, [MAG]: 2.87, [CON]: "Gem", [LINKS]: null },
  { [STAR]: "Regulus", [RA]: 10.139, [DEC]: 11.97, [MAG]: 1.40, [CON]: "Leo", [LINKS]: "TheLeo" },
  { [STAR]: "Denebola", [RA]: 11.818, [DEC]: 14.57, [MAG]: 2.14, [CON]: "Leo", [LINKS]: "Zosma" },
  { [STAR]: "Algieba", [RA]: 10.333, [DEC]: 19.84, [MAG]: 2.08, [CON]: "Leo", [LINKS]: "EtaLeo" },
  { [STAR]: "Zosma", [RA]: 11.235, [DEC]: 20.52, [MAG]: 2.56, [CON]: "Leo", [LINKS]: "Algieba" },
  { [STAR]: "EpsLeo", [RA]: 9.764, [DEC]: 23.77, [MAG]: 2.97, [CON]: "Leo", [LINKS]: "Algieba" },
  { [STAR]: "EtaLeo", [RA]: 10.122, [DEC]: 16.76, [MAG]: 3.49, [CON]: "Leo", [LINKS]: "Regulus" },
  { [STAR]: "TheLeo", [RA]: 11.237, [DEC]: 15.43, [MAG]: 3.33, [CON]: "Leo", [LINKS]: "Denebola" },
  { [STAR]: "Altair", [RA]: 19.846, [DEC]: 8.87, [MAG]: 0.76, [CON]: "Aql", [LINKS]: "Alshain;ZetAql" },
  { [STAR]: "Tarazed", [RA]: 19.771, [DEC]: 10.61, [MAG]: 2.72, [CON]: "Aql", [LINKS]: "Altair" },
  { [STAR]: "Alshain", [RA]: 19.922, [DEC]: 6.41, [MAG]: 3.71, [CON]: "Aql", [LINKS]: null },
  { [STAR]: "ZetAql", [RA]: 19.090, [DEC]: 13.86, [MAG]: 2.99, [CON]: "Aql", [LINKS]: null },
  { [STAR]: "BetTri", [RA]: 2.159, [DEC]: 34.99, [MAG]: 3.00, [CON]: "Tri", [LINKS]: "Mothallah" },
  { [STAR]: "Mothallah", [RA]: 1.884, [DEC]: 29.58, [MAG]: 3.41, [CON]: "Tri", [LINKS]: "GamTri" },
  { [STAR]: "GamTri", [RA]: 2.288, [DEC]: 33.85, [MAG]: 4.01, [CON]: "Tri", [LINKS]: "BetTri" },
  { [STAR]: "BetLac", [RA]: 22.392, [DEC]: 52.23, [MAG]: 4.43, [CON]: "Lac", [LINKS]: "AlpLac" },
  { [STAR]: "AlpLac", [RA]: 22.522, [DEC]: 50.28, [MAG]: 3.77, [CON]: "Lac", [LINKS]: "FiveLac" },
  { [STAR]: "FiveLac", [RA]: 22.492, [DEC]: 47.71, [MAG]: 4.36, [CON]: "Lac", [LINKS]: null },
  { [STAR]: "Sualocin", [RA]: 20.660, [DEC]: 15.91, [MAG]: 3.77, [CON]: "Del", [LINKS]: "GamDel" },
  { [STAR]: "Rotanev", [RA]: 20.626, [DEC]: 14.60, [MAG]: 3.63, [CON]: "Del", [LINKS]: "Sualocin" },
  { [STAR]: "DelDel", [RA]: 20.724, [DEC]: 15.07, [MAG]: 4.43, [CON]: "Del", [LINKS]: "Rotanev" },
  { [STAR]: "GamDel", [RA]: 20.777, [DEC]: 16.12, [MAG]: 4.27, [CON]: "Del", [LINKS]: "DelDel" },
  { [STAR]: "EpsDel", [RA]: 20.554, [DEC]: 11.30, [MAG]: 4.03, [CON]: "Del", [LINKS]: "Rotanev" },
  { [STAR]: "Procyon", [RA]: 7.655, [DEC]: 5.22, [MAG]: 0.34, [CON]: "CMi", [LINKS]: "Gomeisa" },
  { [STAR]: "Gomeisa", [RA]: 7.452, [DEC]: 8.29, [MAG]: 2.89, [CON]: "CMi", [LINKS]: null },
  { [STAR]: "Betelgeuse", [RA]: 5.920, [DEC]: 7.41, [MAG]: 0.45, [CON]: null, [LINKS]: null },
  { [STAR]: "Aldebaran", [RA]: 4.599, [DEC]: 16.51, [MAG]: 0.87, [CON]: null, [LINKS]: null },
  { [STAR]: "Bellatrix", [RA]: 5.419, [DEC]: 6.35, [MAG]: 1.64, [CON]: null, [LINKS]: null },
  { [STAR]: "Elnath", [RA]: 5.438, [DEC]: 28.61, [MAG]: 1.65, [CON]: null, [LINKS]: null },
  { [STAR]: "Hamal", [RA]: 2.120, [DEC]: 23.46, [MAG]: 2.01, [CON]: null, [LINKS]: null },
  { [STAR]: "Rasalhague", [RA]: 17.582, [DEC]: 12.56, [MAG]: 2.08, [CON]: null, [LINKS]: null },
];

const data = catalog;

// Plot: reads only data and the constants above
// North-polar azimuthal equidistant: radius = co-latitude (90 - dec); the pole
// sits at the centre and the celestial equator (dec 0) is the outer boundary.
// RA grows clockwise from 0h at the top, as the sky is seen from the ground.
const DEG = Math.PI / 180;
function project(raH, dec) {
  const ang = raH * 15 * DEG;
  const r = R_SKY - dec;
  return [r * Math.sin(ang), r * Math.cos(ang)];
}

// Magnitude -> marker radius (CSS px in the 1200px mount space): brighter = larger.
const mags = data.map((d) => d[MAG]).filter((v) => v != null);
const magMin = Math.min(...mags);
const magMax = 6.4; // faintest magnitude of the size scale
function radius(mag) {
  const v = Math.max(0, Math.min(1, (magMax - mag) / (magMax - magMin)));
  return 1.0 + 5.2 * Math.pow(v, 1.5);
}

const sky = data.filter((d) => d[RA] != null && d[DEC] != null && d[MAG] != null);
const pointOf = (d) => {
  const [x, y] = project(d[RA], d[DEC]);
  return { x, y, name: d[STAR], mag: d[MAG], marker: { radius: radius(d[MAG]) } };
};
const starData = sky.map(pointOf);

// Stick figures: one null-separated polyline segment per link.
const byId = new Map(sky.map((d) => [d[STAR], d]));
const constLines = [];
const segments = [];
for (const a of sky) {
  for (const id of a[LINKS] ? a[LINKS].split(";") : []) {
    const b = byId.get(id);
    if (!b) continue;
    const p = project(a[RA], a[DEC]), q = project(b[RA], b[DEC]);
    constLines.push(p, q, [null, null]);
    segments.push([p, q]);
  }
}

// Constellation names at the centroid of each figure's projected stars.
const groups = new Map();
for (const d of sky.filter((s) => s[CON] != null)) {
  const [x, y] = project(d[RA], d[DEC]);
  const g = groups.get(d[CON]) || { x: 0, y: 0, n: 0 };
  g.x += x; g.y += y; g.n += 1;
  groups.set(d[CON], g);
}

// Coordinate grid: Dec parallels + RA meridians.
const gridData = [];
for (const dec of [30, 60]) {
  const r = R_SKY - dec;
  for (let a = 0; a <= 360; a += 4) gridData.push([r * Math.sin(a * DEG), r * Math.cos(a * DEG)]);
  gridData.push([null, null]);
}
for (let h = 0; h < 24; h += 2) {
  const ang = h * 15 * DEG;
  gridData.push([0, 0], [R_SKY * Math.sin(ang), R_SKY * Math.cos(ang)], [null, null]);
}

// Boundary ring (celestial equator, dec 0) drawn a touch stronger.
const boundary = [];
for (let a = 0; a <= 360; a += 3) boundary.push([R_SKY * Math.sin(a * DEG), R_SKY * Math.cos(a * DEG)]);

// Ecliptic (the Sun's path), dashed amber; only its northern half is on this chart.
const OBL = 23.4392811 * DEG;
const ecliptic = [];
for (let lon = 0; lon <= 360; lon += 2) {
  const lam = lon * DEG;
  const dec = Math.asin(Math.sin(OBL) * Math.sin(lam)) / DEG;
  if (dec < 0) {
    ecliptic.push([null, null]);
    continue;
  }
  const ang = Math.atan2(Math.cos(OBL) * Math.sin(lam), Math.cos(lam));
  const r = R_SKY - dec;
  ecliptic.push([r * Math.sin(ang), r * Math.cos(ang)]);
}

// Constellation names: each takes the free spot nearest its figure's centroid, a
// box clear of every stick line, the ecliptic, all stars, the rim and earlier names,
// and closer to its own stars than to any other figure's.
const ecl = [];
ecliptic.forEach((p, i) => { if (p[0] != null && ecliptic[i - 1] && ecliptic[i - 1][0] != null) ecl.push([ecliptic[i - 1], p]); });
const lineSegs = segments.concat(ecl);
const hitsBox = (box, [p, q]) => {
  const n = Math.max(2, Math.ceil(Math.hypot(q[0] - p[0], q[1] - p[1]) / 0.4));
  for (let i = 0; i <= n; i++) {
    const x = p[0] + ((q[0] - p[0]) * i) / n, y = p[1] + ((q[1] - p[1]) * i) / n;
    if (Math.abs(x - box.x) < box.hw && Math.abs(y - box.y) < box.hh) return true;
  }
  return false;
};
const placed = [];
const conLabels = [...groups].map(([name, g]) => {
  const cx = g.x / g.n, cy = g.y / g.n;
  const hw = 1.55 * name.length + 1.2, hh = 2.6;
  const own = sky.filter((d) => d[CON] === name).map((d) => project(d[RA], d[DEC]));
  const others = sky.filter((d) => d[CON] !== name).map((d) => project(d[RA], d[DEC]));
  const near = (b, pts) => Math.min(...pts.map((s) => Math.hypot(s[0] - b.x, s[1] - b.y)));
  let best = null;
  for (let rad = 0; rad <= 40 && !best; rad += 1) {
    for (let a = 0; a < 360; a += 10) {
      const box = { x: cx + rad * Math.sin(a * DEG), y: cy + rad * Math.cos(a * DEG), hw, hh };
      const corner = Math.hypot(Math.abs(box.x) + hw, Math.abs(box.y) + hh);
      if (corner > R_SKY - 3) continue;
      if (lineSegs.some((s) => hitsBox(box, s))) continue;
      if (sky.some((d) => { const [x, y] = project(d[RA], d[DEC]); return Math.abs(x - box.x) < hw + 2.6 && Math.abs(y - box.y) < hh + 2.6; })) continue;
      if (placed.some((o) => Math.abs(o.x - box.x) < hw + o.hw && Math.abs(o.y - box.y) < hh + o.hh)) continue;
      if (near(box, own) > near(box, others)) continue;
      best = box;
      break;
    }
  }
  best = best || { x: cx, y: cy, hw, hh };
  placed.push(best);
  return { x: best.x, y: best.y, name };
});

// Tick labels: RA hours around the rim, Dec parallels along the 0h meridian.
const raTicks = [];
for (let h = 0; h < 24; h += 2) {
  const ang = h * 15 * DEG;
  raTicks.push({ x: 96 * Math.sin(ang), y: 96 * Math.cos(ang), name: h + "ʰ" });
}
// (on the empty 9h meridian, clear of the figures)
const decTicks = [30, 60].map((d) => {
  const [x, y] = project(9, d);
  return { x: x + 1, y, name: "+" + d + "°" };
});

const axis = {
  min: -AXIS_LIMIT, max: AXIS_LIMIT, gridLineWidth: 0, lineWidth: 0, tickWidth: 0,
  minPadding: 0, maxPadding: 0, startOnTick: false, endOnTick: false,
  labels: { enabled: false }, title: { text: null },
};

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent", animation: false, margin: [90, 70, 50, 70],
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "star-chart-constellation · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: "Northern sky · azimuthal-equidistant projection · point size ∝ brightness (apparent magnitude)",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  legend: { enabled: false },
  xAxis: axis,
  yAxis: Object.assign({}, axis),
  tooltip: {
    backgroundColor: t.elevatedBg, borderColor: t.grid,
    style: { color: t.ink, fontSize: "13px" },
  },
  plotOptions: {
    series: { animation: false, enableMouseTracking: false, states: { inactive: { opacity: 1 } } },
  },
  series: [
    // Stars → the brand-green categorical series.
    {
      type: "scatter", name: "Stars", data: starData, color: BRAND, zIndex: 6,
      enableMouseTracking: true,
      marker: { symbol: "circle", lineWidth: 0.5, lineColor: t.ink, fillColor: BRAND },
      tooltip: { headerFormat: "", pointFormatter() { return "<b>" + this.name + "</b><br/>mag " + this.mag.toFixed(2); } },
    },
    {
      type: "line", name: "Constellations", data: constLines, zIndex: 4,
      color: LINE_COL, lineWidth: 1.2, marker: { enabled: false }, dashStyle: "Solid",
      cropThreshold: Infinity,
    },
    {
      type: "line", name: "Ecliptic", data: ecliptic, zIndex: 3,
      color: t.amber, lineWidth: 1.4, dashStyle: "Dash", marker: { enabled: false },
      cropThreshold: Infinity,
    },
    {
      type: "line", name: "Equator", data: boundary, zIndex: 2,
      color: t.inkSoft, lineWidth: 1.6, marker: { enabled: false },
    },
    {
      type: "line", name: "Grid", data: gridData, zIndex: 1,
      color: t.grid, lineWidth: 1, marker: { enabled: false },
      cropThreshold: Infinity,
    },
    // Label layers (markers off; only dataLabels render).
    {
      type: "scatter", name: "conLabels", data: conLabels, zIndex: 7,
      marker: { enabled: false },
      dataLabels: {
        enabled: true, allowOverlap: true, format: "{point.name}",
        style: { color: t.ink, fontSize: "14px", fontWeight: "600", fontStyle: "italic", textOutline: "none" },
      },
    },
    {
      type: "scatter", name: "raTicks", data: raTicks, zIndex: 7,
      marker: { enabled: false },
      dataLabels: {
        enabled: true, allowOverlap: true, format: "{point.name}", align: "center", verticalAlign: "middle",
        style: { color: t.inkSoft, fontSize: "14px", fontWeight: "400", textOutline: "none" },
      },
    },
    {
      type: "scatter", name: "decTicks", data: decTicks, zIndex: 7,
      marker: { enabled: false },
      dataLabels: {
        enabled: true, allowOverlap: true, format: "{point.name}", align: "left", verticalAlign: "middle",
        style: { color: t.inkSoft, fontSize: "14px", fontWeight: "400", textOutline: "none" },
      },
    },
  ],
});
