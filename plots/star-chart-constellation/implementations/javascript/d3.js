// anyplot.ai
// star-chart-constellation: Star Chart with Constellations
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-16
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// The night sky is a constant dark sphere on BOTH themes (the spec allows a dark
// sky disc in the light theme). Chrome drawn ON the sphere therefore uses constant
// pale tones for legibility; only the page-surface text flips with the theme.
const SKY_MID = "#16223A"; // sphere centre (radial gradient)
const SKY = "#0E1726"; // sphere body
const SKY_EDGE = "#090F1C"; // sphere rim
const GRID_LINE = "rgba(238,235,222,0.16)"; // RA/Dec graticule
const GRID_TXT = "rgba(238,235,222,0.62)"; // dec tick labels (inside the sphere)
const PAGE_TXT = t.inkSoft; // RA tick labels (outside, on the page surface)
const RING = "rgba(238,235,222,0.34)"; // horizon boundary ring
const CON_LABEL = "rgba(238,235,222,0.74)"; // constellation names
const STAR_LABEL = "rgba(244,238,222,0.94)"; // bright-star names
const STAR = t.amber; // pale-yellow stars (#DDCC77, Imprint anchor)
const LINE = t.palette[0]; // constellation stick-figures: brand green #009E73

// Layout of the sky disc
const cx = width / 2;
const cy = height / 2 + 30;
const R = Math.min(width, height) / 2 - 100; // sphere radius

// Constants
const CON_NAMES = {
  UMa: "Ursa Major", UMi: "Ursa Minor", Cas: "Cassiopeia", Cep: "Cepheus",
  Cyg: "Cygnus", Lyr: "Lyra", Boo: "Boötes", CrB: "Corona Borealis",
  Gem: "Gemini", Aur: "Auriga", Per: "Perseus", And: "Andromeda",
  Peg: "Pegasus", Leo: "Leo", Tri: "Triangulum", Ori: "Orion", Tau: "Taurus",
  Aql: "Aquila", Her: "Hercules", Dra: "Draco", CMi: "Canis Minor",
  Ari: "Aries", Del: "Delphinus", Lac: "Lacerta", Cnc: "Cancer",
};
const MAG_LIMIT = 6.5; // faintest magnitude the dot scale covers
const MAG_BRIGHT = -1.5; // brightest magnitude the dot scale covers
const NAME_MAG = 1.4; // stars at least this bright carry their own name
const FONT = 14; // px, every label on the chart

// Columns: set these to your data's column names
const STAR_ID = "Star"; // role: star_id
const RA = "Right ascension (h)"; // role: ra
const DEC = "Declination (°)"; // role: dec
const MAG = "Magnitude"; // role: magnitude
const CONSTELLATION = "Constellation"; // role: constellation
const LINKS = "Links"; // role: links

