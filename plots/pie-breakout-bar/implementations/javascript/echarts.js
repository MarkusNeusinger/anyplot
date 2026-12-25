// anyplot.ai
// pie-breakout-bar: Bar of Pie Chart with the Small Slices Broken Out into a Stacked Bar
// Library: echarts 6.1.0 | JavaScript 22.24.0
// Quality: pending | Created: 2026-12-25
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
const DARK_INK = "#1A1A17";
const LIGHT_INK = "#F0EFE8";
const MUTED = t.theme === "light" ? "#6B6A63" : "#A8A79F";

// Constants
const N_BAR = 4; // how many of the smallest categories move from the pie to the bar
const OTHER_NAME = "Other";
const SHADE_SPREAD = 0.36; // how far the bar's shades reach toward dark and light

const hexRgb = (c) => [0, 1, 2].map((k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16));
const mix = (a, b, f) =>
  "#" + hexRgb(a).map((v, k) => Math.round(v + (hexRgb(b)[k] - v) * f).toString(16).padStart(2, "0")).join("");
const luminance = (c) => {
  const lin = hexRgb(c).map((v) => (v / 255 <= 0.03928 ? v / 255 / 12.92 : ((v / 255 + 0.055) / 1.055) ** 2.4));
  return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2];
};
const contrast = (a, b) => {
  const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x);
  return (hi + 0.05) / (lo + 0.05);
};
const inkOn = (fill) => (contrast(fill, DARK_INK) >= contrast(fill, LIGHT_INK) ? DARK_INK : LIGHT_INK);

// Columns: set these to your data's column names
const SOURCE = "Revenue source"; // role: category
const REVENUE = "Revenue (million EUR)"; // role: value

// Data: replace this block with your own records, one object per row
const data = [
  { [SOURCE]: "Lift Passes", [REVENUE]: 48.0 },
  { [SOURCE]: "Ski School", [REVENUE]: 21.0 },
  { [SOURCE]: "Equipment Rental", [REVENUE]: 14.5 },
  { [SOURCE]: "Parking", [REVENUE]: 5.2 },
  { [SOURCE]: "Events", [REVENUE]: 4.6 },
  { [SOURCE]: "Lockers", [REVENUE]: 3.4 },
  { [SOURCE]: "Merchandise", [REVENUE]: 2.1 },
];

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[REVENUE] != null && d[REVENUE] > 0).sort((a, b) => b[REVENUE] - a[REVENUE]);
const total = rows.reduce((s, d) => s + d[REVENUE], 0);
const share = (v) => `${((v / total) * 100).toFixed(1)}%`;

// Split: the smallest N_BAR rows go to the bar, plus any row tied with the last one moved; the pie keeps at least one slice and at most seven
let cut = rows.length - Math.min(N_BAR, rows.length - 1);
while (cut > 1 && rows[cut - 1][REVENUE] === rows[cut][REVENUE]) cut -= 1;
cut = Math.min(cut, t.palette.length - 1); // the merged slice needs a palette color no pie slice uses
const pieRows = rows.slice(0, cut);
const barRows = rows.slice(cut);
const otherValue = barRows.reduce((s, d) => s + d[REVENUE], 0);
const otherColor = t.palette[pieRows.length];
const otherAngle = (otherValue / total) * 2 * Math.PI;

// Shades of the merged slice's color: darkest for the largest segment on top, lightest at the bottom
const shades = barRows.map((_, j) => {
  const f = barRows.length > 1 ? SHADE_SPREAD - (2 * SHADE_SPREAD * j) / (barRows.length - 1) : 0;
  return f > 0 ? mix(otherColor, DARK_INK, f) : mix(otherColor, LIGHT_INK, -f);
});

