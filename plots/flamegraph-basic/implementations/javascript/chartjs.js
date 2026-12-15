// anyplot.ai
// flamegraph-basic: Flame Graph for Performance Profiling
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const FUNCTION = "Function";  // role: function
const STACK = "Stack";  // role: stack
const SAMPLES = "Self samples";  // role: value

// Data: simulated CPU profile of a web API request handler, one row per frame
const data = [
  { [FUNCTION]: "main", [STACK]: "main", [SAMPLES]: 1 },
  { [FUNCTION]: "runServer", [STACK]: "main;runServer", [SAMPLES]: 2 },
  { [FUNCTION]: "handleRequest", [STACK]: "main;runServer;handleRequest", [SAMPLES]: 4 },
  { [FUNCTION]: "parseHeaders", [STACK]: "main;runServer;handleRequest;parseHeaders", [SAMPLES]: 3 },
  { [FUNCTION]: "decodeUtf8", [STACK]: "main;runServer;handleRequest;parseHeaders;decodeUtf8", [SAMPLES]: 12 },
  { [FUNCTION]: "lowercaseKeys", [STACK]: "main;runServer;handleRequest;parseHeaders;lowercaseKeys", [SAMPLES]: 8 },
  { [FUNCTION]: "splitCookies", [STACK]: "main;runServer;handleRequest;parseHeaders;splitCookies", [SAMPLES]: 6 },
  { [FUNCTION]: "routeRequest", [STACK]: "main;runServer;handleRequest;routeRequest", [SAMPLES]: 2 },
  { [FUNCTION]: "authMiddleware", [STACK]: "main;runServer;handleRequest;routeRequest;authMiddleware", [SAMPLES]: 3 },
  { [FUNCTION]: "verifyToken", [STACK]: "main;runServer;handleRequest;routeRequest;authMiddleware;verifyToken", [SAMPLES]: 4 },
  { [FUNCTION]: "parseJwt", [STACK]: "main;runServer;handleRequest;routeRequest;authMiddleware;verifyToken;parseJwt", [SAMPLES]: 8 },
  { [FUNCTION]: "validateSig", [STACK]: "main;runServer;handleRequest;routeRequest;authMiddleware;verifyToken;validateSig", [SAMPLES]: 14 },
  { [FUNCTION]: "loadUser", [STACK]: "main;runServer;handleRequest;routeRequest;authMiddleware;loadUser", [SAMPLES]: 3 },
  { [FUNCTION]: "cacheGet", [STACK]: "main;runServer;handleRequest;routeRequest;authMiddleware;loadUser;cacheGet", [SAMPLES]: 4 },
  { [FUNCTION]: "dbFetch", [STACK]: "main;runServer;handleRequest;routeRequest;authMiddleware;loadUser;dbFetch", [SAMPLES]: 22 },
  { [FUNCTION]: "rateLimitCheck", [STACK]: "main;runServer;handleRequest;routeRequest;rateLimitCheck", [SAMPLES]: 2 },
  { [FUNCTION]: "bucketLookup", [STACK]: "main;runServer;handleRequest;routeRequest;rateLimitCheck;bucketLookup", [SAMPLES]: 6 },
  { [FUNCTION]: "bucketUpdate", [STACK]: "main;runServer;handleRequest;routeRequest;rateLimitCheck;bucketUpdate", [SAMPLES]: 8 },
  { [FUNCTION]: "dispatchHandler", [STACK]: "main;runServer;handleRequest;routeRequest;dispatchHandler", [SAMPLES]: 4 },
  { [FUNCTION]: "queryDB", [STACK]: "main;runServer;handleRequest;routeRequest;dispatchHandler;queryDB", [SAMPLES]: 5 },
  { [FUNCTION]: "openConn", [STACK]: "main;runServer;handleRequest;routeRequest;dispatchHandler;queryDB;openConn", [SAMPLES]: 10 },
  { [FUNCTION]: "executeQuery", [STACK]: "main;runServer;handleRequest;routeRequest;dispatchHandler;queryDB;executeQuery", [SAMPLES]: 92 },
  { [FUNCTION]: "parseRows", [STACK]: "main;runServer;handleRequest;routeRequest;dispatchHandler;queryDB;parseRows", [SAMPLES]: 18 },
  { [FUNCTION]: "closeConn", [STACK]: "main;runServer;handleRequest;routeRequest;dispatchHandler;queryDB;closeConn", [SAMPLES]: 6 },
  { [FUNCTION]: "renderTemplate", [STACK]: "main;runServer;handleRequest;routeRequest;dispatchHandler;renderTemplate", [SAMPLES]: 3 },
  { [FUNCTION]: "loadTemplate", [STACK]: "main;runServer;handleRequest;routeRequest;dispatchHandler;renderTemplate;loadTemplate", [SAMPLES]: 10 },
  { [FUNCTION]: "compileTemplate", [STACK]: "main;runServer;handleRequest;routeRequest;dispatchHandler;renderTemplate;compileTemplate", [SAMPLES]: 28 },
  { [FUNCTION]: "renderHTML", [STACK]: "main;runServer;handleRequest;routeRequest;dispatchHandler;renderTemplate;renderHTML", [SAMPLES]: 24 },
  { [FUNCTION]: "escapeHTML", [STACK]: "main;runServer;handleRequest;routeRequest;dispatchHandler;renderTemplate;escapeHTML", [SAMPLES]: 12 },
  { [FUNCTION]: "serialize", [STACK]: "main;runServer;handleRequest;routeRequest;dispatchHandler;serialize", [SAMPLES]: 4 },
  { [FUNCTION]: "jsonStringify", [STACK]: "main;runServer;handleRequest;routeRequest;dispatchHandler;serialize;jsonStringify", [SAMPLES]: 16 },
  { [FUNCTION]: "gzipCompress", [STACK]: "main;runServer;handleRequest;routeRequest;dispatchHandler;serialize;gzipCompress", [SAMPLES]: 22 },
  { [FUNCTION]: "writeResponse", [STACK]: "main;runServer;handleRequest;writeResponse", [SAMPLES]: 3 },
  { [FUNCTION]: "setHeaders", [STACK]: "main;runServer;handleRequest;writeResponse;setHeaders", [SAMPLES]: 6 },
  { [FUNCTION]: "flushBuffer", [STACK]: "main;runServer;handleRequest;writeResponse;flushBuffer", [SAMPLES]: 14 },
  { [FUNCTION]: "gcMinor", [STACK]: "main;runServer;gcMinor", [SAMPLES]: 6 },
  { [FUNCTION]: "markRefs", [STACK]: "main;runServer;gcMinor;markRefs", [SAMPLES]: 10 },
  { [FUNCTION]: "sweepHeap", [STACK]: "main;runServer;gcMinor;sweepHeap", [SAMPLES]: 14 },
  { [FUNCTION]: "logRequest", [STACK]: "main;runServer;logRequest", [SAMPLES]: 2 },
  { [FUNCTION]: "formatLog", [STACK]: "main;runServer;logRequest;formatLog", [SAMPLES]: 4 },
  { [FUNCTION]: "writeLog", [STACK]: "main;runServer;logRequest;writeLog", [SAMPLES]: 8 },
  { [FUNCTION]: "backgroundJobs", [STACK]: "main;backgroundJobs", [SAMPLES]: 2 },
  { [FUNCTION]: "cronTick", [STACK]: "main;backgroundJobs;cronTick", [SAMPLES]: 3 },
  { [FUNCTION]: "scanJobs", [STACK]: "main;backgroundJobs;cronTick;scanJobs", [SAMPLES]: 6 },
  { [FUNCTION]: "claimJob", [STACK]: "main;backgroundJobs;cronTick;claimJob", [SAMPLES]: 4 },
  { [FUNCTION]: "workerLoop", [STACK]: "main;backgroundJobs;workerLoop", [SAMPLES]: 3 },
  { [FUNCTION]: "fetchJob", [STACK]: "main;backgroundJobs;workerLoop;fetchJob", [SAMPLES]: 8 },
  { [FUNCTION]: "runJob", [STACK]: "main;backgroundJobs;workerLoop;runJob", [SAMPLES]: 4 },
  { [FUNCTION]: "emailSend", [STACK]: "main;backgroundJobs;workerLoop;runJob;emailSend", [SAMPLES]: 18 },
  { [FUNCTION]: "imageResize", [STACK]: "main;backgroundJobs;workerLoop;runJob;imageResize", [SAMPLES]: 3 },
  { [FUNCTION]: "decodeImg", [STACK]: "main;backgroundJobs;workerLoop;runJob;imageResize;decodeImg", [SAMPLES]: 12 },
  { [FUNCTION]: "resampleImg", [STACK]: "main;backgroundJobs;workerLoop;runJob;imageResize;resampleImg", [SAMPLES]: 26 },
  { [FUNCTION]: "encodeImg", [STACK]: "main;backgroundJobs;workerLoop;runJob;imageResize;encodeImg", [SAMPLES]: 14 },
  { [FUNCTION]: "dataExport", [STACK]: "main;backgroundJobs;workerLoop;runJob;dataExport", [SAMPLES]: 18 },
];

