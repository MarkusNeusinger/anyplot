// anyplot.ai
// line-function-cartesian: Function Graph on a Cartesian Plane with Key Points and Asymptotes
// Library: echarts 6.1.0 | JavaScript 22.24.0
// Quality: pending | Created: 2026-12-24
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
const BRAND = t.palette[0]; // Imprint palette position 1, the one curve
const MUTED = window.ANYPLOT_THEME === "dark" ? "#A8A79F" : "#6B6A63"; // Imprint muted anchor, the asymptotes

// Constants: profit per home of a modular homebuilder, y = MARGIN − FIXED_COST/x − CONGESTION·x,
// where the fixed cost rises by SECOND_CREW_COST once more than SECOND_CREW_FROM homes a year are built
const MARGIN = 60; // thousand USD per home before fixed costs
const CONGESTION = 1; // thousand USD per home lost for every extra home on the yard
const FIXED_COST = 400; // thousand USD a year for the yard and the first crane crew
const SECOND_CREW_COST = 300; // thousand USD a year for the second crane crew
const SECOND_CREW_FROM = 30; // homes per year the first crew can build
const MAX_HOMES = 50; // right end of the plotted range
const VERTICAL_ASYMPTOTES = [0]; // fixed cost spread over no homes
const OBLIQUE_ASYMPTOTES = [{ slope: -CONGESTION, intercept: MARGIN }]; // fixed cost spread over many homes
const FORMULAS = [
  `y = ${MARGIN} − ${FIXED_COST}/x − x   for 0 < x ≤ ${SECOND_CREW_FROM}`,
  `y = ${MARGIN} − ${FIXED_COST + SECOND_CREW_COST}/x − x   for x > ${SECOND_CREW_FROM}`,
];

// Columns: set these to your data's column names
const SEGMENT = "Segment"; // role: segment
const HOMES = "Homes built per year"; // role: x
const PROFIT = "Profit per home (thousand USD)"; // role: y
const POINT = "Point"; // role: point

// Data: replace this block with your own records, one object per row
const data = (() => {
  const pieces = [
    { fixed: FIXED_COST, from: 0, to: SECOND_CREW_FROM, n: 600 },
    { fixed: FIXED_COST + SECOND_CREW_COST, from: SECOND_CREW_FROM, to: MAX_HOMES, n: 400 },
  ];
  const rows = [];
  pieces.forEach((piece, i) => {
    const f = (x) => MARGIN - piece.fixed / x - CONGESTION * x;
    const keys = new Map();
    const addKey = (x, name) => keys.set(x, keys.has(x) ? `${keys.get(x)} and ${name}` : name);
    // roots: CONGESTION·x² − MARGIN·x + fixed = 0; turning point where f'(x) = fixed/x² − CONGESTION = 0
    const disc = Math.sqrt(MARGIN * MARGIN - 4 * CONGESTION * piece.fixed);
    [(MARGIN - disc) / (2 * CONGESTION), (MARGIN + disc) / (2 * CONGESTION)]
      .filter((x) => x > piece.from && x < piece.to)
      .forEach((x) => addKey(x, "root"));
    const peak = Math.sqrt(piece.fixed / CONGESTION);
    if (peak > piece.from && peak < piece.to) addKey(peak, "maximum");
    if (i === 0) addKey(piece.to, "filled end"); // the first crew still builds the homes at the threshold
    if (i === 1) addKey(piece.from, "open end");
    const xs = Array.from({ length: piece.n }, (_, k) => piece.from + ((piece.to - piece.from) * (k + 1)) / piece.n);
    if (i === 1) xs.unshift(piece.from);
    if (i === 0) xs[xs.length - 1] = piece.to;
    xs.filter((x) => !keys.has(x)).forEach((x) => rows.push({ [SEGMENT]: i + 1, [HOMES]: x, [PROFIT]: f(x), [POINT]: null }));
    // a root lies on the axis by definition, without the rounding error of f(x)
    keys.forEach((name, x) => rows.push({ [SEGMENT]: i + 1, [HOMES]: x, [PROFIT]: /root/.test(name) ? 0 : f(x), [POINT]: name }));
  });
  return rows.sort((a, b) => a[SEGMENT] - b[SEGMENT] || a[HOMES] - b[HOMES]);
})();

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[SEGMENT] != null && d[HOMES] != null && d[PROFIT] != null);
const segments = [...new Set(rows.map((d) => d[SEGMENT]))];
const keyRows = rows.filter((d) => d[POINT] != null && d[POINT] !== "");
const fmt = (v) => {
  const r = Math.abs(v) >= 0.01 || v === 0 ? Number(v.toFixed(2)) : Number(v.toPrecision(2));
  return String(r).replace("-", "−");
};
const niceStep = (span) => {
  const p = 10 ** Math.floor(Math.log10(span / 6));
  return [1, 2, 5, 10].map((m) => m * p).find((s) => span / s <= 7);
};

