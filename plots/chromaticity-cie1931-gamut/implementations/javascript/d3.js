// anyplot.ai
// chromaticity-cie1931-gamut: CIE 1931 Chromaticity Diagram with Color Gamuts
// Library: d3 7.9.2 | JavaScript 22.24.0
// Quality: 89/100 | Created: 2026-12-31
//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 90, right: 40, bottom: 170, left: 150 };
const axisGap = 50; // axes sit a little away from the data so the locus labels near y = 0 have room
const inkMuted = t.theme === "light" ? "#6B6A63" : "#A8A79F";

// Constants
const LOCUS = "locus";
const GAMUT = "gamut";
const WHITE_POINT = "white point";
const SAMPLE = "sample";
const LABEL_STEP_NM = 10; // label every 10 nm where the locus is spread out
const LABEL_RANGE_NM = [460, 620]; // outside it the marks crowd, so only a few are labelled
const EXTRA_LABELS_NM = [640]; // besides the two ends of the locus
// CIE XYZ → linear sRGB (IEC 61966-2-1)
const XYZ_TO_RGB = [
  [3.2406, -1.5372, -0.4986],
  [-0.9689, 1.8758, 0.0415],
  [0.0557, -0.204, 1.057],
];
const chromaToRgb = (cx, cy) => {
  const X = cx / cy;
  const Z = (1 - cx - cy) / cy;
  const lin = XYZ_TO_RGB.map(([a, b, c]) => Math.max(0, a * X + b + c * Z));
  const peak = Math.max(...lin, 1e-9);
  return lin.map((v) => {
    const n = v / peak;
    return 255 * (n <= 0.0031308 ? 12.92 * n : 1.055 * n ** (1 / 2.4) - 0.055);
  });
};

// Columns: set these to your data's column names
const LAYER = "Layer"; // role: layer
const NAME = "Name"; // role: name
const WAVELENGTH = "Wavelength (nm)"; // role: wavelength_nm
const CX = "CIE x"; // role: x
const CY = "CIE y"; // role: y

