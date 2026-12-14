// anyplot.ai
// gauge-basic: Basic Gauge Chart
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const VALUE = "value";              // role: value
const MIN_VALUE = "min_value";      // role: min_value
const MAX_VALUE = "max_value";      // role: max_value
const THRESHOLDS = ["threshold_1", "threshold_2"];  // role: threshold_
const METRIC = "Customer Satisfaction Score";

// Data: replace this block with your own record (Customer Satisfaction Score)
const data = [
  { [VALUE]: 72, [MIN_VALUE]: 0, [MAX_VALUE]: 100, [THRESHOLDS[0]]: 30, [THRESHOLDS[1]]: 70 }
];

// Plot: reads only data and the constants above
const row = data[0];
const lo = row[MIN_VALUE];
const hi = row[MAX_VALUE];
const cuts = [lo, ...THRESHOLDS.map((c) => row[c]), hi];

// Red = bad, amber = warning, green = good (semantic Imprint anchors)
const ZONE_COLORS = ["#AE3030", "#DDCC77", "#009E73"];
const ZONE_NAMES = ["Needs Improvement", "Satisfactory", "Excellent"];
const zones = ZONE_COLORS.map((color, i) => ({
  color,
  name: ZONE_NAMES[i],
  size: cuts[i + 1] - cuts[i],
  range: `${cuts[i]} – ${cuts[i + 1]}`
}));

const TITLE = "gauge-basic · javascript · highcharts · anyplot.ai";
const titleFs = Math.max(15, Math.round(22 * Math.min(1, 67 / TITLE.length))) + "px";

const chart = Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    margin: [60, 30, 30, 30]
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: TITLE,
    style: { color: t.ink, fontSize: titleFs, fontWeight: "600" }
  },
  plotOptions: {
    pie: {
      animation: false,
      startAngle: -90,
      endAngle: 90,
      center: ["50%", "69%"],
      dataLabels: { enabled: false },
      borderWidth: 0
    },
    series: { animation: false }
  },
  tooltip: { enabled: false },
  legend: { enabled: false },
  series: [{
    type: "pie",
    name: METRIC,
    innerSize: "62%",
    size: "100%",
    data: zones.map((z) => ({ name: z.name, y: z.size, color: z.color }))
  }]
});

// SVG overlays (needle, value, scale ends, zone legend)
const ps = chart.series[0];
const cx = chart.plotLeft + ps.center[0];
const cy = chart.plotTop + ps.center[1];
const outerR = ps.center[2] / 2;
const innerR = ps.center[3] / 2;

// Needle angle: -90° (left, min) to +90° (right, max), clockwise from 12 o'clock
const pct = (row[VALUE] - lo) / (hi - lo);
const angleRad = (-90 + pct * 180) * Math.PI / 180;
const needleLen = outerR * 0.82;
const tipX = cx + needleLen * Math.sin(angleRad);
const tipY = cy - needleLen * Math.cos(angleRad);

chart.renderer.path(["M", cx, cy, "L", tipX, tipY])
  .attr({ stroke: t.ink, "stroke-width": 5, "stroke-linecap": "round", zIndex: 5 })
  .add();

chart.renderer.circle(cx, cy, outerR * 0.065)
  .attr({ fill: t.ink, zIndex: 6 })
  .add();

// Value inside the donut hole
const valY = cy - innerR * 0.45;
chart.renderer.text(String(row[VALUE]), cx, valY)
  .attr({ align: "center", zIndex: 5 })
  .css({ fontSize: "66px", fontWeight: "700", color: t.ink, fontFamily: "inherit" })
  .add();

chart.renderer.text(`/ ${hi}`, cx, valY + 38)
  .attr({ align: "center", zIndex: 5 })
  .css({ fontSize: "18px", color: t.inkSoft, fontFamily: "inherit" })
  .add();

// Scale end labels under the arc ends
const midR = (outerR + innerR) / 2;
[[lo, -1], [hi, 1]].forEach(([v, side]) => {
  chart.renderer.text(String(v), cx + side * midR, cy + 26)
    .attr({ align: "center", zIndex: 5 })
    .css({ fontSize: "16px", fontWeight: "600", color: t.inkSoft, fontFamily: "inherit" })
    .add();
});

// Metric name below gauge
chart.renderer.text(METRIC, cx, cy + 70)
  .attr({ align: "center", zIndex: 5 })
  .css({ fontSize: "18px", fontWeight: "600", color: t.ink, fontFamily: "inherit" })
  .add();

// Zone legend (3 columns)
const zoneBaseY = cy + 150;
const colW = chart.chartWidth / zones.length;
zones.forEach((z, i) => {
  const zx = colW * i + colW / 2;
  chart.renderer.rect(zx - 36, zoneBaseY - 34, 72, 12, 6)
    .attr({ fill: z.color, zIndex: 5 })
    .add();
  chart.renderer.text(z.range, zx, zoneBaseY)
    .attr({ align: "center", zIndex: 5 })
    .css({ fontSize: "16px", fontWeight: "700", color: t.ink, fontFamily: "inherit" })
    .add();
  chart.renderer.text(z.name, zx, zoneBaseY + 26)
    .attr({ align: "center", zIndex: 5 })
    .css({ fontSize: "15px", color: t.inkSoft, fontFamily: "inherit" })
    .add();
});
