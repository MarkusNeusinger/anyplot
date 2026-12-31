// anyplot.ai
// star-chart-constellation: Star Chart with Constellations
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-31
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;
const THEME = window.ANYPLOT_THEME;

// Theme-adaptive chrome
const INK = t.ink;
const INK_SOFT = t.inkSoft;
const GRID = t.grid;
const PAGE_BG = t.pageBg;
const LINE_COL = THEME === "light" ? "rgba(74,74,68,0.45)" : "rgba(184,183,176,0.45)";
const FONT = "-apple-system, Segoe UI, Roboto, sans-serif";

// Columns: set these to your data's column names
const STAR = "Star";  // role: star_id
const RA = "Right ascension (h)";  // role: ra
const DEC = "Declination (°)";  // role: dec
const MAG = "Apparent magnitude";  // role: magnitude
const CONSTELLATION = "Constellation";  // role: constellation
const LINKS = "Links";  // role: links

// Data: replace this block with your own records, one object per row
// Real bright northern-sky stars (J2000) in 25 constellations, each stick-figure
// line listed at one of its two stars.
const named = [
  // Ursa Major (Big Dipper)
  { [STAR]: "Dubhe", [RA]: 11.062, [DEC]: 61.75, [MAG]: 1.79, [CONSTELLATION]: "Ursa Major", [LINKS]: "Merak;Megrez" },
  { [STAR]: "Merak", [RA]: 11.030, [DEC]: 56.38, [MAG]: 2.37, [CONSTELLATION]: "Ursa Major", [LINKS]: "Phecda" },
  { [STAR]: "Phecda", [RA]: 11.897, [DEC]: 53.69, [MAG]: 2.44, [CONSTELLATION]: "Ursa Major", [LINKS]: "Megrez" },
  { [STAR]: "Megrez", [RA]: 12.257, [DEC]: 57.03, [MAG]: 3.31, [CONSTELLATION]: "Ursa Major", [LINKS]: "Alioth" },
  { [STAR]: "Alioth", [RA]: 12.900, [DEC]: 55.96, [MAG]: 1.77, [CONSTELLATION]: "Ursa Major", [LINKS]: "Mizar" },
  { [STAR]: "Mizar", [RA]: 13.399, [DEC]: 54.93, [MAG]: 2.27, [CONSTELLATION]: "Ursa Major", [LINKS]: "Alkaid" },
  { [STAR]: "Alkaid", [RA]: 13.792, [DEC]: 49.31, [MAG]: 1.86, [CONSTELLATION]: "Ursa Major", [LINKS]: null },
  // Ursa Minor (Little Dipper)
  { [STAR]: "Polaris", [RA]: 2.530, [DEC]: 89.26, [MAG]: 1.98, [CONSTELLATION]: "Ursa Minor", [LINKS]: "Yildun" },
  { [STAR]: "Yildun", [RA]: 17.537, [DEC]: 86.59, [MAG]: 4.36, [CONSTELLATION]: "Ursa Minor", [LINKS]: "EpsUMi" },
  { [STAR]: "EpsUMi", [RA]: 16.766, [DEC]: 82.04, [MAG]: 4.21, [CONSTELLATION]: "Ursa Minor", [LINKS]: "ZetaUMi" },
  { [STAR]: "ZetaUMi", [RA]: 15.734, [DEC]: 77.79, [MAG]: 4.32, [CONSTELLATION]: "Ursa Minor", [LINKS]: "Kochab" },
  { [STAR]: "Kochab", [RA]: 14.845, [DEC]: 74.16, [MAG]: 2.08, [CONSTELLATION]: "Ursa Minor", [LINKS]: "Pherkad" },
  { [STAR]: "Pherkad", [RA]: 15.345, [DEC]: 71.83, [MAG]: 3.05, [CONSTELLATION]: "Ursa Minor", [LINKS]: "EtaUMi" },
  { [STAR]: "EtaUMi", [RA]: 16.292, [DEC]: 75.76, [MAG]: 4.95, [CONSTELLATION]: "Ursa Minor", [LINKS]: "ZetaUMi" },
  // Cassiopeia (the W)
  { [STAR]: "Segin", [RA]: 1.906, [DEC]: 63.67, [MAG]: 3.35, [CONSTELLATION]: "Cassiopeia", [LINKS]: "Ruchbah" },
  { [STAR]: "Ruchbah", [RA]: 1.430, [DEC]: 60.24, [MAG]: 2.68, [CONSTELLATION]: "Cassiopeia", [LINKS]: "Navi" },
  { [STAR]: "Navi", [RA]: 0.945, [DEC]: 60.72, [MAG]: 2.47, [CONSTELLATION]: "Cassiopeia", [LINKS]: "Schedar" },
  { [STAR]: "Schedar", [RA]: 0.675, [DEC]: 56.54, [MAG]: 2.24, [CONSTELLATION]: "Cassiopeia", [LINKS]: "Caph" },
  { [STAR]: "Caph", [RA]: 0.153, [DEC]: 59.15, [MAG]: 2.28, [CONSTELLATION]: "Cassiopeia", [LINKS]: null },
  // Cepheus (house)
  { [STAR]: "Alderamin", [RA]: 21.310, [DEC]: 62.59, [MAG]: 2.45, [CONSTELLATION]: "Cepheus", [LINKS]: "Alfirk" },
  { [STAR]: "Alfirk", [RA]: 21.477, [DEC]: 70.56, [MAG]: 3.23, [CONSTELLATION]: "Cepheus", [LINKS]: "Errai" },
  { [STAR]: "Errai", [RA]: 23.656, [DEC]: 77.63, [MAG]: 3.21, [CONSTELLATION]: "Cepheus", [LINKS]: "CepIota" },
  { [STAR]: "CepIota", [RA]: 22.828, [DEC]: 66.20, [MAG]: 3.52, [CONSTELLATION]: "Cepheus", [LINKS]: "CepZeta" },
  { [STAR]: "CepZeta", [RA]: 22.181, [DEC]: 58.20, [MAG]: 3.35, [CONSTELLATION]: "Cepheus", [LINKS]: "Alderamin" },
  // Cygnus (Northern Cross)
  { [STAR]: "Deneb", [RA]: 20.690, [DEC]: 45.28, [MAG]: 1.25, [CONSTELLATION]: "Cygnus", [LINKS]: "Sadr" },
  { [STAR]: "Sadr", [RA]: 20.370, [DEC]: 40.26, [MAG]: 2.23, [CONSTELLATION]: "Cygnus", [LINKS]: "Albireo;Gienah" },
  { [STAR]: "Gienah", [RA]: 20.770, [DEC]: 33.97, [MAG]: 2.48, [CONSTELLATION]: "Cygnus", [LINKS]: null },
  { [STAR]: "CygDelta", [RA]: 19.749, [DEC]: 45.13, [MAG]: 2.87, [CONSTELLATION]: "Cygnus", [LINKS]: "Sadr" },
  { [STAR]: "Albireo", [RA]: 19.512, [DEC]: 27.96, [MAG]: 3.05, [CONSTELLATION]: "Cygnus", [LINKS]: null },
  // Lyra
  { [STAR]: "Vega", [RA]: 18.615, [DEC]: 38.78, [MAG]: 0.03, [CONSTELLATION]: "Lyra", [LINKS]: "LyrZeta" },
  { [STAR]: "Sheliak", [RA]: 18.835, [DEC]: 33.36, [MAG]: 3.52, [CONSTELLATION]: "Lyra", [LINKS]: "LyrZeta" },
  { [STAR]: "Sulafat", [RA]: 18.982, [DEC]: 32.69, [MAG]: 3.25, [CONSTELLATION]: "Lyra", [LINKS]: "Sheliak" },
  { [STAR]: "LyrZeta", [RA]: 18.746, [DEC]: 37.60, [MAG]: 4.36, [CONSTELLATION]: "Lyra", [LINKS]: "Sulafat" },
  // Bootes (kite)
  { [STAR]: "Arcturus", [RA]: 14.261, [DEC]: 19.18, [MAG]: -0.05, [CONSTELLATION]: "Bootes", [LINKS]: "Izar" },
  { [STAR]: "Izar", [RA]: 14.750, [DEC]: 27.07, [MAG]: 2.35, [CONSTELLATION]: "Bootes", [LINKS]: "BooDelta" },
  { [STAR]: "Seginus", [RA]: 14.534, [DEC]: 38.31, [MAG]: 3.03, [CONSTELLATION]: "Bootes", [LINKS]: "BooRho" },
  { [STAR]: "Nekkar", [RA]: 15.032, [DEC]: 40.39, [MAG]: 3.49, [CONSTELLATION]: "Bootes", [LINKS]: "Seginus" },
  { [STAR]: "BooDelta", [RA]: 15.258, [DEC]: 33.31, [MAG]: 3.46, [CONSTELLATION]: "Bootes", [LINKS]: "Nekkar" },
  { [STAR]: "BooRho", [RA]: 14.532, [DEC]: 30.37, [MAG]: 3.58, [CONSTELLATION]: "Bootes", [LINKS]: "Arcturus" },
  // Corona Borealis (arc)
  { [STAR]: "Alphecca", [RA]: 15.578, [DEC]: 26.71, [MAG]: 2.22, [CONSTELLATION]: "Corona Borealis", [LINKS]: "CrBGamma" },
  { [STAR]: "CrBBeta", [RA]: 15.464, [DEC]: 29.11, [MAG]: 3.66, [CONSTELLATION]: "Corona Borealis", [LINKS]: "Alphecca" },
  { [STAR]: "CrBTheta", [RA]: 15.553, [DEC]: 31.36, [MAG]: 4.14, [CONSTELLATION]: "Corona Borealis", [LINKS]: "CrBBeta" },
  { [STAR]: "CrBGamma", [RA]: 15.713, [DEC]: 26.30, [MAG]: 3.81, [CONSTELLATION]: "Corona Borealis", [LINKS]: "CrBDelta" },
  { [STAR]: "CrBDelta", [RA]: 15.825, [DEC]: 26.07, [MAG]: 4.59, [CONSTELLATION]: "Corona Borealis", [LINKS]: null },
  // Gemini
  { [STAR]: "Pollux", [RA]: 7.755, [DEC]: 28.03, [MAG]: 1.14, [CONSTELLATION]: "Gemini", [LINKS]: "Castor;Wasat" },
  { [STAR]: "Castor", [RA]: 7.577, [DEC]: 31.89, [MAG]: 1.58, [CONSTELLATION]: "Gemini", [LINKS]: "Mebsuta" },
  { [STAR]: "Alhena", [RA]: 6.629, [DEC]: 16.40, [MAG]: 1.93, [CONSTELLATION]: "Gemini", [LINKS]: "Wasat" },
  { [STAR]: "Wasat", [RA]: 7.335, [DEC]: 21.98, [MAG]: 3.53, [CONSTELLATION]: "Gemini", [LINKS]: null },
  { [STAR]: "Mebsuta", [RA]: 6.732, [DEC]: 25.13, [MAG]: 3.06, [CONSTELLATION]: "Gemini", [LINKS]: "Tejat" },
  { [STAR]: "Tejat", [RA]: 6.383, [DEC]: 22.51, [MAG]: 2.87, [CONSTELLATION]: "Gemini", [LINKS]: null },
  // Auriga (pentagon)
  { [STAR]: "Capella", [RA]: 5.278, [DEC]: 45.998, [MAG]: 0.08, [CONSTELLATION]: "Auriga", [LINKS]: "Menkalinan" },
  { [STAR]: "Menkalinan", [RA]: 5.992, [DEC]: 44.95, [MAG]: 1.90, [CONSTELLATION]: "Auriga", [LINKS]: "AurTheta" },
  { [STAR]: "AurTheta", [RA]: 5.995, [DEC]: 37.21, [MAG]: 2.62, [CONSTELLATION]: "Auriga", [LINKS]: "ElNath" },
  { [STAR]: "ElNath", [RA]: 5.438, [DEC]: 28.61, [MAG]: 1.65, [CONSTELLATION]: "Auriga", [LINKS]: "AurIota" },
  { [STAR]: "AurIota", [RA]: 4.950, [DEC]: 33.17, [MAG]: 2.69, [CONSTELLATION]: "Auriga", [LINKS]: "Capella" },
  // Leo
  { [STAR]: "Regulus", [RA]: 10.139, [DEC]: 11.97, [MAG]: 1.40, [CONSTELLATION]: "Leo", [LINKS]: "LeoEta;LeoTheta" },
  { [STAR]: "Denebola", [RA]: 11.818, [DEC]: 14.57, [MAG]: 2.14, [CONSTELLATION]: "Leo", [LINKS]: null },
  { [STAR]: "Algieba", [RA]: 10.333, [DEC]: 19.84, [MAG]: 2.08, [CONSTELLATION]: "Leo", [LINKS]: "LeoEps" },
  { [STAR]: "Zosma", [RA]: 11.235, [DEC]: 20.52, [MAG]: 2.56, [CONSTELLATION]: "Leo", [LINKS]: "Algieba;Denebola" },
  { [STAR]: "LeoTheta", [RA]: 11.237, [DEC]: 15.43, [MAG]: 3.34, [CONSTELLATION]: "Leo", [LINKS]: "Zosma" },
  { [STAR]: "LeoEps", [RA]: 9.764, [DEC]: 23.77, [MAG]: 2.98, [CONSTELLATION]: "Leo", [LINKS]: null },
  { [STAR]: "LeoEta", [RA]: 10.122, [DEC]: 16.76, [MAG]: 3.48, [CONSTELLATION]: "Leo", [LINKS]: "Algieba" },
  // Andromeda
  { [STAR]: "Alpheratz", [RA]: 0.140, [DEC]: 29.09, [MAG]: 2.06, [CONSTELLATION]: "Andromeda", [LINKS]: "AndDelta;Algenib" },
  { [STAR]: "Mirach", [RA]: 1.162, [DEC]: 35.62, [MAG]: 2.05, [CONSTELLATION]: "Andromeda", [LINKS]: "Almach" },
  { [STAR]: "Almach", [RA]: 2.065, [DEC]: 42.33, [MAG]: 2.10, [CONSTELLATION]: "Andromeda", [LINKS]: null },
  { [STAR]: "AndDelta", [RA]: 0.655, [DEC]: 30.86, [MAG]: 3.27, [CONSTELLATION]: "Andromeda", [LINKS]: "Mirach" },
  // Perseus
  { [STAR]: "Mirfak", [RA]: 3.405, [DEC]: 49.86, [MAG]: 1.79, [CONSTELLATION]: "Perseus", [LINKS]: "PerGamma;PerDelta;Algol" },
  { [STAR]: "Algol", [RA]: 3.136, [DEC]: 40.96, [MAG]: 2.12, [CONSTELLATION]: "Perseus", [LINKS]: null },
  { [STAR]: "PerZeta", [RA]: 3.902, [DEC]: 31.88, [MAG]: 2.85, [CONSTELLATION]: "Perseus", [LINKS]: null },
  { [STAR]: "PerEps", [RA]: 3.964, [DEC]: 40.01, [MAG]: 2.89, [CONSTELLATION]: "Perseus", [LINKS]: "PerZeta" },
  { [STAR]: "PerGamma", [RA]: 3.080, [DEC]: 53.51, [MAG]: 2.91, [CONSTELLATION]: "Perseus", [LINKS]: null },
  { [STAR]: "PerDelta", [RA]: 3.715, [DEC]: 47.79, [MAG]: 3.01, [CONSTELLATION]: "Perseus", [LINKS]: "PerEps" },
  // Draco (head + body)
  { [STAR]: "Eltanin", [RA]: 17.943, [DEC]: 51.49, [MAG]: 2.36, [CONSTELLATION]: "Draco", [LINKS]: "Rastaban;Altais" },
  { [STAR]: "Rastaban", [RA]: 17.507, [DEC]: 52.30, [MAG]: 2.79, [CONSTELLATION]: "Draco", [LINKS]: "DraNu" },
  { [STAR]: "Grumium", [RA]: 17.892, [DEC]: 56.87, [MAG]: 3.73, [CONSTELLATION]: "Draco", [LINKS]: "Eltanin" },
  { [STAR]: "DraNu", [RA]: 17.537, [DEC]: 55.18, [MAG]: 4.88, [CONSTELLATION]: "Draco", [LINKS]: "Grumium" },
  { [STAR]: "Altais", [RA]: 19.209, [DEC]: 67.66, [MAG]: 3.07, [CONSTELLATION]: "Draco", [LINKS]: "DraZeta" },
  { [STAR]: "DraZeta", [RA]: 17.146, [DEC]: 65.71, [MAG]: 3.17, [CONSTELLATION]: "Draco", [LINKS]: "DraEta" },
  { [STAR]: "Edasich", [RA]: 15.415, [DEC]: 58.97, [MAG]: 3.29, [CONSTELLATION]: "Draco", [LINKS]: null },
  { [STAR]: "DraEta", [RA]: 16.400, [DEC]: 61.51, [MAG]: 2.73, [CONSTELLATION]: "Draco", [LINKS]: "Edasich" },
  // Orion (belt-top triangle), Canis Minor, Aquila, Taurus, Ophiuchus
  { [STAR]: "Betelgeuse", [RA]: 5.919, [DEC]: 7.41, [MAG]: 0.45, [CONSTELLATION]: "Orion", [LINKS]: "Bellatrix" },
  { [STAR]: "Bellatrix", [RA]: 5.419, [DEC]: 6.35, [MAG]: 1.64, [CONSTELLATION]: "Orion", [LINKS]: "Meissa" },
  { [STAR]: "Meissa", [RA]: 5.585, [DEC]: 9.93, [MAG]: 3.39, [CONSTELLATION]: "Orion", [LINKS]: "Betelgeuse" },
  { [STAR]: "Procyon", [RA]: 7.655, [DEC]: 5.22, [MAG]: 0.40, [CONSTELLATION]: "Canis Minor", [LINKS]: "Gomeisa" },
  { [STAR]: "Gomeisa", [RA]: 7.453, [DEC]: 8.29, [MAG]: 2.89, [CONSTELLATION]: "Canis Minor", [LINKS]: null },
  { [STAR]: "Altair", [RA]: 19.846, [DEC]: 8.87, [MAG]: 0.76, [CONSTELLATION]: "Aquila", [LINKS]: "Tarazed" },
  { [STAR]: "Tarazed", [RA]: 19.771, [DEC]: 10.61, [MAG]: 2.72, [CONSTELLATION]: "Aquila", [LINKS]: null },
  { [STAR]: "Aldebaran", [RA]: 4.599, [DEC]: 16.51, [MAG]: 0.87, [CONSTELLATION]: "Taurus", [LINKS]: "ElNath" },
  { [STAR]: "Rasalhague", [RA]: 17.582, [DEC]: 12.56, [MAG]: 2.08, [CONSTELLATION]: "Ophiuchus", [LINKS]: null },
  // Triangulum
  { [STAR]: "TriBeta", [RA]: 2.159, [DEC]: 34.99, [MAG]: 3.00, [CONSTELLATION]: "Triangulum", [LINKS]: "TriGamma" },
  { [STAR]: "TriGamma", [RA]: 2.288, [DEC]: 33.85, [MAG]: 4.01, [CONSTELLATION]: "Triangulum", [LINKS]: "TriAlpha" },
  { [STAR]: "TriAlpha", [RA]: 1.884, [DEC]: 29.58, [MAG]: 3.41, [CONSTELLATION]: "Triangulum", [LINKS]: "TriBeta" },
  // Aries
  { [STAR]: "Hamal", [RA]: 2.119, [DEC]: 23.46, [MAG]: 2.00, [CONSTELLATION]: "Aries", [LINKS]: "Sheratan" },
  { [STAR]: "Sheratan", [RA]: 1.911, [DEC]: 20.81, [MAG]: 2.64, [CONSTELLATION]: "Aries", [LINKS]: "Mesarthim" },
  { [STAR]: "Mesarthim", [RA]: 1.892, [DEC]: 19.29, [MAG]: 3.86, [CONSTELLATION]: "Aries", [LINKS]: null },
  // Pegasus (great square, sharing Alpheratz with Andromeda)
  { [STAR]: "Markab", [RA]: 23.079, [DEC]: 15.21, [MAG]: 2.48, [CONSTELLATION]: "Pegasus", [LINKS]: "Scheat" },
  { [STAR]: "Scheat", [RA]: 23.063, [DEC]: 28.08, [MAG]: 2.42, [CONSTELLATION]: "Pegasus", [LINKS]: "Alpheratz" },
  { [STAR]: "Algenib", [RA]: 0.220, [DEC]: 15.18, [MAG]: 2.83, [CONSTELLATION]: "Pegasus", [LINKS]: "Markab" },
  // Hercules (keystone)
  { [STAR]: "HerZeta", [RA]: 16.688, [DEC]: 31.60, [MAG]: 2.81, [CONSTELLATION]: "Hercules", [LINKS]: "HerEta" },
  { [STAR]: "HerEta", [RA]: 16.715, [DEC]: 38.92, [MAG]: 3.48, [CONSTELLATION]: "Hercules", [LINKS]: "HerPi" },
  { [STAR]: "HerPi", [RA]: 17.251, [DEC]: 36.81, [MAG]: 3.16, [CONSTELLATION]: "Hercules", [LINKS]: "HerEps" },
  { [STAR]: "HerEps", [RA]: 17.005, [DEC]: 30.93, [MAG]: 3.92, [CONSTELLATION]: "Hercules", [LINKS]: "HerZeta" },
  // Canes Venatici
  { [STAR]: "CorCaroli", [RA]: 12.934, [DEC]: 38.32, [MAG]: 2.89, [CONSTELLATION]: "Canes Venatici", [LINKS]: "Chara" },
  { [STAR]: "Chara", [RA]: 12.563, [DEC]: 41.36, [MAG]: 4.24, [CONSTELLATION]: "Canes Venatici", [LINKS]: null },
  // Delphinus
  { [STAR]: "Sualocin", [RA]: 20.660, [DEC]: 15.91, [MAG]: 3.77, [CONSTELLATION]: "Delphinus", [LINKS]: "DelGamma" },
  { [STAR]: "Rotanev", [RA]: 20.626, [DEC]: 14.60, [MAG]: 3.64, [CONSTELLATION]: "Delphinus", [LINKS]: "Sualocin" },
  { [STAR]: "DelGamma", [RA]: 20.776, [DEC]: 16.12, [MAG]: 4.27, [CONSTELLATION]: "Delphinus", [LINKS]: "DelDelta" },
  { [STAR]: "DelDelta", [RA]: 20.725, [DEC]: 15.07, [MAG]: 4.43, [CONSTELLATION]: "Delphinus", [LINKS]: "Rotanev" },
];