// Plot: reads only data and the constants above
// A frame's width is its own samples plus those of every frame below it in the
// stack; children sit left to right above the parent and the parent's own
// samples are the leftover width at its right end.
const rows = data.filter((d) => d[STACK] != null && d[SAMPLES] != null);
const frames = [];
const byPath = new Map();
for (const d of rows) {
  const path = d[STACK];
  const parts = path.split(";");
  const total = rows
    .filter((r) => r[STACK] === path || r[STACK].startsWith(path + ";"))
    .reduce((sum, r) => sum + r[SAMPLES], 0);
  const parent = byPath.get(parts.slice(0, -1).join(";"));
  const start = parent ? parent.start + parent.cursor : 0;
  if (parent) parent.cursor += total;
  const frame = { name: d[FUNCTION], depth: parts.length - 1, start, end: start + total, self: d[SAMPLES], cursor: 0 };
  byPath.set(path, frame);
  frames.push(frame);
}
const totalSamples = Math.max(...frames.map((f) => f.end));
const depthLabels = Array.from({ length: Math.max(...frames.map((f) => f.depth)) + 1 }, (_, i) => String(i));

// Warm Imprint anchors assigned per function name (a small hash), so neighbours
// differ in hue without the color carrying any metric.
// Dark text rides on the lighter amber/ochre fills, light text on matte red.
const warm = [
  { fill: "#DDCC77", text: "#1A1A17" },
  { fill: "#BD8233", text: "#1A1A17" },
  { fill: "#AE3030", text: "#FFFDF6" },
];
const colorFor = (name) => warm[[...String(name ?? "")].reduce((h, c) => h * 31 + c.charCodeAt(0), 7) % warm.length];

