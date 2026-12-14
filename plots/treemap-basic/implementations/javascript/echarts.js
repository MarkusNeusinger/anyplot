// anyplot.ai
// treemap-basic: Basic Treemap
// Library: echarts 6.1.0 | JavaScript 22.23.1
// Quality: pending | Created: 2026-08-04

const t = window.ANYPLOT_TOKENS;
// Text drawn on the data-colored tiles themselves (not the page background)
// stays a fixed light cream in both themes, since tile fill colors are
// identical between light/dark — only the page chrome around them flips.
const TILE_LABEL = "#FAF8F1";

// Columns: set these to your data's column names
const DIVISION = "Division"; // role: category
const PROJECT = "Project"; // role: subcategory
const BUDGET = "Budget ($ thousands)"; // role: value

// Data: annual R&D budget by division and project, one object per row
const data = [
  { [DIVISION]: "Platform Engineering", [PROJECT]: "Core Services", [BUDGET]: 1850 },
  { [DIVISION]: "Platform Engineering", [PROJECT]: "Developer Tools", [BUDGET]: 1120 },
  { [DIVISION]: "Platform Engineering", [PROJECT]: "Infrastructure", [BUDGET]: 940 },
  { [DIVISION]: "Platform Engineering", [PROJECT]: "Reliability", [BUDGET]: 560 },
  { [DIVISION]: "Product Design", [PROJECT]: "Mobile Apps", [BUDGET]: 980 },
  { [DIVISION]: "Product Design", [PROJECT]: "Web Experience", [BUDGET]: 720 },
  { [DIVISION]: "Product Design", [PROJECT]: "Research", [BUDGET]: 390 },
  { [DIVISION]: "Data & AI", [PROJECT]: "Machine Learning", [BUDGET]: 1040 },
  { [DIVISION]: "Data & AI", [PROJECT]: "Analytics", [BUDGET]: 610 },
  { [DIVISION]: "Data & AI", [PROJECT]: "Data Platform", [BUDGET]: 470 },
  { [DIVISION]: "Security", [PROJECT]: "Threat Detection", [BUDGET]: 520 },
  { [DIVISION]: "Security", [PROJECT]: "Identity", [BUDGET]: 340 },
  { [DIVISION]: "QA & Support", [PROJECT]: "Test Automation", [BUDGET]: 410 },
  { [DIVISION]: "QA & Support", [PROJECT]: "Customer Support", [BUDGET]: 280 },
];

// Plot: group the rows into the division -> project tree (order of appearance)
const divisions = [...new Set(data.map((d) => d[DIVISION]))].map((name) => ({
  name,
  children: data
    .filter((d) => d[DIVISION] === name)
    .map((d) => ({ name: d[PROJECT], value: d[BUDGET] })),
}));

// --- Init --------------------------------------------------------------------
const chart = echarts.init(document.getElementById("container"));

// --- Option --------------------------------------------------------------------
chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "treemap-basic · javascript · echarts · anyplot.ai",
    left: "center",
    textStyle: { color: t.ink, fontSize: 22 },
  },
  tooltip: { show: false },
  series: [
    {
      type: "treemap",
      top: 70,
      bottom: 20,
      left: 20,
      right: 20,
      roam: false,
      nodeClick: false,
      // The treemap fades its labels in on its own timeline; without these the
      // screenshot can catch them half transparent.
      animation: false,
      animationDuration: 0,
      animationDurationUpdate: 0,
      universalTransition: false,
      breadcrumb: { show: false },
      // Explicit per-division color (indexed by the division's position in
      // this array, not by ECharts' default value-descending sort) so the
      // canonical Imprint palette order is guaranteed regardless of data.
      data: divisions.map((d, i) => ({
        ...d,
        itemStyle: { color: t.palette[i] },
      })),
      itemStyle: {
        borderColor: t.pageBg,
        borderWidth: 3,
        gapWidth: 3,
      },
      levels: [
        {
          // depth 0 — invisible root container, no header of its own
          upperLabel: { show: false },
          itemStyle: { borderWidth: 0, gapWidth: 0 },
        },
        {
          // depth 1 — divisions: colored per Imprint palette above.
          // colorSaturation here sets the *lightness* range ECharts uses to
          // shade this division's own children (depth-2 project tiles) by
          // relative value — capped low enough that even the largest child
          // in a division stays dark enough for the fixed cream label to
          // clear 4.5:1 contrast. borderColorSaturation darkens the
          // division's own hue for the header strip, keeping it distinct
          // from both the page background and the project tiles nested
          // inside it.
          colorSaturation: [0.12, 0.24],
          itemStyle: { borderColorSaturation: 0.2, gapWidth: 4 },
          upperLabel: {
            show: true,
            height: 36,
            color: TILE_LABEL,
            fontSize: 16,
            fontWeight: 600,
          },
        },
        {
          // depth 2 — projects, shaded from the parent division color
          itemStyle: { borderColorSaturation: 0.65, gapWidth: 2 },
          label: {
            show: true,
            color: TILE_LABEL,
            fontSize: 15,
            fontWeight: 500,
            overflow: "truncate",
          },
        },
      ],
    },
  ],
});
