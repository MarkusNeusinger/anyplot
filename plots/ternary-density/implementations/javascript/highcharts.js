// anyplot.ai
// ternary-density: Ternary Density Plot
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;
const TITLE_TEXT = 'ternary-density · javascript · highcharts · anyplot.ai';

// Constants: ternary geometry of the unit triangle (x in [0,1], y in [0, H_UNIT]).
// Vertices: first component on top, second bottom-left, third bottom-right.
const H_UNIT = Math.sqrt(3) / 2;
function baryToXY(fa, fb, fc) {
  return [fc + fa * 0.5, fa * H_UNIT];
}
function xyToBary(x, y) {
  const fa = y / H_UNIT;
  const fc = x - fa * 0.5;
  const fb = 1 - fa - fc;
  return [fa, fb, fc];
}
// Clip a segment to the triangle (Liang-Barsky on the three barycentric coordinates).
function clipToTriangle(p, q) {
  const bp = xyToBary(p[0], p[1]);
  const bq = xyToBary(q[0], q[1]);
  let t0 = 0;
  let t1 = 1;
  for (let k = 0; k < 3; k++) {
    const d = bq[k] - bp[k];
    if (Math.abs(d) < 1e-12) {
      if (bp[k] < 0) return null;
    } else if (d > 0) {
      t0 = Math.max(t0, -bp[k] / d);
    } else {
      t1 = Math.min(t1, -bp[k] / d);
    }
  }
  if (t0 >= t1) return null;
  return [
    [p[0] + t0 * (q[0] - p[0]), p[1] + t0 * (q[1] - p[1])],
    [p[0] + t1 * (q[0] - p[0]), p[1] + t1 * (q[1] - p[1])],
  ];
}
// Marching squares: which of the cell's edges (0 AB, 1 BC, 2 CD, 3 DA) each segment joins, by corner code.
const MS_EDGES = {
  1: [[3, 0]], 14: [[3, 0]], 2: [[0, 1]], 13: [[0, 1]], 3: [[3, 1]], 12: [[3, 1]], 4: [[1, 2]], 11: [[1, 2]],
  6: [[0, 2]], 9: [[0, 2]], 7: [[3, 2]], 8: [[3, 2]], 5: [[3, 0], [1, 2]], 10: [[3, 2], [0, 1]],
};
function lerpEdge(x1, y1, v1, x2, y2, v2, level) {
  const s = (level - v1) / (v2 - v1);
  return [x1 + s * (x2 - x1), y1 + s * (y2 - y1)];
}
function hexToRgb(h) {
  return [1, 3, 5].map((k) => parseInt(h.slice(k, k + 2), 16));
}
// Imprint imprint_seq, fields stops of the theme, interpolated at v in [0, 1].
function rampColor(v) {
  const stops = t.seqFields;
  const last = stops.length - 1;
  const k = v >= stops[last][0] ? last : Math.max(1, stops.findIndex(([p]) => p >= v));
  const [p0, c0] = stops[k - 1];
  const [p1, c1] = stops[k];
  const f = Math.min(1, Math.max(0, (v - p0) / (p1 - p0)));
  const [r0, g0, b0] = hexToRgb(c0);
  const [r1, g1, b1] = hexToRgb(c1);
  return (
    '#' +
    [r0 + f * (r1 - r0), g0 + f * (g1 - g0), b0 + f * (b1 - b0)]
      .map((x) => Math.round(x).toString(16).padStart(2, '0'))
      .join('')
  );
}

// Columns: set these to your data's column names (proportions that sum to 100)
const CLAY = 'Clay (%)'; // role: component_a
const SAND = 'Sand (%)'; // role: component_b
const SILT = 'Silt (%)'; // role: component_c

// Data: simulated soil-texture composition, one object per sediment sample.
// Replace this block with your own records, one object per row.
const data = (() => {
  let state = 7;
  const rand = () => {
    state = (state * 1664525 + 1013904223) >>> 0;
    return state / 4294967296;
  };
  const gaussian = () => {
    const u1 = Math.max(rand(), 1e-9);
    const u2 = rand();
    return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
  };
  // (fa=clay fraction, fb=sand fraction, fc=silt fraction)
  const clusters = [
    { fa: 0.1, fb: 0.65, fc: 0.25, n: 480, spread: 0.065 }, // sandy loam
    { fa: 0.3, fb: 0.15, fc: 0.55, n: 420, spread: 0.07 }, // silty clay loam
    { fa: 0.6, fb: 0.2, fc: 0.2, n: 380, spread: 0.06 }, // clay
  ];
  const clampMin = 0.01;
  const rows = [];
  clusters.forEach(({ fa, fb, fc, n, spread }) => {
    const [ccx, ccy] = baryToXY(fa, fb, fc);
    for (let i = 0; i < n; i++) {
      let [pa, pb, pc] = xyToBary(ccx + gaussian() * spread, ccy + gaussian() * spread);
      pa = Math.max(pa, clampMin);
      pb = Math.max(pb, clampMin);
      pc = Math.max(pc, clampMin);
      const s = pa + pb + pc;
      rows.push({ [CLAY]: (100 * pa) / s, [SAND]: (100 * pb) / s, [SILT]: (100 * pc) / s });
    }
  });
  return rows;
})();

