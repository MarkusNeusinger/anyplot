// anyplot.ai
// chromaticity-cie1931-gamut: CIE 1931 Chromaticity Diagram with Color Gamuts
// Library: echarts 6.1.0 | JavaScript 22.24.0
// Quality: 86/100 | Created: 2026-12-31
//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;
const SIZE = window.ANYPLOT_SIZE;

// Constants
const LAYER_LOCUS = "locus";
const LAYER_GAMUT = "gamut";
const LAYER_WHITE = "white point";
const LAYER_SAMPLE = "sample";
const LABEL_STEP_NM = 10; // wavelength marks every 10 nm inside the uncrowded stretch …
const LABEL_FROM_NM = 460;
const LABEL_TO_NM = 620;
const LABEL_EXTRA_NM = [450, 640, 700]; // … and only a few at the crowded ends
const SAMPLE_LEGEND = "LED samples (invented)";
const CELLS_ACROSS = 260; // fill cells along the longer axis
// The fill sits on light and saturated colors in both themes, so its outlines and labels keep one dark ink
const ON_FILL_INK = "#1A1A17";
const ON_FILL_HALO = "#FAF8F1";

// CIE xy at a fixed luminance Y = 1 → linear sRGB (IEC 61966-2-1 matrix), clipped, normalized, gamma-encoded
const xyToRgb = (x, y) => {
  const X = x / y;
  const Z = (1 - x - y) / y;
  const lin = [3.2406 * X - 1.5372 - 0.4986 * Z, -0.9689 * X + 1.8758 + 0.0415 * Z, 0.0557 * X - 0.204 + 1.057 * Z].map((c) => Math.max(0, c));
  const top = Math.max(...lin) || 1;
  const enc = lin.map((c) => (c / top <= 0.0031308 ? 12.92 * (c / top) : 1.055 * (c / top) ** (1 / 2.4) - 0.055));
  return `rgb(${enc.map((c) => Math.round(255 * c)).join(",")})`;
};
const inside = ([px, py], poly) => {
  let hit = false;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const [xi, yi] = poly[i];
    const [xj, yj] = poly[j];
    if (yi > py !== yj > py && px < ((xj - xi) * (py - yi)) / (yj - yi) + xi) hit = !hit;
  }
  return hit;
};
const area = (poly) => Math.abs(poly.reduce((s, [x, y], i) => s + x * poly[(i + 1) % poly.length][1] - poly[(i + 1) % poly.length][0] * y, 0)) / 2;

// Columns: set these to your data's column names
const LAYER = "Layer"; // role: layer
const NAME = "Name"; // role: name
const WAVELENGTH = "Wavelength (nm)"; // role: wavelength_nm
const CIE_X = "CIE x"; // role: x
const CIE_Y = "CIE y"; // role: y