// Data: replace this block with your own stars, one object per star
// [star, ra (h), dec (°), magnitude, constellation, links to other stars (;)]
const catalogue = [
  ["Dubhe", 11.062, 61.75, 1.79, "UMa", "Merak"],
  ["Merak", 11.030, 56.38, 2.37, "UMa", "Phecda"],
  ["Phecda", 11.897, 53.69, 2.44, "UMa", "Megrez"],
  ["Megrez", 12.257, 57.03, 3.31, "UMa", "Dubhe;Alioth"],
  ["Alioth", 12.900, 55.96, 1.77, "UMa", "Mizar"],
  ["Mizar", 13.399, 54.93, 2.04, "UMa", "Alkaid"],
  ["Alkaid", 13.792, 49.31, 1.86, "UMa", null],
  ["Polaris", 2.530, 89.26, 1.98, "UMi", "Yildun"],
  ["Yildun", 17.537, 86.59, 4.36, "UMi", "ε UMi"],
  ["ε UMi", 16.766, 82.04, 4.23, "UMi", "ζ UMi"],
  ["ζ UMi", 15.734, 77.79, 4.32, "UMi", "η UMi;Kochab"],
  ["η UMi", 16.291, 75.76, 4.95, "UMi", "Pherkad"],
  ["Pherkad", 15.345, 71.83, 3.00, "UMi", "Kochab"],
  ["Kochab", 14.845, 74.16, 2.07, "UMi", null],
  ["Segin", 1.906, 63.67, 3.35, "Cas", "Ruchbah"],
  ["Ruchbah", 1.430, 60.24, 2.68, "Cas", "γ Cas"],
  ["γ Cas", 0.945, 60.72, 2.47, "Cas", "Schedar"],
  ["Schedar", 0.675, 56.54, 2.24, "Cas", "Caph"],
  ["Caph", 0.153, 59.15, 2.28, "Cas", null],
  ["Alderamin", 21.310, 62.59, 2.45, "Cep", "Alfirk;ζ Cep"],
  ["Alfirk", 21.477, 70.56, 3.23, "Cep", "γ Cep"],
  ["γ Cep", 23.656, 77.63, 3.21, "Cep", "ι Cep"],
  ["ι Cep", 22.828, 66.20, 3.52, "Cep", "ζ Cep;Alfirk"],
  ["ζ Cep", 22.181, 58.20, 3.35, "Cep", null],
  ["Deneb", 20.690, 45.28, 1.25, "Cyg", "Sadr"],
  ["Sadr", 20.370, 40.26, 2.23, "Cyg", "Albireo;Gienah;δ Cyg"],
  ["Gienah", 20.770, 33.97, 2.48, "Cyg", null],
  ["δ Cyg", 19.749, 45.13, 2.87, "Cyg", null],
  ["Albireo", 19.512, 27.96, 3.18, "Cyg", null],
  ["Vega", 18.616, 38.78, 0.03, "Lyr", "ε Lyr;ζ Lyr"],
  ["ε Lyr", 18.737, 39.67, 3.90, "Lyr", null],
  ["ζ Lyr", 18.746, 37.60, 4.30, "Lyr", "δ Lyr"],
  ["Sheliak", 18.835, 33.36, 3.52, "Lyr", "ζ Lyr"],
  ["Sulafat", 18.982, 32.69, 3.25, "Lyr", "Sheliak"],
  ["δ Lyr", 18.908, 36.90, 4.30, "Lyr", "Sulafat"],
  ["Arcturus", 14.261, 19.18, -0.05, "Boo", "η Boo;Izar"],
  ["Izar", 14.749, 27.07, 2.35, "Boo", "δ Boo"],
  ["η Boo", 13.911, 18.40, 2.68, "Boo", null],
  ["γ Boo", 14.534, 38.31, 3.00, "Boo", "Arcturus"],
  ["δ Boo", 15.258, 33.31, 3.46, "Boo", "Nekkar"],
  ["Nekkar", 15.032, 40.39, 3.49, "Boo", "γ Boo"],
  ["Alphecca", 15.578, 26.71, 2.22, "CrB", "γ CrB"],
  ["β CrB", 15.464, 29.11, 3.66, "CrB", "Alphecca"],
  ["γ CrB", 15.711, 26.30, 3.81, "CrB", "δ CrB"],
  ["δ CrB", 15.825, 26.07, 4.59, "CrB", null],
  ["θ CrB", 15.548, 31.36, 4.14, "CrB", "β CrB"],
  ["Pollux", 7.755, 28.03, 1.14, "Gem", "δ Gem"],
  ["Castor", 7.577, 31.89, 1.58, "Gem", "Pollux;ε Gem"],
  ["Alhena", 6.629, 16.40, 1.93, "Gem", null],
  ["μ Gem", 6.383, 22.51, 2.87, "Gem", null],
  ["ε Gem", 6.732, 25.13, 3.00, "Gem", "μ Gem"],
  ["δ Gem", 7.335, 21.98, 3.53, "Gem", "Alhena"],
  ["Capella", 5.278, 45.998, 0.08, "Aur", "Menkalinan"],
  ["Menkalinan", 5.992, 44.95, 1.90, "Aur", "θ Aur"],
  ["θ Aur", 5.995, 37.21, 2.62, "Aur", "ι Aur"],
  ["ι Aur", 4.950, 33.17, 2.69, "Aur", "ε Aur"],
  ["ε Aur", 5.033, 43.82, 3.00, "Aur", "Capella"],
  ["Mirfak", 3.405, 49.86, 1.79, "Per", "δ Per;Algol"],
  ["Algol", 3.136, 40.96, 2.12, "Per", null],
  ["γ Per", 3.080, 53.51, 2.93, "Per", "Mirfak"],
  ["δ Per", 3.715, 47.79, 3.01, "Per", "ε Per"],
  ["ε Per", 3.964, 40.01, 2.89, "Per", "ζ Per"],
  ["ζ Per", 3.902, 31.88, 2.85, "Per", null],
  ["Alpheratz", 0.140, 29.09, 2.06, "And", "δ And;Algenib"],
  ["δ And", 0.655, 30.86, 3.27, "And", "Mirach"],
  ["Mirach", 1.162, 35.62, 2.05, "And", "Almach"],
  ["Almach", 2.065, 42.33, 2.10, "And", null],
  ["Markab", 23.079, 15.21, 2.48, "Peg", "Scheat"],
  ["Scheat", 23.063, 28.08, 2.42, "Peg", "Alpheratz"],
  ["Algenib", 0.220, 15.18, 2.83, "Peg", "Markab"],
  ["Regulus", 10.139, 11.97, 1.36, "Leo", "η Leo;θ Leo"],
  ["Denebola", 11.818, 14.57, 2.11, "Leo", "Zosma"],
  ["Algieba", 10.333, 19.84, 2.01, "Leo", "ε Leo"],
  ["Zosma", 11.235, 20.52, 2.56, "Leo", "Algieba"],
  ["ε Leo", 9.764, 23.77, 2.97, "Leo", null],
  ["θ Leo", 11.237, 15.43, 3.33, "Leo", "Denebola"],
  ["η Leo", 10.122, 16.76, 3.48, "Leo", "Algieba"],
  ["Mothallah", 1.885, 29.58, 3.41, "Tri", "β Tri"],
  ["β Tri", 2.159, 34.99, 3.00, "Tri", "γ Tri"],
  ["γ Tri", 2.288, 33.85, 4.01, "Tri", "Mothallah"],
  ["Betelgeuse", 5.919, 7.41, 0.42, "Ori", "Meissa;Alnitak"],
  ["Bellatrix", 5.419, 6.35, 1.64, "Ori", "Meissa;Mintaka"],
  ["Meissa", 5.585, 9.93, 3.39, "Ori", null],
  ["Mintaka", 5.533, -0.30, 2.23, "Ori", "Alnilam;Rigel"],
  ["Alnilam", 5.604, -1.20, 1.69, "Ori", "Alnitak"],
  ["Alnitak", 5.679, -1.94, 1.77, "Ori", "Saiph"],
  ["Saiph", 5.796, -9.67, 2.09, "Ori", "Rigel"],
  ["Rigel", 5.242, -8.20, 0.13, "Ori", null],
  ["Aldebaran", 4.599, 16.51, 0.85, "Tau", "ζ Tau;γ Tau"],
  ["Elnath", 5.438, 28.61, 1.65, "Tau", "Aldebaran"],
  ["ζ Tau", 5.627, 21.14, 3.00, "Tau", null],
  ["γ Tau", 4.330, 15.63, 3.65, "Tau", "ε Tau"],
  ["ε Tau", 4.477, 19.18, 3.53, "Tau", null],
  ["Altair", 19.846, 8.87, 0.76, "Aql", "Alshain;δ Aql"],
  ["Tarazed", 19.771, 10.61, 2.72, "Aql", "Altair;ζ Aql"],
  ["Alshain", 19.922, 6.41, 3.71, "Aql", null],
  ["δ Aql", 19.425, 3.11, 3.36, "Aql", "θ Aql"],
  ["ζ Aql", 19.090, 13.86, 2.99, "Aql", null],
  ["θ Aql", 20.188, -0.82, 3.23, "Aql", null],
  ["ζ Her", 16.688, 31.60, 2.81, "Her", "η Her;ε Her;β Her"],
  ["η Her", 16.715, 38.92, 3.53, "Her", "π Her"],
  ["π Her", 17.251, 36.81, 3.16, "Her", "ε Her"],
  ["ε Her", 17.005, 30.93, 3.92, "Her", "δ Her"],
  ["β Her", 16.504, 21.49, 2.77, "Her", null],
  ["δ Her", 17.251, 24.84, 3.14, "Her", "α Her;μ Her"],
  ["α Her", 17.244, 14.39, 3.37, "Her", null],
  ["μ Her", 17.774, 27.72, 3.42, "Her", null],
  ["Eltanin", 17.943, 51.49, 2.23, "Dra", "Rastaban"],
  ["Rastaban", 17.507, 52.30, 2.79, "Dra", "ν Dra"],
  ["ν Dra", 17.537, 55.17, 4.88, "Dra", "ξ Dra"],
  ["ξ Dra", 17.892, 56.87, 3.75, "Dra", "Eltanin;Altais"],
  ["Altais", 19.209, 67.66, 3.07, "Dra", "Aldhibah"],
  ["Aldhibah", 17.146, 65.71, 3.17, "Dra", "Edasich"],
  ["Edasich", 15.416, 59.04, 3.29, "Dra", "Thuban"],
  ["Thuban", 14.073, 64.38, 3.65, "Dra", null],
  ["Procyon", 7.655, 5.22, 0.34, "CMi", "Gomeisa"],
  ["Gomeisa", 7.452, 8.29, 2.89, "CMi", null],
  ["Hamal", 2.120, 23.46, 2.00, "Ari", "Sheratan;41 Ari"],
  ["Sheratan", 1.911, 20.81, 2.64, "Ari", "Mesarthim"],
  ["Mesarthim", 1.892, 19.29, 3.88, "Ari", null],
  ["41 Ari", 2.833, 27.26, 3.63, "Ari", null],
  ["Sualocin", 20.660, 15.91, 3.77, "Del", "γ Del;Rotanev"],
  ["γ Del", 20.777, 16.12, 4.27, "Del", "δ Del"],
  ["δ Del", 20.724, 15.07, 4.43, "Del", "Rotanev"],
  ["Rotanev", 20.626, 14.60, 3.63, "Del", "ε Del"],
  ["ε Del", 20.554, 11.30, 4.03, "Del", null],
  ["β Lac", 22.392, 52.23, 4.43, "Lac", "α Lac"],
  ["α Lac", 22.522, 50.28, 3.77, "Lac", "4 Lac"],
  ["4 Lac", 22.409, 49.48, 4.57, "Lac", "5 Lac"],
  ["5 Lac", 22.492, 47.71, 4.36, "Lac", "6 Lac"],
  ["6 Lac", 22.508, 43.12, 4.51, "Lac", null],
  ["Altarf", 8.275, 9.19, 3.52, "Cnc", "Asellus Australis"],
  ["Asellus Australis", 8.745, 18.15, 3.94, "Cnc", "Asellus Borealis;Acubens"],
  ["Asellus Borealis", 8.721, 21.47, 4.66, "Cnc", "ι Cnc"],
  ["Acubens", 8.975, 11.86, 4.25, "Cnc", null],
  ["ι Cnc", 8.778, 28.76, 4.02, "Cnc", null],
  ["Sirius", 6.752, -16.72, -1.46, "CMa", null],
  ["Spica", 13.420, -11.16, 0.98, "Vir", null],
  ["Mirzam", 6.378, -17.96, 1.98, "CMa", null],
  ["Alphard", 9.460, -8.66, 1.98, "Hya", null],
  ["Diphda", 0.726, -17.99, 2.04, "Cet", null],
  ["Rasalhague", 17.582, 12.56, 2.08, "Oph", null],
];

