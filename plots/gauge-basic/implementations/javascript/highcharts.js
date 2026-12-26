// anyplot.ai
// gauge-basic: Basic Gauge Chart
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const VALUE = "value";              // role: value
const MIN_VALUE = "min_value";      // role: min_value
const MAX_VALUE = "max_value";      // role: max_value
const THRESHOLDS = ["threshold_1", "threshold_2"];  // role: threshold_
const METRIC = "Fuel level";
const UNIT = "%";
// Zone names, low to high, and the index of the zone that is good (green)
const ZONE_NAMES = ["Reserve", "Low", "Enough"];
const GOOD_ZONE = 2;

// Data: replace this block with your own record (a car's fuel level)
// threshold_1 = 10: warning light; threshold_2 = 25: quarter tank
const data = [
  { [VALUE]: 18, [MIN_VALUE]: 0, [MAX_VALUE]: 100, [THRESHOLDS[0]]: 10, [THRESHOLDS[1]]: 25 }
];

// Plot: reads only data and the constants above
const row = data[0];
const lo = row[MIN_VALUE];
const hi = row[MAX_VALUE];
const cuts = [lo, ...THRESHOLDS.map((c) => row[c]).filter((v) => v != null), hi];

// Semantic Imprint anchors: green = good, amber = next to it, red = further out;
// neighbors always differ, and a lone zone is one neutral gray track
const RED = "#AE3030";
const AMBER = "#DDCC77";
const GREEN = "#009E73";
const NEUTRAL = Highcharts.color(t.inkSoft).setOpacity(0.5).get();
const zoneCount = cuts.length - 1;
const good = Math.min(GOOD_ZONE, zoneCount - 1);
const zoneColor = (i) => {
  if (zoneCount === 1) return NEUTRAL;
  const dist = Math.abs(i - good);
  if (dist === 0) return GREEN;
  if (zoneCount === 2) return RED;
  return dist % 2 === 1 ? AMBER : RED;
};
const zones = Array.from({ length: zoneCount }, (_, i) => ({
  color: zoneColor(i),
  name: zoneCount === 1 ? METRIC : (ZONE_NAMES[i] ?? `Zone ${i + 1}`),
  from: cuts[i],
  to: cuts[i + 1],
  size: cuts[i + 1] - cuts[i]
}));

const TITLE = "gauge-basic · javascript · highcharts · anyplot.ai";
const titleFs = Math.max(15, Math.round(24 * Math.min(1, 67 / TITLE.length))) + "px";

const chart = Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    margin: [70, 30, 30, 30]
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
      center: ["50%", 500],
      dataLabels: { enabled: false },
      borderWidth: 0,
      states: {
        hover: { enabled: false },
        inactive: { enabled: false, opacity: 1 }
      }
    },
    series: { animation: false }
  },
  tooltip: {
    enabled: true,
    animation: false,
    hideDelay: 0,
    backgroundColor: t.elevatedBg,
    borderColor: t.inkSoft,
    borderWidth: 1,
    style: { color: t.ink, fontSize: "26px", fontWeight: "600" },
    formatter() {
      const z = zones[this.point.index];
      return `${z.name}: ${z.from} to ${z.to}${UNIT}`;
    }
  },
  legend: { enabled: false },
  series: [{
    type: "pie",
    name: METRIC,
    innerSize: "62%",
    size: 800,
    data: zones.map((z) => ({ name: z.name, y: z.size, color: z.color }))
  }]
});

// SVG overlays (needle, value, scale labels, zone key)
const ps = chart.series[0];
const cx = chart.plotLeft + ps.center[0];
const cy = chart.plotTop + ps.center[1];
const outerR = ps.center[2] / 2;
const innerR = ps.center[3] / 2;
const angleOf = (v) => ((-90 + ((v - lo) / (hi - lo)) * 180) * Math.PI) / 180;

// Scale labels just outside the ring, at the zone boundaries
cuts.forEach((v) => {
  const a = angleOf(v);
  const r = outerR + 14;
  const s = Math.sin(a);
  chart.renderer.text(String(v), cx + r * s, cy - r * Math.cos(a) + 8 - 12 * Math.cos(a))
    .attr({ align: s < -0.3 ? "right" : s > 0.3 ? "left" : "center", zIndex: 5 })
    .css({ fontSize: "24px", fontWeight: "600", color: t.inkSoft, fontFamily: "inherit", pointerEvents: "none" })
    .add();
});

// Needle: stops at the scale ends, page-colored edge so it parts from the ring
const needleA = angleOf(Math.min(hi, Math.max(lo, row[VALUE])));
const needleLen = outerR * 0.93;
const baseW = 11;
const px = Math.cos(needleA);
const py = Math.sin(needleA);
chart.renderer.path([
  "M", cx + baseW * px, cy + baseW * py,
  "L", cx + needleLen * Math.sin(needleA), cy - needleLen * Math.cos(needleA),
  "L", cx - baseW * px, cy - baseW * py,
  "Z"
])
  .attr({ fill: t.ink, stroke: t.pageBg, "stroke-width": 3, "stroke-linejoin": "round", zIndex: 5 })
  .css({ pointerEvents: "none" })
  .add();

chart.renderer.circle(cx, cy, 20)
  .attr({ fill: t.ink, stroke: t.pageBg, "stroke-width": 3, zIndex: 6 })
  .css({ pointerEvents: "none" })
  .add();

// Value and measure below the hub
chart.renderer.text(`${row[VALUE]}${UNIT}`, cx, cy + 115)
  .attr({ align: "center", zIndex: 5 })
  .css({ fontSize: "88px", fontWeight: "700", color: t.ink, fontFamily: "inherit", pointerEvents: "none" })
  .add();

chart.renderer.text(METRIC, cx, cy + 160)
  .attr({ align: "center", zIndex: 5 })
  .css({ fontSize: "28px", fontWeight: "600", color: t.inkSoft, fontFamily: "inherit", pointerEvents: "none" })
  .add();

// Zone key: swatch, name and range per zone
const keyY = cy + 235;
const colW = Math.min(300, (chart.chartWidth - 60) / zones.length);
const keyX0 = chart.chartWidth / 2 - (colW * zones.length) / 2;
zones.forEach((z, i) => {
  const zx = keyX0 + colW * i + colW / 2;
  chart.renderer.rect(zx - 40, keyY - 38, 80, 14, 7)
    .attr({ fill: z.color, zIndex: 5 })
    .add();
  chart.renderer.text(z.name, zx, keyY)
    .attr({ align: "center", zIndex: 5 })
    .css({ fontSize: "24px", fontWeight: "700", color: t.ink, fontFamily: "inherit", pointerEvents: "none" })
    .add();
  chart.renderer.text(`${z.from} to ${z.to}${UNIT}`, zx, keyY + 30)
    .attr({ align: "center", zIndex: 5 })
    .css({ fontSize: "20px", color: t.inkSoft, fontFamily: "inherit", pointerEvents: "none" })
    .add();
});
