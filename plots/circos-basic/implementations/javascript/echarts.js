// anyplot.ai
// circos-basic: Circos Plot
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;
const { width: W, height: H } = window.ANYPLOT_SIZE;


// Columns: set these to your data's column names
const SOURCE = "Source module";  // role: source
const TARGET = "Target module";  // role: target
const VALUE = "Calls per second (thousands)";  // role: value
const COVERAGE = "Source test coverage (%)";  // role: track_data
const TARGET_COVERAGE = "Target test coverage (%)";  // role: extra

// Data: replace this block with your own records, one object per connection.
// Software-module call graph; the inner track shows each module's test coverage.
const coverageOf = {
  "API Gateway": 82,
  "Auth Service": 90,
  Database: 65,
  "Cache Layer": 78,
  "Job Queue": 55,
  "Web UI": 88,
  Analytics: 70,
  Notifications: 60,
};
const data = [
  ["API Gateway", "Auth Service", 45],
  ["API Gateway", "Database", 60],
  ["API Gateway", "Cache Layer", 35],
  ["API Gateway", "Job Queue", 20],
  ["Auth Service", "Database", 30],
  ["Auth Service", "Cache Layer", 15],
  ["Web UI", "API Gateway", 55],
  ["Web UI", "Analytics", 25],
  ["Job Queue", "Database", 40],
  ["Job Queue", "Notifications", 22],
  ["Cache Layer", "Database", 18],
  ["Analytics", "Database", 28],
  ["Analytics", "Cache Layer", 12],
  ["Notifications", "Web UI", 10],
  ["Notifications", "Database", 14],
  ["Web UI", "Cache Layer", 9],
].map(([source, target, value]) => ({
  [SOURCE]: source,
  [TARGET]: target,
  [VALUE]: value,
  [COVERAGE]: coverageOf[source],
  [TARGET_COVERAGE]: coverageOf[target],
}));

// Plot: reads only data and the constants above
const modules = [...new Set(data.flatMap((d) => [d[SOURCE], d[TARGET]]))];
const coverage = {};
data.forEach((d) => {
  coverage[d[SOURCE]] = d[COVERAGE];
  coverage[d[TARGET]] = d[TARGET_COVERAGE];
});
const connections = data.map((d) => [d[SOURCE], d[TARGET], d[VALUE]]);

// --- Layout geometry ---------------------------------------------------------
const cx = W / 2;
const cy = H / 2 + 30; // nudge down to leave room for the title
const outerLimit = Math.min(W, H) / 2 - 60;
const labelBand = 80;
const segmentOuter = outerLimit - labelBand;
const ringWidth = segmentOuter * 0.09;
const trackOuter = segmentOuter - ringWidth - 8;
const trackBase = trackOuter - ringWidth;
const ribbonRadius = trackBase - 10;

const GAP_DEG = 4;
const moduleColor = modules.map((m, i) => t.palette[i % t.palette.length]);

// Angle allocation for the track (same convention as the chord series: arc span
// is proportional to the total connection value touching each module).
const segmentTotal = Object.fromEntries(modules.map((m) => [m, 0]));
connections.forEach(([source, target, value]) => {
  segmentTotal[source] += value;
  segmentTotal[target] += value;
});
const totalValue = modules.reduce((sum, m) => sum + segmentTotal[m], 0);
const degPerValue = (360 - GAP_DEG * modules.length) / totalValue;
let cursor = 0;
const trackData = modules.map((m) => {
  const start = cursor;
  cursor += segmentTotal[m] * degPerValue;
  const row = [start, cursor, coverage[m], m];
  cursor += GAP_DEG;
  return row;
});

// Imprint marks ramp, sampled at 256 even steps for the visualMap.
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
const rampColors = Array.from({ length: 256 }, (_, k) => rampAt(t.seqMarks, k / 255));
const covValues = Object.values(coverage);
const covMin = Math.min(...covValues);
const covMax = Math.max(...covValues);

// --- Init & option ------------------------------------------------------------
const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  color: moduleColor,
  title: {
    text: "circos-basic · javascript · echarts · anyplot.ai",
    left: "center",
    top: 30,
    textStyle: { color: t.ink, fontSize: 22 },
  },
  visualMap: {
    type: "continuous",
    min: covMin,
    max: covMax,
    dimension: 2,
    seriesIndex: 1,
    calculable: false,
    orient: "horizontal",
    left: "center",
    top: 76,
    itemWidth: 14,
    itemHeight: 150,
    text: [`${covMax} %`, `Inner track: test coverage  ${covMin} %`],
    textGap: 12,
    textStyle: { color: t.inkSoft, fontSize: 16 },
    inRange: { color: rampColors },
  },
  graphic: [
    {
      type: "text",
      left: "center",
      top: H - 50,
      silent: true,
      style: {
        text: "Ribbon width: calls per second (thousands), in the color of the calling module",
        fill: t.inkSoft,
        fontSize: 16,
        textAlign: "center",
      },
    },
  ],
  series: [
    {
      type: "chord",
      center: [cx, cy],
      radius: [ribbonRadius, segmentOuter],
      startAngle: 90,
      padAngle: GAP_DEG,
      silent: true,
      data: modules.map((m) => ({ name: m })),
      links: connections.map(([source, target, value]) => ({ source, target, value })),
      itemStyle: { borderColor: t.pageBg, borderWidth: 2, borderRadius: 0 },
      lineStyle: { color: "source", opacity: 0.5, width: 1, borderColor: t.pageBg, borderWidth: 1 },
      label: { show: true, position: "outside", distance: 14, color: t.ink, fontSize: 18, fontWeight: 500 },
    },
    {
      // Inner track: one sector per module over its segment span; height and
      // color encode test coverage. A page-colored backing hides the ribbon
      // ends and the inner part of the segment ring beneath the track band.
      type: "custom",
      coordinateSystem: "none",
      silent: true,
      z: 5,
      data: trackData,
      encode: { tooltip: [2] },
      renderItem: (params, api) => {
        const start = ((api.value(0) - 90) * Math.PI) / 180;
        const end = ((api.value(1) - 90) * Math.PI) / 180;
        const height = (ringWidth * api.value(2)) / covMax;
        return {
          type: "group",
          children: [
            {
              type: "sector",
              shape: { cx, cy, r0: ribbonRadius - 2, r: trackOuter, startAngle: start, endAngle: end },
              style: { fill: t.pageBg, stroke: t.pageBg, lineWidth: 2 },
            },
            {
              type: "sector",
              shape: { cx, cy, r0: trackBase, r: trackBase + height, startAngle: start, endAngle: end },
              style: { fill: api.visual("color"), stroke: t.pageBg, lineWidth: 1 },
            },
          ],
        };
      },
    },
  ],
});

chart.on("finished", () => {
  window.__anyplotReady = true;
});
