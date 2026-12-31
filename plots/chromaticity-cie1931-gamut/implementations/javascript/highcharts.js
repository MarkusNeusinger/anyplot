// anyplot.ai
// chromaticity-cie1931-gamut: CIE 1931 Chromaticity Diagram with Color Gamuts
// Library: highcharts 13.1.1 | JavaScript 22.24.0
// Quality: pending | Created: 2026-12-31
//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;

// Constants: the layer names of the table and the wavelengths that get a label on the locus
const LOCUS = "locus";
const GAMUT = "gamut";
const WHITE_POINT = "white point";
const LABELLED_NM = [380, 460, 470, 480, 490, 500, 510, 520, 530, 540, 550, 560, 570, 580, 590, 600, 610, 620, 640, 700];
// XYZ (D65) to linear sRGB, IEC 61966-2-1
const XYZ_TO_RGB = [
  [3.2406, -1.5372, -0.4986],
  [-0.9689, 1.8758, 0.0415],
  [0.0557, -0.204, 1.057],
];
// the sRGB colour of a chromaticity at luminance Y = 1, negatives clipped, scaled so the largest channel is 1
const chromaticityColor = (x, y) => {
  const xyz = [x / y, 1, (1 - x - y) / y];
  const lin = XYZ_TO_RGB.map((row) => Math.max(0, row[0] * xyz[0] + row[1] * xyz[1] + row[2] * xyz[2]));
  const top = Math.max(...lin) || 1;
  const enc = (v) => (v <= 0.0031308 ? 12.92 * v : 1.055 * v ** (1 / 2.4) - 0.055);
  return "#" + lin.map((v) => Math.round(255 * enc(v / top)).toString(16).padStart(2, "0")).join("");
};
// ray casting: is (x, y) inside the polygon given as [x, y] pairs
const inside = (poly, x, y) => {
  let hit = false;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const [xi, yi] = poly[i];
    const [xj, yj] = poly[j];
    if (yi > y !== yj > y && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) hit = !hit;
  }
  return hit;
};
// the squares (centre x, y, side s) that lie wholly inside the polygon, a straddling square halved down `depth` times
const cellsInside = (poly, x, y, s, depth) => {
  const h = s / 2;
  const corners = [[x - h, y - h], [x + h, y - h], [x - h, y + h], [x + h, y + h]];
  const hits = corners.filter(([px, py]) => inside(poly, px, py)).length;
  if (hits === 4) return [[x, y, s]];
  if (depth === 0 || (hits === 0 && !inside(poly, x, y))) return [];
  return corners.flatMap(([px, py]) => cellsInside(poly, (x + px) / 2, (y + py) / 2, h, depth - 1));
};
// shoelace area of a polygon given as [x, y] pairs
const area = (poly) => Math.abs(poly.reduce((s, [x0, y0], i) => {
  const [x1, y1] = poly[(i + 1) % poly.length];
  return s + x0 * y1 - x1 * y0;
}, 0)) / 2;

// Columns: set these to your data's column names
const LAYER = "Layer";  // role: layer
const NAME = "Name";  // role: name
const WAVELENGTH = "Wavelength (nm)";  // role: wavelength_nm
const CIE_X = "CIE x";  // role: x
const CIE_Y = "CIE y";  // role: y

