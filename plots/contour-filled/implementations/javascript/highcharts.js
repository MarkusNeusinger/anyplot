// anyplot.ai
// contour-filled: Filled Contour Plot
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const X = 'X (km)'; // role: x
const Y = 'Y (km)'; // role: y
const Z = 'Elevation (m)'; // role: z

// Constants
const TARGET_BANDS = 12; // about this many bands, at a round step

// Data: synthetic mountain-range elevation, one row per grid node of an 80x80
// regular grid; replace with your own records, one object per row.
const data = (() => {
  const n = 80;
  const lo = -10;
  const hi = 10;
  const peak = (x, y, amp, cx, cy, sx, sy) =>
    amp * Math.exp(-((x - cx) ** 2 / (2 * sx * sx) + (y - cy) ** 2 / (2 * sy * sy)));
  const grid = Array.from({ length: n }, (_, i) => lo + (i * (hi - lo)) / (n - 1));
  const rows = [];
  for (const y of grid) {
    for (const x of grid) {
      rows.push({
        [X]: x,
        [Y]: y,
        [Z]:
          peak(x, y, 1150, 2.5, 2.5, 3.2, 3.6) +
          peak(x, y, 850, -4.5, -3, 3.8, 3) +
          peak(x, y, 500, 1, -5.5, 2.4, 2.8),
      });
    }
  }
  return rows;
})();

// Plot
// The core Highcharts bundle has no heatmap/colorAxis module loaded, so the
// filled isobands are computed by hand (quad clipping per band) and drawn with
// the SVG renderer on top of a Highcharts chart that supplies axes and tooltip.
const rows = data.filter((d) => d[X] != null && d[Y] != null && d[Z] != null);
const xs = [...new Set(rows.map((d) => d[X]))].sort((a, b) => a - b);
const ys = [...new Set(rows.map((d) => d[Y]))].sort((a, b) => a - b);
const NX = xs.length;
const NY = ys.length;

// Zgrid[row][col] — row indexes ys, col indexes xs.
const xIndex = new Map(xs.map((v, i) => [v, i]));
const yIndex = new Map(ys.map((v, j) => [v, j]));
const Zgrid = ys.map(() => xs.map(() => NaN));
for (const d of rows) Zgrid[yIndex.get(d[Y])][xIndex.get(d[X])] = d[Z];

const zValues = rows.map((d) => d[Z]);
// Round step (1, 2 or 5 times a power of ten) giving about TARGET_BANDS bands
// whatever the scale of z; 100 for this sample.
const rawStep = (Math.max(...zValues) - Math.min(...zValues)) / TARGET_BANDS;
const mag = 10 ** Math.floor(Math.log10(rawStep));
const LEVEL_STEP = [1, 2, 5, 10].find((m) => m * mag >= rawStep * 0.8) * mag;
const levelStart = Math.floor(Math.min(...zValues) / LEVEL_STEP) * LEVEL_STEP;
const levelEnd = Math.ceil(Math.max(...zValues) / LEVEL_STEP) * LEVEL_STEP;
const BANDS = Math.round((levelEnd - levelStart) / LEVEL_STEP);
const levelBounds = Array.from({ length: BANDS + 1 }, (_, i) => levelStart + i * LEVEL_STEP);

// Color: imprint_seq fields ramp, sampled at each band's mid position
const hexToRgb = (hex) => [1, 3, 5].map((k) => parseInt(hex.slice(k, k + 2), 16));

function bandColor(bandIndex) {
  const frac = (bandIndex + 0.5) / BANDS;
  const stops = t.seqFields;
  let k = 1;
  while (k < stops.length - 1 && frac > stops[k][0]) k++;
  const [p0, c0] = stops[k - 1];
  const [p1, c1] = stops[k];
  const f = (frac - p0) / (p1 - p0);
  const a = hexToRgb(c0);
  const b = hexToRgb(c1);
  const mix = (i) => Math.round(a[i] + (b[i] - a[i]) * f);
  return `rgb(${mix(0)},${mix(1)},${mix(2)})`;
}

// Sutherland-Hodgman clipping of a grid quad against z >= lo, then z <= hi,
// interpolating along the quad's edges.
function clipHalfPlane(poly, inside, level) {
  const out = [];
  for (let i = 0; i < poly.length; i++) {
    const curr = poly[i];
    const prev = poly[(i + poly.length - 1) % poly.length];
    const currIn = inside(curr);
    if (currIn !== inside(prev)) {
      const f = (level - prev.z) / (curr.z - prev.z);
      out.push({ x: prev.x + f * (curr.x - prev.x), y: prev.y + f * (curr.y - prev.y), z: level });
    }
    if (currIn) out.push(curr);
  }
  return out;
}

