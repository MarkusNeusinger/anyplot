// anyplot.ai
// funnel-basic: Basic Funnel Chart
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const STAGE = "Stage"; // role: stage
const VALUE = "Candidates"; // role: value

// Data: replace this block with your own records, one object per row
const data = [
  { [STAGE]: "Applications", [VALUE]: 2400 },
  { [STAGE]: "Screened", [VALUE]: 1450 },
  { [STAGE]: "Interviewed", [VALUE]: 620 },
  { [STAGE]: "Offer Extended", [VALUE]: 240 },
  { [STAGE]: "Hired", [VALUE]: 150 },
];

// Plot: reads only data and the constants above
const first = Math.max(...data.map((d) => d[VALUE]).filter((v) => v != null));
const pct = (v) => Math.round((v / first) * 100);
const fmt = (v) => (v == null ? "n/a" : `${v.toLocaleString()} (${pct(v)}%)`);

// Imprint data colors are theme-invariant, so each label takes a fixed color
// chosen from its own segment's luminance, not from the theme-linked page
// token, which would put dark text on the dark blue and red in the dark theme.
const luminance = (hex) => {
  const [r, g, b] = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255);
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
};
const labelColor = (i) => (luminance(t.palette[i % t.palette.length]) > 0.45 ? "#1A1A17" : "#FFFFFF");

// A segment narrower than this share of the first stage cannot hold its label:
// the label stands close beside it in the page's text color instead.
const NARROW = 0.15;
const funnelData = data.map((d, i) => ({
  name: d[STAGE],
  value: d[VALUE],
  label:
    d[VALUE] / first < NARROW
      ? { position: "right", color: t.ink, align: "left" }
      : { color: labelColor(i) },
}));

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "funnel-basic · javascript · echarts · anyplot.ai",
    left: "center",
    top: 30,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
  },
  tooltip: {
    show: true,
    trigger: "item",
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    textStyle: { color: t.ink },
    formatter: (params) => `${params.name}<br/>${fmt(params.value)}`,
  },
  legend: {
    show: false,
  },
  series: [
    {
      type: "funnel",
      name: VALUE,
      left: "12%",
      right: "12%",
      top: 110,
      bottom: 60,
      width: "76%",
      min: 0,
      max: first,
      minSize: "0%",
      maxSize: "100%",
      sort: "descending",
      gap: 4,
      label: {
        show: true,
        position: "inside",
        formatter: (params) => `${params.name}\n${fmt(params.value)}`,
        fontSize: 16,
        fontWeight: 500,
        lineHeight: 22,
      },
      labelLine: { show: false },
      itemStyle: {
        borderColor: t.pageBg,
        borderWidth: 2,
      },
      emphasis: { disabled: true },
      data: funnelData,
    },
  ],
});
