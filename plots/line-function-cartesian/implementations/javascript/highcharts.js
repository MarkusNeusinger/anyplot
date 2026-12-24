// anyplot.ai
// line-function-cartesian: Function Graph on a Cartesian Plane with Key Points and Asymptotes
// Library: highcharts 13.1.1 | JavaScript 22.24.0
// Quality: pending | Created: 2026-12-24
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
const BRAND = t.palette[0];

// Constants: f(x) = CAP − x² for x < JUMP and LIMIT − DROP·e^(JUMP − x) from JUMP on;
// the second piece levels off at the horizontal asymptote y = LIMIT
const CAP = 2; // height of the parabola's top
const JUMP = 1; // x where the rule changes
const LIMIT = 3; // horizontal asymptote of the second piece
const DROP = 4; // size of the exponential term
const X_MIN = -2.7; // shown range
const X_MAX = 5.7;
const Y_MIN = -5.5; // between ticks, so no grid line lies on the plot edge
const Y_MAX = 4.5;
const HIDDEN_TICKS = [0, CAP, LIMIT]; // y tick labels that a key point or the asymptote's equation already marks
// the names of the spec's key points, as they appear in the point column
const ROOT = "root";
const Y_INTERCEPT = "y-intercept";
const MAXIMUM = "local maximum";
const OPEN_END = "open end";
const FILLED_END = "filled end";

// Columns: set these to your data's column names
const SEGMENT = "Segment"; // role: segment
const X = "x"; // role: x
const Y = "y"; // role: y
const POINT = "Point"; // role: point

// Data: replace this block with your own records, one object per row
// the key points of each piece follow from its formula: roots, vertex and y-intercept
const pieces = [
  {
    segment: 1,
    from: X_MIN,
    to: JUMP,
    f: (x) => CAP - x * x,
    roots: [-Math.sqrt(CAP), Math.sqrt(CAP)],
    vertex: 0, // f'(x) = −2x = 0
    ends: [[JUMP, OPEN_END]],
  },
  {
    segment: 2,
    from: JUMP,
    to: X_MAX,
    f: (x) => LIMIT - DROP * Math.exp(JUMP - x),
    roots: [JUMP + Math.log(DROP / LIMIT)], // LIMIT = DROP·e^(JUMP − x)
    vertex: null, // strictly increasing
    ends: [[JUMP, FILLED_END]],
  },
];
const SAMPLES = 400;
const data = pieces.flatMap((piece) => {
  const keys = [
    ...piece.roots.filter((x) => x >= piece.from && x <= piece.to).map((x) => [x, ROOT]),
    ...(piece.vertex != null && piece.vertex > piece.from && piece.vertex < piece.to ? [[piece.vertex, MAXIMUM]] : []),
    ...(piece.from <= 0 && piece.to >= 0 ? [[0, Y_INTERCEPT]] : []),
    ...piece.ends,
  ].reduce((names, [x, name]) => names.set(x, names.has(x) ? `${names.get(x)}, ${name}` : name), new Map());
  const grid = Array.from({ length: SAMPLES }, (_, i) => piece.from + ((piece.to - piece.from) * i) / (SAMPLES - 1));
  return [...new Set([...grid, ...keys.keys()])]
    .sort((a, b) => a - b)
    .map((x) => ({
      [SEGMENT]: piece.segment,
      [X]: x,
      // a root is zero by definition; the formula would leave a rounding error of about 1e−15
      [Y]: keys.get(x)?.includes(ROOT) ? 0 : piece.f(x),
      [POINT]: keys.get(x) ?? null,
    }));
});

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[X] != null && d[Y] != null);
const segments = [...new Set(rows.map((d) => d[SEGMENT]))];
const [xMin, xMax, yMin, yMax] = [X_MIN, X_MAX, Y_MIN, Y_MAX];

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
const yTickFormat = function () {
  return HIDDEN_TICKS.includes(Math.round(this.value * 1e6) / 1e6) ? "" : fmt(this.value);
};

