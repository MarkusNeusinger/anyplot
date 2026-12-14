// anyplot.ai
// flamegraph-basic: Flame Graph for Performance Profiling
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const FUNCTION = "function"; // role: function
const STACK = "stack"; // role: stack
const SAMPLES = "samples"; // role: value

// Data: folded call-stack samples, one row per exact stack path, with the
// frame's own (exclusive) sample count — the standard folded-stack format
const data = [
  { [FUNCTION]: "main", [STACK]: "main", [SAMPLES]: 25 },
  { [FUNCTION]: "acceptConnections", [STACK]: "main;acceptConnections", [SAMPLES]: 15 },
  { [FUNCTION]: "tlsHandshake", [STACK]: "main;acceptConnections;tlsHandshake", [SAMPLES]: 8 },
  { [FUNCTION]: "certValidation", [STACK]: "main;acceptConnections;tlsHandshake;certValidation", [SAMPLES]: 12 },
  { [FUNCTION]: "cipherNegotiation", [STACK]: "main;acceptConnections;tlsHandshake;cipherNegotiation", [SAMPLES]: 10 },
  { [FUNCTION]: "parseHeaders", [STACK]: "main;acceptConnections;parseHeaders", [SAMPLES]: 45 },
  { [FUNCTION]: "readSocketBuffer", [STACK]: "main;acceptConnections;readSocketBuffer", [SAMPLES]: 10 },
  { [FUNCTION]: "parseFrameHeader", [STACK]: "main;acceptConnections;readSocketBuffer;parseFrameHeader", [SAMPLES]: 18 },
  { [FUNCTION]: "bufferAlloc", [STACK]: "main;acceptConnections;readSocketBuffer;bufferAlloc", [SAMPLES]: 14 },
  { [FUNCTION]: "routeRequest", [STACK]: "main;routeRequest", [SAMPLES]: 12 },
  { [FUNCTION]: "authMiddleware", [STACK]: "main;routeRequest;authMiddleware", [SAMPLES]: 20 },
  { [FUNCTION]: "verifyToken", [STACK]: "main;routeRequest;authMiddleware;verifyToken", [SAMPLES]: 35 },
  { [FUNCTION]: "loadUserSession", [STACK]: "main;routeRequest;authMiddleware;loadUserSession", [SAMPLES]: 28 },
  { [FUNCTION]: "rateLimitCheck", [STACK]: "main;routeRequest;rateLimitCheck", [SAMPLES]: 10 },
  { [FUNCTION]: "checkBucket", [STACK]: "main;routeRequest;rateLimitCheck;checkBucket", [SAMPLES]: 16 },
  { [FUNCTION]: "updateBucket", [STACK]: "main;routeRequest;rateLimitCheck;updateBucket", [SAMPLES]: 12 },
  { [FUNCTION]: "handleApi", [STACK]: "main;routeRequest;handleApi", [SAMPLES]: 8 },
  { [FUNCTION]: "validateInput", [STACK]: "main;routeRequest;handleApi;validateInput", [SAMPLES]: 10 },
  { [FUNCTION]: "schemaCheck", [STACK]: "main;routeRequest;handleApi;validateInput;schemaCheck", [SAMPLES]: 30 },
  { [FUNCTION]: "sanitizeFields", [STACK]: "main;routeRequest;handleApi;validateInput;sanitizeFields", [SAMPLES]: 22 },
  { [FUNCTION]: "queryDatabase", [STACK]: "main;routeRequest;handleApi;queryDatabase", [SAMPLES]: 6 },
  { [FUNCTION]: "acquireConnection", [STACK]: "main;routeRequest;handleApi;queryDatabase;acquireConnection", [SAMPLES]: 14 },
  { [FUNCTION]: "executeQuery", [STACK]: "main;routeRequest;handleApi;queryDatabase;executeQuery", [SAMPLES]: 20 },
  { [FUNCTION]: "planQuery", [STACK]: "main;routeRequest;handleApi;queryDatabase;executeQuery;planQuery", [SAMPLES]: 55 },
  { [FUNCTION]: "fetchRows", [STACK]: "main;routeRequest;handleApi;queryDatabase;executeQuery;fetchRows", [SAMPLES]: 40 },
  {
    [FUNCTION]: "deserializeRow",
    [STACK]: "main;routeRequest;handleApi;queryDatabase;executeQuery;fetchRows;deserializeRow",
    [SAMPLES]: 65,
  },
  {
    [FUNCTION]: "rowToObject",
    [STACK]: "main;routeRequest;handleApi;queryDatabase;executeQuery;fetchRows;rowToObject",
    [SAMPLES]: 48,
  },
  { [FUNCTION]: "parseResults", [STACK]: "main;routeRequest;handleApi;queryDatabase;parseResults", [SAMPLES]: 70 },
  { [FUNCTION]: "cacheLookup", [STACK]: "main;routeRequest;handleApi;cacheLookup", [SAMPLES]: 5 },
  { [FUNCTION]: "cacheHit", [STACK]: "main;routeRequest;handleApi;cacheLookup;cacheHit", [SAMPLES]: 18 },
  { [FUNCTION]: "cacheMiss", [STACK]: "main;routeRequest;handleApi;cacheLookup;cacheMiss", [SAMPLES]: 24 },
  { [FUNCTION]: "businessLogic", [STACK]: "main;routeRequest;handleApi;businessLogic", [SAMPLES]: 8 },
  { [FUNCTION]: "computeDiscounts", [STACK]: "main;routeRequest;handleApi;businessLogic;computeDiscounts", [SAMPLES]: 42 },
  { [FUNCTION]: "applyTaxRules", [STACK]: "main;routeRequest;handleApi;businessLogic;applyTaxRules", [SAMPLES]: 33 },
  { [FUNCTION]: "aggregateTotals", [STACK]: "main;routeRequest;handleApi;businessLogic;aggregateTotals", [SAMPLES]: 27 },
  { [FUNCTION]: "serializeResponse", [STACK]: "main;routeRequest;handleApi;serializeResponse", [SAMPLES]: 12 },
  { [FUNCTION]: "jsonEncode", [STACK]: "main;routeRequest;handleApi;serializeResponse;jsonEncode", [SAMPLES]: 38 },
  { [FUNCTION]: "compressGzip", [STACK]: "main;routeRequest;handleApi;serializeResponse;compressGzip", [SAMPLES]: 30 },
  { [FUNCTION]: "handleStatic", [STACK]: "main;routeRequest;handleStatic", [SAMPLES]: 6 },
  { [FUNCTION]: "readFile", [STACK]: "main;routeRequest;handleStatic;readFile", [SAMPLES]: 44 },
  { [FUNCTION]: "setCacheHeaders", [STACK]: "main;routeRequest;handleStatic;setCacheHeaders", [SAMPLES]: 9 },
  { [FUNCTION]: "backgroundJobs", [STACK]: "main;backgroundJobs", [SAMPLES]: 10 },
  { [FUNCTION]: "garbageCollect", [STACK]: "main;backgroundJobs;garbageCollect", [SAMPLES]: 20 },
  { [FUNCTION]: "markPhase", [STACK]: "main;backgroundJobs;garbageCollect;markPhase", [SAMPLES]: 32 },
  { [FUNCTION]: "sweepPhase", [STACK]: "main;backgroundJobs;garbageCollect;sweepPhase", [SAMPLES]: 28 },
  { [FUNCTION]: "logFlush", [STACK]: "main;backgroundJobs;logFlush", [SAMPLES]: 15 },
  { [FUNCTION]: "metricsExport", [STACK]: "main;backgroundJobs;metricsExport", [SAMPLES]: 5 },
  { [FUNCTION]: "pushToStatsd", [STACK]: "main;backgroundJobs;metricsExport;pushToStatsd", [SAMPLES]: 12 },
  { [FUNCTION]: "formatMetrics", [STACK]: "main;backgroundJobs;metricsExport;formatMetrics", [SAMPLES]: 10 },
  { [FUNCTION]: "logRequest", [STACK]: "main;logRequest", [SAMPLES]: 6 },
  { [FUNCTION]: "formatLogLine", [STACK]: "main;logRequest;formatLogLine", [SAMPLES]: 8 },
  { [FUNCTION]: "escapeChars", [STACK]: "main;logRequest;formatLogLine;escapeChars", [SAMPLES]: 11 },
  { [FUNCTION]: "writeToDisk", [STACK]: "main;logRequest;writeToDisk", [SAMPLES]: 7 },
  { [FUNCTION]: "flushDisk", [STACK]: "main;logRequest;writeToDisk;flushDisk", [SAMPLES]: 13 },
  { [FUNCTION]: "fsync", [STACK]: "main;logRequest;writeToDisk;fsync", [SAMPLES]: 9 },
];

