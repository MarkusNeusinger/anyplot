// anyplot.ai
// star-chart-constellation: Star Chart with Constellations
// Library: d3 7.9.0 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-17
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// The night sky is a constant dark sphere on BOTH themes (the spec requires a
// dark navy/black field). Chrome drawn ON the sphere therefore uses constant
// pale tones for legibility; only the page-surface title flips with the theme.
const SKY_MID = "#16223A"; // sphere centre (radial gradient)
const SKY = "#0E1726"; // sphere body
const SKY_EDGE = "#090F1C"; // sphere rim
const GRID_LINE = "rgba(238,235,222,0.16)"; // RA/Dec graticule
const GRID_TXT = "rgba(238,235,222,0.50)"; // dec tick labels (inside the sphere)
const PAGE_TXT = t.inkSoft; // RA tick labels (outside, on the page surface)
const RING = "rgba(238,235,222,0.34)"; // horizon boundary ring
const CON_LABEL = "rgba(238,235,222,0.72)"; // constellation names
const STAR_LABEL = "rgba(244,238,222,0.92)"; // bright-star names
const STAR = t.amber; // pale-yellow stars (#DDCC77, Imprint anchor)
const LINE = t.palette[0]; // constellation stick-figures — brand green #009E73

// Constants
const DEC_EDGE = -10; // declination at the horizon ring
const DEC_CIRCLES = [0, 30, 60, 80]; // labeled declination circles
const BLOOM_MAG = 2.4; // stars brighter than this get a glow
const LABEL_MAG = 2.0; // stars brighter than this carry their name

// Columns: set these to your table's column names
const STAR_ID = "star_id"; // role: star_id
const RA = "ra"; // role: ra
const DEC = "dec"; // role: dec
const MAGNITUDE = "magnitude"; // role: magnitude
const CONSTELLATION = "constellation"; // role: constellation
const LINKS = "links"; // role: links