// Data: replace this block with your own records, one object per row
// Spectral locus, CIE 1931 2-degree observer: National Bureau of Standards Monograph 104,
// Colorimetry (1968), Table 2(a), a public-domain work of the US government
const locusTable = [
  [380, 0.1741, 0.0050], [385, 0.1740, 0.0050], [390, 0.1738, 0.0049], [395, 0.1736, 0.0049],
  [400, 0.1733, 0.0048], [405, 0.1730, 0.0048], [410, 0.1726, 0.0048], [415, 0.1721, 0.0048],
  [420, 0.1714, 0.0051], [425, 0.1703, 0.0058], [430, 0.1689, 0.0069], [435, 0.1669, 0.0086],
  [440, 0.1644, 0.0109], [445, 0.1611, 0.0138], [450, 0.1566, 0.0177], [455, 0.1510, 0.0227],
  [460, 0.1440, 0.0297], [465, 0.1355, 0.0399], [470, 0.1241, 0.0578], [475, 0.1096, 0.0868],
  [480, 0.0913, 0.1327], [485, 0.0687, 0.2007], [490, 0.0454, 0.2950], [495, 0.0235, 0.4127],
  [500, 0.0082, 0.5384], [505, 0.0039, 0.6548], [510, 0.0139, 0.7502], [515, 0.0389, 0.8120],
  [520, 0.0743, 0.8338], [525, 0.1142, 0.8262], [530, 0.1547, 0.8059], [535, 0.1929, 0.7816],
  [540, 0.2296, 0.7543], [545, 0.2658, 0.7243], [550, 0.3016, 0.6923], [555, 0.3373, 0.6589],
  [560, 0.3731, 0.6245], [565, 0.4087, 0.5896], [570, 0.4441, 0.5547], [575, 0.4788, 0.5202],
  [580, 0.5125, 0.4866], [585, 0.5448, 0.4544], [590, 0.5752, 0.4242], [595, 0.6029, 0.3965],
  [600, 0.6270, 0.3725], [605, 0.6482, 0.3514], [610, 0.6658, 0.3340], [615, 0.6801, 0.3197],
  [620, 0.6915, 0.3083], [625, 0.7006, 0.2993], [630, 0.7079, 0.2920], [635, 0.7140, 0.2859],
  [640, 0.7190, 0.2809], [645, 0.7230, 0.2770], [650, 0.7260, 0.2740], [655, 0.7283, 0.2717],
  [660, 0.7300, 0.2700], [665, 0.7311, 0.2689], [670, 0.7320, 0.2680], [675, 0.7327, 0.2673],
  [680, 0.7334, 0.2666], [685, 0.7340, 0.2660], [690, 0.7344, 0.2656], [695, 0.7346, 0.2654],
  [700, 0.7347, 0.2653],
];
// Gamut primaries (ITU-R BT.709 / sRGB and ITU-R BT.2020), the D65 white point,
// and invented chromaticities of LED fixtures around a seaside resort
const pointRows = [
  [GAMUT, "sRGB", 0.64, 0.33], [GAMUT, "sRGB", 0.30, 0.60], [GAMUT, "sRGB", 0.15, 0.06],
  [GAMUT, "Rec. 2020", 0.708, 0.292], [GAMUT, "Rec. 2020", 0.170, 0.797], [GAMUT, "Rec. 2020", 0.131, 0.046],
  [WHITE_POINT, "D65", 0.3127, 0.3290],
  ["sample", "Lobby warm white", 0.459, 0.410],
  ["sample", "Gallery neutral white", 0.3805, 0.3768],
  ["sample", "Amber sign", 0.530, 0.360],
  ["sample", "Pool cyan", 0.080, 0.420],
  ["sample", "Ride green", 0.205, 0.695],
];
const data = [
  ...locusTable.map(([nm, x, y]) => ({ [LAYER]: LOCUS, [NAME]: "Spectral locus", [WAVELENGTH]: nm, [CIE_X]: x, [CIE_Y]: y })),
  ...pointRows.map(([layer, name, x, y]) => ({ [LAYER]: layer, [NAME]: name, [WAVELENGTH]: null, [CIE_X]: x, [CIE_Y]: y })),
];

// Plot: reads only data and the constants above
const rows = data.filter((d) => Number.isFinite(d[CIE_X]) && Number.isFinite(d[CIE_Y]));
const locus = rows.filter((d) => d[LAYER] === LOCUS)
  .sort((a, b) => (a[WAVELENGTH] ?? Infinity) - (b[WAVELENGTH] ?? Infinity));
const outline = locus.map((d) => [d[CIE_X], d[CIE_Y]]);
const locusArea = area(outline);
const gamutNames = [...new Set(rows.filter((d) => d[LAYER] === GAMUT).map((d) => d[NAME]))];
const pointLayers = [...new Set(rows.filter((d) => d[LAYER] !== LOCUS && d[LAYER] !== GAMUT).map((d) => d[LAYER]))];

