// anyplot.ai
// treemap-basic: Basic Treemap
// Library: echarts 6.1.0 | JavaScript 22.24.0
// Quality: 86/100 | Updated: 2026-12-26

const t = window.ANYPLOT_TOKENS;
// Tile fills are identical in both themes, so text on them is picked per tile
// from its fill: cream on dark tiles, page-dark ink on light ones.
const CREAM = "#FAF8F1";
const DARK_INK = "#1A1A17";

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
const hex = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
const mix = (c1, c2, f) =>
  "#" +
  [0, 1, 2]
    .map((k) => Math.round(hex(c1, k) + (hex(c2, k) - hex(c1, k)) * f).toString(16).padStart(2, "0"))
    .join("");
const lum = (c) => {
  const [r, g, b] = [0, 1, 2].map((k) => {
    const v = hex(c, k) / 255;
    return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
};
const fmt = (v) => v.toLocaleString("en-US");

const divisions = [...new Set(data.map((d) => d[DIVISION]))].map((name, i) => {
  const rows = data.filter((d) => d[DIVISION] === name);
  const top = Math.max(...rows.map((d) => d[BUDGET]));
  const base = t.palette[i % t.palette.length];
  return {
    name,
    itemStyle: { color: base },
    children: rows.map((d) => {
      // the largest project keeps the Imprint hue; smaller ones step darker
      const fill = mix(base, DARK_INK, 0.45 * (1 - d[BUDGET] / top));
      return {
        name: d[PROJECT],
        value: d[BUDGET],
        itemStyle: { color: fill, borderColor: mix(fill, CREAM, 0.22) },
        label: { color: lum(fill) > 0.25 ? DARK_INK : CREAM },
      };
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
  title: [
    {
      text: "treemap-basic · javascript · echarts · anyplot.ai",
      left: "center",
      top: 12,
      textStyle: { color: t.ink, fontSize: 22 },
    },
    {
      // centered in the free band between the title and the rectangles
      text: "Rectangle area = " + BUDGET,
      left: "center",
      top: 58,
      textStyle: { color: t.inkSoft, fontSize: 16, fontWeight: "normal" },
    },
  ],
  tooltip: {
    trigger: "item",
    confine: true,
    formatter: (p) => {
      const path = p.treePathInfo.map((n) => n.name).filter(Boolean);
      return `${path[0]}<br/><b>${p.name}</b><br/>${BUDGET}: ${fmt(p.value)}`;
    },
  },
  series: [
    {
      type: "treemap",
      top: 100,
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
      data: divisions,
      itemStyle: { borderColor: t.pageBg, borderWidth: 1, gapWidth: 2 },
      levels: [
        {
          // depth 0 — invisible root container, no header of its own
          upperLabel: { show: false },
          itemStyle: { borderWidth: 0, gapWidth: 0 },
        },
        {
          // depth 1 — divisions: header strip in the division's Imprint color
          itemStyle: { borderColorSaturation: 0.2, borderWidth: 0, gapWidth: 6 },
          upperLabel: {
            show: true,
            height: 36,
            color: CREAM,
            fontSize: 16,
            fontWeight: 600,
          },
        },
        {
          // depth 2 — projects: thin border a touch lighter than the fill
          itemStyle: { borderWidth: 1, gapWidth: 1 },
          label: {
            show: true,
            fontSize: 15,
            fontWeight: 500,
            overflow: "break",
            formatter: (p) => `${p.name}\n${fmt(p.value)}`,
          },
        },
      ],
    },
  ],
});