// Data: replace this block with your own records, one object per row
// Spectral locus, CIE 1931 2-degree observer: National Bureau of Standards Monograph 104,
// Colorimetry (1968), Table 2(a), a public-domain work of the US government.
const locus = [
  [380, 0.1741, 0.005], [385, 0.174, 0.005], [390, 0.1738, 0.0049], [395, 0.1736, 0.0049],
  [400, 0.1733, 0.0048], [405, 0.173, 0.0048], [410, 0.1726, 0.0048], [415, 0.1721, 0.0048],
  [420, 0.1714, 0.0051], [425, 0.1703, 0.0058], [430, 0.1689, 0.0069], [435, 0.1669, 0.0086],
  [440, 0.1644, 0.0109], [445, 0.1611, 0.0138], [450, 0.1566, 0.0177], [455, 0.151, 0.0227],
  [460, 0.144, 0.0297], [465, 0.1355, 0.0399], [470, 0.1241, 0.0578], [475, 0.1096, 0.0868],
  [480, 0.0913, 0.1327], [485, 0.0687, 0.2007], [490, 0.0454, 0.295], [495, 0.0235, 0.4127],
  [500, 0.0082, 0.5384], [505, 0.0039, 0.6548], [510, 0.0139, 0.7502], [515, 0.0389, 0.812],
  [520, 0.0743, 0.8338], [525, 0.1142, 0.8262], [530, 0.1547, 0.8059], [535, 0.1929, 0.7816],
  [540, 0.2296, 0.7543], [545, 0.2658, 0.7243], [550, 0.3016, 0.6923], [555, 0.3373, 0.6589],
  [560, 0.3731, 0.6245], [565, 0.4087, 0.5896], [570, 0.4441, 0.5547], [575, 0.4788, 0.5202],
  [580, 0.5125, 0.4866], [585, 0.5448, 0.4544], [590, 0.5752, 0.4242], [595, 0.6029, 0.3965],
  [600, 0.627, 0.3725], [605, 0.6482, 0.3514], [610, 0.6658, 0.334], [615, 0.6801, 0.3197],
  [620, 0.6915, 0.3083], [625, 0.7006, 0.2993], [630, 0.7079, 0.292], [635, 0.714, 0.2859],
  [640, 0.719, 0.2809], [645, 0.723, 0.277], [650, 0.726, 0.274], [655, 0.7283, 0.2717],
  [660, 0.73, 0.27], [665, 0.7311, 0.2689], [670, 0.732, 0.268], [675, 0.7327, 0.2673],
  [680, 0.7334, 0.2666], [685, 0.734, 0.266], [690, 0.7344, 0.2656], [695, 0.7346, 0.2654],
  [700, 0.7347, 0.2653],
];
// Display primaries (ITU-R BT.709 / sRGB and ITU-R BT.2020) and the D65 white point
const gamuts = [
  ["sRGB", [[0.64, 0.33], [0.3, 0.6], [0.15, 0.06]]],
  ["Rec. 2020", [[0.708, 0.292], [0.17, 0.797], [0.131, 0.046]]],
];
// Invented LED chromaticities of sports-venue lighting, for illustration only
const samples = [
  ["Cool-white floodlight", 0.348, 0.362],
  ["Warm-white arena", 0.455, 0.38],
  ["Scoreboard red", 0.6, 0.316],
  ["Scoreboard green", 0.235, 0.68],
  ["Pool cyan", 0.205, 0.43],
  ["Court amber", 0.52, 0.4],
  ["Lane blue", 0.205, 0.165],
];
const data = [
  ...locus.map(([nm, x, y]) => ({ [LAYER]: LOCUS, [NAME]: "Spectral locus", [WAVELENGTH]: nm, [CX]: x, [CY]: y })),
  ...gamuts.flatMap(([name, primaries]) =>
    primaries.map(([x, y]) => ({ [LAYER]: GAMUT, [NAME]: name, [WAVELENGTH]: null, [CX]: x, [CY]: y })),
  ),
  { [LAYER]: WHITE_POINT, [NAME]: "D65", [WAVELENGTH]: null, [CX]: 0.3127, [CY]: 0.329 },
  ...samples.map(([name, x, y]) => ({ [LAYER]: SAMPLE, [NAME]: name, [WAVELENGTH]: null, [CX]: x, [CY]: y })),
];

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[CX] != null && d[CY] != null);
// Locus rows are the ones with a wavelength; the other layers are found by their value, or else
// by their order of appearance (gamut, white point, sample), and any further layer is drawn as samples
const locusRows = rows.filter((d) => d[WAVELENGTH] != null).sort((a, b) => a[WAVELENGTH] - b[WAVELENGTH]);
const locusLayers = new Set(locusRows.map((d) => d[LAYER]));
const otherLayers = [...new Set(rows.map((d) => d[LAYER]))].filter((v) => !locusLayers.has(v));
const pickLayer = (value, i) => (otherLayers.includes(value) ? value : otherLayers.filter((v) => ![GAMUT, WHITE_POINT, SAMPLE, LOCUS].includes(v))[i]);
const gamutLayer = pickLayer(GAMUT, 0);
const whiteLayer = pickLayer(WHITE_POINT, 1);
const pointRows = rows.filter((d) => d[WAVELENGTH] == null);
const gamutGroups = d3.groups(pointRows.filter((d) => d[LAYER] === gamutLayer), (d) => d[NAME]);
const whiteRows = pointRows.filter((d) => d[LAYER] === whiteLayer && d[LAYER] !== gamutLayer);
const sampleRows = pointRows.filter((d) => d[LAYER] !== gamutLayer && d[LAYER] !== whiteLayer);
const gamutColor = new Map(gamutGroups.map(([name], i) => [name, t.palette[i]]));

// Equal scale on both axes: one unit of x is as long as one unit of y
const xMax = Math.ceil((d3.max(rows, (d) => d[CX]) + 0.03) * 10) / 10;
const yMax = Math.ceil((d3.max(rows, (d) => d[CY]) + 0.03) * 10) / 10;
const availW = width - margin.left - margin.right;
const availH = height - margin.top - margin.bottom;
const unit = Math.min(availW / xMax, availH / yMax);
const iw = unit * xMax;
const ih = unit * yMax;
const ox = margin.left + (availW - iw) / 2;
const oy = margin.top + (availH - ih) / 2;
const x = d3.scaleLinear().domain([0, xMax]).range([0, iw]);
const y = d3.scaleLinear().domain([0, yMax]).range([ih, 0]);
const fmt = d3.format(".4f");

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height)
  .style("font-family", "Inter, 'Helvetica Neue', Arial, sans-serif");
const g = svg.append("g").attr("transform", `translate(${ox},${oy})`);

// Grid and axes
const xTicks = x.ticks(8);
const yTicks = y.ticks(9);
g.append("g").selectAll("line").data(xTicks).join("line")
  .attr("x1", (v) => x(v)).attr("x2", (v) => x(v)).attr("y1", 0).attr("y2", ih)
  .attr("stroke", t.grid).attr("stroke-width", 1);