// equal scale on both axes: the plot area takes the aspect ratio of the data ranges
const xs = rows.map((d) => d[CIE_X]);
const ys = rows.map((d) => d[CIE_Y]);
const span = Math.max(...xs, ...ys) - Math.min(0, ...xs, ...ys);
const xMin = Math.min(0, ...xs) - 0.08 * span;
const xMax = Math.max(...xs) + 0.07 * span;
const yMin = Math.min(0, ...ys);
const yMax = Math.max(...ys) + 0.07 * span;
const [mountW, mountH] = [window.ANYPLOT_SIZE.width, window.ANYPLOT_SIZE.height];
const [marginTop, marginLeft, marginBottom] = [70, 90, 140];
const plotH = Math.min(mountH - marginTop - marginBottom, ((mountW - marginLeft - 40) * (yMax - yMin)) / (xMax - xMin));
const plotW = (plotH * (xMax - xMin)) / (yMax - yMin);

// the fill: squares wholly inside the outline, finer along its edge, coloured by their chromaticity
const columns = 230;
const step = (xMax - xMin) / columns;
const pxPerUnit = plotW / (xMax - xMin);
const fill = [];
for (let gx = xMin + step / 2; gx < xMax; gx += step) {
  for (let gy = yMin + step / 2; gy < yMax; gy += step) {
    if (outline.length < 3) continue;
    for (const [x, y, s] of cellsInside(outline, gx, gy, step, 3)) {
      fill.push({ x, y, color: chromaticityColor(x, y), marker: { radius: (s * pxPerUnit) / 2 + 0.6 } });
    }
  }
}

// wavelength labels point away from the centre of the outline
const cx = outline.reduce((s, p) => s + p[0], 0) / (outline.length || 1);
const cy = outline.reduce((s, p) => s + p[1], 0) / (outline.length || 1);
// distance from a mark to the label centre along the outward unit vector (ux, uy): 12 px from the mark centre to the
// line edge and clear gap, plus the half extent of a three-digit 14 px label box in that direction (14 px wide, 8 px high)
const gap = (ux, uy) => 20 + 14 * Math.abs(ux) + 8 * Math.abs(uy);
const locusPoints = locus.map((d) => {
  const labelled = LABELLED_NM.includes(d[WAVELENGTH]);
  const [dx, dy] = [d[CIE_X] - cx, d[CIE_Y] - cy];
  const len = Math.hypot(dx, dy) || 1;
  return {
    x: d[CIE_X], y: d[CIE_Y], nm: d[WAVELENGTH],
    marker: { enabled: labelled, radius: 3.5, fillColor: t.ink, lineWidth: 0 },
    dataLabels: { enabled: labelled, x: (dx / len) * gap(dx / len, dy / len), y: (-dy / len) * gap(dx / len, dy / len) },
  };
});

const lineStyle = { color: t.ink, fontSize: "14px", fontWeight: "500", textOutline: `3px ${t.pageBg}` };
const gamutSeries = gamutNames.flatMap((name, i) => {
  const corners = rows.filter((d) => d[LAYER] === GAMUT && d[NAME] === name).map((d) => ({ x: d[CIE_X], y: d[CIE_Y] }));
  const closed = [...corners, corners[0]];
  const share = (100 * area(corners.map((p) => [p.x, p.y]))) / locusArea;
  return [
    { type: "line", data: closed, color: t.pageBg, lineWidth: 9, zIndex: 3, enableMouseTracking: false,
      showInLegend: false, linkedTo: `gamut-${i}`, marker: { enabled: false } },
    { id: `gamut-${i}`, type: "line", name: `${name} gamut · ${share.toFixed(1)} % of the locus area`, data: closed,
      color: t.palette[i], lineWidth: 3.5, zIndex: 4, dashStyle: i % 2 ? "Dash" : "Solid",
      marker: { enabled: true, radius: 5, symbol: "circle", lineColor: t.pageBg, lineWidth: 2 },
      tooltip: { headerFormat: "", pointFormat: `<b>${name}</b> primary<br>x {point.x:.3f}, y {point.y:.3f}` } },
  ];
});
const pointSeries = pointLayers.map((layer, i) => ({
  type: "scatter",
  name: layer === WHITE_POINT ? "White point" : `${String(layer ?? "point").replace(/^./, (c) => c.toUpperCase())}s (invented LED chromaticities)`,
  data: rows.filter((d) => d[LAYER] === layer).map((d) => ({ x: d[CIE_X], y: d[CIE_Y], name: d[NAME] })),
  color: layer === WHITE_POINT ? t.ink : t.palette[(gamutNames.length + i) % t.palette.length],
  zIndex: 5,
  marker: { symbol: layer === WHITE_POINT ? "diamond" : "circle", radius: layer === WHITE_POINT ? 8 : 6.5,
            lineColor: t.pageBg, lineWidth: 2 },
  dataLabels: { enabled: true, format: "{point.name}", style: lineStyle, verticalAlign: "top", y: 8,
                allowOverlap: true },
  tooltip: { headerFormat: "", pointFormat: "<b>{point.name}</b><br>x {point.x:.4f}, y {point.y:.4f}" },
}));