// One floating-bar dataset per frame: [start, end] on its depth row.
const datasets = frames.map((f) => {
  const { fill, text } = colorFor(f.name);
  return {
    label: f.name,
    data: depthLabels.map((_, i) => (i === f.depth ? [f.start, f.end] : null)),
    grouped: false, // frames of one depth share the row instead of splitting it
    barPercentage: 0.94,
    categoryPercentage: 1,
    backgroundColor: fill,
    borderColor: t.pageBg, // hairline separates adjacent siblings on both themes
    borderWidth: 1,
    borderSkipped: false,
    textColor: text,
  };
});

// Frame names inside the bars wide enough to hold them.
const labelPlugin = {
  id: "frameLabels",
  afterDatasetsDraw(chart) {
    const { ctx } = chart;
    ctx.save();
    ctx.font = "600 14px -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif";
    ctx.textBaseline = "middle";
    chart.data.datasets.forEach((ds, di) => {
      const f = frames[di];
      const bar = chart.getDatasetMeta(di).data[f.depth];
      const { x, y, base } = bar.getProps(["x", "y", "base"], true);
      const w = x - base;
      if (w < 60) return;
      const maxText = w - 12;
      let label = ds.label;
      if (ctx.measureText(label).width > maxText) {
        while (label.length > 2 && ctx.measureText(label + "…").width > maxText) label = label.slice(0, -1);
        label += "…";
      }
      ctx.fillStyle = ds.textColor;
      ctx.fillText(label, base + 6, y);
    });
    ctx.restore();
  },
};

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "bar",
  data: { labels: depthLabels, datasets },
  options: {
    indexAxis: "y",
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { left: 8, right: 18, top: 4, bottom: 8 } },
    plugins: {
      title: {
        display: true,
        text: "flamegraph-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "600" },
        padding: { top: 4, bottom: 6 },
      },
      subtitle: {
        display: true,
        text: "Simulated CPU profile · bar width = samples · horizontal order is arbitrary, not temporal",
        color: t.inkSoft,
        font: { size: 14, style: "italic" },
        padding: { bottom: 16 },
      },
      legend: { display: false },
      tooltip: { enabled: false },
    },
    scales: {
      x: {
        type: "linear",
        min: 0,
        max: totalSamples,
        title: { display: true, text: "Samples", color: t.ink, font: { size: 14 }, padding: { top: 8 } },
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid, drawTicks: false },
        border: { color: t.grid },
      },
      y: {
        type: "category",
        labels: depthLabels,
        reverse: true, // depth 0 (root) at the bottom
        title: { display: true, text: "Call stack depth  (root → leaf)", color: t.ink, font: { size: 14 } },
        ticks: { display: false }, // stacking and the axis title already convey depth
        grid: { display: false, drawTicks: false },
        border: { color: t.grid },
      },
    },
  },
  plugins: [labelPlugin],
});
