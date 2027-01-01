// anyplot.ai
// nyquist-basic: Nyquist Plot for Control Systems
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Constants
const CRITICAL_X = -1; // the Nyquist critical point is (-1, 0) for any loop
const LABEL_FREQUENCIES = [[0.3, -4], [1, 24]]; // [rad/s, label offset in px below the point]; nearest rows get a frequency label
const ARROW_FREQUENCIES = [0.5, 2]; // rad/s, nearest rows get a direction arrow

// Columns: set these to your data's column names
const FREQUENCY = "Frequency (rad/s)"; // role: frequency
const REAL = "Real"; // role: real
const IMAGINARY = "Imaginary"; // role: imaginary

// Data: replace this block with your own rows (frequencies ascending), one object per row
// Open loop G(s) = 30 / ((s+1)(s+2)(s+3)) evaluated at s = jw, 400 log-spaced frequencies
const data = Array.from({ length: 401 }, (_, i) => {
  const w = Math.exp(Math.log(0.01) + ((Math.log(100) - Math.log(0.01)) * i) / 400);
  const dr = 6 - 6 * w * w;
  const di = 11 * w - w * w * w;
  const d2 = dr * dr + di * di;
  return { [FREQUENCY]: w, [REAL]: (30 * dr) / d2, [IMAGINARY]: (-30 * di) / d2 };
});

// Plot: reads only data and the constants above
const rows = data.filter((d) => [d[FREQUENCY], d[REAL], d[IMAGINARY]].every((v) => v != null && Number.isFinite(v)));
const mag = (d) => Math.hypot(d[REAL], d[IMAGINARY]);
const posData = rows.map((d) => [d[REAL], d[IMAGINARY]]);
// Negative frequencies are the conjugate of the positive ones, traversed in reverse
const negData = posData.slice().reverse().map(([re, im]) => [re, -im]);
// Series points carry their frequency for the hover text (negative on the mirror curve)
const posSeries = rows.map((d) => ({ x: d[REAL], y: d[IMAGINARY], w: d[FREQUENCY] }));
const negSeries = rows.slice().reverse().map((d) => ({ x: d[REAL], y: -d[IMAGINARY], w: -d[FREQUENCY] }));
const fmt = (v) => (Math.abs(v) < 0.0005 ? 0 : v).toFixed(3).replace("-", "−");
const unitCircle = Array.from({ length: 201 }, (_, i) => [Math.cos((2 * Math.PI * i) / 200), Math.sin((2 * Math.PI * i) / 200)]);
const nearest = (w) => rows.reduce((b, d, i) => (Math.abs(d[FREQUENCY] - w) < Math.abs(rows[b][FREQUENCY] - w) ? i : b), 0);

// Crossings by linear interpolation between neighbouring rows
const crossing = (f) => {
  for (let i = 0; i < rows.length - 1; i++) {
    const a = f(rows[i]), b = f(rows[i + 1]);
    if (a > 0 && b <= 0) {
      const s = a / (a - b);
      const lerp = (k) => rows[i][k] + s * (rows[i + 1][k] - rows[i][k]);
      return { w: lerp(FREQUENCY), re: lerp(REAL), im: lerp(IMAGINARY) };
    }
  }
  return null;
};
const gc = crossing((d) => mag(d) - 1); // gain crossover: |G| falls through 1
// phase crossover: Im G rises through 0 (the curve crosses the real axis)
const phaseCrossing = crossing((d) => -d[IMAGINARY]);
const margins = [];
if (phaseCrossing) margins.push(`Gain margin: ${(-20 * Math.log10(Math.abs(phaseCrossing.re))).toFixed(0)} dB`);
if (gc) margins.push(`Phase margin: ${(180 + (Math.atan2(gc.im, gc.re) * 180) / Math.PI).toFixed(0)}°`);

const freqPoints = LABEL_FREQUENCIES.map(([w, dy]) => [rows[nearest(w)], dy]).map(([d, dy]) => ({
  x: d[REAL], y: d[IMAGINARY], w: d[FREQUENCY], dataLabels: { align: "right", x: -10, y: dy }, name: `${d[FREQUENCY].toFixed(1).replace(/\.0$/, "")} rad/s`,
}));
if (gc) freqPoints.push({ x: gc.re, y: gc.im, w: gc.w, name: `ω_gc ≈ ${gc.w.toFixed(2)} rad/s`, dataLabels: { align: "right", x: -10, y: 4 } });