const data = catalogue.map(([star, ra, dec, mag, con, links]) => ({
  [STAR_ID]: star, [RA]: ra, [DEC]: dec, [MAG]: mag, [CONSTELLATION]: con, [LINKS]: links,
}));

// Plot: reads only data and the constants above
// --- Projection: north-polar azimuthal equidistant, edge at the southernmost 10° band
const stars = data.filter((d) => d[RA] != null && d[DEC] != null && d[MAG] != null);
const DEC_EDGE = Math.floor((d3.min(stars, (d) => d[DEC]) - 1) / 10) * 10; // horizon ring, the 10° band below the southernmost star
const decToR = (dec) => (R * (90 - dec)) / (90 - DEC_EDGE);
const project = (raHours, dec) => {
  const ang = (raHours / 24) * 2 * Math.PI; // 0h points up, RA winds clockwise
  const r = decToR(dec);
  return [cx + r * Math.sin(ang), cy - r * Math.cos(ang)];
};

// Apparent magnitude → brightness 0..1 → dot radius (brighter = lower mag = larger)
const brightness = (m) => Math.max(0, Math.min(1, (MAG_LIMIT - m) / (MAG_LIMIT - MAG_BRIGHT)));
const magToRadius = (m) => 0.6 + 7.0 * Math.pow(brightness(m), 1.5);