// Plot: reads only data and the constants above

// --- Build the call tree: own time per node, then roll up totals -----------
const rootName = data[0][STACK].split(";")[0];
const root = { name: rootName, children: {}, own: 0 };
for (const d of data) {
  const parts = d[STACK].split(";");
  let node = root;
  for (let i = 1; i < parts.length; i++) {
    const name = parts[i];
    if (!node.children[name]) node.children[name] = { name, children: {}, own: 0 };
    node = node.children[name];
  }
  node.own += d[SAMPLES];
}

let maxDepth = 0;
const rollUp = (node, depth) => {
  maxDepth = Math.max(maxDepth, depth);
  const kids = Object.values(node.children);
  node.total = node.own + kids.reduce((sum, kid) => sum + rollUp(kid, depth + 1), 0);
  return node.total;
};
rollUp(root, 0);
const rootTotal = root.total;

// --- Flatten the tree into left-to-right stacked bars, one series per frame
// A stacked bar chart tiles series strictly by declaration order per row, so
// a depth-first walk reproduces the classic flame-graph layout. Any node that
// doesn't fully cover its own width in the row below it (self time, or a
// leaf ending before the deepest row) needs an invisible spacer series to
// keep every deeper row aligned under the correct parent.
const frames = [];

const padDown = (value, depth) => {
  if (depth > maxDepth) return;
  frames.push({ depth, value, name: null, real: false });
  padDown(value, depth + 1);
};