// Equal data span on both axes, centred on the curve, unit circle and critical point
const xs = posData.map((p) => p[0]).concat(negData.map((p) => p[0]), [CRITICAL_X - 1, 1]);
const ys = posData.map((p) => p[1]).concat(negData.map((p) => p[1]), [-1, 1]);
const lo = [Math.min(...xs), Math.min(...ys)], hi = [Math.max(...xs), Math.max(...ys)];
const half = (Math.max(hi[0] - lo[0], hi[1] - lo[1]) * 1.1) / 2;
const mid = [(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2];

// Square plot area so that one unit is the same length on both axes (unit circle stays round)
const size = window.ANYPLOT_SIZE;
const side = size.width - 2 * 100;
// Phase-crossover label: below the real axis and wholly right of the imaginary axis (x = 0)
if (phaseCrossing) {
  const pxPerUnit = side / (2 * half);
  freqPoints.push({
    x: phaseCrossing.re, y: 0, w: phaseCrossing.w, name: `ω_pc ≈ ${phaseCrossing.w.toFixed(2)} rad/s`,
    dataLabels: { align: "left", x: Math.round(-phaseCrossing.re * pxPerUnit) + 12, y: 26 },
  });
}
const marginTop = 90;

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "line",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    marginLeft: 100, marginRight: 100, marginTop, marginBottom: size.height - marginTop - side,
    events: {
      render() {
        if (this._svgExtra) this._svgExtra.forEach((el) => el.destroy());
        this._svgExtra = [];
        const ax = this.xAxis[0], ay = this.yAxis[0];

        // "×" at the critical point
        const cx0 = ax.toPixels(CRITICAL_X), cy0 = ay.toPixels(0), xs0 = 11;
        this._svgExtra.push(
          this.renderer.path(["M", cx0 - xs0, cy0 - xs0, "L", cx0 + xs0, cy0 + xs0, "M", cx0 + xs0, cy0 - xs0, "L", cx0 - xs0, cy0 + xs0])
            .attr({ stroke: t.palette[4], "stroke-width": 3.5, zIndex: 6 }).add()
        );

        // Direction arrows on the ω > 0 curve and on its dashed mirror
        const hs = 13;
        const arrow = (p1, p2, opacity) => {
          const x1 = ax.toPixels(p1[0]), y1 = ay.toPixels(p1[1]);
          const x2 = ax.toPixels(p2[0]), y2 = ay.toPixels(p2[1]);
          const ang = Math.atan2(y2 - y1, x2 - x1);
          const cx = (x1 + x2) / 2, cy = (y1 + y2) / 2;
          this._svgExtra.push(
            this.renderer.path([
              "M", cx + hs * Math.cos(ang), cy + hs * Math.sin(ang),
              "L", cx - hs * Math.cos(ang - 0.55), cy - hs * Math.sin(ang - 0.55),
              "L", cx - hs * Math.cos(ang + 0.55), cy - hs * Math.sin(ang + 0.55),
              "Z",
            ]).attr({ fill: t.palette[0], zIndex: 5, opacity }).add()
          );
        };
        ARROW_FREQUENCIES.forEach((w) => {
          const i = Math.min(nearest(w), posData.length - 2);
          arrow(posData[i], posData[i + 1], 1);
          arrow([posData[i + 1][0], -posData[i + 1][1]], [posData[i][0], -posData[i][1]], 0.6);
        });
      },
    },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: { text: "nyquist-basic · javascript · highcharts · anyplot.ai", style: { color: t.ink, fontSize: "22px", fontWeight: "600" } },
  subtitle: { text: margins.join("  ·  "), style: { color: t.inkSoft, fontSize: "14px" } },
  xAxis: {
    type: "linear",
    title: { text: REAL, style: { color: t.inkSoft, fontSize: "16px" } },
    min: mid[0] - half, max: mid[0] + half, startOnTick: false, endOnTick: false, tickInterval: 1,
    gridLineColor: t.grid, gridLineWidth: 1, lineColor: t.inkSoft, tickColor: t.inkSoft,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    plotLines: [{ value: 0, color: t.inkSoft, width: 1, zIndex: 2 }],
  },
  yAxis: {
    title: { text: IMAGINARY, style: { color: t.inkSoft, fontSize: "16px" } },
    min: mid[1] - half, max: mid[1] + half, startOnTick: false, endOnTick: false, tickInterval: 1,
    gridLineColor: t.grid, gridLineWidth: 1, lineColor: t.inkSoft, tickColor: t.inkSoft,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    plotLines: [{ value: 0, color: t.inkSoft, width: 1, zIndex: 2 }],
  },
  tooltip: {
    useHTML: false,
    style: { fontSize: "14px" },
    formatter() {
      const p = this.point;
      if (p.w === undefined) return `Critical point (${CRITICAL_X}, 0)`.replace("-", "−");
      return `ω = ${fmt(p.w)} rad/s, Real ${fmt(p.x)}, Imaginary ${fmt(p.y)}`;
    },
  },
  legend: { itemStyle: { color: t.inkSoft, fontSize: "13px" }, itemHoverStyle: { color: t.ink } },
  plotOptions: {
    series: { animation: false },
    line: { marker: { enabled: false, states: { hover: { enabled: true, radius: 5 } } }, states: { hover: { lineWidthPlus: 0 } }, findNearestPointBy: "xy", stickyTracking: true },
    scatter: { findNearestPointBy: "xy", states: { hover: { enabled: false } } },
  },
  series: [
    { name: "G(jω), ω > 0", type: "line", data: posSeries, color: t.palette[0], lineWidth: 2.5 },
    { name: "G(jω), ω < 0", type: "line", data: negSeries, color: t.palette[0], lineWidth: 2.5, dashStyle: "ShortDash", opacity: 0.6 },
    { name: "Unit circle", type: "line", data: unitCircle, color: t.inkSoft, lineWidth: 1, dashStyle: "Dash", enableMouseTracking: false },
    {
      name: `Critical point (${CRITICAL_X}, 0)`.replace("-", "−"),
      type: "scatter",
      data: [{ x: CRITICAL_X, y: 0 }],
      color: t.palette[4],
      marker: { symbol: "circle", radius: 8 },
      dataLabels: {
        enabled: true, format: `(${CRITICAL_X}, 0)`.replace("-", "−"),
        style: { color: t.palette[4], fontSize: "13px", fontWeight: "600", textOutline: "none" }, align: "right", x: -14, y: -24,
      },
    },
    {
      name: "Frequency markers",
      type: "scatter",
      data: freqPoints,
      color: t.palette[2],
      marker: { symbol: "circle", radius: 5 },
      dataLabels: { enabled: true, format: "{point.name}", style: { color: t.inkSoft, fontSize: "12px", fontWeight: "normal", textOutline: "none" }, allowOverlap: false },
      showInLegend: false,
    },
  ],
});