const data = named;

// Plot: reads only data and the constants above
// Azimuthal-equidistant projection from the north celestial pole: radius is the
// angular distance from the pole (90 - dec), azimuth is right ascension, growing
// clockwise from the top, as the sky looks from the ground.
const RIM = 90; // celestial equator, the disk boundary
const RA_STEP = 3; // hours between labelled RA spokes
const project = (raHours, decDeg) => {
  const r = RIM - decDeg;
  const ang = (raHours / 24) * 2 * Math.PI;
  return { x: r * Math.sin(ang), y: r * Math.cos(ang) };
};

// Magnitude → size (brighter = larger) and the Imprint marks ramp
const mags = data.map((d) => d[MAG]);
const MAG_MIN = Math.min(...mags);
const MAG_MAX = Math.max(...mags);
const rampAt = (stops, v) => {
  if (!Number.isFinite(v)) return "transparent";
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
// The brightest stars take the high end of the ramp: pale on the dark sky, deep on the light page
// On the dark sky only the pale top of the ramp is used, so every star reads white to pale blue
const RAMP_FLOOR = THEME === "dark" ? 0.8 : 0;
const magColor = (mag) => rampAt(t.seqMarks, RAMP_FLOOR + (1 - RAMP_FLOOR) * (MAG_MAX - mag) / (MAG_MAX - MAG_MIN));
const magRadius = (mag) => 1.5 + (MAG_MAX - mag) * 1.45;

const points = data.map((d) => project(d[RA], d[DEC]));
const byStar = Object.fromEntries(data.map((d, i) => [d[STAR], points[i]]));

// Stick-figure edges come from the links column; labels sit at the centroid of each constellation
const edges = data.flatMap((d, i) =>
  (d[LINKS] ? d[LINKS].split(";") : []).filter((to) => byStar[to]).map((to) => [points[i], byStar[to]]));
const constellations = [...new Set(data.map((d) => d[CONSTELLATION]).filter((c) => c != null))];
const labels = constellations.map((name) => {
  const pts = data.map((d, i) => (d[CONSTELLATION] === name ? points[i] : null)).filter(Boolean);
  return {
    name,
    x: pts.reduce((s, p) => s + p.x, 0) / pts.length,
    y: pts.reduce((s, p) => s + p.y, 0) / pts.length,
  };
});

// Label placement: the free spot (rectangle centred at the offset) with no star under it and the least distance
const rectHitsStar = (r, s) => Math.hypot(s.x - Math.max(r.x0, Math.min(s.x, r.x1)), s.y - Math.max(r.y0, Math.min(s.y, r.y1))) < s.r + 2;
const rectsOverlap = (a, b) => a.x0 < b.x1 && b.x0 < a.x1 && a.y0 < b.y1 && b.y0 < a.y1;
const labelRect = (cx, cy, w, h) => ({ x0: cx - w / 2, x1: cx + w / 2, y0: cy - h / 2, y1: cy + h / 2 });
// Liang-Barsky clip of the segment against the rectangle
const rectHitsSegment = (r, [a, b]) => {
  const dx = b.x - a.x;
  const dy = b.y - a.y;
  let lo = 0;
  let hi = 1;
  const sides = [[-dx, a.x - r.x0], [dx, r.x1 - a.x], [-dy, a.y - r.y0], [dy, r.y1 - a.y]];
  for (const [p, q] of sides) {
    if (p === 0) {
      if (q < 0) return false;
    } else {
      const f = q / p;
      if (p < 0) lo = Math.max(lo, f);
      else hi = Math.min(hi, f);
    }
  }
  return lo <= hi;
};
const labelCost = (r, stars, placed, segs = []) =>
  1000 * stars.filter((s) => rectHitsStar(r, s)).length + 1000 * placed.filter((q) => rectsOverlap(r, q)).length +
  300 * segs.filter((sg) => rectHitsSegment(r, sg)).length;

// Plugin: RA/Dec grid and stick figures behind the stars; labels and key in front
const skyPlugin = {
  id: "skyChart",
  beforeDatasetsDraw(chart) {
    const { ctx, scales: { x, y } } = chart;
    const toPx = (X, Y) => [x.getPixelForValue(X), y.getPixelForValue(Y)];

    // Dec circles (0°, 30°, 60°) sampled through the projection
    ctx.save();
    ctx.strokeStyle = GRID;
    for (const decRing of [0, 30, 60]) {
      const rad = RIM - decRing;
      ctx.lineWidth = decRing === 0 ? 1.8 : 1;
      ctx.beginPath();
      for (let k = 0; k <= 120; k++) {
        const a = (k / 120) * 2 * Math.PI;
        const [px, py] = toPx(rad * Math.sin(a), rad * Math.cos(a));
        k === 0 ? ctx.moveTo(px, py) : ctx.lineTo(px, py);
      }
      ctx.closePath();
      ctx.stroke();
    }

    // RA spokes every 3 h from the pole to the rim, one per RA label
    ctx.lineWidth = 1;
    const [cx, cy] = toPx(0, 0);
    for (let h = 0; h < 24; h += RA_STEP) {
      const a = (h / 24) * 2 * Math.PI;
      const [ex, ey] = toPx(RIM * Math.sin(a), RIM * Math.cos(a));
      ctx.beginPath();
      ctx.moveTo(cx, cy);
      ctx.lineTo(ex, ey);
      ctx.stroke();
    }
    ctx.restore();

    // Constellation stick figures: thin, semi-transparent
    ctx.save();
    ctx.strokeStyle = LINE_COL;
    ctx.lineWidth = 1.6;
    ctx.lineCap = "round";
    for (const [a, b] of edges) {
      const [ax, ay] = toPx(a.x, a.y);
      const [bx, by] = toPx(b.x, b.y);
      ctx.beginPath();
      ctx.moveTo(ax, ay);
      ctx.lineTo(bx, by);
      ctx.stroke();
    }
    ctx.restore();
  },

  afterDatasetsDraw(chart) {
    const { ctx, chartArea, scales: { x, y } } = chart;
    const toPx = (X, Y) => [x.getPixelForValue(X), y.getPixelForValue(Y)];

    // RA labels just outside the rim
    ctx.save();
    ctx.fillStyle = INK_SOFT;
    ctx.font = `600 17px ${FONT}`;
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    for (let h = 0; h < 24; h += RA_STEP) {
      const a = (h / 24) * 2 * Math.PI;
      const [px, py] = toPx(98 * Math.sin(a), 98 * Math.cos(a));
      ctx.fillText(`${h}h`, px, py);
    }
    ctx.restore();

    // Place the labels first: constellation names near their centroids, then the Dec labels between two spokes
    const stars = points.map((p, i) => {
      const [sx, sy] = toPx(p.x, p.y);
      return { x: sx, y: sy, r: magRadius(data[i][MAG]) };
    });
    const segs = edges.map(([a, b]) => {
      const [ax, ay] = toPx(a.x, a.y);
      const [bx, by] = toPx(b.x, b.y);
      return [{ x: ax, y: ay }, { x: bx, y: by }];
    });
    const placed = [];
    ctx.font = `italic 600 16px ${FONT}`;
    const names = labels.map((l) => {
      const [bx, by] = toPx(l.x, l.y);
      const w = ctx.measureText(l.name).width + 6;
      let best = null;
      for (let dy = -40; dy <= 40; dy += 6) {
        for (let dx = -80; dx <= 80; dx += 8) {
          const r = labelRect(bx + dx, by + dy, w, 20);
          const cost = labelCost(r, stars, placed, segs) + Math.hypot(dx, dy);
          if (!best || cost < best.cost) best = { cost, r, x: bx + dx, y: by + dy };
        }
      }
      placed.push(best.r);
      return { name: l.name, x: best.x, y: best.y };
    });
    const DEC_RINGS = [30, 60];
    ctx.font = `15px ${FONT}`;
    let decSpot = null;
    for (let h = RA_STEP / 2; h < 24; h += RA_STEP) {
      const a = (h / 24) * 2 * Math.PI;
      const spots = DEC_RINGS.map((decRing) => {
        const rad = RIM - decRing;
        const [px, py] = toPx(rad * Math.sin(a), rad * Math.cos(a));
        return { text: `+${decRing}°`, x: px, y: py, r: labelRect(px, py, ctx.measureText(`+${decRing}°`).width + 6, 18) };
      });
      const cost = spots.reduce((c, sp) => c + labelCost(sp.r, stars, placed), 0);
      if (!decSpot || cost < decSpot.cost) decSpot = { cost, spots };
    }

    // Dec ring labels, with a page-colour halo
    ctx.save();
    ctx.fillStyle = INK_SOFT;
    ctx.font = `15px ${FONT}`;
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.lineJoin = "round";
    ctx.lineWidth = 4;
    ctx.strokeStyle = PAGE_BG;
    for (const sp of decSpot.spots) {
      ctx.strokeText(sp.text, sp.x, sp.y);
      ctx.fillText(sp.text, sp.x, sp.y);
    }
    ctx.restore();

    // Constellation names, haloed so spokes and lines do not cut the letters
    ctx.save();
    ctx.fillStyle = INK;
    ctx.strokeStyle = PAGE_BG;
    ctx.lineJoin = "round";
    ctx.lineWidth = 5;
    ctx.font = `italic 600 16px ${FONT}`;
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    for (const l of names) {
      ctx.strokeText(l.name, l.x, l.y);
      ctx.fillText(l.name, l.x, l.y);
    }
    ctx.restore();

    // Magnitude size key (bottom-left)
    ctx.save();
    const keyX = chartArea.left + 20;
    let keyY = chartArea.bottom - 104;
    ctx.fillStyle = INK;
    ctx.font = `600 17px ${FONT}`;
    ctx.textAlign = "left";
    ctx.textBaseline = "middle";
    ctx.fillText(MAG, keyX, keyY);
    keyY += 28;
    ctx.font = `15px ${FONT}`;
    for (const mag of [0, 2, 4]) {
      ctx.beginPath();
      ctx.fillStyle = magColor(mag);
      ctx.arc(keyX + 8, keyY, magRadius(mag), 0, 2 * Math.PI);
      ctx.fill();
      ctx.fillStyle = INK_SOFT;
      const note = mag === 0 ? " · bright" : mag === 4 ? " · faint" : "";
      ctx.fillText(`mag ${mag}${note}`, keyX + 30, keyY);
      keyY += 25;
    }
    ctx.restore();
  },
};

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "scatter",
  data: {
    datasets: [{
      label: "Stars",
      data: points,
      pointRadius: data.map((d) => magRadius(d[MAG])),
      pointBackgroundColor: data.map((d) => magColor(d[MAG])),
      pointBorderWidth: 0,
      pointHoverRadius: data.map((d) => magRadius(d[MAG])),
    }],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: 12 },
    plugins: {
      title: {
        display: true,
        text: "star-chart-constellation · javascript · chartjs · anyplot.ai",
        color: INK,
        font: { size: 22, weight: "600" },
        padding: { top: 4, bottom: 14 },
      },
      legend: { display: false },
      tooltip: { enabled: false },
    },
    scales: {
      x: { type: "linear", min: -105, max: 105, display: false },
      y: { type: "linear", min: -105, max: 105, display: false },
    },
  },
  plugins: [skyPlugin],
});
