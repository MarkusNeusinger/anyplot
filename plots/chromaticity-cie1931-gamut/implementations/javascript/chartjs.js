// anyplot.ai
// chromaticity-cie1931-gamut: CIE 1931 Chromaticity Diagram with Color Gamuts
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: 88/100 | Created: 2026-12-31
//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;

// Constants
const LOCUS_LAYER = "locus";
const GAMUT_LAYER = "gamut";
const WHITE_LAYER = "white point";
const SAMPLE_LAYER = "sample";
const MARK_STEP_NM = 10; // wavelength marks every 10 nm inside the band below
const MARK_BAND_NM = [460, 620]; // outside this band the locus is crowded: only its two ends are marked
const FILL_CELLS = 320;// fill cells across the wider side of the locus

// CIE XYZ (Y = 1) to normalized, gamma-encoded sRGB; negative channels clip to 0
const xyToSrgb = (x, y) => {
  if (!(y > 0)) return "transparent";
  const X = x / y;
  const Z = (1 - x - y) / y;
  const lin = [
    3.2406 * X - 1.5372 - 0.4986 * Z,
    -0.9689 * X + 1.8758 + 0.0415 * Z,
    0.0557 * X - 0.204 + 1.057 * Z,
  ].map((c) => Math.max(0, c));
  const top = Math.max(...lin) || 1;
  const enc = lin.map((c) => c / top).map((c) => (c <= 0.0031308 ? 12.92 * c : 1.055 * c ** (1 / 2.4) - 0.055));
  return "#" + enc.map((c) => Math.round(255 * c).toString(16).padStart(2, "0")).join("");
};
// even-odd ray test of a point against a closed polygon of {x, y}
const insidePolygon = (poly, px, py) => {
  let inside = false;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const [a, b] = [poly[i], poly[j]];
    if (a.y > py !== b.y > py && px < ((b.x - a.x) * (py - a.y)) / (b.y - a.y) + a.x) inside = !inside;
  }
  return inside;
};
// shoelace area of a closed polygon of {x, y}
const polygonArea = (poly) =>
  Math.abs(poly.reduce((s, p, i) => s + p.x * poly[(i + 1) % poly.length].y - poly[(i + 1) % poly.length].x * p.y, 0)) / 2;

// Columns: set these to your data's column names
const LAYER = "Layer"; // role: layer
const NAME = "Name"; // role: name
const WAVELENGTH = "Wavelength (nm)"; // role: wavelength_nm
const CIE_X = "CIE x"; // role: x
const CIE_Y = "CIE y"; // role: y