// x range from the data; y range wide enough around the key points, rounded to the tick step
const xs = rows.map((d) => d[HOMES]);
const xMin = Math.min(0, ...xs);
const xMax = Math.max(0, ...xs);
const keyYs = (keyRows.length ? keyRows : rows).map((d) => d[PROFIT]);
const keySpan = Math.max(Math.max(...keyYs) - Math.min(...keyYs), 1);
const yStep = niceStep(3 * keySpan);
const yMin = Math.min(0, Math.floor((Math.min(...keyYs) - keySpan) / yStep) * yStep);
const yMax = Math.max(0, Math.ceil((Math.max(...keyYs) + keySpan) / yStep) * yStep);
const xStep = niceStep(xMax - xMin);
// tick positions strictly inside the plot area
const innerTicks = (lo, hi, step) => {
  const first = Math.ceil(lo / step - 1e-9);
  const last = Math.floor(hi / step + 1e-9);
  return Array.from({ length: Math.max(0, last - first + 1) }, (_, k) => (first + k) * step).filter((v) => v > lo + 1e-9 && v < hi - 1e-9);
};
const gridXs = innerTicks(xMin, xMax, xStep);
const gridYs = innerTicks(yMin, yMax, yStep);

// labels: a key point names itself and its coordinates, a jump end gives only its coordinates
const isEnd = (d) => /open end|filled end/.test(d[POINT]);
const labelFor = (d) => {
  const coords = `(${fmt(d[HOMES])}, ${fmt(d[PROFIT])})`;
  const names = d[POINT].split(" and ").filter((n) => !/end$/.test(n));
  if (!names.length) return coords;
  return `${names.length > 1 ? `${names.slice(0, -1).join(", ")} and ${names.at(-1)}` : names[0]} ${coords}`;
};
const placeLabel = (d) => {
  if (isEnd(d)) {
    // toward the other piece of the jump, away from the other end
    const other = keyRows.find((o) => o !== d && isEnd(o) && Math.abs(o[HOMES] - d[HOMES]) < 1e-9);
    const side = other && other[SEGMENT] > d[SEGMENT] ? "right" : "left";
    const up = !other || d[PROFIT] >= other[PROFIT];
    return { position: side, offset: [0, up ? -14 : 14] };
  }
  if (/maximum/.test(d[POINT])) return { position: "top", offset: [0, -6] };
  if (/minimum/.test(d[POINT])) return { position: "bottom", offset: [0, 6] };
  // roots and intercepts: on the side where the curve runs below the axis, above it
  const seg = rows.filter((r) => r[SEGMENT] === d[SEGMENT]);
  const i = seg.indexOf(d);
  const a = seg[Math.max(0, i - 1)];
  const b = seg[Math.min(seg.length - 1, i + 1)];
  const rising = b[PROFIT] - a[PROFIT] >= 0;
  return { position: rising ? "left" : "right", offset: [0, -18] };
};

const axisText = { color: t.inkSoft, fontSize: 15 };
const labelText = { color: t.ink, fontSize: 16, backgroundColor: t.pageBg, padding: [2, 4] };

