// anyplot.ai
// contour-basic: Basic Contour Plot
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Constants
const NUM_LEVELS = 10;
const CANVAS = 1200; // CSS px of the square mount
const PLOT_WIDTH = 1075; // CSS px: about 2150 px of the 2400 px PNG
const MARGIN_LEFT = 95;
const MARGIN_TOP = 115;

// Columns: set these to your data's column names
const X = "X (km)"; // role: x
const Y = "Y (km)"; // role: y
const Z = "Elevation (m)"; // role: z

// Data: replace this block with your own grid, one record per grid point
const data = Array.from({ length: 80 * 80 }, (_, n) => {
  const x = -5 + (10 * Math.floor(n / 80)) / 79;
  const y = -4 + (8 * (n % 80)) / 79;
  const hill = Math.exp(-((x - 1.4) ** 2 + (y - 0.9) ** 2) / 3.5);
  const second = 0.84 * Math.exp(-((x + 1.6) ** 2 + (y + 0.5) ** 2) / 3.8);
  const ridge = 0.4 * Math.exp(-((x - 0.4) ** 2 / 6 + (y - 2.6) ** 2 / 1.8));
  return { [X]: x, [Y]: y, [Z]: 100 + 900 * (hill + second + ridge) };
});

// Plot: reads only data and the constants above
const xs = [...new Set(data.map((d) => d[X]))].sort((a, b) => a - b);
const ys = [...new Set(data.map((d) => d[Y]))].sort((a, b) => a - b);
const grid = xs.map(() => ys.map(() => null));
data.forEach((d) => {
  grid[xs.indexOf(d[X])][ys.indexOf(d[Y])] = d[Z];
});
const zVals = data.map((d) => d[Z]).filter((v) => v != null);
const zMin = Math.min(...zVals);
const zMax = Math.max(...zVals);
// Round level step: 1, 2 or 5 times a power of ten, the first that covers the range in NUM_LEVELS steps
const rawStep = (zMax - zMin) / NUM_LEVELS;
const magnitude = 10 ** Math.floor(Math.log10(rawStep));
const step = [1, 2, 5, 10].map((m) => m * magnitude).find((s) => s >= rawStep * 0.95);
// Levels sit at the middle of the round steps: 150, 250, ... 1050 m for this field
const firstLevel = Math.floor(zMin / step) * step + step / 2;
const levels = Array.from({ length: NUM_LEVELS }, (_, k) => firstLevel + k * step);

// Channels of a "#rrggbb" color
const hexRgb = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16));

// Color of a level: the Imprint sequential ramp (marks stops), interpolated at position p
function rampColor(p) {
  const stops = t.seqMarks;
  const k = Math.max(1, stops.findIndex(([pos]) => pos >= p));
  const [p0, c0] = stops[k - 1];
  const [p1, c1] = stops[k];
  const f = Math.min(1, Math.max(0, (p - p0) / (p1 - p0)));
  const [a, b] = [hexRgb(c0), hexRgb(c1)];
  return "#" + a.map((v, n) => Math.round(v + f * (b[n] - v)).toString(16).padStart(2, "0")).join("");
}

// Point on the edge (x1, y1)-(x2, y2) where the field, v1 to v2, equals `level`
function cross(level, x1, y1, v1, x2, y2, v2) {
  const s = (level - v1) / (v2 - v1);
  return [x1 + s * (x2 - x1), y1 + s * (y2 - y1)];
}

// Marching squares: line segments [[x1, y1], [x2, y2]] where the field crosses `level`
function contourSegments(level) {
  const segs = [];
  for (let i = 0; i < xs.length - 1; i++) {
    for (let j = 0; j < ys.length - 1; j++) {
      const a = grid[i][j], b = grid[i + 1][j], c = grid[i + 1][j + 1], d = grid[i][j + 1];
      const code = (a >= level ? 1 : 0) | (b >= level ? 2 : 0) | (c >= level ? 4 : 0) | (d >= level ? 8 : 0);
      if (code === 0 || code === 15) continue;
      const eAB = cross(level, xs[i], ys[j], a, xs[i + 1], ys[j], b);
      const eBC = cross(level, xs[i + 1], ys[j], b, xs[i + 1], ys[j + 1], c);
      const eCD = cross(level, xs[i + 1], ys[j + 1], c, xs[i], ys[j + 1], d);
      const eDA = cross(level, xs[i], ys[j + 1], d, xs[i], ys[j], a);
      const pairs = {
        1: [[eDA, eAB]], 14: [[eDA, eAB]],
        2: [[eAB, eBC]], 13: [[eAB, eBC]],
        3: [[eDA, eBC]], 12: [[eDA, eBC]],
        4: [[eBC, eCD]], 11: [[eBC, eCD]],
        6: [[eAB, eCD]], 9: [[eAB, eCD]],
        7: [[eDA, eCD]], 8: [[eDA, eCD]],
        5: [[eDA, eAB], [eBC, eCD]],
        10: [[eDA, eCD], [eAB, eBC]],
      }[code];
      segs.push(...pairs);
    }
  }
  return segs;
}