// each key point's label goes to the side the curve leaves free: up-left of a rising root,
// up-right of a falling point or an open end, below-right of a filled end; a maximum on the y-axis
// takes the right, so the label stays clear of the axis line
const keyPoints = rows
  .map((d, i) => ({ d, i }))
  .filter(({ d }) => d[POINT] != null && d[POINT] !== "")
  .map(({ d, i }) => {
    const prev = rows[i - 1]?.[SEGMENT] === d[SEGMENT] ? rows[i - 1] : d;
    const next = rows[i + 1]?.[SEGMENT] === d[SEGMENT] ? rows[i + 1] : d;
    const slope = (next[Y] - prev[Y]) / (next[X] - prev[X] || 1);
    const names = String(d[POINT]).split(/,\s*/);
    const ends = [OPEN_END, FILLED_END];
    const isEnd = names.some((n) => ends.includes(n));
    const shown = names.filter((n) => !ends.includes(n)).join(" and ");
    const text = `${shown ? `${shown} ` : ""}(${fmt(d[X])}, ${fmt(d[Y])})`;
    let side;
    if (names.includes(MAXIMUM)) side = { align: "left", verticalAlign: "bottom", x: 18, y: -10 };
    else if (names.includes(FILLED_END)) side = { align: "left", verticalAlign: "top", x: 14, y: 10 };
    else if (slope > 0 && names.includes(ROOT)) side = { align: "right", verticalAlign: "bottom", x: -12, y: -8 };
    else side = { align: "left", verticalAlign: "bottom", x: 14, y: -10 };
    const hollow = names.includes(OPEN_END);
    return {
      x: d[X],
      y: d[Y],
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

// one formula per piece, printed beside its piece on the side the curve leaves free
const pieceFormulas = [`f(x) = ${CAP} − x<sup>2</sup>,  x < ${JUMP}`, `f(x) = ${LIMIT} − ${DROP}e<sup>${JUMP} − x</sup>,  x ≥ ${JUMP}`];
const formulaLabels = segments.map((s, k) => {
  const piece = rows.filter((d) => d[SEGMENT] === s);
  const mid = piece[Math.floor(piece.length / 2)];
  return {
    x: mid[X],
    y: mid[Y],
    dataLabels:
      k === 0
        ? { useHTML: true, format: pieceFormulas[k], align: "right", verticalAlign: "bottom", x: -14, y: -10 }
        : { useHTML: true, format: pieceFormulas[k], align: "left", verticalAlign: "top", x: 14, y: 30 },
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
  tooltip: { valueDecimals: 2, headerFormat: "", pointFormat: "x = {point.x:.2f}, y = {point.y:.2f}" },
  xAxis: {
    ...axisStyle,
    min: xMin,
    max: xMax,
    offset: -(plotH - originY),
    labels: { formatter: tickFormat, style: { color: t.inkSoft, fontSize: "15px" } },
    title: {
      text: X,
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
      formatter: yTickFormat,
      align: "right",
      x: -18,
      reserveSpace: false,
      style: { color: t.inkSoft, fontSize: "15px", textOverflow: "none", whiteSpace: "nowrap" },
    },
    title: {
      text: Y,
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
      name: `${Y}, piece ${s}`,
      data: rows.filter((d) => d[SEGMENT] === s).map((d) => [d[X], d[Y]]),
    })),
    {
      type: "line",
      name: `asymptote y = ${LIMIT}`,
      enableMouseTracking: false,
      color: t.inkSoft,
      lineWidth: 2.5,
      dashStyle: "Dash",
      zIndex: 1,
      data: [[xMin, LIMIT], [xMax, LIMIT]],
    },
    {
      type: "scatter",
      name: "Asymptote equation",
      enableMouseTracking: false,
      marker: { enabled: false },
      data: [{ x: xMax - 1.2, y: LIMIT, dataLabels: { format: `y = ${LIMIT}`, align: "center", verticalAlign: "bottom", x: 0, y: -8 } }],
      dataLabels: { style: { color: t.inkSoft, fontSize: "19px", fontWeight: "500", textOutline: `3px ${t.pageBg}` } },
    },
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