// Data: replace this block with your own records, one object per star
const data = (() => {
  // Real stars of 15 northern constellations: [ra (h), dec (deg), magnitude]
  // plus each constellation's stick-figure edges.
  const cons = [
    { name: "Ursa Major",
      stars: { dubhe: [11.062, 61.75, 1.79], merak: [11.030, 56.38, 2.37],
        phecda: [11.897, 53.69, 2.44], megrez: [12.257, 57.03, 3.31],
        alioth: [12.900, 55.96, 1.77], mizar: [13.399, 54.93, 2.04],
        alkaid: [13.792, 49.31, 1.86] },
      edges: [["dubhe", "merak"], ["merak", "phecda"], ["phecda", "megrez"],
        ["megrez", "dubhe"], ["megrez", "alioth"], ["alioth", "mizar"],
        ["mizar", "alkaid"]] },
    { name: "Ursa Minor",
      stars: { polaris: [2.530, 89.26, 1.98], yildun: [17.537, 86.59, 4.36],
        eps_umi: [16.766, 82.04, 4.23], zeta_umi: [15.734, 77.79, 4.32],
        eta_umi: [16.291, 75.76, 4.95], pherkad: [15.345, 71.83, 3.00],
        kochab: [14.845, 74.16, 2.07] },
      edges: [["polaris", "yildun"], ["yildun", "eps_umi"], ["eps_umi", "zeta_umi"],
        ["zeta_umi", "eta_umi"], ["eta_umi", "pherkad"], ["pherkad", "kochab"],
        ["kochab", "zeta_umi"]] },
    { name: "Cassiopeia",
      stars: { segin: [1.906, 63.67, 3.35], ruchbah: [1.430, 60.24, 2.68],
        gamma_cas: [0.945, 60.72, 2.47], schedar: [0.675, 56.54, 2.24],
        caph: [0.153, 59.15, 2.28] },
      edges: [["segin", "ruchbah"], ["ruchbah", "gamma_cas"],
        ["gamma_cas", "schedar"], ["schedar", "caph"]] },
    { name: "Cepheus",
      stars: { alderamin: [21.310, 62.59, 2.45], alfirk: [21.477, 70.56, 3.23],
        gamma_cep: [23.656, 77.63, 3.21], iota_cep: [22.828, 66.20, 3.52],
        zeta_cep: [22.181, 58.20, 3.35] },
      edges: [["alderamin", "alfirk"], ["alfirk", "gamma_cep"],
        ["gamma_cep", "iota_cep"], ["iota_cep", "alderamin"],
        ["alderamin", "zeta_cep"]] },
    { name: "Cygnus",
      stars: { deneb: [20.690, 45.28, 1.25], sadr: [20.370, 40.26, 2.23],
        gienah_cyg: [20.770, 33.97, 2.48], delta_cyg: [19.749, 45.13, 2.87],
        albireo: [19.512, 27.96, 3.18] },
      edges: [["deneb", "sadr"], ["sadr", "albireo"], ["sadr", "gienah_cyg"],
        ["sadr", "delta_cyg"]] },
    { name: "Lyra",
      stars: { vega: [18.616, 38.78, 0.03], eps_lyr: [18.737, 39.67, 3.90],
        zeta_lyr: [18.746, 37.60, 4.30], sheliak: [18.835, 33.36, 3.52],
        sulafat: [18.982, 32.69, 3.25], delta_lyr: [18.908, 36.90, 4.30] },
      edges: [["vega", "eps_lyr"], ["vega", "zeta_lyr"], ["zeta_lyr", "delta_lyr"],
        ["delta_lyr", "sulafat"], ["sulafat", "sheliak"], ["sheliak", "zeta_lyr"]] },
    { name: "Boötes",
      stars: { arcturus: [14.261, 19.18, -0.05], izar: [14.749, 27.07, 2.35],
        eta_boo: [13.911, 18.40, 2.68], gamma_boo: [14.534, 38.31, 3.00],
        delta_boo: [15.258, 33.31, 3.46], nekkar: [15.032, 40.39, 3.49] },
      edges: [["arcturus", "eta_boo"], ["arcturus", "izar"], ["izar", "delta_boo"],
        ["delta_boo", "nekkar"], ["nekkar", "gamma_boo"], ["gamma_boo", "arcturus"]] },
    { name: "Corona Borealis",
      stars: { alphecca: [15.578, 26.71, 2.22], beta_crb: [15.464, 29.11, 3.66],
        gamma_crb: [15.711, 26.30, 3.81], delta_crb: [15.825, 26.07, 4.59],
        theta_crb: [15.548, 31.36, 4.14] },
      edges: [["theta_crb", "beta_crb"], ["beta_crb", "alphecca"],
        ["alphecca", "gamma_crb"], ["gamma_crb", "delta_crb"]] },
    { name: "Gemini",
      stars: { pollux: [7.755, 28.03, 1.14], castor: [7.577, 31.89, 1.58],
        alhena: [6.629, 16.40, 1.93], mu_gem: [6.383, 22.51, 2.87],
        eps_gem: [6.732, 25.13, 3.00], delta_gem: [7.335, 21.98, 3.53] },
      edges: [["castor", "pollux"], ["castor", "eps_gem"], ["eps_gem", "mu_gem"],
        ["pollux", "delta_gem"], ["delta_gem", "alhena"]] },
    { name: "Auriga",
      stars: { capella: [5.278, 45.998, 0.08], menkalinan: [5.992, 44.95, 1.90],
        theta_aur: [5.995, 37.21, 2.62], iota_aur: [4.950, 33.17, 2.69],
        eps_aur: [5.033, 43.82, 3.00] },
      edges: [["capella", "menkalinan"], ["menkalinan", "theta_aur"],
        ["theta_aur", "iota_aur"], ["iota_aur", "eps_aur"], ["eps_aur", "capella"]] },
    { name: "Perseus",
      stars: { mirfak: [3.405, 49.86, 1.79], algol: [3.136, 40.96, 2.12],
        gamma_per: [3.080, 53.51, 2.93], delta_per: [3.715, 47.79, 3.01],
        eps_per: [3.964, 40.01, 2.89], zeta_per: [3.902, 31.88, 2.85] },
      edges: [["gamma_per", "mirfak"], ["mirfak", "delta_per"], ["delta_per", "eps_per"],
        ["eps_per", "zeta_per"], ["mirfak", "algol"]] },
    { name: "Andromeda",
      stars: { alpheratz: [0.140, 29.09, 2.06], delta_and: [0.655, 30.86, 3.27],
        mirach: [1.162, 35.62, 2.05], almach: [2.065, 42.33, 2.10] },
      edges: [["alpheratz", "delta_and"], ["delta_and", "mirach"],
        ["mirach", "almach"]] },
    { name: "Pegasus",
      stars: { markab: [23.079, 15.21, 2.48], scheat: [23.063, 28.08, 2.42],
        algenib: [0.220, 15.18, 2.83] },
      edges: [["markab", "scheat"], ["scheat", "alpheratz"],
        ["alpheratz", "algenib"], ["algenib", "markab"]] },
    { name: "Leo",
      stars: { regulus: [10.139, 11.97, 1.36], denebola: [11.818, 14.57, 2.11],
        algieba: [10.333, 19.84, 2.01], zosma: [11.235, 20.52, 2.56],
        eps_leo: [9.764, 23.77, 2.97], theta_leo: [11.237, 15.43, 3.33],
        eta_leo: [10.122, 16.76, 3.48] },
      edges: [["regulus", "eta_leo"], ["eta_leo", "algieba"], ["algieba", "eps_leo"],
        ["regulus", "theta_leo"], ["theta_leo", "denebola"], ["denebola", "zosma"],
        ["zosma", "algieba"]] },
    { name: "Triangulum",
      stars: { mothallah: [1.885, 29.58, 3.41], beta_tri: [2.159, 34.99, 3.00],
        gamma_tri: [2.288, 33.85, 4.01] },
      edges: [["mothallah", "beta_tri"], ["beta_tri", "gamma_tri"],
        ["gamma_tri", "mothallah"]] },
  ];
  // "eps_umi" -> "Eps umi"; edges are looked up by the raw key
  const starName = (key) => key.charAt(0).toUpperCase() + key.slice(1).replace(/_/g, " ");

  // One row per star; each edge is listed at its first star
  const rows = [];
  for (const c of cons) {
    for (const [key, [ra, dec, mag]] of Object.entries(c.stars)) {
      const to = c.edges.filter(([a]) => a === key).map(([, b]) => starName(b));
      rows.push({
        [STAR_ID]: starName(key), [RA]: ra, [DEC]: dec, [MAGNITUDE]: mag,
        [CONSTELLATION]: c.name, [LINKS]: to.length ? to.join(";") : null,
      });
    }
  }

  // Faint background stars: deterministic LCG, area-uniform on the disk
  let seed = 20260617;
  const rand = () => (seed = (seed * 1664525 + 1013904223) % 4294967296) / 4294967296;
  for (let i = 0; i < 165; i++) {
    const frac = Math.sqrt(0.01 + 0.98 * rand());
    rows.push({
      [STAR_ID]: `Field ${i + 1}`,
      [RA]: +(rand() * 24).toFixed(3),
      [DEC]: +(90 - frac * (90 - DEC_EDGE)).toFixed(3),
      [MAGNITUDE]: +(3.8 + rand() * 2.6).toFixed(2),
      [CONSTELLATION]: null,
      [LINKS]: null,
    });
  }
  return rows;
})();