// Data: replace this block with your own records, one object per row
// Spectral locus, CIE 1931 2-degree observer: National Bureau of Standards Monograph 104,
// Colorimetry (1968), Table 2(a), a public-domain work of the US government. 380 to 700 nm, 5 nm steps.
const LOCUS_TABLE = [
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
// Display primaries (ITU-R BT.709 / sRGB and ITU-R BT.2020), the D65 white point, and
// invented chromaticities of indicator LEDs measured on a machine-tool signal tower
const OTHER_ROWS = [
  ["gamut", "sRGB", 0.64, 0.33], ["gamut", "sRGB", 0.3, 0.6], ["gamut", "sRGB", 0.15, 0.06],
  ["gamut", "Rec. 2020", 0.708, 0.292], ["gamut", "Rec. 2020", 0.17, 0.797], ["gamut", "Rec. 2020", 0.131, 0.046],
  ["white point", "D65", 0.3127, 0.329],
  ["sample", "Fault red LED", 0.58, 0.32],
  ["sample", "Warning amber LED", 0.48, 0.42],
  ["sample", "Run green LED", 0.172, 0.702],
  ["sample", "Coolant cyan LED", 0.085, 0.42],
  ["sample", "Service blue LED", 0.21, 0.2],
  ["sample", "Phosphor white LED", 0.3805, 0.3768],
];
const data = [
  ...LOCUS_TABLE.map(([nm, x, y]) => ({ [LAYER]: "locus", [NAME]: "Spectral locus", [WAVELENGTH]: nm, [CIE_X]: x, [CIE_Y]: y })),
  ...OTHER_ROWS.map(([layer, name, x, y]) => ({ [LAYER]: layer, [NAME]: name, [WAVELENGTH]: null, [CIE_X]: x, [CIE_Y]: y })),
];

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[CIE_X] != null && d[CIE_Y] != null);
const locusRows = rows.filter((d) => d[LAYER] === LAYER_LOCUS && d[WAVELENGTH] != null).sort((a, b) => a[WAVELENGTH] - b[WAVELENGTH]);
const locus = locusRows.map((d) => [d[CIE_X], d[CIE_Y]]);
const locusName = locusRows[0]?.[NAME] ?? LAYER_LOCUS;
const locusArea = area(locus);
const gamutNames = [...new Set(rows.filter((d) => d[LAYER] === LAYER_GAMUT).map((d) => d[NAME]))];
const gamuts = gamutNames.map((name, i) => {
  const corners = rows.filter((d) => d[LAYER] === LAYER_GAMUT && d[NAME] === name).map((d) => [d[CIE_X], d[CIE_Y]]);
  const share = (100 * area(corners)) / locusArea;
  return { name, corners, color: t.palette[i], label: `${name} · ${share.toFixed(1)} % of the xy area` };
});
const whiteRows = rows.filter((d) => d[LAYER] === LAYER_WHITE);
const sampleRows = rows.filter((d) => d[LAYER] === LAYER_SAMPLE);
const whiteLabel = `${whiteRows.map((d) => d[NAME]).join(", ")} white point`;
const marks = locusRows.filter((d) => {
  const nm = d[WAVELENGTH];
  return (nm >= LABEL_FROM_NM && nm <= LABEL_TO_NM && nm % LABEL_STEP_NM === 0) || LABEL_EXTRA_NM.includes(nm);
});

// Equal scale on both axes: one chromaticity unit spans the same number of pixels in x and y
const xMax = Math.ceil(Math.max(...rows.map((d) => d[CIE_X])) * 10) / 10;
const yMax = Math.ceil(Math.max(...rows.map((d) => d[CIE_Y])) * 10) / 10;
const top = 110;
const bottom = 80;
const ppu = Math.min((SIZE.width - 200) / xMax, (SIZE.height - top - bottom) / yMax);
const gridW = xMax * ppu;
const gridLeft = (SIZE.width - gridW) / 2 + 30;

// Outward direction of each wavelength mark, perpendicular to the locus, away from the outline's centre
const cx = locus.reduce((s, p) => s + p[0], 0) / locus.length;
const cy = locus.reduce((s, p) => s + p[1], 0) / locus.length;
const markData = marks.map((d) => {
  const k = locusRows.indexOf(d);
  const [ax, ay] = locus[Math.max(0, k - 1)];
  const [bx, by] = locus[Math.min(locus.length - 1, k + 1)];
  let [nx, ny] = [by - ay, ax - bx];
  if (nx * (d[CIE_X] - cx) + ny * (d[CIE_Y] - cy) < 0) [nx, ny] = [-nx, -ny];
  const len = Math.hypot(nx, ny) || 1;
  // near the x axis a label goes sideways, so it never sits on the axis line
  const [ux, uy] = d[CIE_Y] < 0.04 ? [Math.sign(nx) || -1, 0] : [nx / len, ny / len];
  return {
    value: [d[CIE_X], d[CIE_Y], d[WAVELENGTH]],
    label: { offset: [ux * 30, -uy * 22] },
  };
});

// One cell per CELL × CELL square that touches the outline, colored by its own chromaticity
const CELL = Math.max(xMax, yMax) / CELLS_ACROSS;
const cells = [];
const [x0, x1] = [Math.min(...locus.map((p) => p[0])), Math.max(...locus.map((p) => p[0]))];
const [y0, y1] = [Math.min(...locus.map((p) => p[1])), Math.max(...locus.map((p) => p[1]))];
for (let x = x0 - CELL; x < x1; x += CELL) {
  for (let y = y0 - CELL; y < y1; y += CELL) {
    const touches = [[x, y], [x + CELL, y], [x, y + CELL], [x + CELL, y + CELL]].some((p) => inside(p, locus));
    if (touches) cells.push([x, y, xyToRgb(x + CELL / 2, y + CELL / 2)]);
  }
}

