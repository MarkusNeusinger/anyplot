// anyplot.ai
// line-function-cartesian: Function Graph on a Cartesian Plane with Key Points and Asymptotes
// Library: Highcharts | Node
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-12-24
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
const BRAND = t.palette[0];

// Constants: the monthly profit of a store, P(q) = −a·q² + m·q − F, plus a volume bonus
// from the wholesaler that is paid once the monthly order reaches the threshold
const CURVATURE = 0.5; // a: price discounts grow with volume (thousand USD per (thousand units)²)
const MARGIN = 8; // m: gross margin per thousand units (thousand USD)
const FIXED_COST = 10; // F: rent and staff per month (thousand USD)
const BONUS = 6; // volume bonus paid from the threshold on (thousand USD)
const THRESHOLD = 6; // order volume that earns the bonus (thousand units)
const Q_MAX = 16; // largest monthly volume shown (thousand units)
// the names of the spec's key points, as they appear in the point column
const ROOT = "root";
const Y_INTERCEPT = "y-intercept";
const MAXIMUM = "maximum";
const MINIMUM = "minimum";
const OPEN_END = "open end";
const FILLED_END = "filled end";
const profit = (q, bonus) => -CURVATURE * q * q + MARGIN * q - FIXED_COST + bonus;
// the roots of −a·q² + m·q + c, from the quadratic formula
const profitRoots = (bonus) => {
  const disc = Math.sqrt(MARGIN * MARGIN - 4 * CURVATURE * (FIXED_COST - bonus));
  return [(MARGIN - disc) / (2 * CURVATURE), (MARGIN + disc) / (2 * CURVATURE)];
};

// Columns: set these to your data's column names
const SEGMENT = "Segment"; // role: segment
const VOLUME = "q (thousand units/month)"; // role: x
const PROFIT = "P (thousand USD/month)"; // role: y
const POINT = "Point"; // role: point

// Data: replace this block with your own records, one object per row
// below the threshold the bonus is not paid (the end at q = THRESHOLD is open); from it on, it is
const pieces = [
  { segment: 1, from: 0, to: THRESHOLD, bonus: 0, ends: [[THRESHOLD, OPEN_END]] },
  { segment: 2, from: THRESHOLD, to: Q_MAX, bonus: BONUS, ends: [[THRESHOLD, FILLED_END]] },
];
const vertex = MARGIN / (2 * CURVATURE); // P'(q) = 0
const SAMPLES = 400;
const data = pieces.flatMap((piece) => {
  const keys = [
    ...profitRoots(piece.bonus)
      .filter((q) => q >= piece.from && q <= piece.to)
      .map((q) => [q, ROOT]),
    ...(vertex > piece.from && vertex < piece.to ? [[vertex, MAXIMUM]] : []),
    ...(piece.from === 0 ? [[0, Y_INTERCEPT]] : []),
    ...piece.ends,
  ].reduce((names, [q, name]) => names.set(q, names.has(q) ? `${names.get(q)}, ${name}` : name), new Map());
  const grid = Array.from({ length: SAMPLES }, (_, i) => piece.from + ((piece.to - piece.from) * i) / (SAMPLES - 1));
  return [...new Set([...grid, ...keys.keys()])]
    .sort((a, b) => a - b)
    .map((q) => ({
      [SEGMENT]: piece.segment,
      [VOLUME]: q,
      // a root is zero by definition; the formula would leave a rounding error of about 1e−15
      [PROFIT]: keys.get(q)?.includes(ROOT) ? 0 : profit(q, piece.bonus),
      [POINT]: keys.get(q) ?? null,
    }));
});

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[VOLUME] != null && d[PROFIT] != null);
const segments = [...new Set(rows.map((d) => d[SEGMENT]))];
const xs = rows.map((d) => d[VOLUME]);
const ys = rows.map((d) => d[PROFIT]);
const [xLo, xHi] = [Math.min(0, ...xs), Math.max(0, ...xs)];
const [yLo, yHi] = [Math.min(0, ...ys), Math.max(0, ...ys)];
const xMin = xLo - 0.07 * (xHi - xLo);
const xMax = xHi + 0.17 * (xHi - xLo); // room for the axis name beside the arrowhead, clear of the curve
const yMin = yLo - 0.14 * (yHi - yLo);
const yMax = yHi + 0.14 * (yHi - yLo);