// Geometry in CSS pixels of the mount
const chart = echarts.init(document.getElementById("container"));
const W = chart.getWidth();
const H = chart.getHeight();
const R = H * 0.39;
const cx = W * 0.33;
const cy = H * 0.56;
const explode = R * 0.04;
const halfChord = R * Math.sin(otherAngle / 2);
const barHeight = Math.min(2 * R * 0.96, Math.max(1.5 * R, 2 * halfChord * 1.15));
const barWidth = W * 0.1;
const barLeft = cx + R + W * 0.14;
const barTop = cy - barHeight / 2;
// The page-colored borders (2 px on the slice, 1.5 px on the bar) eat into the colored area, so the lines end INSET px inside it
const INSET = 4.5;
const BAR_INSET = 6; // the bar's colored edge sits right of its grid edge, behind its page-colored border
const cornerR = R - INSET;
const cornerAngle = otherAngle / 2 - INSET / R;
const cornerUpX = cx + explode + cornerR * Math.cos(cornerAngle);
const cornerUpY = cornerR * Math.sin(cornerAngle);
const minInsideHeight = 48; // a segment lower than two text lines takes its label outside

const pieData = [
  {
    name: OTHER_NAME,
    value: otherValue,
    selected: true,
    itemStyle: { color: otherColor },
    label: { color: inkOn(otherColor) },
  },
  ...pieRows.map((d, i) => ({
    name: d[SOURCE],
    value: d[REVENUE],
    itemStyle: { color: t.palette[i] },
    label: { color: inkOn(t.palette[i]) },
  })),
];

// Stacked bar: the first series sits at the bottom, so the smallest goes first and the largest ends on top
const barSeries = barRows
  .map((d, j) => {
    const inside = (d[REVENUE] / otherValue) * barHeight >= minInsideHeight;
    return {
      type: "bar",
      name: d[SOURCE],
      stack: OTHER_NAME,
      xAxisIndex: 0,
      yAxisIndex: 0,
      barWidth: "100%",
      data: [d[REVENUE]],
      itemStyle: { color: shades[j], borderColor: t.pageBg, borderWidth: 1.5 },
      label: {
        show: true,
        position: inside ? "inside" : "right",
        distance: 18,
        formatter: `{b|${d[SOURCE]}}\n${share(d[REVENUE])}`,
        color: inside ? inkOn(shades[j]) : t.ink,
        fontSize: 16,
        lineHeight: 21,
        align: inside ? "center" : "left",
        rich: { b: { fontSize: 16, fontWeight: "bold", lineHeight: 21 } },
      },
      labelLine: { show: !inside, length2: 0, lineStyle: { color: MUTED, width: 1.2 } },
    };
  })
  .reverse();

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "pie-breakout-bar · javascript · echarts · anyplot.ai",
    subtext: `Total ${REVENUE}: ${total.toFixed(1)}`,
    left: "center",
    top: 22,
    itemGap: 10,
    textStyle: { color: t.ink, fontSize: 24, fontWeight: 600 },
    subtextStyle: { color: t.inkSoft, fontSize: 16 },
  },
  grid: { left: barLeft, top: barTop, width: barWidth, height: barHeight },
  xAxis: { type: "category", data: [OTHER_NAME], show: false },
  yAxis: { type: "value", min: 0, max: otherValue, show: false },
  series: [
    {
      type: "pie",
      center: [cx, cy],
      radius: R,
      startAngle: (otherAngle / 2) * (180 / Math.PI),
      clockwise: true,
      selectedMode: "multiple",
      selectedOffset: explode,
      silent: true, // no click or hover moves a slice: the merged slice stays pulled out, the others stay in place
      avoidLabelOverlap: false,
      itemStyle: { borderColor: t.pageBg, borderWidth: 2 },
      label: {
        show: true,
        position: "inside",
        formatter: (p) => `{b|${p.name}}\n${share(p.value)}`,
        fontSize: 17,
        lineHeight: 23,
        width: R * 0.36,
        overflow: "break",
        rich: { b: { fontSize: 17, fontWeight: "bold", lineHeight: 23 } },
      },
      labelLine: { show: false },
      emphasis: { scale: false },
      data: pieData,
    },
    ...barSeries,
  ],
  graphic: [
    {
      type: "line",
      shape: { x1: cornerUpX, y1: cy - cornerUpY, x2: barLeft + BAR_INSET, y2: barTop + INSET },
      style: { stroke: MUTED, lineWidth: 1.5 },
      z: 10,
      silent: true,
    },
    {
      type: "line",
      shape: { x1: cornerUpX, y1: cy + cornerUpY, x2: barLeft + BAR_INSET, y2: barTop + barHeight - INSET },
      style: { stroke: MUTED, lineWidth: 1.5 },
      z: 10,
      silent: true,
    },
  ],
});