const dots = stars.map((d) => {
  const [x, y] = project(d[RA], d[DEC]);
  return { id: d[STAR_ID], x, y, mag: d[MAG], r: magToRadius(d[MAG]), con: d[CONSTELLATION] };
});
const dotById = new Map(dots.map((s) => [s.id, s]));

// Stick-figure segments: each link is listed at one of its two stars
const edges = [];
for (const d of stars) {
  for (const to of (d[LINKS] ?? "").split(";").filter(Boolean)) {
    if (dotById.has(to)) edges.push({ a: dotById.get(d[STAR_ID]), b: dotById.get(to), con: d[CONSTELLATION] });
  }
}

// Constellation name anchors: centroid of the stars its figure joins
const conLabels = d3.groups(edges, (e) => e.con).map(([con, es]) => {
  const pts = [...new Set(es.flatMap((e) => [e.a, e.b]))];
  return { con, name: CON_NAMES[con] ?? con, x: d3.mean(pts, (p) => p.x), y: d3.mean(pts, (p) => p.y) };
});
const starLabels = dots.filter((s) => s.mag <= NAME_MAG);

// --- SVG mount ---------------------------------------------------------------
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);

const defs = svg.append("defs");
const sky = defs.append("radialGradient").attr("id", "sky").attr("cx", "50%").attr("cy", "42%").attr("r", "62%");
sky.append("stop").attr("offset", "0%").attr("stop-color", SKY_MID);
sky.append("stop").attr("offset", "62%").attr("stop-color", SKY);
sky.append("stop").attr("offset", "100%").attr("stop-color", SKY_EDGE);

