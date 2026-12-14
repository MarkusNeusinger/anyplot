// anyplot.ai
// sunburst-basic: Basic Sunburst Chart
// Library: echarts 6.1.0 | JavaScript 22.23.1
// Quality: pending | Created: 2026-07-26

//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const LEVEL_1 = "Department";  // role: level_1
const LEVEL_2 = "Team";  // role: level_2
const LEVEL_3 = "Project";  // role: level_3
const VALUE = "Budget ($k)";  // role: value

// Data: R&D budget allocation, department -> team -> project ($k)
const data = [
  { [LEVEL_1]: "Engineering", [LEVEL_2]: "Platform", [LEVEL_3]: "Core API", [VALUE]: 420 },
  { [LEVEL_1]: "Engineering", [LEVEL_2]: "Platform", [LEVEL_3]: "Infra Migration", [VALUE]: 260 },
  { [LEVEL_1]: "Engineering", [LEVEL_2]: "Product", [LEVEL_3]: "Mobile App", [VALUE]: 380 },
  { [LEVEL_1]: "Engineering", [LEVEL_2]: "Product", [LEVEL_3]: "Web App", [VALUE]: 310 },
  { [LEVEL_1]: "Engineering", [LEVEL_2]: "Data Science", [LEVEL_3]: "ML Models", [VALUE]: 300 },
  { [LEVEL_1]: "Engineering", [LEVEL_2]: "Data Science", [LEVEL_3]: "Analytics", [VALUE]: 190 },
  { [LEVEL_1]: "Sales", [LEVEL_2]: "Enterprise", [LEVEL_3]: "Key Accounts", [VALUE]: 340 },
  { [LEVEL_1]: "Sales", [LEVEL_2]: "Enterprise", [LEVEL_3]: "New Business", [VALUE]: 210 },
  { [LEVEL_1]: "Sales", [LEVEL_2]: "SMB", [LEVEL_3]: "Inbound", [VALUE]: 160 },
  { [LEVEL_1]: "Sales", [LEVEL_2]: "SMB", [LEVEL_3]: "Outbound", [VALUE]: 140 },
  { [LEVEL_1]: "Marketing", [LEVEL_2]: "Brand", [LEVEL_3]: "Content", [VALUE]: 150 },
  { [LEVEL_1]: "Marketing", [LEVEL_2]: "Brand", [LEVEL_3]: "Design", [VALUE]: 120 },
  { [LEVEL_1]: "Marketing", [LEVEL_2]: "Growth", [LEVEL_3]: "Paid Ads", [VALUE]: 220 },
  { [LEVEL_1]: "Marketing", [LEVEL_2]: "Growth", [LEVEL_3]: "SEO", [VALUE]: 130 },
  { [LEVEL_1]: "Operations", [LEVEL_2]: "Finance", [LEVEL_3]: "Accounting", [VALUE]: 130 },
  { [LEVEL_1]: "Operations", [LEVEL_2]: "Finance", [LEVEL_3]: "Payroll", [VALUE]: 110 },
  { [LEVEL_1]: "Operations", [LEVEL_2]: "HR", [LEVEL_3]: "Recruiting", [VALUE]: 95 },
  { [LEVEL_1]: "Operations", [LEVEL_2]: "HR", [LEVEL_3]: "Benefits", [VALUE]: 85 },
];

// Plot: reads only data and the constants above
// A branch keeps its Imprint color on the root ring; team and project rings
// are lighter tints of it, and each label takes the higher-contrast ink.
const mix = (hex, f) =>
  "#" + [0, 1, 2].map((k) => {
    const c = parseInt(hex.slice(1 + 2 * k, 3 + 2 * k), 16);
    return Math.round(c + (255 - c) * f).toString(16).padStart(2, "0");
  }).join("");
const lum = (hex) => {
  const [r, g, b] = [0, 1, 2].map((k) => {
    const c = parseInt(hex.slice(1 + 2 * k, 3 + 2 * k), 16) / 255;
    return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
};
const textOn = (hex) => (lum(hex) > 0.18 ? "#1A1A17" : "#FFFFFF");

const departments = [...new Set(data.map((d) => d[LEVEL_1]))];
const tree = departments.map((dept, i) => {
  const fills = [t.palette[i % t.palette.length], mix(t.palette[i % t.palette.length], 0.35), mix(t.palette[i % t.palette.length], 0.6)];
  const rows = data.filter((d) => d[LEVEL_1] === dept);
  const teams = [...new Set(rows.map((d) => d[LEVEL_2]))];
  return {
    name: dept,
    itemStyle: { color: fills[0] },
    label: { color: textOn(fills[0]) },
    children: teams.map((team) => ({
      name: team,
      itemStyle: { color: fills[1] },
      label: { color: textOn(fills[1]) },
      children: rows.filter((d) => d[LEVEL_2] === team).map((d) => ({
        name: d[LEVEL_3],
        value: d[VALUE],
        itemStyle: { color: fills[2] },
        label: { color: textOn(fills[2]) },
      })),
    })),
  };
});

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "sunburst-basic · javascript · echarts · anyplot.ai",
    left: "center",
    top: 24,
    textStyle: { color: t.ink, fontSize: 22 },
  },
  tooltip: { formatter: (p) => `${p.name}: $${p.value}k` },
  series: [
    {
      type: "sunburst",
      center: ["50%", "54%"],
      sort: null,
      emphasis: { focus: "ancestor" },
      itemStyle: { borderColor: t.pageBg, borderWidth: 3 },
      label: { rotate: "radial", overflow: "truncate" },
      levels: [
        {},
        { r0: 0, r: "38%", label: { fontSize: 19, fontWeight: "bold" } },
        { r0: "38%", r: "64%", label: { fontSize: 15 } },
        { r0: "64%", r: "80%", label: { fontSize: 13, rotate: "tangential" } },
      ],
      data: tree,
    },
  ],
});