const walk = (node, depth) => {
  frames.push({ depth, value: node.total, name: node.name, real: true });
  const kids = Object.values(node.children).sort((a, b) => a.name.localeCompare(b.name));
  if (kids.length) {
    for (const kid of kids) walk(kid, depth + 1);
    if (node.own > 0) padDown(node.own, depth + 1);
  } else if (node.total > 0) {
    padDown(node.total, depth + 1);
  }
};
walk(root, 0);

// --- Color: conventional warm flame-graph palette, built from Imprint's ----
// warm-family anchors only (amber -> ochre -> matte-red). The spec calls for
// yellows/oranges/reds by domain convention (Brendan Gregg's original flame
// graph aesthetic), which is the semantic-exception case in the style guide
// — so frames don't follow the usual "first series is brand green" rule.
const warmStops = [t.amber, t.palette[3], t.palette[4]];
const hash = (str) => {
  let h = 0;
  for (let i = 0; i < str.length; i++) h = (h * 31 + str.charCodeAt(i)) >>> 0;
  return (h % 1000) / 1000;
};
// The shade comes from the frame name alone, so no frame reads as a hot path:
// the same name always lands on the same spot of the amber -> ochre -> red ramp.
const warmColor = (name) => {
  const f = hash(name);
  const color = Highcharts.color;
  return f < 0.5
    ? color(warmStops[0]).tweenTo(color(warmStops[1]), f * 2)
    : color(warmStops[1]).tweenTo(color(warmStops[2]), (f - 0.5) * 2);
};
// In-bar label ink follows the fill: whichever of the dark and light page inks
// has the higher WCAG contrast against the frame color.
const luminance = (css) => {
  const [r, g, b] = Highcharts.color(css)
    .rgba.slice(0, 3)
    .map((v) => {
      const c = v / 255;
      return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
    });
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
};
const labelInk = (fill) => {
  const L = luminance(fill);
  return (L + 0.05) / (luminance("#1A1A17") + 0.05) >= (luminance("#FAF8F1") + 0.05) / (L + 0.05) ? "#1A1A17" : "#FAF8F1";
};

const categories = Array.from({ length: maxDepth + 1 }, (_, i) => (i === 0 ? "Depth 0 · root" : `Depth ${i}`));

const series = frames.map((frame) => {
  const values = new Array(categories.length).fill(null);
  values[frame.depth] = frame.value;
  const widthFraction = frame.value / rootTotal;
  const fill = frame.real ? warmColor(frame.name) : "transparent";
  return {
    type: "bar",
    name: frame.real ? frame.name : undefined,
    data: values,
    stack: "flame",
    color: fill,
    borderWidth: frame.real ? 1 : 0,
    borderColor: t.pageBg,
    enableMouseTracking: frame.real,
    showInLegend: false,
    // Ink follows the fill, not the theme: the label only shows once the
    // post-render fit check below confirms it sits inside the warm fill,
    // which is the same in both themes.
    dataLabels: {
      enabled: frame.real && widthFraction > 0.02,
      inside: true,
      align: "center",
      verticalAlign: "middle",
      format: frame.name,
      style: { color: frame.real ? labelInk(fill) : t.ink, fontSize: "13px", fontWeight: "500", textOutline: "none" },
    },
  };
});

// Highcharts doesn't hide inside bar/column labels that are wider than their
// own point box — it lets them overflow into whatever sits next door. Measure
// each label against its bar's real rendered box after every render and hide
// any label that doesn't fit, so it never bleeds past the warm fill it
// depends on for contrast.
// `type: "bar"` charts render inverted: each point's SVG rect keeps its
// pre-rotation local coordinates, so `getBBox().width` is the constant row
// thickness and the bar's actual on-screen length is `getBBox().height`.
const FIT_PADDING = 12;
function hideOverflowingLabels() {
  for (const s of this.series) {
    for (const point of s.points) {
      if (!point.dataLabel || !point.graphic) continue;
      const fits = point.dataLabel.getBBox().width + FIT_PADDING <= point.graphic.getBBox().height;
      point.dataLabel.attr({ visibility: fits ? "inherit" : "hidden" });
    }
  }
}

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "bar",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    events: { render: hideOverflowingLabels },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "flamegraph-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: "CPU profile of a request-handling call stack — bar width is share of total samples",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    categories,
    reversed: false,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    title: { text: "Call stack depth", style: { color: t.inkSoft, fontSize: "16px" } },
  },
  yAxis: { visible: false, min: 0, max: rootTotal, reversed: true, startOnTick: false, endOnTick: false },
  legend: { enabled: false },
  plotOptions: {
    series: { animation: false, stacking: "normal", pointPadding: 0.02, groupPadding: 0, borderRadius: 0 },
  },
  tooltip: {
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    style: { color: t.ink, fontSize: "14px" },
    formatter() {
      const pct = ((this.y / rootTotal) * 100).toFixed(1);
      return `<b>${this.series.name}</b><br/>${this.y.toLocaleString()} ${SAMPLES} (${pct}%)`;
    },
  },
  series,
});
