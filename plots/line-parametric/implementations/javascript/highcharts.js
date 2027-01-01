// anyplot.ai
// line-parametric: Parametric Curve Plot
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const tok = window.ANYPLOT_TOKENS;

// Columns
const CURVE = "Curve"; // one value per curve, named by its formula
const T = "t"; // role: t
const X = "x(t)"; // role: x
const Y = "y(t)"; // role: y

// Data: two parametric curves, one after the other, sampled densely so cusps stay smooth
const N = 1200;
const data = [
  ...Array.from({ length: N + 1 }, (_, i) => {
    const t = (i / N) * 2 * Math.PI;
    return { [CURVE]: "Lissajous 3:2 · x = sin 3t, y = sin 2t", [T]: t, [X]: Math.sin(3 * t), [Y]: Math.sin(2 * t) };
  }),
  ...Array.from({ length: N + 1 }, (_, i) => {
    const t = (i / N) * 4 * Math.PI;
    return { [CURVE]: "Spiral · x = t·cos t, y = t·sin t", [T]: t, [X]: t * Math.cos(t), [Y]: t * Math.sin(t) };
  }),
];

// Plot
const { width: W, height: H } = window.ANYPLOT_SIZE;
const valid = (d) => [d[T], d[X], d[Y]].every(Number.isFinite);
const curves = [...new Set(data.map((d) => d[CURVE]))].map((name) => {
  const rows = data.filter((d) => d[CURVE] === name && valid(d));
  const [tMin, tMax] = [Math.min(...rows.map((d) => d[T])), Math.max(...rows.map((d) => d[T]))];
  const span = (key) => [Math.min(...rows.map((d) => d[key])), Math.max(...rows.map((d) => d[key]))];
  const [[x0, x1], [y0, y1]] = [span(X), span(Y)];
  // One unit is equally long on x and y: both axes get the same span, centered on their data
  const half = (Math.max(x1 - x0, y1 - y0) / 2) * 1.25 || 1;
  return { name, rows, tMin, tMax, half, cx: (x0 + x1) / 2, cy: (y0 + y1) / 2 };
});

// Grid of square panels: two per row, more curves add rows
const COLS = Math.min(2, curves.length);
const ROWS = Math.ceil(curves.length / COLS);
const [TOP, TITLE_BAND, AXIS_BAND, BAR_BAND, LEFT_BAND, GAP] = [70, 34, 60, 70, 75, 20];
const S = Math.floor(Math.min((H - TOP - BAR_BAND) / ROWS - TITLE_BAND - AXIS_BAND, (W - COLS * LEFT_BAND - (COLS - 1) * GAP) / COLS - 20));
const blockW = COLS * (S + LEFT_BAND) + (COLS - 1) * GAP;
const origin = (i) => ({
  left: (W - blockW) / 2 + LEFT_BAND + (i % COLS) * (S + LEFT_BAND + GAP),
  top: TOP + Math.floor(i / COLS) * (S + TITLE_BAND + AXIS_BAND) + TITLE_BAND,
});

// The color at v (0..1) along the [position, hex] stops, blended linearly in sRGB
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};

// Label for t as a multiple of π: "0", "2π", "4π"
const tText = (t) => (t === 0 ? "0" : +(t / Math.PI).toFixed(2) + "π");

// Where a label stands beside its point: the direction whose box lies farthest from every
// curve point and from the boxes already placed, and stays inside the panel (pixel space)
const boxGap = (a, b) => Math.hypot(Math.max(Math.abs(a.x - b.x) - (a.w + b.w) / 2, 0), Math.max(Math.abs(a.y - b.y) - (a.h + b.h) / 2, 0));
const placeLabel = (curve, row, text, placed) => {
  const k = S / (2 * curve.half);
  const toPx = (d) => ({ x: (d[X] - curve.cx) * k + S / 2, y: S / 2 - (d[Y] - curve.cy) * k, w: 0, h: 0 });
  const obstacles = curve.rows.filter((_, i) => i % 3 === 0).map(toPx).concat(placed);
  const [point, w, h] = [toPx(row), text.length * 9 + 14, 30];
  const fits = (b) => b.x - w / 2 >= 0 && b.x + w / 2 <= S && b.y - h / 2 >= 0 && b.y + h / 2 <= S;
  const options = Array.from({ length: 24 }, (_, j) => {
    const a = (j / 24) * 2 * Math.PI;
    const b = { x: point.x + Math.cos(a) * (w / 2 + 16), y: point.y + Math.sin(a) * (h / 2 + 16), w, h };
    return { ...b, score: fits(b) ? Math.min(...obstacles.map((o) => boxGap(b, o))) : -1 };
  });
  const best = options.reduce((m, o) => (o.score > m.score ? o : m));
  return { box: best, dx: best.x - point.x, dy: best.y - point.y };
};

