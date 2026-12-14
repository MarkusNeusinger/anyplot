// anyplot.ai
// bar-diverging-likert: Likert Scale Diverging Bar Chart
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-08-24
//# anyplot-orientation: landscape

const THEME = window.ANYPLOT_THEME;
const t = window.ANYPLOT_TOKENS;

// Diverging red-to-blue scheme from the Imprint palette (red = disagree, blue = agree).
const RED = "#AE3030";
const BLUE = "#4467A3";
// Opaque tints (55% of the color over white): plain hex values, so they stay
// identical in the light and dark themes (an alpha blend would not).
const RED_SOFT = "#D28D8D";
const BLUE_SOFT = "#98ABCC";
// Theme-adaptive muted anchor for the neutral category (style guide, semantic anchors).
const NEUTRAL = THEME === "dark" ? "#A8A79F" : "#6B6A63";

// Constants
const MIN_LABEL_SHARE = 6; // segments narrower than this many percent get no label
const MIN_NEUTRAL_LABEL_SHARE = 8; // the neutral label sits on the right half, so it needs more room

// Columns: set these to your data's column names
const QUESTION = "Question"; // role: question
const STRONGLY_DISAGREE = "Strongly Disagree"; // role: strongly_disagree
const DISAGREE = "Disagree"; // role: disagree
const NEUTRAL_LEVEL = "Neutral"; // role: neutral
const AGREE = "Agree"; // role: agree
const STRONGLY_AGREE = "Strongly Agree"; // role: strongly_agree

// Data: replace this block with your own records, one object per question (percentages per row sum to 100)
// Employee engagement survey on a 5-point Likert scale.
const data = [
  { [QUESTION]: "I'd recommend this company as a great place to work", [STRONGLY_DISAGREE]: 3, [DISAGREE]: 7, [NEUTRAL_LEVEL]: 10, [AGREE]: 45, [STRONGLY_AGREE]: 35 },
  { [QUESTION]: "I understand how my role contributes to company goals", [STRONGLY_DISAGREE]: 2, [DISAGREE]: 8, [NEUTRAL_LEVEL]: 15, [AGREE]: 42, [STRONGLY_AGREE]: 33 },
  { [QUESTION]: "I feel valued by my manager", [STRONGLY_DISAGREE]: 4, [DISAGREE]: 9, [NEUTRAL_LEVEL]: 12, [AGREE]: 40, [STRONGLY_AGREE]: 35 },
  { [QUESTION]: "I have the resources I need to do my job well", [STRONGLY_DISAGREE]: 5, [DISAGREE]: 12, [NEUTRAL_LEVEL]: 18, [AGREE]: 38, [STRONGLY_AGREE]: 27 },
  { [QUESTION]: "I see a clear path for career growth here", [STRONGLY_DISAGREE]: 8, [DISAGREE]: 18, [NEUTRAL_LEVEL]: 22, [AGREE]: 32, [STRONGLY_AGREE]: 20 },
  { [QUESTION]: "I trust leadership to make the right decisions during organizational change", [STRONGLY_DISAGREE]: 25, [DISAGREE]: 9, [NEUTRAL_LEVEL]: 8, [AGREE]: 15, [STRONGLY_AGREE]: 43 },
  { [QUESTION]: "I receive regular, constructive feedback", [STRONGLY_DISAGREE]: 9, [DISAGREE]: 19, [NEUTRAL_LEVEL]: 24, [AGREE]: 31, [STRONGLY_AGREE]: 17 },
  { [QUESTION]: "Leadership communicates changes effectively", [STRONGLY_DISAGREE]: 12, [DISAGREE]: 23, [NEUTRAL_LEVEL]: 20, [AGREE]: 28, [STRONGLY_AGREE]: 17 },
  { [QUESTION]: "I feel comfortable raising concerns to leadership", [STRONGLY_DISAGREE]: 15, [DISAGREE]: 22, [NEUTRAL_LEVEL]: 18, [AGREE]: 27, [STRONGLY_AGREE]: 18 },
  { [QUESTION]: "I'm satisfied with our compensation and benefits", [STRONGLY_DISAGREE]: 18, [DISAGREE]: 27, [NEUTRAL_LEVEL]: 15, [AGREE]: 25, [STRONGLY_AGREE]: 15 },
];