// fixed margins, so the pixel position of the origin is known before the chart is drawn
const MARGINS = [80, 40, 30, 30];
const plotW = window.ANYPLOT_SIZE.width - MARGINS[1] - MARGINS[3];
const plotH = window.ANYPLOT_SIZE.height - MARGINS[0] - MARGINS[2];
const originX = (plotW * (0 - xMin)) / (xMax - xMin);
const originY = (plotH * (yMax - 0)) / (yMax - yMin);

const fmt = (v) => {
  const r = Math.abs(v) >= 0.01 || v === 0 ? Math.round(v * 100) / 100 : Number(v.toPrecision(2));
  return String(r).replace("-", "−");
};
const tickFormat = function () {
  return this.value === 0 ? "" : fmt(this.value);
};

// each key point's label goes to the side the curve leaves free: up-left of a rising point,
// up-right of a falling one, above a maximum and below a minimum; a rising root and a point on
// the y-axis take the lower right instead, so the label stays clear of the axis and its tick labels
const keyPoints = rows
  .map((d, i) => ({ d, i }))
  .filter(({ d }) => d[POINT] != null && d[POINT] !== "")
  .map(({ d, i }) => {
    const prev = rows[i - 1]?.[SEGMENT] === d[SEGMENT] ? rows[i - 1] : d;
    const next = rows[i + 1]?.[SEGMENT] === d[SEGMENT] ? rows[i + 1] : d;
    const slope = (next[PROFIT] - prev[PROFIT]) / (next[VOLUME] - prev[VOLUME] || 1);
    const names = String(d[POINT]).split(/,\s*/);
    const ends = [OPEN_END, FILLED_END];
    const isEnd = names.some((n) => ends.includes(n));
    const shown = names.filter((n) => !ends.includes(n)).join(", ");
    const text = `${shown ? `${shown} ` : ""}(${fmt(d[VOLUME])}, ${fmt(d[PROFIT])})`;
    let side;
    if (names.includes(MAXIMUM)) side = { align: "center", verticalAlign: "bottom", x: 0, y: -14 };
    else if (names.includes(MINIMUM)) side = { align: "center", verticalAlign: "top", x: 0, y: 14 };
    else if (slope > 0 && names.includes(ROOT)) side = { align: "left", verticalAlign: "top", x: 12, y: 32 };
    else if (slope > 0 && d[VOLUME] > 0) side = { align: "right", verticalAlign: "bottom", x: -12, y: -8 };
    else if (slope > 0) side = { align: "left", verticalAlign: "top", x: 14, y: 6 };
    else side = { align: "left", verticalAlign: "bottom", x: 14, y: -42 };
    const hollow = names.includes(OPEN_END);
    return {
      x: d[VOLUME],
      y: d[PROFIT],
      marker: {
        symbol: "circle",
        fillColor: hollow ? t.pageBg : BRAND,
        lineColor: hollow ? BRAND : t.pageBg,
        lineWidth: hollow ? 3 : 2,
        radius: isEnd ? 7 : 8,
      },
      dataLabels: { ...side, format: text },
    };
  });

