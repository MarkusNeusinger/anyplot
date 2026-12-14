// anyplot.ai
// treemap-basic: Basic Treemap
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14

const t = window.ANYPLOT_TOKENS;
// Text drawn on the data-colored tiles themselves (not the page background)
// stays a fixed light cream in both themes, since tile fill colors are
// identical between light/dark — only the page chrome around them flips.
const TILE_LABEL = "#FAF8F1";
const DARK = "#1A1A17";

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

// Blend a hex color toward the dark page tone; tile fills must not depend on the theme.
const shade = (hex, f) => {
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(hex, k) * (1 - f) + ch(DARK, k) * f).toString(16).padStart(2, "0")).join("");
};
// Label color with the higher contrast against a tile fill.
const lum = (hex) => {
  const ch = (k) => {
    const v = parseInt(hex.slice(1 + 2 * k, 3 + 2 * k), 16) / 255;
    return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4;
  };
  return 0.2126 * ch(0) + 0.7152 * ch(1) + 0.0722 * ch(2);
};
const labelOn = (hex) => ((lum(TILE_LABEL) + 0.05) / (lum(hex) + 0.05) >= (lum(hex) + 0.05) / (lum(DARK) + 0.05) ? TILE_LABEL : DARK);
// The largest project of a division keeps the Imprint hue; smaller ones darken up to 30 %.
const tree = divisions.map((div, i) => {
  const hue = t.palette[i % t.palette.length];
  const top = Math.max(...div.children.map((c) => c.value));
  return {
    ...div,
    itemStyle: { color: hue, borderColor: shade(hue, 0.55) },
    children: div.children.map((c) => {
      const fill = shade(hue, 0.3 * (1 - c.value / top));
      return { ...c, itemStyle: { color: fill }, label: { color: labelOn(fill) } };
    }),
  };
});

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
      data: tree,
      itemStyle: {
        borderColor: t.pageBg,
        borderWidth: 1.5,
        gapWidth: 2,
      },
      levels: [
        {
          // depth 0 — invisible root container, no header of its own
          upperLabel: { show: false },
          itemStyle: { borderWidth: 0, gapWidth: 0 },
        },
        {
          // depth 1 — divisions: their border is the darkened header strip
          itemStyle: { borderWidth: 3, gapWidth: 4 },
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
          itemStyle: { borderColor: t.pageBg, borderWidth: 1.5, gapWidth: 2 },
          label: {
            show: true,
            fontSize: 15,
            fontWeight: 500,
            overflow: "truncate",
          },
        },
      ],
    },
  ],
});