// Plot: reads only data and the constants above
// Sort by net agreement (agree + strongly agree - disagree - strongly disagree), highest first.
const net = (d) => d[AGREE] + d[STRONGLY_AGREE] - d[DISAGREE] - d[STRONGLY_DISAGREE];
const rows = [...data].sort((a, b) => net(b) - net(a));
const categories = rows.map((d) => d[QUESTION]);

const labelIfWide = (minShare) =>
  function () {
    return this.point.pct >= minShare ? this.point.pct + "%" : null;
  };

const LABEL_STYLE = {
  fontSize: "13px",
  fontWeight: "600",
  color: "#FFFFFF",
  textOutline: "1px contrast",
};

// Highcharts stacks each subsequent same-signed series CLOSER to zero than the
// one before it, so the array order (per sign) is farthest-from-zero first:
// Strongly D/A, then Disagree/Agree, then the Neutral half last (closest to
// the center, where the two Neutral halves meet). legendIndex keeps the
// legend in the natural SD -> D -> Neutral -> A -> SA reading order.
const side = (col, sign, color, legendIndex) => ({
  name: col,
  legendIndex,
  data: rows.map((d) => ({ y: d[col] == null ? null : sign * d[col], pct: d[col] })),
  color,
  dataLabels: { formatter: labelIfWide(MIN_LABEL_SHARE) },
});

const series = [
  side(STRONGLY_DISAGREE, -1, RED, 0),
  side(STRONGLY_AGREE, 1, BLUE, 4),
  side(DISAGREE, -1, RED_SOFT, 1),
  side(AGREE, 1, BLUE_SOFT, 3),
  {
    id: "neutral-left",
    name: NEUTRAL_LEVEL,
    data: rows.map((d) => ({ y: d[NEUTRAL_LEVEL] == null ? null : -d[NEUTRAL_LEVEL] / 2, pct: d[NEUTRAL_LEVEL] })),
    color: NEUTRAL,
    showInLegend: false,
    dataLabels: { enabled: false },
  },
  {
    id: "neutral-right",
    name: NEUTRAL_LEVEL,
    legendIndex: 2,
    data: rows.map((d) => ({ y: d[NEUTRAL_LEVEL] == null ? null : d[NEUTRAL_LEVEL] / 2, pct: d[NEUTRAL_LEVEL] })),
    color: NEUTRAL,
    dataLabels: { formatter: labelIfWide(MIN_NEUTRAL_LABEL_SHARE) },
  },
];

const LEVELS = [STRONGLY_DISAGREE, DISAGREE, NEUTRAL_LEVEL, AGREE, STRONGLY_AGREE];

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "bar",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "bar-diverging-likert · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: "Employee engagement survey · sorted by net agreement",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    categories,
    reversed: true,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  yAxis: {
    min: -100,
    max: 100,
    tickInterval: 25,
    gridLineColor: t.grid,
    title: {
      text: "Share of responses",
      style: { color: t.inkSoft, fontSize: "16px" },
    },
    labels: {
      style: { color: t.inkSoft, fontSize: "14px" },
      formatter: function () {
        return Math.abs(this.value) + "%";
      },
    },
    plotLines: [{ value: 0, width: 2, color: t.inkSoft, zIndex: 5 }],
  },
  legend: {
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: {
    shared: true,
    formatter: function () {
      const r = rows[this.points[0].point.index];
      return `<b>${r[QUESTION]}</b><br/>` + LEVELS.map((c) => `${c}: ${r[c]}%`).join("<br/>");
    },
  },
  plotOptions: {
    series: {
      animation: false,
      stacking: "normal",
      dataLabels: { enabled: true, inside: true, style: LABEL_STYLE },
    },
    bar: { groupPadding: 0.12, pointPadding: 0.02, borderWidth: 0, borderRadius: 2 },
  },
  series,
});