g.append("g").selectAll("line").data(yTicks).join("line")
  .attr("y1", (v) => y(v)).attr("y2", (v) => y(v)).attr("x1", 0).attr("x2", iw)
  .attr("stroke", t.grid).attr("stroke-width", 1);
const xAxis = g.append("g").attr("transform", `translate(0,${ih + axisGap})`)
  .call(d3.axisBottom(x).tickValues(xTicks).tickFormat(d3.format(".1f")).tickSize(0).tickPadding(12));
const yAxis = g.append("g").attr("transform", `translate(${-axisGap},0)`)
  .call(d3.axisLeft(y).tickValues(yTicks).tickFormat(d3.format(".1f")).tickSize(0).tickPadding(12));
for (const ax of [xAxis, yAxis]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "16px");
  ax.select(".domain").attr("stroke", t.inkSoft).attr("stroke-width", 1.2);
}
g.append("text").attr("x", iw / 2).attr("y", ih + axisGap + 66).attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", "19px").text(CX);
g.append("text").attr("transform", "rotate(-90)").attr("x", -ih / 2).attr("y", -axisGap - 72)
  .attr("text-anchor", "middle").attr("fill", t.ink).style("font-size", "19px").text(CY);

// Colour fill: every chromaticity converted to sRGB at a fixed luminance, clipped to the outline
const outline = locusRows.map((d) => [x(d[CX]), y(d[CY])]);
svg.append("defs").append("clipPath").attr("id", "locus-clip")
  .append("path").attr("d", `M${outline.join("L")}Z`);
const res = 2;
const canvas = document.createElement("canvas");
canvas.width = Math.round(iw * res);
canvas.height = Math.round(ih * res);
const ctx = canvas.getContext("2d");
const img = ctx.createImageData(canvas.width, canvas.height);
for (let py = 0; py < canvas.height; py++) {
  const cy = y.invert((py + 0.5) / res);
  for (let px = 0; px < canvas.width; px++) {
    const cx = x.invert((px + 0.5) / res);
    const k = 4 * (py * canvas.width + px);
    if (cy <= 0.001 || cx + cy >= 1) continue;
    const [r, gr, b] = chromaToRgb(cx, cy);
    img.data[k] = r;
    img.data[k + 1] = gr;
    img.data[k + 2] = b;
    img.data[k + 3] = 255;
  }
}
ctx.putImageData(img, 0, 0);
g.append("image").attr("href", canvas.toDataURL("image/png")).attr("width", iw).attr("height", ih)
  .attr("preserveAspectRatio", "none").attr("clip-path", "url(#locus-clip)");

// Spectral locus and the straight line of purples
const line = d3.line().x((d) => x(d[CX])).y((d) => y(d[CY]));
g.append("path").datum(locusRows).attr("d", line).attr("fill", "none")
  .attr("stroke", t.ink).attr("stroke-width", 2.6).attr("stroke-linejoin", "round");
g.append("path").datum([locusRows[0], locusRows[locusRows.length - 1]]).attr("d", line)
  .attr("stroke", t.ink).attr("stroke-width", 2).attr("stroke-dasharray", "8 6");

// Wavelength marks, perpendicular to the locus and pointing away from its centre
const centre = [d3.mean(locusRows, (d) => x(d[CX])), d3.mean(locusRows, (d) => y(d[CY]))];
const firstNm = locusRows[0][WAVELENGTH];
const lastNm = locusRows[locusRows.length - 1][WAVELENGTH];
const labelled = locusRows.map((d, i) => {
  const prev = locusRows[Math.max(0, i - 1)];
  const next = locusRows[Math.min(locusRows.length - 1, i + 1)];
  const tx = x(next[CX]) - x(prev[CX]);
  const ty = y(next[CY]) - y(prev[CY]);
  const len = Math.hypot(tx, ty) || 1;
  let nx = ty / len;
  let ny = -tx / len;
  const px = x(d[CX]);
  const py = y(d[CY]);
  if (nx * (px - centre[0]) + ny * (py - centre[1]) < 0) { nx = -nx; ny = -ny; }
  const nm = d[WAVELENGTH];
  const show = (nm >= LABEL_RANGE_NM[0] && nm <= LABEL_RANGE_NM[1] && nm % LABEL_STEP_NM === 0)
    || EXTRA_LABELS_NM.includes(nm) || nm === firstNm || nm === lastNm;
  return { d, px, py, nx, ny, show };
}).filter((m) => m.show);
const marks = g.append("g");
marks.selectAll("line").data(labelled).join("line")
  .attr("x1", (m) => m.px).attr("y1", (m) => m.py)
  .attr("x2", (m) => m.px + m.nx * 10).attr("y2", (m) => m.py + m.ny * 10)
  .attr("stroke", t.ink).attr("stroke-width", 2);
