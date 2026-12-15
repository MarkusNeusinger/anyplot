// anyplot.ai
// root-locus-basic: Root Locus Plot for Control Systems
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Constants
// Closed-loop roots of s³ + 6s² + 8s + K = 0, i.e. G(s) = K / (s(s+2)(s+4)).
// Substituting s = u−2 gives the depressed cubic u³ − 4u + K = 0.
// disc < 0: three real roots (trigonometric); disc > 0: one real + a complex pair (Cardano).
// Returns [[re, im], [re, im], [re, im]] in a FIXED branch order across all K:
//   0 → pole at 0 (upper complex after the breakaway), 1 → pole at −2 (lower complex), 2 → pole at −4.
function cubicRoots(K) {
  const disc = (K * K) / 4 - 64 / 27;

  if (disc <= 0) {
    const r = 4 / Math.sqrt(3);
    const phi = Math.acos(Math.max(-1, Math.min(1, (-3 * K * Math.sqrt(3)) / 16)));
    return [
      [r * Math.cos(phi / 3) - 2, 0],
      [r * Math.cos(phi / 3 - (2 * Math.PI) / 3) - 2, 0],
      [r * Math.cos(phi / 3 - (4 * Math.PI) / 3) - 2, 0],
    ];
  }

  const D = Math.sqrt(disc);
  const u1 = -Math.pow(K / 2 - D, 1 / 3);
  const u2 = -Math.pow(K / 2 + D, 1 / 3);
  const re = -(u1 + u2) / 2 - 2;
  const im = (Math.sqrt(3) / 2) * (u1 - u2);
  return [
    [re, im],
    [re, -im],
    [u1 + u2 - 2, 0],
  ];
}

// Columns: set these to your data's column names
const REAL = "Real part (σ)"; // role: real
const IMAG = "Imaginary part (jω)"; // role: imaginary
const GAIN = "Gain K"; // role: gain
const BRANCH = "Branch"; // role: branch

// Data: replace this block with your own rows, one per closed-loop pole and gain
// Open-loop poles 0, −2, −4 (no zeros); breakaway near s ≈ −0.845 (K ≈ 3.08);
// imaginary-axis crossing at K = 48, s = ±j2√2.
const N_STEPS = 400;
const K_MAX = 90;
// The breakaway gain, where the discriminant of the cubic vanishes, joins the uniform gains
// so the two branches meet on the real axis instead of cutting the corner.
const K_BREAKAWAY = 16 / (3 * Math.sqrt(3));
const gains = [...Array.from({ length: N_STEPS + 1 }, (_, i) => (i / N_STEPS) * K_MAX), K_BREAKAWAY].sort((a, b) => a - b);
const data = gains.flatMap((K) =>
  cubicRoots(K).map(([re, im], b) => ({
    [REAL]: +re.toFixed(3),
    [IMAG]: +im.toFixed(3),
    [GAIN]: K,
    [BRANCH]: `Branch ${b + 1}`,
  })),
);

// Plot: reads only data and the constants above
const branchNames = [...new Set(data.map((d) => d[BRANCH]))];
const branches = branchNames.map((name) => data.filter((d) => d[BRANCH] === name));

// Axis limits from the data, equal scaling on a square plot area
// two units of headroom beyond the tallest branch, so the locus and its arrows sit well inside
const yLim = Math.ceil(Math.max(...data.map((d) => Math.abs(d[IMAG])))) + 2;
const xMin = -(yLim + 1);
const xMax = yLim - 1;

// Square plot area: margins chosen so one data unit is the same length on both axes
const { width: W, height: H } = window.ANYPLOT_SIZE;
const [marginTop, marginBottom, marginLeft] = [60, 150, 90];
const plotH = H - marginTop - marginBottom;
const plotW = (plotH * (xMax - xMin)) / (2 * yLim);
const marginRight = Math.max(20, W - marginLeft - plotW);

// Custom × marker symbol for open-loop poles
Highcharts.SVGRenderer.prototype.symbols.x_pole = function (x, y, w, h) {
  const p = 0.22 * w;
  return ["M", x + p, y + p, "L", x + w - p, y + h - p, "M", x + w - p, y + p, "L", x + p, y + h - p];
};

const branchSeries = branches.map((rows, b) => ({
  name: branchNames[b],
  type: "line",
  data: rows.map((d) => [d[REAL], d[IMAG]]),
  color: t.palette[b],
  lineWidth: 2.5,
  marker: { enabled: false },
  enableMouseTracking: false,
  cropThreshold: Infinity,
  zIndex: 3,
}));

