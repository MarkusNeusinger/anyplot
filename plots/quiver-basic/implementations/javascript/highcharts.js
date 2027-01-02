// anyplot.ai
// quiver-basic: Basic Quiver Plot
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const X = "Grid x"; // role: x
const Y = "Grid y"; // role: y
const U = "u"; // role: u
const V = "v"; // role: v

// Data: idealized vortex/eddy flow field u = -y + 0.2x, v = x + 0.2y on a
// 12x12 grid (a rotating current with a slight outward drift, as in eddies)
const GRID = 12;
const data = Array.from({ length: GRID * GRID }, (_, n) => {
  const x = -6 + Math.floor(n / GRID) * (12 / (GRID - 1));
  const y = -6 + (n % GRID) * (12 / (GRID - 1));
  return { [X]: x, [Y]: y, [U]: -y + 0.2 * x, [V]: x + 0.2 * y };
});

// Plot: reads only data and the constants above
const magnitudes = data.map((d) => Math.hypot(d[U], d[V]));
const maxMagnitude = Math.max(...magnitudes);
const xs = data.map((d) => d[X]);
const ys = data.map((d) => d[Y]);
const xMin = Math.min(...xs);
const xMax = Math.max(...xs);
const yMin = Math.min(...ys);
const yMax = Math.max(...ys);
const stepX = (xMax - xMin) / Math.max(1, new Set(xs).size - 1) || 1;
const stepY = (yMax - yMin) / Math.max(1, new Set(ys).size - 1) || 1;
const xLo = xMin - stepX;
const xHi = xMax + stepX;
const yLo = yMin - stepY;
const yHi = yMax + stepY;

// One scale for the whole field: the longest arrow spans ~90% of the grid
// spacing, so no arrow reaches its neighbor.
const ARROW_SCALE = (Math.min(stepX, stepY) * 0.9) / maxMagnitude;

// Fixed margins make the plot area a square in CSS px, so the arrowheads,
// sized in pixels, keep their shape and one unit is as long on y as on x.
const mountSize = document.getElementById("container").clientWidth;
const MARGIN = { top: 110, left: 90, right: 130 };
const plotPx = mountSize - MARGIN.left - MARGIN.right;
const MARGIN_BOTTOM = mountSize - MARGIN.top - plotPx;
const pxPerX = plotPx / (xHi - xLo);
const pxPerY = plotPx / (yHi - yLo);

const HEAD_LENGTH_PX = 20;
const HEAD_HALF_WIDTH_PX = 6;
const HEAD_FILL_ROWS = 16;

// Imprint sequential ramp for marks, interpolated between its stops
const hexToRgb = (hex) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));
const colorForMagnitude = (magnitude) => {
  const f = magnitude / maxMagnitude;
  const k = Math.max(1, t.seqMarks.findIndex(([pos]) => pos >= f));
  const [p0, h0] = t.seqMarks[k - 1];
  const [p1, h1] = t.seqMarks[k];
  const g = Math.min(1, Math.max(0, (f - p0) / (p1 - p0)));
  const [r0, g0, b0] = hexToRgb(h0);
  const [r1, g1, b1] = hexToRgb(h1);
  return `rgb(${Math.round(r0 + (r1 - r0) * g)}, ${Math.round(g0 + (g1 - g0) * g)}, ${Math.round(b0 + (b1 - b0) * g)})`;
};

// One arrow as a single path of data points: the shaft from tail to tip, then
// the head, filled by rows across it from the tip back to its base.
// The geometry is worked out in pixels and mapped back to axis units.
const arrowPath = (d) => {
  const dx = ((d[U] * ARROW_SCALE) / 2) * pxPerX;
  const dy = ((d[V] * ARROW_SCALE) / 2) * pxPerY;
  const cx = d[X] * pxPerX;
  const cy = d[Y] * pxPerY;
  const length = 2 * Math.hypot(dx, dy);
  const ux = dx / Math.hypot(dx, dy);
  const uy = dy / Math.hypot(dx, dy);
  const head = Math.min(HEAD_LENGTH_PX, length * 0.5);
  const half = (HEAD_HALF_WIDTH_PX * head) / HEAD_LENGTH_PX;
  const toAxis = ([px, py]) => [px / pxPerX, py / pxPerY];
  const tip = [cx + dx, cy + dy];
  const alongHead = (s, side) => [
    tip[0] - ux * head * s - uy * half * s * side,
    tip[1] - uy * head * s + ux * half * s * side,
  ];
  // rows straight across the head, each one a wing-to-wing stroke, about 1.3 px apart
  const rows = Array.from({ length: HEAD_FILL_ROWS }, (_, i) => {
    const s = (i + 1) / HEAD_FILL_ROWS;
    return i % 2 === 0 ? [alongHead(s, 1), alongHead(s, -1)] : [alongHead(s, -1), alongHead(s, 1)];
  }).flat();
  return [[cx - dx, cy - dy], tip, ...rows].map(toAxis);
};