marks.selectAll("text").data(labelled).join("text")
  .attr("x", (m) => m.px + m.nx * 18).attr("y", (m) => m.py + m.ny * 18)
  .attr("text-anchor", (m) => (m.nx > 0.35 ? "start" : m.nx < -0.35 ? "end" : "middle"))
  .attr("dominant-baseline", (m) => (m.ny > 0.35 ? "hanging" : m.ny < -0.35 ? "auto" : "middle"))
  .attr("fill", t.inkSoft).style("font-size", "14px")
  .text((m) => m.d[WAVELENGTH]);

// Gamut triangles: coloured outline over a page-coloured halo, so they stay visible on the fill
const visibleArea = Math.abs(d3.polygonArea(locusRows.map((d) => [d[CX], d[CY]])));
const triangles = g.append("g");
for (const [name, corners] of gamutGroups) {
  const pts = corners.map((d) => [x(d[CX]), y(d[CY])]);
  const share = Math.abs(d3.polygonArea(corners.map((d) => [d[CX], d[CY]]))) / visibleArea;
  const dash = name === gamutGroups[0][0] ? null : "14 7";
  triangles.append("path").attr("d", `M${pts.join("L")}Z`).attr("fill", "none")
    .attr("stroke", t.pageBg).attr("stroke-width", 8).attr("stroke-linejoin", "round").attr("opacity", 0.9);
  triangles.append("path").attr("d", `M${pts.join("L")}Z`).attr("fill", "none")
    .attr("stroke", gamutColor.get(name)).attr("stroke-width", 3.5).attr("stroke-linejoin", "round")
    .attr("stroke-dasharray", dash)
    .append("title").text(`${name} gamut: ${d3.format(".1%")(share)} of the visible x, y area`);
  triangles.selectAll(null).data(corners).join("circle")
    .attr("cx", (d) => x(d[CX])).attr("cy", (d) => y(d[CY])).attr("r", 6.5)
    .attr("fill", gamutColor.get(name)).attr("stroke", t.pageBg).attr("stroke-width", 2.5)
    .append("title").text((d) => `${name} primary: x ${fmt(d[CX])}, y ${fmt(d[CY])}`);
}

// Hover targets on the locus points
g.append("g").selectAll("circle").data(locusRows).join("circle")
  .attr("cx", (d) => x(d[CX])).attr("cy", (d) => y(d[CY])).attr("r", 7).attr("fill", "transparent")
  .append("title").text((d) => `${d[WAVELENGTH]} nm: x ${fmt(d[CX])}, y ${fmt(d[CY])}`);

// White point and samples, each labelled beside its mark with a halo
const halo = (sel) => sel.clone(true).lower().attr("fill", "none").attr("stroke", t.pageBg)
  .attr("stroke-width", 5).attr("stroke-linejoin", "round").attr("opacity", 0.9);
const points = g.append("g");
points.selectAll("circle.sample").data(sampleRows).join("circle").attr("class", "sample")
  .attr("cx", (d) => x(d[CX])).attr("cy", (d) => y(d[CY])).attr("r", 8)
  .attr("fill", t.pageBg).attr("stroke", t.ink).attr("stroke-width", 2.5)
  .append("title").text((d) => `${d[NAME]} (invented): x ${fmt(d[CX])}, y ${fmt(d[CY])}`);
const white = points.selectAll("g.white").data(whiteRows).join("g").attr("class", "white")
  .attr("transform", (d) => `translate(${x(d[CX])},${y(d[CY])})`);
white.append("circle").attr("r", 10).attr("fill", t.ink).attr("stroke", t.pageBg).attr("stroke-width", 2.5);
white.append("circle").attr("r", 3.5).attr("fill", t.pageBg);
white.append("title").text((d) => `${d[NAME]} white point: x ${fmt(d[CX])}, y ${fmt(d[CY])}`);
// Each label takes the first side of its mark (right, left, below, above) that crosses no line
// and no other label or mark; with no clear side it takes the one with the fewest collisions
const toPx = (d) => [x(d[CX]), y(d[CY])];
const segments = [locusRows, ...gamutGroups.map(([, c]) => c)]
  .flatMap((ring) => d3.pairs([...ring, ring[0]]).map(([a, b]) => [toPx(a), toPx(b)]));