// Plot: reads only data and the constants above
const SUBTITLE_TEXT = `Simulated soil-texture composition — ${data.length.toLocaleString('en-US')} sediment samples, Gaussian KDE overlay`;
const COLORBAR_TITLE = 'Sample density';
const points = data
  .filter((d) => d[CLAY] != null && d[SAND] != null && d[SILT] != null)
  .map((d) => {
    const total = d[CLAY] + d[SAND] + d[SILT];
    return baryToXY(d[CLAY] / total, d[SAND] / total, d[SILT] / total);
  });

// --- Fixed chart geometry (square canvas, harness-guaranteed 1200x1200 CSS) ---
const W = window.ANYPLOT_SIZE.width;
const H_PX = window.ANYPLOT_SIZE.height;
const MARGIN_SIDE = 70;
const MARGIN_TOP_MIN = 155;
const MARGIN_BOTTOM_MIN = 95;
const PLOT_W = W - 2 * MARGIN_SIDE;
const PLOT_H = PLOT_W * H_UNIT;
const V_SLACK = H_PX - MARGIN_TOP_MIN - PLOT_H - MARGIN_BOTTOM_MIN;
const CHART_MARGIN = [MARGIN_TOP_MIN + V_SLACK / 2, MARGIN_SIDE, MARGIN_BOTTOM_MIN + V_SLACK / 2, MARGIN_SIDE];

// --- Kernel density estimate on a fine grid whose nodes are the density cells ---
const NX = 200;
const dx = 1 / NX;
const NY = Math.ceil(H_UNIT / dx);
const CELL_PX = PLOT_W * dx;
const gx = Array.from({ length: NX + 1 }, (_, i) => i * dx);
const gy = Array.from({ length: NY + 1 }, (_, j) => j * dx);
const BANDWIDTH = 0.06;
const TWO_BW2 = 2 * BANDWIDTH * BANDWIDTH;
const density = gx.map((x) =>
  gy.map((y) => {
    let sum = 0;
    for (let k = 0; k < points.length; k++) {
      const ddx = x - points[k][0];
      const ddy = y - points[k][1];
      sum += Math.exp(-(ddx * ddx + ddy * ddy) / TWO_BW2);
    }
    return sum;
  })
);
const TOL = 1e-9;
const insideNode = (i, j) => xyToBary(gx[i], gy[j]).every((f) => f >= -TOL);
let maxDensity = 0;
for (let i = 0; i <= NX; i++) {
  for (let j = 0; j <= NY; j++) {
    if (insideNode(i, j)) maxDensity = Math.max(maxDensity, density[i][j]);
  }
}
const normDensity = density.map((col) => col.map((v) => v / maxDensity));

// Density cells: one square marker per grid node inside the triangle, colored by its density.
const cellData = [];
for (let i = 0; i <= NX; i++) {
  for (let j = 0; j <= NY; j++) {
    if (!insideNode(i, j)) continue;
    const [fa, fb, fc] = xyToBary(gx[i], gy[j]);
    const v = normDensity[i][j];
    cellData.push({ x: gx[i], y: gy[j], color: rampColor(Math.min(v, 1)), clay: fa * 100, sand: fb * 100, silt: fc * 100, density: v * 100 });
  }
}