// Isoline segments through one cell: the cell edges whose endpoints straddle
// the level are joined; an ambiguous saddle cell is resolved from corner a.
function cellContourSegments(a, b, c, d, level) {
  const cross = (p1, p2) => {
    if (p1.z >= level === p2.z >= level) return null;
    const f = (level - p1.z) / (p2.z - p1.z);
    return { x: p1.x + f * (p2.x - p1.x), y: p1.y + f * (p2.y - p1.y) };
  };
  const top = cross(a, b);
  const right = cross(b, c);
  const bottom = cross(d, c);
  const left = cross(a, d);
  const present = [top, right, bottom, left].filter(Boolean);
  if (present.length === 2) return [present];
  if (present.length === 4) {
    return a.z >= level
      ? [
          [top, left],
          [right, bottom],
        ]
      : [
          [top, right],
          [left, bottom],
        ];
  }
  return [];
}

// Title (fontsize scaled off the 67-char baseline)
const TITLE_TEXT = 'Synthetic Mountain Range Elevation · contour-filled · javascript · highcharts · anyplot.ai';
const TITLE_FS = Math.max(Math.round(22 * Math.min(1, 67 / TITLE_TEXT.length)), 14);

// Fixed, theme-independent isoline stroke: the band colors are identical in
// both themes, so the boundary lines must be too.
const ISOLINE_STROKE = 'rgba(26, 26, 23, 0.45)';

// Sparse invisible scatter layer so hovering the surface still gives a real
// Highcharts tooltip with the exact elevation at nearby grid points.
const SAMPLE_STRIDE = 8;
const samplePoints = [];
for (let j = 0; j < NY; j += SAMPLE_STRIDE) {
  for (let i = 0; i < NX; i += SAMPLE_STRIDE) {
    samplePoints.push({ x: xs[i], y: ys[j], elevation: Zgrid[j][i] });
  }
}

const chart = Highcharts.chart('container', {
  palette: { colorScheme: t.theme },
  chart: {
    type: 'scatter',
    backgroundColor: 'transparent',
    animation: false,
    style: { fontFamily: 'inherit' },
    margin: [100, 220, 90, 100],
  },
  credits: { enabled: false },
  title: {
    text: TITLE_TEXT,
    style: { color: t.ink, fontSize: TITLE_FS + 'px', fontWeight: '600' },
  },
  subtitle: {
    text: `Elevation sampled on a ${NX}×${NY} grid, banded every ${LEVEL_STEP} m`,
    style: { color: t.inkSoft, fontSize: '14px' },
  },
  xAxis: {
    title: { text: X, style: { color: t.inkSoft, fontSize: '16px' } },
    min: xs[0],
    max: xs[NX - 1],
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineWidth: 0,
    labels: { style: { color: t.inkSoft, fontSize: '14px' } },
  },
  yAxis: {
    title: { text: Y, style: { color: t.inkSoft, fontSize: '16px' } },
    min: ys[0],
    max: ys[NY - 1],
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineWidth: 0,
    labels: { style: { color: t.inkSoft, fontSize: '14px' } },
  },
  legend: { enabled: false },
  tooltip: {
    backgroundColor: t.elevatedBg,
    borderColor: t.inkSoft,
    borderRadius: 6,
    style: { color: t.ink, fontSize: '13px' },
    formatter: function () {
      const p = this.point;
      return `<b>(${p.x.toFixed(1)}, ${p.y.toFixed(1)}) km</b><br/>Elevation: ${Math.round(p.elevation)} m`;
    },
  },
  plotOptions: {
    series: { animation: false },
    scatter: {
      stickyTracking: false,
      marker: {
        enabled: true,
        symbol: 'circle',
        radius: 14,
        fillColor: 'rgba(0,0,0,0.001)',
        lineWidth: 0,
        states: { hover: { enabled: false } },
      },
    },
  },
  series: [{ type: 'scatter', name: 'Elevation sample', data: samplePoints, zIndex: 1 }],
});

const r = chart.renderer;
const xAxis = chart.xAxis[0];
const yAxis = chart.yAxis[0];
const px = (p) => [xAxis.toPixels(p.x), yAxis.toPixels(p.y)];

