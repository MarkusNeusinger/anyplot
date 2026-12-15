// anyplot.ai
// sunburst-basic: Basic Sunburst Chart
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const LEVEL_1 = "level_1"; // role: level_1
const LEVEL_2 = "level_2"; // role: level_2
const LEVEL_3 = "level_3"; // role: level_3
const SIZE = "Size (MB)"; // role: value

// Data: local drive usage, one row per leaf folder (MB)
const data = [
  { [LEVEL_1]: "Documents", [LEVEL_2]: "Reports", [LEVEL_3]: "Q1 Report", [SIZE]: 80 },
  { [LEVEL_1]: "Documents", [LEVEL_2]: "Reports", [LEVEL_3]: "Q2 Report", [SIZE]: 60 },
  { [LEVEL_1]: "Documents", [LEVEL_2]: "Invoices", [LEVEL_3]: "Acme Corp", [SIZE]: 55 },
  { [LEVEL_1]: "Documents", [LEVEL_2]: "Invoices", [LEVEL_3]: "Northwind", [SIZE]: 45 },
  { [LEVEL_1]: "Documents", [LEVEL_2]: "Contracts", [LEVEL_3]: "Globex Lease", [SIZE]: 50 },
  { [LEVEL_1]: "Documents", [LEVEL_2]: "Contracts", [LEVEL_3]: "Initech NDA", [SIZE]: 30 },
  { [LEVEL_1]: "Photos", [LEVEL_2]: "Vacation", [LEVEL_3]: "Summer 2024", [SIZE]: 95 },
  { [LEVEL_1]: "Photos", [LEVEL_2]: "Vacation", [LEVEL_3]: "Winter 2024", [SIZE]: 65 },
  { [LEVEL_1]: "Photos", [LEVEL_2]: "Family", [LEVEL_3]: "Birthdays", [SIZE]: 70 },
  { [LEVEL_1]: "Photos", [LEVEL_2]: "Family", [LEVEL_3]: "Holidays", [SIZE]: 50 },
  { [LEVEL_1]: "Code", [LEVEL_2]: "Frontend", [LEVEL_3]: "React App", [SIZE]: 90 },
  { [LEVEL_1]: "Code", [LEVEL_2]: "Frontend", [LEVEL_3]: "UI Kit", [SIZE]: 60 },
  { [LEVEL_1]: "Code", [LEVEL_2]: "Backend", [LEVEL_3]: "API Server", [SIZE]: 65 },
  { [LEVEL_1]: "Code", [LEVEL_2]: "Backend", [LEVEL_3]: "Database", [SIZE]: 45 },
  { [LEVEL_1]: "Videos", [LEVEL_2]: "Tutorials", [LEVEL_3]: "Beginner", [SIZE]: 55 },
  { [LEVEL_1]: "Videos", [LEVEL_2]: "Tutorials", [LEVEL_3]: "Advanced", [SIZE]: 35 },
  { [LEVEL_1]: "Videos", [LEVEL_2]: "Clips", [LEVEL_3]: "Highlights", [SIZE]: 30 },
  { [LEVEL_1]: "Videos", [LEVEL_2]: "Clips", [LEVEL_3]: "Bloopers", [SIZE]: 20 },
];

// Plot: reads only data and the constants above
// --- Hierarchy levels derived from the leaf rows ------------------------------
// Each parent's value is the sum of its children, so every ring shares the same
// total and order: a parent arc spans exactly its children's combined angle.
const level1 = [...new Set(data.map((d) => d[LEVEL_1]))].map((label) => ({
  label,
  value: data.filter((d) => d[LEVEL_1] === label).reduce((s, d) => s + d[SIZE], 0),
}));

const level2Keys = [...new Set(data.map((d) => `${d[LEVEL_1]}\u0000${d[LEVEL_2]}`))];
const level2 = level2Keys.map((key) => {
  const [l1, label] = key.split("\u0000");
  return {
    parent: level1.findIndex((p) => p.label === l1),
    label,
    value: data.filter((d) => d[LEVEL_1] === l1 && d[LEVEL_2] === label).reduce((s, d) => s + d[SIZE], 0),
  };
});

const level3 = data.map((d) => ({
  parent: level2Keys.indexOf(`${d[LEVEL_1]}\u0000${d[LEVEL_2]}`),
  label: d[LEVEL_3],
  value: d[SIZE],
}));

// --- Branch coloring: same hue per branch, lighter tint per outward ring ----
// Tints mix toward white (not the page background) so data colors stay
// identical between light and dark themes — only chrome flips.
const branchColors = level1.map((_, i) => t.palette[i] ?? t.inkSoft); // past the eighth branch: neutral grey