// Highcharts colors a whole series, so each curve is a run of short series, one per
// stretch of t, colored along the theme's marks ramp from start to end
const SEG = 10; // points per colored stretch
const series = [];
curves.forEach((c, i) => {
  const frac = (row) => (row[T] - c.tMin) / (c.tMax - c.tMin || 1);
  for (let s = 0; s < c.rows.length - 1; s += SEG) {
    const part = c.rows.slice(s, s + SEG + 1);
    series.push({
      type: "line",
      name: c.name,
      xAxis: i,
      yAxis: i,
      data: part.map((d) => ({ x: d[X], y: d[Y], t: d[T] })),
      color: rampAt(tok.seqMarks, frac(part[Math.floor(part.length / 2)])),
      lineWidth: 4,
      lineCap: "round",
      marker: { enabled: false },
      findNearestPointBy: "xy",
    });
  }
  // Start and end beside the first and last point, taken from the data
  const [first, last] = [c.rows[0], c.rows[c.rows.length - 1]];
  const texts = ["start " + T + " = " + tText(first[T]), "end " + T + " = " + tText(last[T])];
  const startPlace = placeLabel(c, first, texts[0], []);
  const endPlace = placeLabel(c, last, texts[1], [startPlace.box]);
  [[first, texts[0], startPlace, "circle", 0], [last, texts[1], endPlace, "diamond", 1]].forEach(([row, label, place, symbol, end]) => {
    series.push({
      type: "scatter",
      name: label,
      xAxis: i,
      yAxis: i,
      data: [{ x: row[X], y: row[Y], t: row[T] }],
      color: rampAt(tok.seqMarks, end),
      marker: { radius: 8, symbol, lineWidth: 2, lineColor: tok.ink },
      dataLabels: {
        enabled: true,
        format: label,
        align: "center",
        verticalAlign: "middle",
        x: place.dx,
        y: place.dy,
        allowOverlap: true,
        crop: false,
        overflow: "allow",
        style: { color: tok.ink, fontSize: "16px", fontWeight: "500", textOutline: "none" },
        backgroundColor: tok.elevatedBg,
        borderRadius: 3,
        padding: 4,
      },
    });
  });
});

const axis = (i, name, horizontal) => {
  const { left, top } = origin(i);
  const [c, centre] = [curves[i], horizontal ? curves[i].cx : curves[i].cy];
  return {
    title: { text: name, style: { color: tok.inkSoft, fontSize: "18px" } },
    left,
    top,
    // A nonzero offset keeps Highcharts from stacking this axis beside the earlier ones
    offset: 0.01,
    width: S,
    height: S,
    min: centre - c.half,
    max: centre + c.half,
    startOnTick: false,
    endOnTick: false,
    lineColor: tok.inkSoft,
    lineWidth: 1,
    tickColor: tok.inkSoft,
    gridLineColor: tok.grid,
    gridLineWidth: 1,
    labels: { style: { color: tok.inkSoft, fontSize: "15px" } },
    plotLines: [{ value: 0, color: tok.inkSoft, width: 1, zIndex: 1, dashStyle: "Dot" }],
  };
};

const chart = Highcharts.chart("container", {
  palette: { colorScheme: tok.theme },
  chart: {
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    margin: [TOP, 0, 0, 0],
    plotBorderWidth: 0,
  },
  credits: { enabled: false },
  colors: tok.palette,
  title: {
    text: "line-parametric · javascript · highcharts · anyplot.ai",
    style: { color: tok.ink, fontSize: "24px", fontWeight: "600" },
  },
  subtitle: {
    text: "Color runs along each curve in the direction of increasing t",
    style: { color: tok.inkSoft, fontSize: "16px" },
  },
  xAxis: curves.map((_, i) => axis(i, X, true)),
  yAxis: curves.map((_, i) => axis(i, Y, false)),
  legend: { enabled: false },
  tooltip: {
    headerFormat: '<span style="font-size:13px">{series.name}</span><br/>',
    pointFormat: `${T} = {point.t:.2f}<br/>${X} = {point.x:.2f}<br/>${Y} = {point.y:.2f}`,
  },
  plotOptions: { series: { animation: false, turboThreshold: 0, stickyTracking: true } },
  series,
});

// Panel titles: the curve names with their formulas, above each panel
curves.forEach((c, i) => {
  const { left, top } = origin(i);
  chart.renderer
    .text(c.name, left + S / 2, top - 12)
    .attr({ align: "center" })
    .css({ color: tok.ink, fontSize: "18px", fontWeight: "600" })
    .add();
});

// One color bar for all panels: "Parameter t: start" → "end", on the theme's marks ramp
const BAR_W = 420;
const [barLeft, barTop] = [(W - BAR_W) / 2, H - BAR_BAND / 2 - 8];
chart.renderer
  .rect(barLeft, barTop, BAR_W, 16, 3)
  .attr({ fill: { linearGradient: { x1: 0, y1: 0, x2: 1, y2: 0 }, stops: tok.seqMarks }, stroke: tok.grid, "stroke-width": 1 })
  .add();
chart.renderer.text("Parameter " + T + ": start", barLeft - 12, barTop + 14).attr({ align: "right" }).css({ color: tok.ink, fontSize: "16px" }).add();
chart.renderer.text("end", barLeft + BAR_W + 12, barTop + 14).css({ color: tok.ink, fontSize: "16px" }).add();
