// anyplot.ai
// sunburst-basic: Basic Sunburst Chart
// Library: echarts 6.1.0 | JavaScript 22.23.1
// Quality: pending | Created: 2026-07-26

//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DEPARTMENT = "Department"; // role: level_1
const TEAM = "Team"; // role: level_2
const PROJECT = "Project"; // role: level_3
const BUDGET = "Budget (k USD)"; // role: value

// Data: R&D budget allocation, department -> team -> project
const data = [
  { [DEPARTMENT]: "Engineering", [TEAM]: "Platform", [PROJECT]: "Core API", [BUDGET]: 420 },
  { [DEPARTMENT]: "Engineering", [TEAM]: "Platform", [PROJECT]: "Infra Migration", [BUDGET]: 260 },
  { [DEPARTMENT]: "Engineering", [TEAM]: "Product", [PROJECT]: "Mobile App", [BUDGET]: 380 },
  { [DEPARTMENT]: "Engineering", [TEAM]: "Product", [PROJECT]: "Web App", [BUDGET]: 310 },
  { [DEPARTMENT]: "Engineering", [TEAM]: "Data Science", [PROJECT]: "ML Models", [BUDGET]: 300 },
  { [DEPARTMENT]: "Engineering", [TEAM]: "Data Science", [PROJECT]: "Analytics", [BUDGET]: 190 },
  { [DEPARTMENT]: "Sales", [TEAM]: "Enterprise", [PROJECT]: "Key Accounts", [BUDGET]: 340 },
  { [DEPARTMENT]: "Sales", [TEAM]: "Enterprise", [PROJECT]: "New Business", [BUDGET]: 210 },
  { [DEPARTMENT]: "Sales", [TEAM]: "SMB", [PROJECT]: "Inbound", [BUDGET]: 160 },
  { [DEPARTMENT]: "Sales", [TEAM]: "SMB", [PROJECT]: "Outbound", [BUDGET]: 140 },
  { [DEPARTMENT]: "Marketing", [TEAM]: "Brand", [PROJECT]: "Content", [BUDGET]: 150 },
  { [DEPARTMENT]: "Marketing", [TEAM]: "Brand", [PROJECT]: "Design", [BUDGET]: 120 },
  { [DEPARTMENT]: "Marketing", [TEAM]: "Growth", [PROJECT]: "Paid Ads", [BUDGET]: 220 },
  { [DEPARTMENT]: "Marketing", [TEAM]: "Growth", [PROJECT]: "SEO", [BUDGET]: 130 },
  { [DEPARTMENT]: "Operations", [TEAM]: "Finance", [PROJECT]: "Accounting", [BUDGET]: 130 },
  { [DEPARTMENT]: "Operations", [TEAM]: "Finance", [PROJECT]: "Payroll", [BUDGET]: 110 },
  { [DEPARTMENT]: "Operations", [TEAM]: "HR", [PROJECT]: "Recruiting", [BUDGET]: 95 },
  { [DEPARTMENT]: "Operations", [TEAM]: "HR", [PROJECT]: "Benefits", [BUDGET]: 85 },
];

// Plot: reads only data and the constants above
// Label ink with the higher contrast against a fill (WCAG relative luminance)
const lum = (hex) => {
  const lin = (c) => ((c /= 255) <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4);
  const [r, g, b] = echarts.color.parse(hex);
  return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b);
};
const inkOn = (fill) => (lum(fill) > 0.3 ? "#1A1A17" : "#FFFFFF");

const departments = [...new Set(data.map((d) => d[DEPARTMENT]))];
const tree = departments.map((dept, i) => {
  const color = t.palette[i % t.palette.length];
  const teamFill = echarts.color.lerp(0.35, [color, "#FFFFFF"]);
  const projectFill = echarts.color.lerp(0.6, [color, "#FFFFFF"]);
  const rows = data.filter((d) => d[DEPARTMENT] === dept);
  const teams = [...new Set(rows.map((d) => d[TEAM]))];
  return {
    name: dept,
    itemStyle: { color },
    label: { color: inkOn(color) },
    children: teams.map((team) => ({
      name: team,
      itemStyle: { color: teamFill },
      label: { color: inkOn(teamFill) },
      children: rows
        .filter((d) => d[TEAM] === team)
        .map((d) => ({
          name: d[PROJECT],
          value: d[BUDGET],
          itemStyle: { color: projectFill },
          label: { color: inkOn(projectFill) },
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
  tooltip: { formatter: (p) => `${p.name}: ${p.value}k USD` },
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
