// anyplot.ai
// curve-hype-maturity: Technology Hype Curve with Maturity Phases
// Library: highcharts 13.1.1 | JavaScript 22.24.0
// Quality: pending | Created: 2026-12-25
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
const MUTED = t.theme === "light" ? "#6B6A63" : "#A8A79F";

// Constants
const YEAR_CLASSES = ["Under 2 years", "2 to 5 years", "5 to 10 years", "Over 10 years"];
const CLASS_SYMBOLS = ["circle", "square", "diamond", "triangle"];
const PHASES = ["Trigger", "Peak", "Trough", "Recovery", "Plateau"];
const PHASE_LIMITS = [0.12, 0.29, 0.47, 0.72];
// the hype curve: a narrow bell for the peak on top of a slow logistic rise to the plateau
const expectation = (x) => 0.03 + 0.8 * Math.exp(-(((x - 0.2) / 0.065) ** 2)) + 0.4 / (1 + Math.exp(-(x - 0.6) / 0.075));

// Columns: set these to your data's column names
const TECHNOLOGY = "Technology";  // role: technology
const POSITION = "Position along the curve";  // role: position
const YEARS = "Years to plateau";  // role: years_to_plateau

// Data: replace this block with your own records, one object per row
const data = [
  { [TECHNOLOGY]: "Neuromorphic processors", [POSITION]: 0.04, [YEARS]: "Over 10 years" },
  { [TECHNOLOGY]: "Quantum error correction", [POSITION]: 0.085, [YEARS]: "Over 10 years" },
  { [TECHNOLOGY]: "Autonomous coding agents", [POSITION]: 0.15, [YEARS]: "2 to 5 years" },
  { [TECHNOLOGY]: "AI code review", [POSITION]: 0.185, [YEARS]: "2 to 5 years" },
  { [TECHNOLOGY]: "Vector databases", [POSITION]: 0.225, [YEARS]: "Under 2 years" },
  { [TECHNOLOGY]: "Server-side WebAssembly", [POSITION]: 0.26, [YEARS]: "5 to 10 years" },
  { [TECHNOLOGY]: "Low-code platforms", [POSITION]: 0.32, [YEARS]: "2 to 5 years" },
  { [TECHNOLOGY]: "Serverless edge functions", [POSITION]: 0.38, [YEARS]: "2 to 5 years" },
  { [TECHNOLOGY]: "Homomorphic encryption", [POSITION]: 0.44, [YEARS]: "Over 10 years" },
  { [TECHNOLOGY]: "Post-quantum cryptography", [POSITION]: 0.52, [YEARS]: "5 to 10 years" },
  { [TECHNOLOGY]: "Platform engineering", [POSITION]: 0.6, [YEARS]: "Under 2 years" },
  { [TECHNOLOGY]: "Memory-safe system languages", [POSITION]: 0.67, [YEARS]: "2 to 5 years" },
  { [TECHNOLOGY]: "Container orchestration", [POSITION]: 0.78, [YEARS]: "Under 2 years" },
  { [TECHNOLOGY]: "Infrastructure as code", [POSITION]: 0.86, [YEARS]: "Under 2 years" },
  { [TECHNOLOGY]: "Continuous delivery", [POSITION]: 0.94, [YEARS]: "Under 2 years" },
];

// Plot: reads only data and the constants above
// the color at v (0..1) along [position, hex] stops, blended linearly in sRGB
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};

// classes keep their ramp step whatever the data holds; an unknown class gets the muted anchor
const extraClasses = [...new Set(data.map((d) => d[YEARS]))].filter((c) => c != null && !YEAR_CLASSES.includes(c));
const classes = [...YEAR_CLASSES, ...extraClasses];
const classColor = (i) => (i < YEAR_CLASSES.length ? rampAt(t.seqMarks, i / (YEAR_CLASSES.length - 1)) : MUTED);

// the curve and the axis ranges
const curve = Array.from({ length: 401 }, (_, i) => [i / 400, expectation(i / 400)]);
const peakY = Math.max(...curve.map((p) => p[1]));
const [yMin, yMax] = [-0.1 * peakY, 1.1 * peakY];

// fixed margins, so data and pixels convert without a rendered chart
const { width: W, height: H } = window.ANYPLOT_SIZE;
const M = { top: 118, right: 40, bottom: 104, left: 70 };
const plotW = W - M.left - M.right;
const plotH = H - M.top - M.bottom;
const toPx = (x, y) => [x * plotW, ((yMax - y) / (yMax - yMin)) * plotH];
const curvePx = curve.map(([x, y]) => toPx(x, y));