// Filled isobands: one path per band, built cell by cell.
const bandPaths = Array.from({ length: BANDS }, () => []);
for (let j = 0; j < NY - 1; j++) {
  for (let i = 0; i < NX - 1; i++) {
    const quad = [
      { x: xs[i], y: ys[j], z: Zgrid[j][i] },
      { x: xs[i + 1], y: ys[j], z: Zgrid[j][i + 1] },
      { x: xs[i + 1], y: ys[j + 1], z: Zgrid[j + 1][i + 1] },
      { x: xs[i], y: ys[j + 1], z: Zgrid[j + 1][i] },
    ];
    const cellMin = Math.min(...quad.map((p) => p.z));
    const cellMax = Math.max(...quad.map((p) => p.z));
    for (let b = 0; b < BANDS; b++) {
      const lo = levelBounds[b];
      const hi = levelBounds[b + 1];
      if (hi < cellMin || lo > cellMax) continue;
      let poly = clipHalfPlane(quad, (p) => p.z >= lo, lo);
      if (poly.length >= 3) poly = clipHalfPlane(poly, (p) => p.z <= hi, hi);
      if (poly.length < 3) continue;
      poly.forEach((p, idx) => bandPaths[b].push(idx === 0 ? 'M' : 'L', ...px(p)));
      bandPaths[b].push('Z');
    }
  }
}
bandPaths.forEach((path, b) => {
  const fill = bandColor(b);
  r.path(path).attr({ fill, stroke: fill, 'stroke-width': 0.6, zIndex: 2 }).add();
});

// Isolines at each interior level boundary, with an elevation label on every
// third one, anchored on that line's longest cell segment.
for (let k = 1; k < BANDS; k++) {
  const level = levelBounds[k];
  const path = [];
  const segments = [];
  for (let j = 0; j < NY - 1; j++) {
    for (let i = 0; i < NX - 1; i++) {
      const a = { x: xs[i], y: ys[j], z: Zgrid[j][i] };
      const b = { x: xs[i + 1], y: ys[j], z: Zgrid[j][i + 1] };
      const c = { x: xs[i + 1], y: ys[j + 1], z: Zgrid[j + 1][i + 1] };
      const d = { x: xs[i], y: ys[j + 1], z: Zgrid[j + 1][i] };
      for (const [p1, p2] of cellContourSegments(a, b, c, d, level)) {
        path.push('M', ...px(p1), 'L', ...px(p2));
        segments.push([p1, p2]);
      }
    }
  }
  if (!path.length) continue;
  r.path(path).attr({ fill: 'none', stroke: ISOLINE_STROKE, 'stroke-width': 1.1, zIndex: 3 }).add();
  if (k % 3 === 0) {
    const segLen = ([p1, p2]) => (p2.x - p1.x) ** 2 + (p2.y - p1.y) ** 2;
    const longest = segments.reduce((best, s) => (segLen(s) > segLen(best) ? s : best));
    const [midX, midY] = px({ x: (longest[0].x + longest[1].x) / 2, y: (longest[0].y + longest[1].y) / 2 });
    r.label(`${level} m`, midX, midY, 'rect')
      .attr({ fill: t.elevatedBg, stroke: t.inkSoft, 'stroke-width': 1, r: 4, padding: 3, zIndex: 4 })
      .css({ color: t.ink, fontSize: '13px', fontWeight: '600' })
      .add();
  }
}

// Discrete colorbar right of the plot area: one swatch per band, ticked at
// every level boundary.
const barLeft = chart.plotLeft + chart.plotWidth + 60;
const barWidth = 30;
const barTop = chart.plotTop + 10;
const barHeight = chart.plotHeight - 20;
const swatchH = barHeight / BANDS;
for (let b = 0; b < BANDS; b++) {
  r.rect(barLeft, barTop + (BANDS - 1 - b) * swatchH, barWidth, swatchH + 0.5)
    .attr({ fill: bandColor(b), zIndex: 2 })
    .add();
}
r.rect(barLeft, barTop, barWidth, barHeight)
  .attr({ fill: 'none', stroke: t.inkSoft, 'stroke-width': 1, zIndex: 3 })
  .add();
levelBounds.forEach((value, k) => {
  r.text(value.toString(), barLeft + barWidth + 10, barTop + (BANDS - k) * swatchH + 5)
    .attr({ align: 'left', zIndex: 3 })
    .css({ color: t.inkSoft, fontSize: '14px' })
    .add();
});
r.text(Z, barLeft + barWidth / 2, barTop - 18)
  .attr({ align: 'center', zIndex: 3 })
  .css({ color: t.inkSoft, fontSize: '15px', fontWeight: '500' })
  .add();