// Plot: reads only data and the constants above
const stars = data.filter((d) => d[RA] != null && d[DEC] != null && d[MAGNITUDE] != null);

// --- Geometry: north-polar azimuthal-equidistant projection ------------------
const cx = width / 2;
const cy = height / 2 + 30;
const R = Math.min(width, height) / 2 - 100; // sphere radius
const raSpan = d3.max(stars, (d) => d[RA]) > 24 ? 360 : 24; // hours or degrees
const raStep = raSpan / 12;
const decToR = (dec) => (R * (90 - dec)) / (90 - DEC_EDGE);
const project = (ra, dec) => {
  const ang = (ra / raSpan) * 2 * Math.PI; // 0h points up, RA winds clockwise
  const r = decToR(dec);
  return [cx + r * Math.sin(ang), cy - r * Math.cos(ang)];
};

// Apparent magnitude → point radius (brighter = lower mag = larger)
const [magBright, magLimit] = d3.extent(stars, (d) => d[MAGNITUDE]);
const magToRadius = (m) => {
  const u = (magLimit - m) / (magLimit - magBright || 1);
  return 0.6 + 7.0 * Math.pow(Math.max(0, Math.min(1, u)), 1.5);
};

const points = stars.map((d) => {
  const [x, y] = project(d[RA], d[DEC]);
  return { id: d[STAR_ID], con: d[CONSTELLATION], mag: d[MAGNITUDE], x, y };
});
const byId = new Map(points.map((p) => [p.id, p]));

// Constellation stick-figure segments: each row lists the stars it links to
const edgeData = [];
for (const d of data) {
  const a = byId.get(d[STAR_ID]);
  if (!a || !d[LINKS]) continue;
  for (const id of String(d[LINKS]).split(";")) {
    const b = byId.get(id.trim());
    if (b) edgeData.push([a, b]);
  }
}

// Constellation labels at the centroid of each star group
const conLabels = Array.from(
  d3.group(points.filter((p) => p.con), (p) => p.con),
  ([name, pts]) => ({ name, x: d3.mean(pts, (p) => p.x), y: d3.mean(pts, (p) => p.y) })
);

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

const clip = defs.append("clipPath").attr("id", "disk");
clip.append("circle").attr("cx", cx).attr("cy", cy).attr("r", R);