// Contour lines at key density levels, clipped to the triangle; segments are separated by nulls.
const CONTOUR_LEVELS = [0.25, 0.5, 0.75];
const contourLines = CONTOUR_LEVELS.map((level) => {
  const line = [];
  for (let i = 0; i < NX; i++) {
    for (let j = 0; j < NY; j++) {
      const a = normDensity[i][j];
      const b = normDensity[i + 1][j];
      const c = normDensity[i + 1][j + 1];
      const d = normDensity[i][j + 1];
      const code = (a >= level ? 1 : 0) | (b >= level ? 2 : 0) | (c >= level ? 4 : 0) | (d >= level ? 8 : 0);
      if (code === 0 || code === 15) continue;
      const edges = [
        lerpEdge(gx[i], gy[j], a, gx[i + 1], gy[j], b, level),
        lerpEdge(gx[i + 1], gy[j], b, gx[i + 1], gy[j + 1], c, level),
        lerpEdge(gx[i + 1], gy[j + 1], c, gx[i], gy[j + 1], d, level),
        lerpEdge(gx[i], gy[j + 1], d, gx[i], gy[j], a, level),
      ];
      MS_EDGES[code].forEach(([e1, e2]) => {
        const seg = clipToTriangle(edges[e1], edges[e2]);
        if (seg) line.push(seg[0], seg[1], null);
      });
    }
  }
  return line;
});

// Ternary gridlines: three sets parallel to the sides, at 20/40/60/80 %.
const GRID_TICKS = [0.2, 0.4, 0.6, 0.8];
const gridLine = [];
GRID_TICKS.forEach((k) => {
  [
    [baryToXY(k, 1 - k, 0), baryToXY(k, 0, 1 - k)],
    [baryToXY(1 - k, k, 0), baryToXY(0, k, 1 - k)],
    [baryToXY(1 - k, 0, k), baryToXY(0, 1 - k, k)],
  ].forEach(([p1, p2]) => gridLine.push(p1, p2, null));
});

// Band just outside the outline: a page-colored line on the triangle scaled about its centroid, so
// the square cells that reach past the edges are covered while the inside stays untouched.
const BAND_PX = 14;
const BAND_SHIFT = (BAND_PX / 2 + 0.5) / PLOT_W; // center of the band, in unit-triangle lengths
const BAND_SCALE = 1 + BAND_SHIFT / (H_UNIT / 3); // the inradius of the unit triangle is H_UNIT / 3
const CENTROID = [0.5, H_UNIT / 3];
const bandLine = [baryToXY(1, 0, 0), baryToXY(0, 1, 0), baryToXY(0, 0, 1), baryToXY(1, 0, 0)].map(([x, y]) => [
  CENTROID[0] + (x - CENTROID[0]) * BAND_SCALE,
  CENTROID[1] + (y - CENTROID[1]) * BAND_SCALE,
]);

// Color bar: a column of the same square markers, low density at the bottom.
const BAR_COLS = 7;
const BAR_X0 = 0.905;
const BAR_Y0 = 0.4;
const BAR_ROWS = Math.round(0.38 / dx);
const barData = [];
for (let j = 0; j < BAR_ROWS; j++) {
  for (let i = 0; i < BAR_COLS; i++) {
    barData.push({ x: BAR_X0 + (i + 0.5) * dx, y: BAR_Y0 + (j + 0.5) * dx, color: rampColor(j / (BAR_ROWS - 1)) });
  }
}
const BAR_X1 = BAR_X0 + BAR_COLS * dx;
const BAR_Y1 = BAR_Y0 + BAR_ROWS * dx;

// Text on the triangle (vertex names, edge ticks, color bar captions) as data labels of one point series.
const tickStyle = { color: t.inkSoft, fontSize: '13px', fontWeight: '400', textOutline: 'none' };
const captionStyle = { color: t.inkSoft, fontSize: '14px', fontWeight: '500', textOutline: 'none' };
const vertexStyle = { color: t.ink, fontSize: '17px', fontWeight: '600', textOutline: 'none' };
function textPoint(xy, name, align, dxPx, dyPx, style) {
  return { x: xy[0], y: xy[1], name, dataLabels: { align, x: dxPx, y: dyPx, style } };
}
const labelData = [
  textPoint(baryToXY(1, 0, 0), CLAY, 'center', 0, -26, vertexStyle),
  textPoint(baryToXY(0, 1, 0), SAND, 'center', 0, 56, vertexStyle),
  textPoint(baryToXY(0, 0, 1), SILT, 'center', 0, 56, vertexStyle),
  textPoint([BAR_X0 + (BAR_COLS * dx) / 2, BAR_Y1], COLORBAR_TITLE, 'center', 0, -22, captionStyle),
  textPoint([BAR_X1, BAR_Y1], 'High', 'left', 10, 6, tickStyle),
  textPoint([BAR_X1, BAR_Y0], 'Low', 'left', 10, -6, tickStyle),
];
GRID_TICKS.forEach((k) => {
  const label = `${Math.round(k * 100)}`;
  labelData.push(textPoint(baryToXY(k, 1 - k, 0), label, 'right', -12, 0, tickStyle));
  labelData.push(textPoint(baryToXY(1 - k, 0, k), label, 'left', 12, 0, tickStyle));
  labelData.push(textPoint(baryToXY(0, k, 1 - k), label, 'center', 0, 22, tickStyle));
});