// Round color-bar ticks across the range: a step of 1, 2 or 5 times a power of ten
const rawStep = maxMagnitude / 5;
const power = 10 ** Math.floor(Math.log10(rawStep));
const tickStep = [1, 2, 5, 10].map((m) => m * power).find((s) => s >= rawStep);
const tickValues = Array.from({ length: Math.floor(maxMagnitude / tickStep) + 1 }, (_, i) => i * tickStep);

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    animation: false,
    marginTop: MARGIN.top,
    marginLeft: MARGIN.left,
    marginRight: MARGIN.right,
    marginBottom: MARGIN_BOTTOM,
    style: { fontFamily: "inherit" },
    events: {
      // Only the magnitude color bar is drawn here: one gradient rectangle
      // with its ticks, labels and title, in the reserved right margin.
      render() {
        if (this.magnitudeScale) this.magnitudeScale.destroy();
        this.magnitudeScale = this.renderer.g("magnitude-scale").add();

        const barX = this.plotLeft + this.plotWidth + 24;
        const barWidth = 16;
        const barTop = this.plotTop + 20;
        const barHeight = this.plotHeight - 40;

        this.renderer
          .rect(barX, barTop, barWidth, barHeight)
          .attr({
            fill: { linearGradient: { x1: 0, y1: 1, x2: 0, y2: 0 }, stops: t.seqMarks },
            stroke: t.inkSoft,
            "stroke-width": 1,
          })
          .add(this.magnitudeScale);

        tickValues.forEach((value) => {
          const y = barTop + barHeight * (1 - value / maxMagnitude);
          this.renderer
            .path(["M", barX + barWidth, y, "L", barX + barWidth + 5, y])
            .attr({ stroke: t.inkSoft, "stroke-width": 1 })
            .add(this.magnitudeScale);
          this.renderer
            .text(String(value), barX + barWidth + 9, y + 5)
            .attr({ align: "left" })
            .css({ color: t.inkSoft, fontSize: "14px" })
            .add(this.magnitudeScale);
        });
        this.renderer
          .text("‖v‖ (speed)", barX + barWidth / 2, barTop - 14)
          .attr({ align: "center" })
          .css({ color: t.inkSoft, fontSize: "14px" })
          .add(this.magnitudeScale);
      },
    },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "quiver-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: "Idealized vortex/eddy flow field · arrow color + length encode vector magnitude",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    min: xLo,
    max: xHi,
    startOnTick: false,
    endOnTick: false,
    gridLineWidth: 1,
    title: { text: X + " position", style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  yAxis: {
    min: yLo,
    max: yHi,
    startOnTick: false,
    endOnTick: false,
    title: { text: Y + " position", style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  legend: { enabled: false },
  tooltip: {
    useHTML: false,
    formatter() {
      const { x, y, u, v, m } = this.series.userOptions.custom;
      return `${X}: ${x.toFixed(2)}, ${Y}: ${y.toFixed(2)}<br/>${U} = ${u.toFixed(2)}, ${V} = ${v.toFixed(2)}<br/>‖v‖ = ${m.toFixed(2)}`;
    },
  },
  plotOptions: {
    series: {
      animation: false,
      stickyTracking: true,
      findNearestPointBy: "xy",
      states: { hover: { lineWidthPlus: 0, halo: { size: 0 } }, inactive: { enabled: false } },
    },
  },
  series: data.map((d, n) => ({
    type: "scatter",
    name: `Arrow ${n + 1}`,
    data: arrowPath(d),
    color: colorForMagnitude(magnitudes[n]),
    lineWidth: 2.2,
    linecap: "round",
    opacity: 0.9,
    marker: { enabled: false },
    showInLegend: false,
    custom: { x: d[X], y: d[Y], u: d[U], v: d[V], m: magnitudes[n] },
  })),
});