const glow = defs.append("filter").attr("id", "glow")
  .attr("x", "-150%").attr("y", "-150%").attr("width", "400%").attr("height", "400%");
glow.append("feGaussianBlur").attr("stdDeviation", 3.4).attr("result", "b");
const merge = glow.append("feMerge");
merge.append("feMergeNode").attr("in", "b");
merge.append("feMergeNode").attr("in", "SourceGraphic");

defs.append("clipPath").attr("id", "disk").append("circle").attr("cx", cx).attr("cy", cy).attr("r", R);

// Night-sky sphere
svg.append("circle").attr("cx", cx).attr("cy", cy).attr("r", R).attr("fill", "url(#sky)");

const inner = svg.append("g").attr("clip-path", "url(#disk)");

// --- Coordinate grid: Dec circles every 30° + RA spokes every 2h --------------
const decRings = d3.range(Math.ceil(DEC_EDGE / 30) * 30, 90, 30);
inner.selectAll("circle.dec").data(decRings).join("circle")
  .attr("cx", cx).attr("cy", cy).attr("r", (d) => decToR(d))
  .attr("fill", "none").attr("stroke", GRID_LINE).attr("stroke-width", 1);

const raSpokes = d3.range(0, 24, 2);
inner.selectAll("line.ra").data(raSpokes).join("line")
  .attr("x1", cx).attr("y1", cy)
  .attr("x2", (h) => project(h, DEC_EDGE)[0])
  .attr("y2", (h) => project(h, DEC_EDGE)[1])
  .attr("stroke", GRID_LINE).attr("stroke-width", 1);