// Spread the labels of every other level over different parts of the plot
const labelZones = [[-3.0, 2.5], [0.0, -2.0], [3.0, 0.5], [-2.5, -1.0], [2.0, 2.0]];

const series = levels.map((level, k) => {
  const color = rampColor(k / (NUM_LEVELS - 1));
  const segs = contourSegments(level);
  const [zx, zy] = labelZones[(k / 2) % labelZones.length | 0];
  const labelled = k % 2 === 0 && segs.length > 0;
  let best = 0;
  if (labelled) {
    // Prefer a spot where the line runs level, so the label reads straight on it
    const level_ = ([p, q]) => Math.abs(q[1] - p[1]) <= 0.08 * Math.abs(q[0] - p[0]);
    const dist = ([p, q]) => ((p[0] + q[0]) / 2 - zx) ** 2 + ((p[1] + q[1]) / 2 - zy) ** 2;
    const pool = segs.map((s, n) => n).filter((n) => level_(segs[n]));
    const candidates = pool.length > 0 ? pool : segs.map((s, n) => n);
    best = candidates.reduce((m, n) => (dist(segs[n]) < dist(segs[m]) ? n : m), candidates[0]);
  }
  const points = [];
  segs.forEach(([p, q], n) => {
    points.push({ x: p[0], y: p[1] });
    // The label sits on the midpoint of its segment, which lies on the line itself
    points.push(
      n === best && labelled
        ? { x: (p[0] + q[0]) / 2, y: (p[1] + q[1]) / 2, dataLabels: { enabled: true } }
        : { x: (p[0] + q[0]) / 2, y: (p[1] + q[1]) / 2 }
    );
    points.push({ x: q[0], y: q[1] });
    points.push(null);
  });
  return {
    type: "line",
    name: String(Math.round(level)),
    color,
    data: points,
    lineWidth: 2,
    linecap: "round",
    cropThreshold: Infinity,
    findNearestPointBy: "xy",
    marker: { enabled: false },
    dataLabels: {
      enabled: false,
      format: Math.round(level) + " m",
      align: "center",
      verticalAlign: "middle",
      x: 0,
      y: 0,
      allowOverlap: true,
      crop: false,
      overflow: "allow",
      backgroundColor: t.pageBg,
      borderRadius: 3,
      padding: 3,
      style: { color, fontSize: "13px", fontWeight: "700", textOutline: "none" },
    },
  };
});

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    // Plot area of exactly 10 : 8 in CSS px, so 1 km is as long along Y as along X
    marginLeft: MARGIN_LEFT,
    marginTop: MARGIN_TOP,
    marginRight: CANVAS - MARGIN_LEFT - PLOT_WIDTH,
    marginBottom: CANVAS - MARGIN_TOP - (PLOT_WIDTH * (ys[ys.length - 1] - ys[0])) / (xs[xs.length - 1] - xs[0]),
  },
  credits: { enabled: false },
  title: {
    text: "contour-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  xAxis: {
    min: xs[0],
    max: xs[xs.length - 1],
    title: { text: X, style: { color: t.inkSoft, fontSize: "16px" } },
    lineWidth: 0,
    tickWidth: 0,
    gridLineColor: t.grid,
    gridLineWidth: 1,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  yAxis: {
    min: ys[0],
    max: ys[ys.length - 1],
    title: { text: Y, style: { color: t.inkSoft, fontSize: "16px" } },
    lineWidth: 0,
    gridLineColor: t.grid,
    gridLineWidth: 1,
    startOnTick: false,
    endOnTick: false,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  legend: {
    title: { text: Z, style: { color: t.inkSoft, fontSize: "14px" } },
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
    layout: "horizontal",
    align: "center",
    verticalAlign: "bottom",
    itemDistance: 24,
    y: -85,
  },
  tooltip: {
    headerFormat: "",
    pointFormat: "<b>{series.name} m</b><br/>" + X + ": {point.x:.2f}<br/>" + Y + ": {point.y:.2f}",
  },
  plotOptions: { series: { animation: false } },
  series,
});