// Each sample name takes the first side where its box stays inside the outline and no gamut edge or locus runs through it
const SAMPLE_FONT = 15;
const LABEL_GAP = 18; // half the diamond plus the label distance, in pixels
const edges = [locus, ...gamuts.map((g) => g.corners)].flatMap((poly) => poly.map((p, i) => [p, poly[(i + 1) % poly.length]]));
const labelBox = (x, y, name, side) => {
  const w = (name.length * 0.56 * SAMPLE_FONT + 8) / ppu;
  const h = (SAMPLE_FONT + 8) / ppu;
  const g = LABEL_GAP / ppu;
  if (side === "right") return [x + g, x + g + w, y - h / 2, y + h / 2];
  if (side === "left") return [x - g - w, x - g, y - h / 2, y + h / 2];
  if (side === "top") return [x - w / 2, x + w / 2, y + g, y + g + h];
  return [x - w / 2, x + w / 2, y - g - h, y - g];
};
const labelFits = ([xa, xb, ya, yb]) =>
  [[xa, ya], [xb, ya], [xa, yb], [xb, yb]].every((p) => inside(p, locus)) &&
  !edges.some(([[ax, ay], [bx, by]]) =>
    Array.from({ length: 41 }, (_, k) => [ax + ((bx - ax) * k) / 40, ay + ((by - ay) * k) / 40]).some(([px, py]) => px > xa && px < xb && py > ya && py < yb),
  );
const labelSide = (x, y, name) => ["right", "left", "top", "bottom"].find((s) => labelFits(labelBox(x, y, name, s))) ?? "right";

const chromaTip = (label, x, y) => `${label}<br/>x ${x.toFixed(4)} · y ${y.toFixed(4)}`;
const axisStyle = (name) => ({
  type: "value",
  name,
  min: 0,
  interval: 0.1,
  nameLocation: "middle",
  nameTextStyle: { color: t.ink, fontSize: 18 },
  axisLabel: { color: t.inkSoft, fontSize: 15, formatter: (v) => v.toFixed(1) },
  axisLine: { show: true, lineStyle: { color: t.inkSoft } },
  axisTick: { show: false },
  splitLine: { lineStyle: { color: t.grid } },
});