function tint(hex, amount) {
  const n = parseInt(hex.slice(1), 16);
  const mix = (c) => Math.round(c + (255 - c) * amount);
  const r = mix((n >> 16) & 255);
  const g = mix((n >> 8) & 255);
  const b = mix(n & 255);
  return `#${[r, g, b].map((c) => c.toString(16).padStart(2, "0")).join("")}`;
}

function relativeLuminance(r, g, b) {
  const lin = (c) => {
    const s = c / 255;
    return s <= 0.03928 ? s / 12.92 : Math.pow((s + 0.055) / 1.055, 2.4);
  };
  return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b);
}

function contrastRatio(l1, l2) {
  const lighter = Math.max(l1, l2);
  const darker = Math.min(l1, l2);
  return (lighter + 0.05) / (darker + 0.05);
}

function labelColorFor(hex) {
  const n = parseInt(hex.slice(1), 16);
  const luminance = relativeLuminance((n >> 16) & 255, (n >> 8) & 255, n & 255);
  const darkContrast = contrastRatio(luminance, relativeLuminance(0x1a, 0x1a, 0x17));
  const lightContrast = contrastRatio(luminance, relativeLuminance(0xf0, 0xef, 0xe8));
  return darkContrast >= lightContrast ? "#1A1A17" : "#F0EFE8";
}

const level1Colors = level1.map((d, i) => branchColors[i]);
const level2Colors = level2.map((d) => tint(branchColors[d.parent], 0.35));
const level3Colors = level3.map((d) => tint(branchColors[level2[d.parent].parent], 0.6));

// --- Breadcrumb paths for tooltips (leaf-level detail is hover-only) --------
const level1Paths = level1.map((d) => d.label);
const level2Paths = level2.map((d) => `${level1[d.parent].label} ▸ ${d.label}`);
const level3Paths = level3.map((d) => {
  const mid = level2[d.parent];
  return `${level1[mid.parent].label} ▸ ${mid.label} ▸ ${d.label}`;
});

// --- Custom plugin: draw labels directly on segments wide enough to hold ----
// them (the sunburst spec calls for labeling major segments only, leaving
// smaller ones to the interactive tooltip).
const MIN_LABEL_ANGLE = (20 * Math.PI) / 180;

const radialLabels = {
  id: "radialLabels",
  afterDatasetsDraw(chart) {
    const { ctx } = chart;
    ctx.save();
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    chart.data.datasets.forEach((dataset, dsIndex) => {
      if (!dataset.sliceLabels) return;
      const meta = chart.getDatasetMeta(dsIndex);
      meta.data.forEach((arc, i) => {
        const { startAngle, endAngle } = arc.getProps(["startAngle", "endAngle"], true);
        if (endAngle - startAngle < MIN_LABEL_ANGLE) return;
        const { x, y } = arc.getCenterPoint(true);
        ctx.font = dataset.labelFont;
        ctx.fillStyle = dataset.sliceLabelColors[i];
        ctx.fillText(dataset.sliceLabels[i], x, y);
      });
    });
    ctx.restore();
  },
};
Chart.register(radialLabels);

// --- Mount -------------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Chart: three concentric doughnut rings = one sunburst ------------------
// Dataset order matters: Chart.js draws dataset 0 as the outermost ring, so
// the leaf level (level3) comes first and the root level (level1) comes last.
new Chart(canvas, {
  type: "doughnut",
  data: {
    datasets: [
      {
        data: level3.map((d) => d.value),
        backgroundColor: level3Colors,
        borderColor: t.pageBg,
        borderWidth: 2,
        spacing: 2,
        weight: 1,
        paths: level3Paths,
        sliceLabels: level3.map((d) => d.label),
        sliceLabelColors: level3Colors.map(labelColorFor),
        labelFont: "500 15px sans-serif",
      },
      {
        data: level2.map((d) => d.value),
        backgroundColor: level2Colors,
        borderColor: t.pageBg,
        borderWidth: 2,
        spacing: 2,
        weight: 1,
        paths: level2Paths,
        sliceLabels: level2.map((d) => d.label),
        sliceLabelColors: level2Colors.map(labelColorFor),
        labelFont: "500 15px sans-serif",
      },
      {
        data: level1.map((d) => d.value),
        backgroundColor: level1Colors,
        borderColor: t.pageBg,
        borderWidth: 2,
        spacing: 2,
        weight: 1,
        paths: level1Paths,
        sliceLabels: level1.map((d) => d.label),
        sliceLabelColors: level1Colors.map(labelColorFor),
        labelFont: "600 20px sans-serif",
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    cutout: "8%",
    plugins: {
      title: {
        display: true,
        text: "sunburst-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
        padding: { bottom: 24 },
      },
      legend: { display: false },
      tooltip: {
        callbacks: {
          title: (items) => items[0].dataset.paths[items[0].dataIndex],
          label: (item) => `${item.parsed} MB`,
        },
      },
    },
  },
});