// Data: replace this block with your own records, one object per row
// Spectral locus, CIE 1931 2-degree observer: National Bureau of Standards Monograph 104,
// Colorimetry (1968), Table 2(a), a public-domain work of the US government
const nbsLocus = [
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
// Gamut primaries (red, green, blue) as published by IEC 61966-2-1 and ITU-R BT.2020
const primaries = {
  sRGB: [[0.64, 0.33], [0.3, 0.6], [0.15, 0.06]],
  "Rec. 2020": [[0.708, 0.292], [0.17, 0.797], [0.131, 0.046]],
};
// Sample chromaticities are invented: emitters of a university optics teaching lab
const samples = [
  ["Warm-white lab LED", 0.44, 0.4],
  ["Cyan LED", 0.05, 0.45],
  ["Green phosphor", 0.19, 0.64],
  ["Magenta phosphor", 0.38, 0.24],
];
const data = [
  ...nbsLocus.map(([nm, x, y]) => ({ [LAYER]: "locus", [NAME]: "Spectral locus", [WAVELENGTH]: nm, [CIE_X]: x, [CIE_Y]: y })),
  ...Object.entries(primaries).flatMap(([gamut, corners]) =>
    corners.map(([x, y]) => ({ [LAYER]: "gamut", [NAME]: gamut, [WAVELENGTH]: null, [CIE_X]: x, [CIE_Y]: y })),
  ),
  { [LAYER]: "white point", [NAME]: "D65", [WAVELENGTH]: null, [CIE_X]: 0.3127, [CIE_Y]: 0.329 },
  ...samples.map(([name, x, y]) => ({ [LAYER]: "sample", [NAME]: name, [WAVELENGTH]: null, [CIE_X]: x, [CIE_Y]: y })),
];

// Plot: reads only data and the constants above
const rows = data.filter((d) => Number.isFinite(d[CIE_X]) && Number.isFinite(d[CIE_Y]));
const pt = (d) => ({ x: d[CIE_X], y: d[CIE_Y] });
const locus = rows
  .filter((d) => d[LAYER] === LOCUS_LAYER && Number.isFinite(d[WAVELENGTH]))
  .sort((a, b) => a[WAVELENGTH] - b[WAVELENGTH])
  .map((d) => ({ ...pt(d), nm: d[WAVELENGTH], name: d[NAME] }));
const locusArea = polygonArea(locus);
const gamutNames = [...new Set(rows.filter((d) => d[LAYER] === GAMUT_LAYER).map((d) => d[NAME]))];
const gamuts = gamutNames.map((name) => rows.filter((d) => d[LAYER] === GAMUT_LAYER && d[NAME] === name).map(pt));
const whitePoints = rows.filter((d) => d[LAYER] === WHITE_LAYER).map((d) => ({ ...pt(d), name: d[NAME] }));
const sampleMarks = rows.filter((d) => d[LAYER] === SAMPLE_LAYER).map((d) => ({ ...pt(d), name: d[NAME] }));
const markIdx = locus
  .map((p, i) => i)
  .filter((i) => {
    const nm = locus[i].nm;
    return i === 0 || i === locus.length - 1 || (nm % MARK_STEP_NM === 0 && nm >= MARK_BAND_NM[0] && nm <= MARK_BAND_NM[1]);
  });

// axis ranges: a margin around every point, the x range set after layout so both axes share one scale
const allX = rows.map((d) => d[CIE_X]);
const allY = rows.map((d) => d[CIE_Y]);
const [x0, x1, y0, y1] = [Math.min(...allX), Math.max(...allX), Math.min(...allY), Math.max(...allY)];
const pad = 0.06 * Math.max(x1 - x0, y1 - y0);
const [xMin, xMax, yMin, yMax] = [Math.min(0, x0 - pad), x1 + pad, Math.min(0, y0 - pad), y1 + pad];

// chromaticity fill: grid cells whose centre lies inside the outline, coloured by their sRGB colour
const lx = locus.map((p) => p.x);
const ly = locus.map((p) => p.y);
const step = Math.max(Math.max(...lx) - Math.min(...lx), Math.max(...ly) - Math.min(...ly)) / FILL_CELLS;
const fill = [];
for (let gx = Math.min(...lx); gx <= Math.max(...lx); gx += step) {
  for (let gy = Math.min(...ly); gy <= Math.max(...ly); gy += step) {
    if (locus.length > 2 && insidePolygon(locus, gx, gy)) fill.push({ x: gx, y: gy });
  }
}

// the fill is the same in both themes, so marks on it are too: a dark body with a light edge
const [markDark, markLight] = window.ANYPLOT_THEME === "dark" ? [t.pageBg, t.ink] : [t.ink, t.pageBg];
const share = (poly) => (locusArea > 0 && poly.length > 2 ? ` · ${((100 * polygonArea(poly)) / locusArea).toFixed(1)} % of the area` : "");
const closed = (poly) => (poly.length ? [...poly, poly[0]] : poly);

const datasets = [
  {
    label: "Approximate sRGB colour",
    data: fill,
    pointStyle: "rect",
    pointRadius: 3,
    pointHoverRadius: 3,
    pointBorderWidth: 0,
    pointHoverBorderWidth: 0,
    pointBackgroundColor: fill.map((p) => xyToSrgb(p.x, p.y)),
    pointHoverBackgroundColor: fill.map((p) => xyToSrgb(p.x, p.y)),
    order: 10,
    helper: "fill",
  },
  ...gamuts.map((poly) => ({
    label: "halo",
    data: closed(poly),
    showLine: true,
    borderColor: t.pageBg,
    borderWidth: 9,
    pointRadius: 0,
    pointHitRadius: 0,
    order: 6,
    helper: "halo",
  })),
  {
    label: locus[0]?.name ?? LOCUS_LAYER,
    data: locus.map((p) => ({ x: p.x, y: p.y, label: `${p.nm} nm` })),
    showLine: true,
    borderColor: t.ink,
    borderWidth: 4,
    pointRadius: 0,
    pointHoverRadius: 5,
    pointHitRadius: 6,
    pointBackgroundColor: t.ink,
    order: 4,
  },
  {
    label: "Line of purples",
    data: locus.length > 1 ? [locus[locus.length - 1], locus[0]].map((p) => ({ x: p.x, y: p.y, label: `${p.nm} nm end` })) : [],
    showLine: true,
    borderColor: t.ink,
    borderWidth: 4,
    pointRadius: 0,
    pointHoverRadius: 5,
    pointHitRadius: 6,
    pointBackgroundColor: t.ink,
    order: 4,
  },
  ...gamuts.map((poly, i) => ({
    label: gamutNames[i] + share(poly),
    data: closed(poly).map((p, k) => ({ ...p, label: `primary ${(k % poly.length) + 1}` })),
    showLine: true,
    borderColor: t.palette[i],
    backgroundColor: t.palette[i],
    borderWidth: 4,
    pointRadius: 6,
    pointHoverRadius: 8,
    pointBorderColor: t.pageBg,
    pointBorderWidth: 2,
    order: 3,
  })),
  {
    label: "Wavelength marks",
    data: markIdx.map((i) => ({ x: locus[i].x, y: locus[i].y, label: `${locus[i].nm} nm` })),
    pointRadius: 5,
    pointHoverRadius: 7,
    backgroundColor: t.ink,
    pointBorderColor: t.pageBg,
    pointBorderWidth: 1.5,
    order: 2,
  },
  {
    label: "White point",
    data: whitePoints.map((p) => ({ x: p.x, y: p.y, label: p.name })),
    pointStyle: "triangle",
    pointRadius: 11,
    pointHoverRadius: 13,
    backgroundColor: markDark,
    pointBorderColor: markLight,
    pointBorderWidth: 2.5,
    order: 1,
  },
  {
    label: "Samples (invented)",
    data: sampleMarks.map((p) => ({ x: p.x, y: p.y, label: p.name })),
    pointStyle: "rectRot",
    pointRadius: 9,
    pointHoverRadius: 11,
    backgroundColor: markDark,
    pointBorderColor: markLight,
    pointBorderWidth: 2.5,
    order: 1,
  },
];

// text labels beside the wavelength marks, the white point and the samples, with a page-coloured halo
const labelPlugin = {
  id: "markLabels",
  afterDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    const px = (p) => ({ x: scales.x.getPixelForValue(p.x), y: scales.y.getPixelForValue(p.y) });
    const centre = px({ x: locus.reduce((s, p) => s + p.x, 0) / (locus.length || 1), y: locus.reduce((s, p) => s + p.y, 0) / (locus.length || 1) });
    const write = (text, x, y, align, base, size, weight) => {
      ctx.font = `${weight} ${size}px sans-serif`;
      ctx.textAlign = align;
      ctx.textBaseline = base;
      ctx.lineJoin = "round";
      ctx.lineWidth = 5;
      ctx.strokeStyle = t.pageBg;
      ctx.strokeText(text, x, y);
      ctx.fillStyle = t.ink;
      ctx.fillText(text, x, y);
    };
    ctx.save();
    markIdx.forEach((i) => {
      const p = px(locus[i]);
      const a = px(locus[Math.max(0, i - 1)]);
      const b = px(locus[Math.min(locus.length - 1, i + 1)]);
      let [nx, ny] = [-(b.y - a.y), b.x - a.x];
      const len = Math.hypot(nx, ny) || 1;
      [nx, ny] = [nx / len, ny / len];
      if (nx * (p.x - centre.x) + ny * (p.y - centre.y) < 0) [nx, ny] = [-nx, -ny];
      const align = nx > 0.35 ? "left" : nx < -0.35 ? "right" : "center";
      const base = ny > 0.35 ? "top" : ny < -0.35 ? "bottom" : "middle";
      write(`${locus[i].nm}`, p.x + nx * 14, p.y + ny * 14, align, base, 15, 500);
    });
    // marks right of the locus's middle take their name on the left, toward the open inside
    const midX = px({ x: (Math.min(...lx) + Math.max(...lx)) / 2, y: 0 }).x;
    [...whitePoints, ...sampleMarks].forEach((m) => {
      const p = px(m);
      const left = p.x > midX;
      write(m.name, p.x + (left ? -16 : 16), p.y, left ? "right" : "left", "middle", 16, 600);
    });
    ctx.restore();
  },
};

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