// one marker per technology with a position, centered on the curve
const MARKER_R = 10;
const LABEL_FONT = 15;
const LABEL_H = 20;
const LEADER_GAP = 9; // a letter's width: a leader stops this far before its name
// real text widths in the chart's own font place the text and end its leader; the wider box estimate keeps the search room
const measure = document.createElement("canvas").getContext("2d");
measure.font = `${LABEL_FONT}px ${getComputedStyle(document.getElementById("container")).fontFamily}`;
const points = data
  .filter((d) => Number.isFinite(d[POSITION]))
  .map((d) => {
    const x = d[POSITION];
    const [px, py] = toPx(x, expectation(x));
    const slope = (expectation(x + 0.005) - expectation(x - 0.005)) / 0.01;
    const name = d[TECHNOLOGY] == null ? "" : String(d[TECHNOLOGY]);
    return { d, x, px, py, slope, name, w: name.length * LABEL_FONT * 0.54 + 6, tw: measure.measureText(name).width };
  });

// the note sits in the lower right corner and keeps its box free of labels
const NOTE = "Positions are illustrative assessments";
const noteBox = { l: plotW - NOTE.length * 13 * 0.54 - 20, r: plotW, t: plotH - 34, b: plotH };

// label placement: try positions around each marker, nearest first, and keep the first that is free
const hits = (a, b, pad) => a.l < b.r + pad && b.l < a.r + pad && a.t < b.b + pad && b.t < a.b + pad;
const segHit = (p1, p2, p3, p4) => {
  const cross = (a, b, c) => (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]);
  return cross(p1, p2, p3) * cross(p1, p2, p4) < 0 && cross(p3, p4, p1) * cross(p3, p4, p2) < 0;
};
const segNear = (a, b, c, r) => {
  const [dx, dy] = [b[0] - a[0], b[1] - a[1]];
  const s = Math.max(0, Math.min(1, ((c[0] - a[0]) * dx + (c[1] - a[1]) * dy) / (dx * dx + dy * dy || 1)));
  return Math.hypot(a[0] + s * dx - c[0], a[1] + s * dy - c[1]) < r;
};
const placed = [];
const leaders = [];
for (const p of points) {
  // the second-last marker along the curve sits between two neighbours and takes its label centered below
  if (p === [...points].sort((a, b) => a.x - b.x).at(-2)) {
    const t0 = p.py + MARKER_R + 6;
    const box = { l: p.px - p.w / 2, r: p.px + p.w / 2, t: t0, b: t0 + LABEL_H };
    placed.push(box);
    p.label = { x: -p.tw / 2, y: box.t - p.py };
    continue;
  }
  const steep = Math.abs(p.slope) > 1.5;
  const side = p.slope > 0 ? -1 : 1;
  const angles = steep
    ? [0, -25, 25, -50, 50, -75, 75].map((a) => (side < 0 ? 180 - a : a))
    : [-90, -60, -120, -30, -150, 0, 180, 90, 60, 120];
  let best = null;
  for (const r of [MARKER_R + 8, 46, 78, 112, 150, 195]) {
    for (const a of angles) {
      const [cx, cy] = [p.px + r * Math.cos((a * Math.PI) / 180), p.py + r * Math.sin((a * Math.PI) / 180)];
      const cos = Math.cos((a * Math.PI) / 180);
      const align = cos > 0.35 ? "left" : cos < -0.35 ? "right" : "center";
      const l = align === "left" ? cx : align === "right" ? cx - p.w : cx - p.w / 2;
      const vy = Math.sin((a * Math.PI) / 180);
      const top = align !== "center" ? cy - LABEL_H / 2 : vy < 0 ? cy - LABEL_H : cy;
      const box = { l, r: l + p.w, t: top, b: top + LABEL_H };
      const end = [align === "left" ? box.l : align === "right" ? box.r : cx, align !== "center" ? cy : vy < 0 ? box.b : box.t];
      const start = [p.px + (MARKER_R + 2) * Math.cos((a * Math.PI) / 180), p.py + (MARKER_R + 2) * Math.sin((a * Math.PI) / 180)];
      const free =
        box.l > 4 && box.r < plotW - 4 && box.t > 4 && box.b < plotH - 4 &&
        !hits(box, noteBox, 4) &&
        placed.every((q) => !hits(box, q, 5)) &&
        points.every((q) => !hits(box, { l: q.px - MARKER_R, r: q.px + MARKER_R, t: q.py - MARKER_R, b: q.py + MARKER_R }, 4)) &&
        curvePx.every(([cxp, cyp]) => !hits(box, { l: cxp, r: cxp, t: cyp, b: cyp }, 5)) &&
        (r < 40 ||
          (leaders.every(([s, e]) => !segHit(start, end, s, e)) &&
            points.every((q) => q === p || !segNear(start, end, [q.px, q.py], MARKER_R + 4))));
      if (free) {
        const len = Math.hypot(end[0] - start[0], end[1] - start[1]) || 1;
        const stop = [end[0] - ((end[0] - start[0]) / len) * LEADER_GAP, end[1] - ((end[1] - start[1]) / len) * LEADER_GAP];
        best = { box, align, start, end, stop, leader: r >= 40 };
        break;
      }
    }
    if (best) break;
  }
  if (!best) {
    const l = p.px + MARKER_R + 6;
    best = { box: { l, r: l + p.w, t: p.py - LABEL_H / 2, b: p.py + LABEL_H / 2 }, leader: false };
  }
  placed.push(best.box);
  if (best.leader) {
    leaders.push([best.start, best.end]);
    p.leader = [best.start, best.stop];
  }
  const textL = best.align === "right" ? best.box.r - p.tw : best.align === "center" ? (best.box.l + best.box.r) / 2 - p.tw / 2 : best.box.l;
  p.label = { x: textL - p.px, y: best.box.t - p.py };
}