// --- Constellation stick-figure lines (brand green) --------------------------
inner.selectAll("line.con").data(edges).join("line")
  .attr("x1", (d) => d.a.x).attr("y1", (d) => d.a.y)
  .attr("x2", (d) => d.b.x).attr("y2", (d) => d.b.y)
  .attr("stroke", LINE).attr("stroke-width", 1.6).attr("stroke-opacity", 0.55)
  .attr("stroke-linecap", "round");

// --- Stars: bloom under the brightest, then every dot -------------------------
inner.selectAll("circle.bloom").data(dots.filter((s) => s.mag < 2.4)).join("circle")
  .attr("cx", (d) => d.x).attr("cy", (d) => d.y)
  .attr("r", (d) => d.r * 1.9)
  .attr("fill", STAR).attr("fill-opacity", 0.35).attr("filter", "url(#glow)");

inner.selectAll("circle.star").data(dots).join("circle")
  .attr("cx", (d) => d.x).attr("cy", (d) => d.y)
  .attr("r", (d) => d.r)
  .attr("fill", STAR).attr("fill-opacity", (d) => 0.5 + 0.5 * brightness(d.mag));

// --- Horizon boundary ring ---------------------------------------------------
svg.append("circle").attr("cx", cx).attr("cy", cy).attr("r", R)
  .attr("fill", "none").attr("stroke", RING).attr("stroke-width", 2);

// --- Graticule tick labels ---------------------------------------------------
raSpokes.forEach((h) => {
  const [x, y] = project(h, DEC_EDGE);
  svg.append("text")
    .attr("x", cx + ((x - cx) / R) * (R + 24)).attr("y", cy + ((y - cy) / R) * (R + 24) + 5)
    .attr("text-anchor", "middle").attr("fill", PAGE_TXT)
    .style("font-size", `${FONT}px`).text(`${h}h`);
});

// --- Label layout: text moves, stars and lines never do ------------------------
// Each label takes the free spot nearest its anchor: clear of dots, figure lines
// and the labels already placed, and inside the sphere.
const placed = [];
const linePts = edges.flatMap((e) => {
  const n = Math.max(2, Math.ceil(Math.hypot(e.b.x - e.a.x, e.b.y - e.a.y) / 4));
  return d3.range(n + 1).map((i) => [e.a.x + ((e.b.x - e.a.x) * i) / n, e.a.y + ((e.b.y - e.a.y) * i) / n, e.con]);
});

// Cost of a w x h box centred on (x, y), counting only the obstacles in `near`
const spotCost = (x, y, w, h, near) => {
  const x0 = x - w / 2, x1 = x + w / 2, y0 = y - h / 2, y1 = y + h / 2;
  let c = 0;
  for (const [px, py] of [[x0, y0], [x1, y0], [x0, y1], [x1, y1]]) {
    if (Math.hypot(px - cx, py - cy) > R - 8) c += 1e5;
  }
  for (const s of near.dots) {
    const dx = s.x - Math.max(x0, Math.min(s.x, x1));
    const dy = s.y - Math.max(y0, Math.min(s.y, y1));
    if (Math.hypot(dx, dy) < s.r + 3) c += 600;
  }
  for (const [px, py] of near.pts) {
    if (px > x0 - 3 && px < x1 + 3 && py > y0 - 3 && py < y1 + 3) c += 40;
  }
  for (const p of placed) {
    if (x0 < p.x1 && x1 > p.x0 && y0 < p.y1 && y1 > p.y0) c += 2000;
  }
  return c;
};

// Coarse points (about every 12 px) along each figure, grouped by constellation
const figPts = d3.group(
  edges.flatMap((e) => {
    const n = Math.max(1, Math.ceil(Math.hypot(e.b.x - e.a.x, e.b.y - e.a.y) / 12));
    return d3.range(n + 1).map((i) => [e.a.x + ((e.b.x - e.a.x) * i) / n, e.a.y + ((e.b.y - e.a.y) * i) / n, e.con]);
  }),
  (p) => p[2],
);