const axis = (title, min, max) => ({
  type: "linear",
  min,
  max,
  ticks: {
    color: t.inkSoft,
    font: { size: 14 },
    stepSize: 0.1,
    callback: (v) => (Math.abs(v * 10 - Math.round(v * 10)) < 1e-6 ? v.toFixed(1) : null),
  },
  grid: { color: t.grid },
  border: { display: false },
  title: { display: true, text: title, color: t.ink, font: { size: 17 } },
});

const chart = new Chart(canvas, {
  type: "scatter",
  data: { datasets },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 4, right: 24, bottom: 8, left: 8 } },
    interaction: { mode: "nearest", intersect: true },
    plugins: {
      title: {
        display: true,
        text: "chromaticity-cie1931-gamut · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "600" },
        padding: { top: 8, bottom: 14 },
      },
      legend: {
        position: "top",
        onClick: () => {},
        labels: {
          color: t.ink,
          font: { size: 16 },
          usePointStyle: true,
          padding: 12,
          boxWidth: 30,
          filter: (item, chartData) => !chartData.datasets[item.datasetIndex].helper,
          generateLabels: (c) =>
            Chart.defaults.plugins.legend.labels.generateLabels(c).map((item) => {
              const ds = c.data.datasets[item.datasetIndex];
              return ds.showLine ? { ...item, pointStyle: "line", lineWidth: 4, strokeStyle: ds.borderColor } : item;
            }),
        },
      },
      tooltip: {
        callbacks: {
          title: (items) => (items.length ? items[0].dataset.label : ""),
          label: (ctx) =>
            `${ctx.raw.label ? ctx.raw.label + ": " : ""}x ${ctx.raw.x.toFixed(4)}, y ${ctx.raw.y.toFixed(4)}`,
        },
        filter: (item) => item.dataset.helper !== "halo",
      },
    },
    scales: { x: axis(CIE_X, xMin, xMax), y: axis(CIE_Y, yMin, yMax) },
  },
  plugins: [labelPlugin],
});

// equal scale: one pixels-per-unit for both axes, the tighter axis decides, the other range widens around its centre
const area = chart.chartArea;
const [w, h] = [area.right - area.left, area.bottom - area.top];
const pxPerUnit = Math.min(w / (xMax - xMin), h / (yMax - yMin));
const widen = (lo, hi, px) => [(lo + hi) / 2 - px / pxPerUnit / 2, (lo + hi) / 2 + px / pxPerUnit / 2];
[chart.options.scales.x.min, chart.options.scales.x.max] = widen(xMin, xMax, w);
[chart.options.scales.y.min, chart.options.scales.y.max] = widen(yMin, yMax, h);
datasets[0].pointRadius = datasets[0].pointHoverRadius = (step * pxPerUnit * 0.85) || 1;
chart.update();