const chart = echarts.init(document.getElementById("container"));
chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "line-function-cartesian · javascript · echarts · anyplot.ai",
    subtext: `Profit per home of a modular homebuilder; a second crane crew is hired above ${SECOND_CREW_FROM} homes a year`,
    left: "center",
    top: 18,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 600 },
    subtextStyle: { color: t.inkSoft, fontSize: 15 },
  },
  grid: { left: 80, right: 200, top: 110, bottom: 50 },
  xAxis: {
    type: "value",
    min: xMin,
    max: xMax,
    name: HOMES,
    nameLocation: "end",
    nameGap: 14,
    nameTextStyle: { color: t.ink, fontSize: 16, align: "left", verticalAlign: "middle" },
    axisLine: { onZero: false, symbol: ["none", "arrow"], symbolSize: [12, 18], lineStyle: { color: t.ink, width: 2 } },
    axisTick: { show: false },
    axisLabel: { ...axisText, margin: 10, formatter: (v) => (v === 0 ? "" : fmt(v)) },
    interval: xStep,
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    min: yMin,
    max: yMax,
    interval: yStep,
    name: PROFIT,
    nameLocation: "end",
    nameGap: 0,
    nameTextStyle: { color: t.ink, fontSize: 16, align: "left", verticalAlign: "top", padding: [2, 0, 0, 18] },
    axisLine: { onZero: false, symbol: ["none", "arrow"], symbolSize: [12, 18], lineStyle: { color: t.ink, width: 2 } },
    axisTick: { show: false },
    axisLabel: { ...axisText, margin: 10, formatter: (v) => fmt(v) },
    splitLine: { show: false },
  },
  series: [
    // grid: inner tick lines only, so no line runs along the outer edges of the plot area
    {
      type: "line",
      data: [],
      silent: true,
      z: 1,
      markLine: {
        silent: true,
        animation: false,
        symbol: "none",
        label: { show: false },
        lineStyle: { color: t.grid, width: 1, type: "solid" },
        data: [...gridXs.map((x) => ({ xAxis: x })), ...gridYs.map((y) => ({ yAxis: y }))],
      },
    },
    // each unbroken piece is its own line, never joined across the jump
    ...segments.map((s) => ({
      type: "line",
      name: `${PROFIT} ${s}`,
      data: rows.filter((d) => d[SEGMENT] === s).map((d) => [d[HOMES], d[PROFIT]]),
      showSymbol: false,
      clip: true,
      z: 3,
      lineStyle: { color: BRAND, width: 4 },
    })),
    // asymptotes: dashed, lighter than the curve; one that lies on an axis is the axis itself
    ...OBLIQUE_ASYMPTOTES.map((a) => ({
      type: "line",
      data: [xMin, xMax].map((x) => [x, a.intercept + a.slope * x]),
      showSymbol: false,
      clip: true,
      silent: true,
      z: 2,
      lineStyle: { color: MUTED, width: 2.5, type: [10, 8] },
    })),
    ...VERTICAL_ASYMPTOTES.filter((x) => x !== 0).map((x) => ({
      type: "line",
      data: [[x, yMin], [x, yMax]],
      showSymbol: false,
      silent: true,
      z: 2,
      lineStyle: { color: MUTED, width: 2.5, type: [10, 8] },
    })),
    // key points: filled markers on the curve, a ring with a page-colored center for the open end
    {
      type: "scatter",
      z: 5,
      data: keyRows.map((d) => ({
        value: [d[HOMES], d[PROFIT]],
        symbolSize: 16,
        itemStyle: /open end/.test(d[POINT])
          ? { color: t.pageBg, borderColor: BRAND, borderWidth: 3.5, opacity: 1 }
          : { color: BRAND, borderWidth: 0, opacity: 1 },
        label: { show: true, formatter: labelFor(d), distance: 10, ...labelText, ...placeLabel(d) },
      })),
    },
  ],
});

// asymptote equations next to their lines, the formula in the empty upper right of the plot area
const span = { x: xMax - xMin, y: yMax - yMin };
const at = (x, y) => chart.convertToPixel({ gridIndex: 0 }, [x, y]);
const equation = { fill: MUTED, fontSize: 16, fontStyle: "italic" };
const obliqueLabels = OBLIQUE_ASYMPTOTES.map((a) => {
  // where the line runs at 88 % of the plot height, or at its left end if it stays lower
  const yAt = yMin + 0.88 * span.y;
  const x = a.slope === 0 ? xMin + 0.05 * span.x : Math.min(xMax, Math.max(xMin, (yAt - a.intercept) / a.slope));
  const [px, py] = at(x, a.intercept + a.slope * x);
  const b = a.intercept === 0 ? "" : fmt(a.intercept);
  const m = a.slope === 0 ? "" : `${a.slope < 0 ? (b ? " − " : "−") : b ? " + " : ""}${Math.abs(a.slope) === 1 ? "" : fmt(Math.abs(a.slope))}x`;
  // to the right of the line, on the side it leaves free: above a falling line, below a rising one
  const below = a.slope > 0;
  return { type: "text", x: px + 12, y: py + (below ? 10 : -10), style: { ...equation, text: `y = ${b}${m}`, verticalAlign: below ? "top" : "bottom" } };
});
const verticalLabels = VERTICAL_ASYMPTOTES.map((x) => {
  const [px, py] = at(x, yMin + 0.06 * span.y);
  return { type: "text", x: px + 12, y: py, style: { ...equation, text: `x = ${fmt(x)}`, verticalAlign: "middle" } };
});
const [fx, fy] = at(xMax - 0.03 * span.x, yMax - 0.1 * span.y);
// ECharts keeps tick labels at the grid edge when an axis line sits on zero, so the whole axis moves there
const [zeroX, zeroY] = at(0, 0);
const [leftX, bottomY] = at(xMin, yMin);
chart.setOption({
  xAxis: { offset: zeroY - bottomY },
  yAxis: { offset: leftX - zeroX },
  graphic: [
    ...obliqueLabels,
    ...verticalLabels,
    {
      type: "text",
      x: fx,
      y: fy,
      style: { text: FORMULAS.join("\n"), fill: t.ink, fontSize: 18, lineHeight: 30, align: "right", verticalAlign: "top" },
    },
  ],
});