// True when another figure runs nearer to (x, y) than constellation `con`'s own
const nearerOther = (x, y, con) => {
  const own = d3.min(figPts.get(con) ?? [], (p) => Math.hypot(p[0] - x, p[1] - y)) ?? Infinity;
  for (const [c, pts] of figPts) {
    if (c === con) continue;
    for (const p of pts) if (Math.hypot(p[0] - x, p[1] - y) < own) return true;
  }
  return false;
};

// Pick the cheapest centre among candidates [x, y, penalty] and reserve its box
const placeLabel = (node, candidates, extra = () => 0) => {
  const w = node.getComputedTextLength() + 6;
  const h = FONT + 4;
  const [lx0, lx1] = d3.extent(candidates, (c) => c[0]);
  const [ly0, ly1] = d3.extent(candidates, (c) => c[1]);
  const inWindow = (x, y) => x > lx0 - w && x < lx1 + w && y > ly0 - h && y < ly1 + h;
  const near = {
    dots: dots.filter((s) => inWindow(s.x, s.y)),
    pts: linePts.filter(([x, y]) => inWindow(x, y)),
  };
  // `extra` is the costly term: add it in order of rising base cost, stop once no later candidate can win
  const ranked = candidates
    .map((c) => ({ c, base: spotCost(c[0], c[1], w, h, near) + c[2] }))
    .sort((p, q) => p.base - q.base);
  let best = null;
  let bestCost = Infinity;
  for (const { c, base } of ranked) {
    if (base >= bestCost) break;
    const cost = base + extra(c[0], c[1]);
    if (cost < bestCost) [best, bestCost] = [c, cost];
  }
  placed.push({ x0: best[0] - w / 2 - 4, x1: best[0] + w / 2 + 4, y0: best[1] - h / 2 - 4, y1: best[1] + h / 2 + 4 });
  d3.select(node).attr("x", best[0]).attr("y", best[1] + FONT * 0.35);
};

// --- Dec labels: on their ring, at the free meridian nearest 0h ---------------
svg.selectAll("text.dec").data(decRings).join("text")
  .attr("text-anchor", "middle").attr("fill", GRID_TXT).style("font-size", `${FONT}px`)
  .text((d) => (d > 0 ? `+${d}°` : `${d}°`))
  .each(function (d) {
    placeLabel(this, raSpokes.map((h) => [...project(h, d), 3 * Math.min(h, 24 - h)]));
  });

// --- Bright-star names: beside the star, first free side wins -----------------
inner.selectAll("text.star").data(starLabels).join("text")
  .attr("text-anchor", "middle").attr("fill", STAR_LABEL)
  .style("font-size", `${FONT}px`).style("font-weight", "500")
  .text((d) => d.id)
  .each(function (d) {
    const w = this.getComputedTextLength() + 6;
    const gx = d.r + 6 + w / 2;
    const gy = d.r + 14;
    placeLabel(this, [
      [d.x + gx, d.y, 0], [d.x - gx, d.y, 4], [d.x, d.y - gy, 8], [d.x, d.y + gy, 12],
      [d.x + gx, d.y - gy, 16], [d.x - gx, d.y - gy, 20], [d.x + gx, d.y + gy, 24], [d.x - gx, d.y + gy, 28],
    ]);
  });

// --- Constellation names: nearest free spot around the centroid ----------------
inner.selectAll("text.con").data(conLabels).join("text")
  .attr("text-anchor", "middle").attr("fill", CON_LABEL)
  .style("font-size", `${FONT}px`).style("font-weight", "500")
  .style("letter-spacing", "1.5px").style("text-transform", "uppercase")
  .text((d) => d.name)
  .each(function (d) {
    const spots = d3.cross(d3.range(-96, 97, 6), d3.range(-60, 61, 5))
      .map(([dx, dy]) => [d.x + dx, d.y + dy, 2 * Math.hypot(dx, dy)]);
    // a name must stand at least as near its own figure as any other figure
    placeLabel(this, spots, (x, y) => (nearerOther(x, y, d.con) ? 1e4 : 0));
  });

// --- Title -------------------------------------------------------------------
svg.append("text").attr("x", width / 2).attr("y", 46).attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", "22px").style("font-weight", "600")
  .text("star-chart-constellation · javascript · d3 · anyplot.ai");