const inBox = (b, [px, py]) => px >= b.x0 && px <= b.x1 && py >= b.y0 && py <= b.y1;
const crosses = (b, [[x1, y1], [x2, y2]]) => {
  const n = Math.ceil(Math.hypot(x2 - x1, y2 - y1) / 3);
  return d3.range(n + 1).some((i) => inBox(b, [x1 + ((x2 - x1) * i) / n, y1 + ((y2 - y1) * i) / n]));
};
const overlaps = (a, b) => a.x0 < b.x1 && b.x0 < a.x1 && a.y0 < b.y1 && b.y0 < a.y1;
const taken = [...whiteRows, ...sampleRows, ...gamutGroups.flatMap(([, c]) => c)].map((d) => {
  const [mx, my] = toPx(d);
  return { x0: mx - 10, x1: mx + 10, y0: my - 10, y1: my + 10 };
});
const labels = g.append("g").style("font-size", "15px");
labels.selectAll("text").data([...whiteRows, ...sampleRows]).join("text")
  .attr("fill", t.ink).style("font-weight", (d) => (d[LAYER] === whiteLayer ? 600 : 400))
  .attr("dy", "0.35em")
  .text((d) => d[NAME])
  .each(function (d) {
    const { width: w, height: h } = this.getBBox();
    const [mx, my] = toPx(d);
    const sides = d[LAYER] === whiteLayer
      ? [[mx - w / 2, my + 30 - h / 2]]
      : [[mx + 14, my - h / 2], [mx - 14 - w, my - h / 2], [mx - w / 2, my + 14], [mx - w / 2, my - 14 - h]];
    const boxes = sides.map(([x0, y0]) => ({ x0: x0 - 3, x1: x0 + w + 3, y0: y0 - 2, y1: y0 + h + 2 }));
    const own = (b) => inBox(b, [mx, my]);
    const cost = (b) => segments.filter((s) => crosses(b, s)).length
      + taken.filter((o) => !own(o) && overlaps(b, o)).length;
    const best = boxes[d3.minIndex(boxes, (b, i) => cost(b) * 10 + i)];
    taken.push(best);
    d3.select(this).attr("x", best.x0 + 3).attr("y", (best.y0 + best.y1) / 2);
    halo(d3.select(this));
  });

// Legend in the empty corner above the long-wavelength side of the locus
const legend = g.append("g").attr("transform", `translate(${x(xMax * 0.6)},${y(yMax * 0.96)})`);
const legendRows = [
  ...gamutGroups.map(([name, corners]) => ({
    kind: "gamut", name,
    text: `${name} · ${d3.format(".1%")(Math.abs(d3.polygonArea(corners.map((d) => [d[CX], d[CY]]))) / visibleArea)} of visible area`,
  })),
  ...whiteRows.map((d) => ({ kind: "white", text: `${d[NAME]} white point` })),
  ...(sampleRows.length ? [{ kind: "sample", text: "Sample LEDs (invented)" }] : []),
];
const entry = legend.selectAll("g").data(legendRows).join("g").attr("transform", (_, i) => `translate(0,${i * 32})`);
entry.filter((r) => r.kind === "gamut").append("line").attr("x1", 0).attr("x2", 36)
  .attr("stroke", (r) => gamutColor.get(r.name)).attr("stroke-width", 3.5)
  .attr("stroke-dasharray", (r) => (r.name === gamutGroups[0][0] ? null : "14 7"));
entry.filter((r) => r.kind === "white").append("circle").attr("cx", 18).attr("r", 10).attr("fill", t.ink);
entry.filter((r) => r.kind === "white").append("circle").attr("cx", 18).attr("r", 3.5).attr("fill", t.pageBg);
entry.filter((r) => r.kind === "sample").append("circle").attr("cx", 18).attr("r", 8)
  .attr("fill", t.pageBg).attr("stroke", t.ink).attr("stroke-width", 2.5);
entry.append("text").attr("x", 48).attr("dy", "0.35em").attr("fill", t.inkSoft).style("font-size", "16px").text((r) => r.text);

// Title and source note
svg.append("text").attr("x", width / 2).attr("y", 52).attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", "22px").style("font-weight", "600")
  .text("chromaticity-cie1931-gamut · javascript · d3 · anyplot.ai");
svg.append("text").attr("x", width / 2).attr("y", height - 20).attr("text-anchor", "middle")
  .attr("fill", inkMuted).style("font-size", "14px")
  .text("Locus: NBS Monograph 104 (1968), 2° observer · fill approximate outside the sRGB triangle · sample LEDs are invented");