const axis = {
  lineColor: t.inkSoft, tickColor: t.inkSoft, gridLineColor: t.grid, gridLineWidth: 1, tickInterval: 0.1,
  startOnTick: false, endOnTick: false,
  labels: { format: "{value:.1f}", style: { color: t.inkSoft, fontSize: "15px" } },
};
Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: { backgroundColor: "transparent", animation: false, style: { fontFamily: "inherit" },
           marginTop, marginLeft, marginBottom, marginRight: mountW - marginLeft - plotW },
  credits: { enabled: false },
  colors: t.palette,
  title: { text: "chromaticity-cie1931-gamut · javascript · highcharts · anyplot.ai",
           style: { color: t.ink, fontSize: "22px", fontWeight: "600" } },
  caption: {
    text: "Fill: approximate sRGB colour of each chromaticity at equal luminance, clipped outside the sRGB gamut. " +
          "Locus: NBS Monograph 104 (1968), Table 2(a). Sample LED chromaticities are invented.",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: { ...axis, min: xMin, max: xMax, title: { text: CIE_X, style: { color: t.ink, fontSize: "17px" } } },
  yAxis: { ...axis, min: yMin, max: yMax, title: { text: CIE_Y, style: { color: t.ink, fontSize: "17px" } } },
  legend: {
    layout: "vertical", align: "right", verticalAlign: "top", floating: true,
    x: -20, y: marginTop + 10, backgroundColor: t.elevatedBg, borderColor: t.grid, borderWidth: 1, padding: 12,
    itemStyle: { color: t.inkSoft, fontSize: "15px", fontWeight: "normal" }, itemHoverStyle: { color: t.ink },
    itemMarginBottom: 4,
  },
  tooltip: { valueDecimals: 4, backgroundColor: t.elevatedBg, style: { color: t.ink, fontSize: "14px" } },
  plotOptions: { series: { animation: false, findNearestPointBy: "xy", cropThreshold: Infinity, turboThreshold: 0,
                           states: { inactive: { opacity: 1 } } } },
  series: [
    { type: "scatter", name: "Approximate sRGB fill", data: fill, showInLegend: false, enableMouseTracking: false,
      zIndex: 1, marker: { symbol: "square", lineWidth: 0 } },
    { type: "line", name: "Spectral locus (labels in nm)", data: locusPoints, color: t.ink, lineWidth: 3.5, zIndex: 4.5,
      dataLabels: { format: "{point.nm}", align: "center", verticalAlign: "middle", crop: false, overflow: "allow",
                    style: { color: t.ink, fontSize: "14px", fontWeight: "500", textOutline: "none" } },
      tooltip: { headerFormat: "", pointFormat: "<b>{point.nm} nm</b><br>x {point.x:.4f}, y {point.y:.4f}" } },
    { type: "line", name: "Line of purples", data: outline.length ? [outline[outline.length - 1], outline[0]] : [],
      color: t.inkSoft, lineWidth: 3.5, zIndex: 2, marker: { enabled: false },
      enableMouseTracking: false },
    ...gamutSeries,
    ...pointSeries,
  ],
});