const poleSeries = {
  name: "Open-loop poles",
  type: "scatter",
  data: branches.map((rows) => [rows[0][REAL], rows[0][IMAG]]), // each branch starts at its open-loop pole (K = 0)
  color: t.ink,
  marker: { symbol: "x_pole", lineWidth: 3.5, lineColor: t.ink, fillColor: "none", radius: 9 },
  enableMouseTracking: false,
  zIndex: 5,
};

// Imaginary-axis crossing: the point of a branch where its real part changes sign
const crossings = branches.flatMap((rows) =>
  rows.flatMap((d, i) => {
    const prev = rows[i - 1];
    if (!prev || prev[REAL] >= 0 === d[REAL] >= 0 || d[IMAG] === 0) return [];
    const f = Math.abs(prev[REAL]) / (Math.abs(prev[REAL]) + Math.abs(d[REAL]));
    const im = prev[IMAG] + f * (d[IMAG] - prev[IMAG]);
    return [[0, im]];
  }),
);
const crossSeries = {
  name: "jω crossings  (stability boundary)",
  type: "scatter",
  data: crossings,
  color: t.palette[4], // matte red: stability / loss
  marker: { symbol: "diamond", radius: 8, lineWidth: 2, lineColor: t.palette[4] },
  enableMouseTracking: false,
  zIndex: 5,
};

// Constant damping-ratio rays (ζ = 0.5, 0.7) and natural-frequency arcs (ωn = 2, 4, 6) in the left half-plane
const ZETAS = [0.5, 0.7];
const OMEGAS = [2, 4, 6];
const guide = (points) => ({
  type: "line",
  data: points,
  color: t.grid,
  lineWidth: 1.2,
  dashStyle: "ShortDash",
  marker: { enabled: false },
  enableMouseTracking: false,
  showInLegend: false,
  zIndex: 1,
});
const rays = ZETAS.flatMap((zeta) => {
  const slope = Math.sqrt(1 - zeta * zeta) / zeta;
  const xEnd = -Math.min(yLim / slope, -xMin);
  return [1, -1].map((sgn) =>
    guide([
      [0, 0],
      [xEnd, sgn * -xEnd * slope],
    ]),
  );
});
const arcs = OMEGAS.map((w) =>
  guide(
    Array.from({ length: 91 }, (_, i) => {
      const a = Math.PI / 2 + (i / 90) * Math.PI;
      return [w * Math.cos(a), w * Math.sin(a)];
    }),
  ),
);

const axisStyle = (title, min, max) => ({
  title: { text: title, style: { color: t.inkSoft, fontSize: "16px" } },
  lineColor: t.inkSoft,
  tickColor: t.inkSoft,
  gridLineColor: t.grid,
  gridLineWidth: 1,
  labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  min,
  max,
  startOnTick: false,
  endOnTick: false,
  tickInterval: 1,
  plotLines: [{ value: 0, color: t.inkSoft, width: 1.5, zIndex: 2 }],
});

const chart = Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    marginTop,
    marginBottom,
    marginLeft,
    marginRight,
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "root-locus-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  xAxis: axisStyle(REAL.replace("part ", "axis "), xMin, xMax),
  yAxis: axisStyle(IMAG.replace("part ", "axis "), -yLim, yLim),
  legend: {
    enabled: true,
    verticalAlign: "bottom",
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  plotOptions: { series: { animation: false } },
  series: [...rays, ...arcs, ...branchSeries, poleSeries, crossSeries],
});

// Gain-direction arrows: filled tips tangent to each branch at two gains
const ARROW_GAINS = [20, 60];
ARROW_GAINS.forEach((arrowK) => {
  branches.forEach((rows, b) => {
    const idx = rows.findIndex((d) => d[GAIN] >= arrowK);
    if (idx < 1 || idx >= rows.length - 1) return;
    const [prev, cur, next] = [rows[idx - 1], rows[idx], rows[idx + 1]];
    const dx = chart.xAxis[0].toPixels(next[REAL], false) - chart.xAxis[0].toPixels(prev[REAL], false);
    const dy = chart.yAxis[0].toPixels(next[IMAG], false) - chart.yAxis[0].toPixels(prev[IMAG], false);
    if (dx * dx + dy * dy < 1e-6) return;
    const cx = chart.xAxis[0].toPixels(cur[REAL], false);
    const cy = chart.yAxis[0].toPixels(cur[IMAG], false);
    const theta = Math.atan2(dy, dx);
    const [c, s] = [Math.cos(theta), Math.sin(theta)];
    const [len, w] = [10, 5];
    chart.renderer
      .path([
        "M", cx + len * c, cy + len * s,
        "L", cx - (len / 3) * c - w * s, cy - (len / 3) * s + w * c,
        "L", cx - (len / 3) * c + w * s, cy - (len / 3) * s - w * c,
        "Z",
      ])
      .attr({ fill: t.palette[b], "stroke-width": 0, zIndex: 6 })
      .add();
  });
});