// one formula per piece, printed beside the middle of its piece on the side away from the curve
const pieceFormula = (s) => {
  const constant = -FIXED_COST + (s === segments[segments.length - 1] && segments.length > 1 ? BONUS : 0);
  const sign = constant < 0 ? "−" : "+";
  const domain = s === segments[0] && segments.length > 1 ? `q < ${THRESHOLD}` : `q ≥ ${THRESHOLD}`;
  return `P(q) = −${CURVATURE}q² + ${MARGIN}q ${sign} ${Math.abs(constant)},  ${domain}`;
};
const formulaLabels = segments.map((s) => {
  const piece = rows.filter((d) => d[SEGMENT] === s);
  const mid = piece[Math.floor(piece.length / 2)];
  const rising = piece[piece.length - 1][PROFIT] > piece[0][PROFIT];
  return {
    x: mid[VOLUME],
    y: mid[PROFIT],
    dataLabels: rising
      ? { format: pieceFormula(s), align: "left", verticalAlign: "top", x: 50, y: 70 }
      : { format: pieceFormula(s), align: "center", verticalAlign: "top", x: 0, y: 120 },
  };
});

const axisStyle = {
  lineColor: t.ink,
  lineWidth: 2,
  gridLineColor: t.grid,
  gridLineWidth: 1,
  tickWidth: 0,
  startOnTick: false,
  endOnTick: false,
};

const chart = Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    animation: false,
    margin: MARGINS,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "line-function-cartesian · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  legend: { enabled: false },
  tooltip: { valueDecimals: 2, headerFormat: "", pointFormat: "q = {point.x:.2f}, P = {point.y:.2f}" },
  xAxis: {
    ...axisStyle,
    min: xMin,
    max: xMax,
    offset: -(plotH - originY),
    labels: { formatter: tickFormat, style: { color: t.inkSoft, fontSize: "15px" } },
    title: {
      text: VOLUME,
      align: "high",
      offset: 0,
      y: -38,
      x: -4,
      textAlign: "right",
      style: { color: t.ink, fontSize: "17px" },
    },
  },
  yAxis: {
    ...axisStyle,
    min: yMin,
    max: yMax,
    offset: -originX,
    // the labels sit inside the plot next to the moved axis line, so the narrow left margin must not truncate them
    labels: {
      formatter: tickFormat,
      align: "right",
      x: -18,
      reserveSpace: false,
      style: { color: t.inkSoft, fontSize: "15px", textOverflow: "none", whiteSpace: "nowrap" },
    },
    title: {
      text: PROFIT,
      align: "high",
      rotation: 0,
      offset: 0,
      x: 18,
      y: 6,
      textAlign: "left",
      style: { color: t.ink, fontSize: "17px" },
    },
  },
  plotOptions: {
    series: { animation: false, states: { inactive: { opacity: 1 } } },
    line: { lineWidth: 3.5, marker: { enabled: false }, color: BRAND },
    scatter: {
      dataLabels: { enabled: true, allowOverlap: true, crop: false, overflow: "allow", padding: 0 },
    },
  },
  series: [
    ...segments.map((s) => ({
      type: "line",
      name: `${PROFIT}, piece ${s}`,
      data: rows.filter((d) => d[SEGMENT] === s).map((d) => [d[VOLUME], d[PROFIT]]),
    })),
    {
      type: "scatter",
      name: POINT,
      color: BRAND,
      zIndex: 5,
      data: keyPoints,
      dataLabels: { style: { color: t.ink, fontSize: "16px", fontWeight: "500", textOutline: `3px ${t.pageBg}` } },
    },
    {
      type: "scatter",
      name: "Formula",
      enableMouseTracking: false,
      marker: { enabled: false },
      data: formulaLabels,
      dataLabels: { style: { color: t.ink, fontSize: "19px", fontWeight: "400", fontStyle: "italic", textOutline: "none" } },
    },
  ],
});

// arrowheads on the positive ends of both axis lines
const ax = chart.plotLeft + originX;
const ay = chart.plotTop + originY;
const right = chart.plotLeft + chart.plotWidth;
const top = chart.plotTop;
chart.renderer
  .path(["M", right + 2, ay, "L", right - 16, ay - 8, "L", right - 16, ay + 8, "Z"])
  .attr({ fill: t.ink, zIndex: 6 })
  .add();
chart.renderer
  .path(["M", ax, top - 2, "L", ax - 8, top + 16, "L", ax + 8, top + 16, "Z"])
  .attr({ fill: t.ink, zIndex: 6 })
  .add();