// pixels back to data units for the leader line series
const toData = ([px, py]) => [px / plotW, yMax - (py / plotH) * (yMax - yMin)];
const leaderData = (cls) =>
  points.filter((p) => p.d[YEARS] === cls && p.leader).flatMap((p) => [toData(p.leader[0]), toData(p.leader[1]), null]);
const phaseCenters = [0, ...PHASE_LIMITS, 1].slice(0, -1).map((lo, i) => (lo + [...PHASE_LIMITS, 1][i]) / 2);

const chart = Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    marginTop: M.top,
    marginRight: M.right,
    marginBottom: M.bottom,
    marginLeft: M.left,
  },
  credits: { enabled: false },
  title: {
    text: "Computing Hype Curve · curve-hype-maturity · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "18px", fontWeight: "600" },
  },
  legend: {
    title: { text: YEARS, style: { color: t.ink, fontSize: "15px", fontWeight: "600" } },
    layout: "horizontal",
    align: "center",
    verticalAlign: "top",
    y: 0,
    itemStyle: { color: t.inkSoft, fontSize: "15px", fontWeight: "normal" },
    itemHoverStyle: { color: t.ink },
    symbolWidth: 22,
    itemDistance: 34,
  },
  tooltip: {
    backgroundColor: t.elevatedBg,
    style: { color: t.ink, fontSize: "14px" },
    formatter: function () {
      return `<b>${this.point.name}</b><br/>${YEARS}: ${this.series.name}`;
    },
  },
  xAxis: {
    min: 0,
    max: 1,
    startOnTick: false,
    endOnTick: false,
    tickPositions: phaseCenters,
    tickLength: 0,
    gridLineWidth: 0,
    lineColor: t.inkSoft,
    lineWidth: 1.5,
    labels: {
      formatter: function () {
        return PHASES[phaseCenters.indexOf(this.value)];
      },
      style: { color: t.inkSoft, fontSize: "16px" },
      y: 26,
    },
    title: { text: "Time", margin: 18, style: { color: t.inkSoft, fontSize: "17px" } },
    plotLines: PHASE_LIMITS.map((v) => ({ value: v, color: MUTED, width: 1.2, zIndex: 0 })),
  },
  yAxis: {
    min: yMin,
    max: yMax,
    startOnTick: false,
    endOnTick: false,
    tickPositions: [],
    gridLineWidth: 0,
    lineColor: t.inkSoft,
    lineWidth: 1.5,
    labels: { enabled: false },
    title: { text: "Expectations", margin: 18, style: { color: t.inkSoft, fontSize: "17px" } },
  },
  plotOptions: {
    series: { animation: false },
    scatter: {
      marker: { radius: MARKER_R, lineColor: t.pageBg, lineWidth: 2 },
      dataLabels: {
        enabled: true,
        allowOverlap: true,
        crop: false,
        overflow: "allow",
        align: "left",
        verticalAlign: "top",
        padding: 0,
        format: "{point.name}",
        style: { color: t.ink, fontSize: `${LABEL_FONT}px`, fontWeight: "normal", textOutline: "none" },
      },
    },
  },
  series: [
    {
      type: "line",
      name: "Expectations curve",
      data: curve,
      color: t.ink,
      lineWidth: 3.5,
      marker: { enabled: false },
      enableMouseTracking: false,
      showInLegend: false,
      zIndex: 1,
    },
    ...classes.flatMap((c, i) => [{
      type: "scatter",
      name: c,
      color: classColor(i),
      marker: { symbol: CLASS_SYMBOLS[i % CLASS_SYMBOLS.length] },
      zIndex: 3,
      data: points
        .filter((p) => p.d[YEARS] === c)
        .map((p) => ({ x: p.x, y: expectation(p.x), name: p.name, dataLabels: { x: p.label.x, y: p.label.y } })),
    },
    {
      // the leader lines of this class follow its legend toggle
      type: "line",
      name: `${c} leaders`,
      linkedTo: ":previous",
      data: leaderData(c),
      color: MUTED,
      lineWidth: 1.2,
      marker: { enabled: false },
      enableMouseTracking: false,
      cropThreshold: Infinity,
      zIndex: 2,
    }]),
  ],
});

// the note, inside the plot area in its free corner
chart.renderer
  .text(NOTE, chart.plotLeft + chart.plotWidth - 10, chart.plotTop + chart.plotHeight - 14)
  .attr({ align: "right" })
  .css({ color: t.inkSoft, fontSize: "13px", fontStyle: "italic" })
  .add();
