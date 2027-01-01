// anyplot.ai
// surface-basic: Basic 3D Surface Plot
// Library: highcharts 13.1.1 | JavaScript 22.24.0
// Quality: pending | Updated: 2027-01-01
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const X = "x"; // role: x
const Y = "y"; // role: y
const Z = "Height z"; // role: z

// Data: replace this block with your own records, one object per grid point
// (a full grid of x and y, one row per pair)
const GRID = 34;
const HALF_RANGE = 4.5;
const data = Array.from({ length: GRID * GRID }, (_, k) => {
  const x = -HALF_RANGE + (2 * HALF_RANGE * Math.floor(k / GRID)) / (GRID - 1);
  const y = -HALF_RANGE + (2 * HALF_RANGE * (k % GRID)) / (GRID - 1);
  return { [X]: x, [Y]: y, [Z]: Math.sin(x) * Math.cos(y) };
});

// Plot: reads only data and the constants above
// Highcharts has no surface series and the core bundle has no 3D module, so the
// chart projects the grid itself: every cell becomes one marker of the chart's
// own scatter series, drawn as the quadrilateral of its four projected corners,
// far cells first so near slopes hide far ones.

// Short helpers ------------------------------------------------------------
const finite = (v) => typeof v === "number" && Number.isFinite(v);
// the color at v (0..1) along [position, hex] stops, blended linearly in sRGB
const rampAt = (stops, v) => {
  if (!Number.isFinite(v)) return "transparent";
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
// a tick step of 1, 2 or 5 times a power of ten that gives about four steps over the span
const niceStep = (span) => {
  const raw = (span || 1) / 4;
  const p = 10 ** Math.floor(Math.log10(raw));
  const m = raw / p;
  return [1, 2, 5, 10].reduce((a, b) => (Math.abs(b - m) < Math.abs(a - m) ? b : a)) * p;
};
const ticksOf = (lo, hi, step) => {
  const out = [];
  for (let k = Math.ceil(lo / step - 1e-9); k * step <= hi + step * 1e-9; k++) out.push(Number((k * step).toPrecision(8)) + 0);
  return out;
};

// Grid and limits, all read from the records -------------------------------
const xs = [...new Set(data.map((d) => d[X]).filter(finite))].sort((a, b) => a - b);
const ys = [...new Set(data.map((d) => d[Y]).filter(finite))].sort((a, b) => a - b);
const height = new Map(data.filter((d) => finite(d[Z])).map((d) => [`${d[X]}|${d[Y]}`, d[Z]]));
const zAt = (i, j) => height.get(`${xs[i]}|${ys[j]}`);
const zAbs = Math.max(0, ...[...height.values()].map(Math.abs));
const zStep = niceStep(2 * zAbs);
const zLim = Math.max(1, Math.ceil(zAbs / zStep - 1e-9)) * zStep;
const xTicks = ticksOf(xs[0], xs[xs.length - 1], niceStep(xs[xs.length - 1] - xs[0]));
const yTicks = ticksOf(ys[0], ys[ys.length - 1], niceStep(ys[ys.length - 1] - ys[0]));
const zTicks = ticksOf(-zLim, zLim, zStep);

// The drawn box runs -1..1 in x and y and -BOX_Z..BOX_Z in z (model units)
const BOX_Z = 0.55;
const xMid = (xs[0] + xs[xs.length - 1]) / 2;
const yMid = (ys[0] + ys[ys.length - 1]) / 2;
const xHalf = (xs[xs.length - 1] - xs[0]) / 2 || 1;
const yHalf = (ys[ys.length - 1] - ys[0]) / 2 || 1;
const nx = (x) => (x - xMid) / xHalf;
const ny = (y) => (y - yMid) / yHalf;
const nz = (z) => (z / zLim) * BOX_Z;

// Cells: four corners each (missing heights leave a hole), colored by their mean height
const cells = [];
for (let i = 0; i + 1 < xs.length; i++) {
  for (let j = 0; j + 1 < ys.length; j++) {
    const ij = [[i, j], [i + 1, j], [i + 1, j + 1], [i, j + 1]];
    const zs = ij.map(([a, b]) => zAt(a, b));
    if (!zs.every(finite)) continue;
    const zMean = zs.reduce((s, v) => s + v, 0) / 4;
    cells.push({
      corners: ij.map(([a, b], k) => [nx(xs[a]), ny(ys[b]), nz(zs[k])]),
      color: rampAt(t.divFields, (zMean / zLim + 1) / 2),
      cx: (xs[i] + xs[i + 1]) / 2,
      cy: (ys[j] + ys[j + 1]) / 2,
      cz: zMean,
    });
  }
}

// Layout: the plot area is a fixed pixel frame, and the projection is in pixels
const SIZE = window.ANYPLOT_SIZE;
const MARGIN = { top: 70, right: 150, bottom: 110, left: 110 };
const PLOT_W = SIZE.width - MARGIN.left - MARGIN.right;
const PLOT_H = SIZE.height - MARGIN.top - MARGIN.bottom;
const SCALE = 0.32 * Math.min(PLOT_W, PLOT_H);

// Oblique orthographic view: rotate about z by az, tilt by el (90° = straight from above).
// With x to the right, y lies a quarter turn counterclockwise from x when seen from above.
const projector = (az, el) => {
  const [a, b, ce, se] = [Math.cos(az), Math.sin(az), Math.cos(el), Math.sin(el)];
  return (px, py, pz) => {
    const far = px * b + py * a;
    return { x: SCALE * (px * a - py * b), y: SCALE * (pz * ce + far * se), d: far * ce - pz * se };
  };
};

// the unit normal of the segment p0-p1 that points away from the drawing's center
const outward = (p0, p1) => {
  const len = Math.hypot(p1.x - p0.x, p1.y - p0.y) || 1;
  let [ox, oy] = [-(p1.y - p0.y) / len, (p1.x - p0.x) / len];
  if (ox * (p0.x + p1.x) + oy * (p0.y + p1.y) < 0) [ox, oy] = [-ox, -oy];
  return [ox, oy];
};

// Axes sit on the bottom edges nearest the viewer (x, y) and on the left silhouette corner (z)
const axesOf = (P) => {
  const corner = [[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([sx, sy]) => ({ sx, sy, ...P(sx, sy, -BOX_Z) }));
  const front = corner.reduce((m, c) => (c.d < m.d ? c : m));
  const left = corner.filter((c) => c !== front).reduce((m, c) => (c.x < m.x ? c : m));
  const xA = [P(-1, front.sy, -BOX_Z), P(1, front.sy, -BOX_Z)];
  const yA = [P(front.sx, -1, -BOX_Z), P(front.sx, 1, -BOX_Z)];
  const [xo, yo] = [outward(...xA), outward(...yA)];
  const TICK = 8;
  const PAD = 24;
  const lines = [];
  const labels = [];
  const seg = (p, q) => lines.push({ x: p.x, y: p.y }, { x: q.x, y: q.y }, { x: 0, y: null });
  seg(...xA);
  seg(...yA);
  seg(P(left.sx, left.sy, -BOX_Z), P(left.sx, left.sy, BOX_Z));
  xTicks.forEach((v) => {
    const p = P(nx(v), front.sy, -BOX_Z);
    seg(p, { x: p.x + xo[0] * TICK, y: p.y + xo[1] * TICK });
    labels.push({ x: p.x + xo[0] * PAD, y: p.y + xo[1] * PAD, label: String(v) });
  });
  yTicks.forEach((v) => {
    const p = P(front.sx, ny(v), -BOX_Z);
    seg(p, { x: p.x + yo[0] * TICK, y: p.y + yo[1] * TICK });
    labels.push({ x: p.x + yo[0] * PAD, y: p.y + yo[1] * PAD, label: String(v) });
  });
  zTicks.forEach((v) => {
    const p = P(left.sx, left.sy, nz(v));
    seg(p, { x: p.x - TICK, y: p.y });
    labels.push({ x: p.x - TICK - 18, y: p.y, label: String(v) });
  });
  const mid = (pa, o, far) => ({ x: (pa[0].x + pa[1].x) / 2 + o[0] * far, y: (pa[0].y + pa[1].y) / 2 + o[1] * far });
  const zTop = P(left.sx, left.sy, BOX_Z);
  const titles = [
    { ...mid(xA, xo, 62), label: X },
    { ...mid(yA, yo, 62), label: Y },
    { x: zTop.x - 10, y: zTop.y + 34, label: Z },
  ];
  return { lines, labels, titles };
};

// The surface cells, far ones first so near slopes hide far ones
const surfaceOf = (P) =>
  cells
    .map((c) => {
      const q = c.corners.map((p) => P(...p));
      const mx = q.reduce((s, p) => s + p.x, 0) / 4;
      const my = q.reduce((s, p) => s + p.y, 0) / 4;
      return {
        x: mx,
        y: my,
        d: q.reduce((s, p) => s + p.d, 0) / 4,
        color: c.color,
        marker: { symbol: "cell", corners: q.map((p) => [p.x - mx, p.y - my]) },
        gx: c.cx,
        gy: c.cy,
        gz: c.cz,
      };
    })
    .sort((p, q) => q.d - p.d);

const view = (az, el) => {
  const P = projector(az, el);
  return { surface: surfaceOf(P), ...axesOf(P) };
};

let [az, el] = [(-38 * Math.PI) / 180, (30 * Math.PI) / 180];
const first = view(az, el);

// One quadrilateral per marker: the symbol draws the four corner offsets of its point
Highcharts.SVGRenderer.prototype.symbols.cell = function (x, y, w, h, options) {
  const [cx, cy] = [x + w / 2, y + h / 2];
  const c = (options && options.corners) || [[-w / 2, -h / 2], [w / 2, -h / 2], [w / 2, h / 2], [-w / 2, h / 2]];
  return ["M", cx + c[0][0], cy - c[0][1], "L", cx + c[1][0], cy - c[1][1], "L", cx + c[2][0], cy - c[2][1], "L", cx + c[3][0], cy - c[3][1], "Z"];
};

const labelStyle = (size) => ({ color: t.inkSoft, fontSize: size, fontWeight: "normal", textOutline: "none" });
const labelSeries = (name, points, size) => ({
  type: "scatter",
  name,
  data: points,
  enableMouseTracking: false,
  marker: { enabled: false },
  dataLabels: {
    enabled: true,
    crop: false,
    overflow: "allow",
    allowOverlap: true,
    verticalAlign: "middle",
    align: "center",
    y: 0,
    style: labelStyle(size),
    formatter: function () {
      return this.point.label;
    },
  },
});

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "scatter",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    margin: [MARGIN.top, MARGIN.right, MARGIN.bottom, MARGIN.left],
    events: {
      load: function () {
        const chart = this;
        // Color bar (the core bundle has no colorAxis): a gradient rect along the diverging stops
        const [bx, bw] = [chart.chartWidth - 105, 22];
        const [by, bh] = [chart.plotTop + chart.plotHeight * 0.24, chart.plotHeight * 0.5];
        chart.renderer
          .rect(bx, by, bw, bh)
          .attr({ fill: { linearGradient: { x1: 0, y1: 1, x2: 0, y2: 0 }, stops: t.divFields }, stroke: t.inkSoft, "stroke-width": 1, zIndex: 3 })
          .add();
        zTicks.forEach((v) => {
          const y = by + bh * (1 - (v + zLim) / (2 * zLim));
          chart.renderer.path(["M", bx + bw, y, "L", bx + bw + 6, y]).attr({ stroke: t.inkSoft, "stroke-width": 1, zIndex: 3 }).add();
          chart.renderer.text(String(v), bx + bw + 12, y + 5).css(labelStyle("14px")).attr({ zIndex: 3 }).add();
        });
        chart.renderer.text(Z, bx + bw / 2, by - 18).css(labelStyle("16px")).attr({ align: "center", zIndex: 3 }).add();

        // Dragging turns the surface
        let last = null;
        let frame = 0;
        const el90 = Math.PI / 2;
        chart.container.style.touchAction = "none";
        chart.container.style.cursor = "grab";
        chart.container.addEventListener("pointerdown", (e) => {
          last = [e.clientX, e.clientY];
          chart.container.setPointerCapture(e.pointerId);
          chart.container.style.cursor = "grabbing";
        });
        chart.container.addEventListener("pointermove", (e) => {
          if (!last) return;
          az -= (e.clientX - last[0]) * 0.008;
          el = Math.min(el90, Math.max(0.12, el + (e.clientY - last[1]) * 0.008));
          last = [e.clientX, e.clientY];
          if (frame) return;
          frame = requestAnimationFrame(() => {
            frame = 0;
            const v = view(az, el);
            chart.series[0].setData(v.surface, false, false, false);
            chart.series[1].setData(v.lines, false, false);
            chart.series[2].setData(v.labels, false, false);
            chart.series[3].setData(v.titles, false, false);
            chart.redraw(false);
          });
        });
        const release = () => {
          last = null;
          chart.container.style.cursor = "grab";
        };
        chart.container.addEventListener("pointerup", release);
        chart.container.addEventListener("pointercancel", release);
      },
    },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "surface-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: `${Z} over a ${xs.length}×${ys.length} grid — color encodes height, drag to rotate`,
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: { visible: false, min: -PLOT_W / 2, max: PLOT_W / 2, startOnTick: false, endOnTick: false },
  yAxis: { visible: false, min: -PLOT_H / 2, max: PLOT_H / 2, startOnTick: false, endOnTick: false, gridLineWidth: 0 },
  legend: { enabled: false },
  tooltip: {
    useHTML: false,
    formatter: function () {
      const p = this.point;
      return `${X}: ${p.gx.toFixed(2)}<br>${Y}: ${p.gy.toFixed(2)}<br>${Z}: ${p.gz.toFixed(3)}`;
    },
  },
  plotOptions: {
    series: { animation: false, clip: false, states: { hover: { enabled: false }, inactive: { enabled: false } } },
  },
  series: [
    {
      type: "scatter",
      name: Z,
      turboThreshold: 0,
      data: first.surface,
      stickyTracking: false,
      marker: { enabled: true, radius: 2, lineWidth: 0.6, lineColor: t.inkSoft },
    },
    {
      type: "line",
      name: "axes",
      data: first.lines,
      color: t.inkSoft,
      lineWidth: 1.6,
      enableMouseTracking: false,
      marker: { enabled: false },
    },
    labelSeries("tick labels", first.labels, "14px"),
    labelSeries("axis titles", first.titles, "16px"),
  ],
});
