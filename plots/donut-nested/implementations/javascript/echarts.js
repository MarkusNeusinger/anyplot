// anyplot.ai
// donut-nested: Nested Donut Chart
// Library: echarts 6.1.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-08-18

//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DEPARTMENT = "Department"; // role: level_1
const CATEGORY = "Expense category"; // role: level_2
const AMOUNT = "Budget ($ thousand)"; // role: value

// Data: replace this block with your own records, one object per row
// Company operating budget: expense categories (outer ring) roll up into
// departments (inner ring); categories are listed largest-first per department.
const data = [
  { [DEPARTMENT]: "Engineering", [CATEGORY]: "Salaries & Benefits", [AMOUNT]: 340 },
  { [DEPARTMENT]: "Engineering", [CATEGORY]: "Cloud Infrastructure", [AMOUNT]: 180 },
  { [DEPARTMENT]: "Engineering", [CATEGORY]: "Software Licenses", [AMOUNT]: 95 },
  { [DEPARTMENT]: "Marketing", [CATEGORY]: "Digital Advertising", [AMOUNT]: 150 },
  { [DEPARTMENT]: "Marketing", [CATEGORY]: "Content Production", [AMOUNT]: 80 },
  { [DEPARTMENT]: "Marketing", [CATEGORY]: "Events & Sponsorship", [AMOUNT]: 60 },
  { [DEPARTMENT]: "Sales", [CATEGORY]: "Sales Commissions", [AMOUNT]: 210 },
  { [DEPARTMENT]: "Sales", [CATEGORY]: "Travel & Entertainment", [AMOUNT]: 70 },
  { [DEPARTMENT]: "Sales", [CATEGORY]: "CRM Tools", [AMOUNT]: 40 },
  { [DEPARTMENT]: "Operations", [CATEGORY]: "Facilities", [AMOUNT]: 120 },
  { [DEPARTMENT]: "Operations", [CATEGORY]: "Logistics", [AMOUNT]: 95 },
  { [DEPARTMENT]: "Operations", [CATEGORY]: "IT Support", [AMOUNT]: 65 },
];

// Plot: reads only data and the constants above
// Fixed near-black / near-white label tones (not theme-driven: the data fill
// colors never change with theme, so label contrast is computed from the fill).
const LABEL_ON_LIGHT_FILL = "#1A1A17";
const LABEL_ON_DARK_FILL = "#F0EFE8";

function relativeLuminance(hex) {
  const c = hex.replace("#", "");
  const [r, g, b] = [0, 2, 4].map((i) => parseInt(c.substr(i, 2), 16) / 255);
  const lin = (v) => (v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4));
  return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b);
}
const labelColorFor = (hex) => (relativeLuminance(hex) > 0.55 ? LABEL_ON_LIGHT_FILL : LABEL_ON_DARK_FILL);

// Colour families: one palette hue per department, a lighter tint per category
const departments = [...new Set(data.map((d) => d[DEPARTMENT]))];
const innerData = departments.map((dept, i) => {
  const color = t.palette[i % t.palette.length];
  const total = data.filter((d) => d[DEPARTMENT] === dept).reduce((sum, d) => sum + d[AMOUNT], 0);
  return { name: dept, value: total, itemStyle: { color }, label: { color: labelColorFor(color) } };
});
const outerData = departments.flatMap((dept, i) =>
  data
    .filter((d) => d[DEPARTMENT] === dept)
    .map((d, ci) => ({
      name: d[CATEGORY],
      value: d[AMOUNT],
      itemStyle: { color: echarts.color.lift(t.palette[i % t.palette.length], Math.min(0.22 * ci, 0.42)) },
    }))
);

// --- Title (fontsize scales down if the descriptive prefix runs long) ------
const title = "Operating Budget by Department · donut-nested · javascript · echarts · anyplot.ai";
const titleFontSize = Math.round(22 * Math.min(1, 67 / title.length));

// --- Init --------------------------------------------------------------------
const chart = echarts.init(document.getElementById("container"));

// --- Option -------------------------------------------------------------------
chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: title,
    left: "center",
    top: 28,
    textStyle: { color: t.ink, fontSize: titleFontSize, fontWeight: 600 },
  },
  tooltip: {
    trigger: "item",
    formatter: "{b}: ${c}k ({d}%)",
  },
  legend: {
    bottom: 12,
    left: "center",
    width: "90%",
    itemWidth: 14,
    itemHeight: 14,
    itemGap: 16,
    textStyle: { color: t.inkSoft, fontSize: 13 },
    data: outerData.map((c) => c.name),
  },
  series: [
    {
      name: DEPARTMENT,
      type: "pie",
      center: ["50%", "53%"],
      radius: ["0%", "30%"],
      padAngle: 2,
      label: {
        show: true,
        position: "inside",
        formatter: "{b}",
        fontSize: 16,
        fontWeight: 600,
      },
      labelLine: { show: false },
      itemStyle: { borderColor: t.pageBg, borderWidth: 3 },
      data: innerData,
    },
    {
      name: CATEGORY,
      type: "pie",
      center: ["50%", "53%"],
      radius: ["40%", "68%"],
      padAngle: 1.5,
      minShowLabelAngle: 12,
      label: {
        show: true,
        position: "outside",
        formatter: "{b}",
        fontSize: 13,
        color: t.inkSoft,
      },
      labelLine: { length: 14, length2: 10, lineStyle: { color: t.grid } },
      labelLayout: { hideOverlap: true },
      itemStyle: { borderColor: t.pageBg, borderWidth: 3 },
      data: outerData,
    },
  ],
});