// Night-sky sphere
svg.append("circle").attr("cx", cx).attr("cy", cy).attr("r", R).attr("fill", "url(#sky)");

const inner = svg.append("g").attr("clip-path", "url(#disk)");

// --- Coordinate grid: Dec circles + RA spokes --------------------------------
inner.selectAll("circle.dec").data(DEC_CIRCLES).join("circle")
  .attr("cx", cx).attr("cy", cy).attr("r", (d) => decToR(d))
  .attr("fill", "none").attr("stroke", GRID_LINE).attr("stroke-width", 1);

const raSpokes = d3.range(0, raSpan, raStep);
inner.selectAll("line.ra").data(raSpokes).join("line")
  .attr("x1", cx).attr("y1", cy)
  .attr("x2", (h) => project(h, DEC_EDGE)[0])
  .attr("y2", (h) => project(h, DEC_EDGE)[1])
  .attr("stroke", GRID_LINE).attr("stroke-width", 1);

// --- Constellation stick-figure lines (brand green) --------------------------
inner.selectAll("line.con").data(edgeData).join("line")
  .attr("x1", (d) => d[0].x).attr("y1", (d) => d[0].y)
  .attr("x2", (d) => d[1].x).attr("y2", (d) => d[1].y)
  .attr("stroke", LINE).attr("stroke-width", 1.6).attr("stroke-opacity", 0.55)
  .attr("stroke-linecap", "round");

// --- Bright-star bloom + stars -----------------------------------------------
inner.selectAll("circle.bloom").data(points.filter((s) => s.mag < BLOOM_MAG)).join("circle")
  .attr("cx", (d) => d.x).attr("cy", (d) => d.y)
  .attr("r", (d) => magToRadius(d.mag) * 1.9)
  .attr("fill", STAR).attr("fill-opacity", 0.35).attr("filter", "url(#glow)");

// Stars outside any figure are dimmer the fainter they are
inner.selectAll("circle.star").data(points).join("circle")
  .attr("cx", (d) => d.x).attr("cy", (d) => d.y)
  .attr("r", (d) => magToRadius(d.mag))
  .attr("fill", STAR)
  .attr("fill-opacity", (d) => (d.con ? 1 : 0.35 + 0.5 * (magLimit - d.mag) / (magLimit - magBright || 1)));

// --- Constellation name labels (centroids) -----------------------------------
inner.selectAll("text.con").data(conLabels).join("text")
  .attr("x", (d) => d.x).attr("y", (d) => d.y - 14)
  .attr("text-anchor", "middle").attr("fill", CON_LABEL)
  .style("font-size", "14px").style("font-weight", "500")
  .style("letter-spacing", "1.5px").style("text-transform", "uppercase")
  .text((d) => d.name);

// --- Bright-star name labels --------------------------------------------------
inner.selectAll("text.star").data(points.filter((s) => s.con && s.mag < LABEL_MAG)).join("text")
  .attr("x", (d) => d.x + magToRadius(d.mag) + 6).attr("y", (d) => d.y + 4)
  .attr("fill", STAR_LABEL).style("font-size", "12.5px").style("font-weight", "500")
  .text((d) => d.id);

// --- Horizon boundary ring ---------------------------------------------------
svg.append("circle").attr("cx", cx).attr("cy", cy).attr("r", R)
  .attr("fill", "none").attr("stroke", RING).attr("stroke-width", 2);

// --- Graticule tick labels (outside the ring & along the meridian) -----------
const raUnit = raSpan === 24 ? "h" : "°";
svg.append("g").selectAll("text").data(raSpokes).join("text")
  .attr("x", (h) => cx + ((project(h, DEC_EDGE)[0] - cx) / R) * (R + 22))
  .attr("y", (h) => cy + ((project(h, DEC_EDGE)[1] - cy) / R) * (R + 22) + 5)
  .attr("text-anchor", "middle").attr("fill", PAGE_TXT)
  .style("font-size", "13px").text((h) => `${h}${raUnit}`);

svg.append("g").selectAll("text").data(DEC_CIRCLES.filter((d) => d > 0)).join("text")
  .attr("x", cx + 6).attr("y", (d) => cy - decToR(d) + 16)
  .attr("fill", GRID_TXT).style("font-size", "11.5px").text((d) => `+${d}°`);

// --- Title -------------------------------------------------------------------
svg.append("text").attr("x", width / 2).attr("y", 46).attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", "22px").style("font-weight", "600")
  .text("star-chart-constellation · javascript · d3 · anyplot.ai");
