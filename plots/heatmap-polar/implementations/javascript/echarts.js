// anyplot.ai
// heatmap-polar: Polar Heatmap for Cyclic Two-Dimensional Data
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DAY = "Day of week"; // role: radial
const HOUR = "Hour of day"; // role: angular
const VISITS = "Website visits"; // role: value

// Seeded generator so every render draws the same data
function makeLcg(seed) {
  let s = seed;
  return () => {
    s = (s * 1664525 + 1013904223) % 4294967296;
    return s / 4294967296;
  };
}

// Data: replace this block with your own records, one object per row
const rand = makeLcg(42);
const data = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"].flatMap((day, dayIdx) =>
  Array.from({ length: 24 }, (_, hour) => {
    const isWeekend = dayIdx >= 5;
    const businessBump = !isWeekend && hour >= 9 && hour <= 17 ? 400 : 0;
    const lunchBump = !isWeekend && (hour === 12 || hour === 13) ? 150 : 0;
    const eveningBump = isWeekend && hour >= 18 ? 350 : 0;
    const overnightDip = hour <= 5 ? -90 : 0;
    const base = 150 + businessBump + lunchBump + eveningBump + overnightDip;
    return { [DAY]: day, [HOUR]: hour, [VISITS]: Math.max(15, Math.round(base + rand() * 100 - 50)) };
  })
);

// Plot: reads only data and the constants above
const days = [...new Set(data.map((d) => d[DAY]))];
const hours = [...new Set(data.map((d) => d[HOUR]))];
const values = data.map((d) => d[VISITS]).filter((v) => v != null);
// [radiusIndex, angleIndex, value] — the order the polar custom series expects
const cells = data.map((d) => [days.indexOf(d[DAY]), hours.indexOf(d[HOUR]), d[VISITS]]);

// visualMap takes evenly spaced colors only, so sample the Imprint fields ramp at 256 steps
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
const ramp = Array.from({ length: 256 }, (_, k) => rampAt(t.seqFields, k / 255));

// One annular sector per (day, hour) cell. ECharts' native heatmap has no polar
// coordinate system, so a custom series draws the sectors from the polar mapping.
function renderItem(params, api) {
  if (api.value(2) == null) return null;
  const point = api.coord([api.value(0), api.value(1)]); // [x, y, radius, angleRad]
  const size = api.size([1, 1], [api.value(0), api.value(1)]); // [radiusBand, angleBandRad]
  // zrender's sector sweeps in the opposite rotational direction from the polar
  // coordinate system's angle, so the angle is negated to match the axis labels.
  const angle = -point[3];
  return {
    type: "sector",
    shape: {
      cx: params.coordSys.cx,
      cy: params.coordSys.cy,
      r0: point[2] - size[0] / 2,
      r: point[2] + size[0] / 2,
      startAngle: angle - size[1] / 2,
      endAngle: angle + size[1] / 2,
    },
    style: api.style({ fill: api.visual("color"), stroke: t.pageBg, lineWidth: 1.5 }),
  };
}

const title = "Website Traffic by Hour & Day · heatmap-polar · javascript · echarts · anyplot.ai";
const hourLabel = (h) => `${h % 12 || 12}${h < 12 ? "am" : "pm"}`;
const labelEvery = Math.max(1, Math.round(hours.length / 4));

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: [
    {
      text: title,
      left: "center",
      top: 24,
      textStyle: { color: t.ink, fontSize: 18, fontWeight: 500 },
    },
    // names the quantity the color bar encodes, above its top end
    {
      text: VISITS + " per hour",
      right: 40,
      top: 360,
      textStyle: { color: t.ink, fontSize: 15, fontWeight: 500 },
    },
  ],
  polar: { center: ["46%", "56%"], radius: ["16%", "78%"] },
  angleAxis: {
    type: "category",
    data: hours.map(String),
    polarIndex: 0,
    startAngle: 90,
    clockwise: true,
    z: 10,
    axisLabel: {
      color: t.inkSoft,
      fontSize: 15,
      formatter: (value, index) => (index % labelEvery === 0 ? hourLabel(Number(value)) : ""),
    },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  // z lifts the radius labels above the opaque sector cells. They are plain
  // outlined text (no box), so they hide only their own glyph pixels.
  radiusAxis: {
    type: "category",
    data: days,
    polarIndex: 0,
    z: 10,
    axisLabel: {
      color: t.ink,
      fontSize: 15,
      fontWeight: 600,
      textBorderColor: t.pageBg,
      textBorderWidth: 4,
    },
    axisLine: { show: false },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  visualMap: {
    type: "continuous",
    dimension: 2,
    min: Math.min(...values),
    max: Math.max(...values),
    right: 70,
    top: "middle",
    itemHeight: 320,
    orient: "vertical",
    text: [String(Math.max(...values)), String(Math.min(...values))],
    textStyle: { color: t.inkSoft, fontSize: 15 },
    inRange: { color: ramp },
  },
  series: [{ type: "custom", coordinateSystem: "polar", data: cells, renderItem }],
});

chart.on("finished", () => {
  window.__anyplotReady = true;
});