const lineSeries = (id, name, data_, color, width, opacity, zIndex) => ({
  type: 'line',
  id,
  name,
  data: data_,
  color,
  opacity,
  lineWidth: width,
  zIndex,
  clip: false,
  cropThreshold: Infinity,
  enableMouseTracking: false,
  marker: { enabled: false },
  states: { inactive: { enabled: false } },
});
const squareMarker = (px) => ({ enabled: true, symbol: 'square', radius: px / 2 + 0.45, lineWidth: 0, states: { hover: { enabled: false } } });

// --- Chart ---
Highcharts.chart('container', {
  palette: { colorScheme: t.theme },
  chart: {
    type: 'scatter',
    backgroundColor: 'transparent',
    animation: false,
    style: { fontFamily: 'inherit' },
    margin: CHART_MARGIN,
  },
  credits: { enabled: false },
  title: { text: TITLE_TEXT, style: { color: t.ink, fontSize: '22px', fontWeight: '600' } },
  subtitle: { text: SUBTITLE_TEXT, style: { color: t.inkSoft, fontSize: '14px' } },
  xAxis: { visible: false, min: 0, max: 1, startOnTick: false, endOnTick: false, lineWidth: 0, tickWidth: 0, gridLineWidth: 0 },
  yAxis: { visible: false, min: 0, max: H_UNIT, startOnTick: false, endOnTick: false, lineWidth: 0, tickWidth: 0, gridLineWidth: 0 },
  legend: { enabled: false },
  tooltip: {
    backgroundColor: t.elevatedBg,
    borderColor: t.inkSoft,
    borderRadius: 6,
    style: { color: t.ink, fontSize: '13px' },
    formatter: function () {
      const p = this.point;
      return `<b>${CLAY} ${p.clay.toFixed(0)} · ${SAND} ${p.sand.toFixed(0)} · ${SILT} ${p.silt.toFixed(0)}</b><br/>Relative density: ${p.density.toFixed(0)}%`;
    },
  },
  plotOptions: {
    series: { animation: false, turboThreshold: 0 },
    scatter: { cropThreshold: Infinity, stickyTracking: false, states: { inactive: { enabled: false } } },
  },
  series: [
    { type: 'scatter', name: 'Density', data: cellData, zIndex: 1, clip: true, marker: squareMarker(CELL_PX) },
    lineSeries('edge-band', 'Page-colored band outside the triangle', bandLine, t.pageBg, BAND_PX, 1, 1.5),
    lineSeries('grid-halo', 'Ternary grid halo', gridLine, t.pageBg, 3.5, 0.5, 2),
    lineSeries('grid', 'Ternary grid', gridLine, t.inkSoft, 1, 1, 2.2),
    lineSeries('contour-halo', 'Contour halo', contourLines.flat(), t.pageBg, 4, 0.55, 3),
    lineSeries('contours', 'Density contours', contourLines.flat(), t.ink, 1.5, 1, 4),
    lineSeries(
      'outline',
      'Triangle',
      [baryToXY(1, 0, 0), baryToXY(0, 1, 0), baryToXY(0, 0, 1), baryToXY(1, 0, 0)],
      t.inkSoft,
      5,
      1,
      5
    ),
    { type: 'scatter', name: 'Color bar', data: barData, zIndex: 1, clip: false, enableMouseTracking: false, marker: squareMarker(CELL_PX) },
    lineSeries(
      'bar-outline',
      'Color bar frame',
      [[BAR_X0, BAR_Y0], [BAR_X1, BAR_Y0], [BAR_X1, BAR_Y1], [BAR_X0, BAR_Y1], [BAR_X0, BAR_Y0]],
      t.inkSoft,
      1,
      1,
      2
    ),
    {
      type: 'scatter',
      name: 'Labels',
      data: labelData,
      zIndex: 6,
      clip: false,
      enableMouseTracking: false,
      marker: { enabled: false },
      dataLabels: { enabled: true, format: '{point.name}', allowOverlap: true, crop: false, overflow: 'allow', verticalAlign: 'middle' },
    },
  ],
});