const chart = echarts.init(document.getElementById("container"));
chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  textStyle: { color: t.inkSoft },
  title: {
    text: "chromaticity-cie1931-gamut · javascript · echarts · anyplot.ai",
    subtext: "Spectral locus: CIE 1931 2° observer, NBS Monograph 104 (1968) · wavelengths in nm · fill approximate outside sRGB",
    left: "center",
    top: 22,
    itemGap: 10,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 600 },
    subtextStyle: { color: t.inkSoft, fontSize: 14 },
  },
  tooltip: { trigger: "item", backgroundColor: t.elevatedBg, borderColor: t.grid, textStyle: { color: t.ink, fontSize: 14 } },
  legend: {
    data: [locusName, ...gamuts.map((g) => g.label), whiteLabel, SAMPLE_LEGEND],
    orient: "vertical",
    right: SIZE.width - gridLeft - gridW + 10,
    top: top + 16,
    itemGap: 14,
    itemWidth: 34,
    itemHeight: 14,
    textStyle: { color: t.ink, fontSize: 16 },
  },
  grid: { left: gridLeft, top, width: gridW, height: yMax * ppu },
  xAxis: { ...axisStyle(CIE_X), max: xMax, nameGap: 40 },
  yAxis: { ...axisStyle(CIE_Y), max: yMax, nameGap: 50 },
  series: [
    {
      type: "custom",
      name: "fill",
      silent: true,
      z: 1,
      tooltip: { show: false },
      data: [0],
      renderItem: (params, api) => {
        const [w, h] = api.size([CELL, CELL]);
        return {
          type: "group",
          clipPath: { type: "polygon", shape: { points: locus.map((p) => api.coord(p)) } },
          children: cells.map(([x, y, color]) => {
            const [px, py] = api.coord([x, y + CELL]);
            return { type: "rect", shape: { x: px, y: py, width: w + 0.8, height: h + 0.8 }, style: { fill: color } };
          }),
        };
      },
    },
    {
      type: "line",
      name: locusName,
      z: 3,
      data: [...locus, locus[0]],
      symbol: "none",
      silent: true,
      lineStyle: { color: t.ink, width: 2.5 },
      itemStyle: { color: t.ink },
    },
    {
      type: "scatter",
      name: locusName,
      z: 5,
      data: markData,
      symbol: "circle",
      symbolSize: 8,
      itemStyle: { color: t.ink, opacity: 1 },
      label: {
        show: true,
        position: "inside",
        formatter: (p) => `${p.value[2]}`,
        color: t.inkSoft,
        fontSize: 14,
        opacity: 1,
      },
      tooltip: { formatter: (p) => chromaTip(`${p.value[2]} nm`, p.value[0], p.value[1]) },
    },
    {
      type: "scatter",
      name: locusName,
      z: 6,
      data: locusRows.map((d) => [d[CIE_X], d[CIE_Y], d[WAVELENGTH]]),
      symbolSize: 12,
      itemStyle: { color: "transparent" },
      tooltip: { formatter: (p) => chromaTip(`Spectral locus · ${p.value[2]} nm`, p.value[0], p.value[1]) },
    },
    ...gamuts.flatMap((g) => [
      {
        type: "line",
        name: g.label,
        z: 8,
        data: [...g.corners, g.corners[0]],
        symbol: "circle",
        symbolSize: 11,
        lineStyle: { color: g.color, width: 3.5 },
        itemStyle: { color: g.color, borderColor: ON_FILL_INK, borderWidth: 2, opacity: 1 },
        tooltip: { formatter: (p) => chromaTip(`${g.name} primary`, p.value[0], p.value[1]) },
      },
      {
        type: "line",
        name: g.label,
        z: 7,
        silent: true,
        data: [...g.corners, g.corners[0]],
        symbol: "none",
        lineStyle: { color: ON_FILL_INK, width: 8, opacity: 0.85 },
      },
    ]),
    {
      type: "scatter",
      name: whiteLabel,
      z: 10,
      data: whiteRows.map((d) => [d[CIE_X], d[CIE_Y], d[NAME]]),
      symbol: "circle",
      symbolSize: 18,
      itemStyle: { color: t.ink, borderColor: t.pageBg, borderWidth: 3, opacity: 1 },
      label: {
        show: true,
        position: "right",
        distance: 10,
        formatter: (p) => p.value[2],
        color: ON_FILL_INK,
        fontSize: 16,
        fontWeight: 600,
        textBorderColor: ON_FILL_HALO,
        textBorderWidth: 3,
      },
      tooltip: { formatter: (p) => chromaTip(`${p.value[2]} white point`, p.value[0], p.value[1]) },
    },
    {
      type: "scatter",
      name: SAMPLE_LEGEND,
      z: 11,
      data: sampleRows.map((d) => ({
        value: [d[CIE_X], d[CIE_Y], d[NAME]],
        label: { position: labelSide(d[CIE_X], d[CIE_Y], d[NAME]) },
      })),
      symbol: "diamond",
      symbolSize: 20,
      itemStyle: { color: t.palette[gamuts.length], borderColor: ON_FILL_INK, borderWidth: 2, opacity: 1 },
      label: {
        show: true,
        position: "right",
        distance: 8,
        formatter: (p) => p.value[2],
        color: ON_FILL_INK,
        fontSize: SAMPLE_FONT,
        textBorderColor: ON_FILL_HALO,
        textBorderWidth: 3,
        opacity: 1,
      },
      tooltip: { formatter: (p) => chromaTip(`${p.value[2]} (invented)`, p.value[0], p.value[1]) },
    },
  ],
});
