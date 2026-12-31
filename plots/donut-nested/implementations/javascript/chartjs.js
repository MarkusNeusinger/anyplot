// anyplot.ai
// donut-nested: Nested Donut Chart
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DEPARTMENT = "Department"; // role: level_1
const CATEGORY = "Expense category"; // role: level_2
const BUDGET = "Budget (million USD)"; // role: value

// Data: company budget, one row per expense category. Rows are grouped by
// department, so the two rings' arc boundaries line up radially.
const data = [
  { [DEPARTMENT]: "Engineering", [CATEGORY]: "R&D", [BUDGET]: 18 },
  { [DEPARTMENT]: "Engineering", [CATEGORY]: "Infrastructure", [BUDGET]: 9 },
  { [DEPARTMENT]: "Engineering", [CATEGORY]: "QA", [BUDGET]: 6 },
  { [DEPARTMENT]: "Marketing", [CATEGORY]: "Advertising", [BUDGET]: 10 },
  { [DEPARTMENT]: "Marketing", [CATEGORY]: "Content", [BUDGET]: 6 },
  { [DEPARTMENT]: "Marketing", [CATEGORY]: "Events", [BUDGET]: 4 },
  { [DEPARTMENT]: "Sales", [CATEGORY]: "Direct Sales", [BUDGET]: 14 },
  { [DEPARTMENT]: "Sales", [CATEGORY]: "Partnerships", [BUDGET]: 5 },
  { [DEPARTMENT]: "Sales", [CATEGORY]: "Customer Success", [BUDGET]: 6 },
  { [DEPARTMENT]: "Operations", [CATEGORY]: "Facilities", [BUDGET]: 8 },
  { [DEPARTMENT]: "Operations", [CATEGORY]: "Logistics", [BUDGET]: 5 },
];

// Plot: reads only data and the constants above
// --- Color families: children share their parent's hue at rising lightness -
function hexToHsl(hex) {
  const r = parseInt(hex.slice(1, 3), 16) / 255;
  const g = parseInt(hex.slice(3, 5), 16) / 255;
  const b = parseInt(hex.slice(5, 7), 16) / 255;
  const max = Math.max(r, g, b);
  const min = Math.min(r, g, b);
  let h = 0;
  let s = 0;
  const l = (max + min) / 2;
  if (max !== min) {
    const d = max - min;
    s = l > 0.5 ? d / (2 - max - min) : d / (max + min);
    if (max === r) h = (g - b) / d + (g < b ? 6 : 0);
    else if (max === g) h = (b - r) / d + 2;
    else h = (r - g) / d + 4;
    h /= 6;
  }
  return [h * 360, s * 100, l * 100];
}

function hslToHex(h, s, l) {
  const sf = s / 100;
  const lf = l / 100;
  const c = (1 - Math.abs(2 * lf - 1)) * sf;
  const x = c * (1 - Math.abs(((h / 60) % 2) - 1));
  const m = lf - c / 2;
  let rgb;
  if (h < 60) rgb = [c, x, 0];
  else if (h < 120) rgb = [x, c, 0];
  else if (h < 180) rgb = [0, c, x];
  else if (h < 240) rgb = [0, x, c];
  else if (h < 300) rgb = [x, 0, c];
  else rgb = [c, 0, x];
  const toHex = (v) =>
    Math.round((v + m) * 255)
      .toString(16)
      .padStart(2, "0");
  return `#${toHex(rgb[0])}${toHex(rgb[1])}${toHex(rgb[2])}`;
}

function childShade(baseHex, index, count) {
  const [h, s, l] = hexToHsl(baseHex);
  // Spread the siblings over a fixed range below the cap so each gets its own step.
  const top = Math.min(l + 36, 88);
  const bottom = Math.min(l + 12, top - 22);
  const step = count > 1 ? (top - bottom) / (count - 1) : 0;
  const lightness = bottom + step * index;
  return hslToHex(h, s, lightness);
}

// --- Flatten into the two rings ---------------------------------------------
const departmentLabels = [...new Set(data.map((d) => d[DEPARTMENT]))];
const departmentColors = departmentLabels.map((_, i) => t.palette[i % t.palette.length]);
const departmentTotals = departmentLabels.map((dep) =>
  data.filter((d) => d[DEPARTMENT] === dep).reduce((sum, d) => sum + d[BUDGET], 0),
);

const categoryLabels = data.map((d) => d[CATEGORY]);
const categoryValues = data.map((d) => d[BUDGET]);
const categoryColors = data.map((d) => {
  const siblings = data.filter((r) => r[DEPARTMENT] === d[DEPARTMENT]);
  return childShade(
    departmentColors[departmentLabels.indexOf(d[DEPARTMENT])],
    siblings.indexOf(d),
    siblings.length,
  );
});
const grandTotal = departmentTotals.reduce((sum, v) => sum + v, 0);

// --- Mount -------------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Plugin: direct labels on the department ring's large segments ---------
// (Chart.js draws dataset 0 as the outermost ring, working inward, so dataset
// index 1 — the department ring — is the one with enough radial room and few
// enough segments for on-arc labels; the finer category ring gets a legend.)
const ringLabelsPlugin = {
  id: "ringLabels",
  afterDatasetsDraw(chart) {
    const { ctx } = chart;
    const meta = chart.getDatasetMeta(1);
    ctx.save();
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.lineJoin = "round";
    meta.data.forEach((arc, i) => {
      const angle = (arc.startAngle + arc.endAngle) / 2;
      const radius = (arc.innerRadius + arc.outerRadius) / 2;
      const x = arc.x + Math.cos(angle) * radius;
      const y = arc.y + Math.sin(angle) * radius;

      ctx.font = "600 21px sans-serif";
      ctx.strokeStyle = "rgba(0,0,0,0.35)";
      ctx.lineWidth = 4;
      ctx.strokeText(departmentLabels[i], x, y - 14);
      ctx.fillStyle = "#FFFFFF";
      ctx.fillText(departmentLabels[i], x, y - 14);

      ctx.font = "400 20px sans-serif";
      ctx.strokeText(`$${departmentTotals[i]}M`, x, y + 14);
      ctx.fillText(`$${departmentTotals[i]}M`, x, y + 14);
    });

    // Category ring: name the larger segments on their arc; smaller ones stay in the legend.
    chart.getDatasetMeta(0).data.forEach((arc, i) => {
      if (categoryValues[i] / grandTotal < 0.1) return;
      const angle = (arc.startAngle + arc.endAngle) / 2;
      const radius = (arc.innerRadius + arc.outerRadius) / 2;
      const x = arc.x + Math.cos(angle) * radius;
      const y = arc.y + Math.sin(angle) * radius;
      ctx.font = "600 19px sans-serif";
      ctx.strokeStyle = "rgba(0,0,0,0.35)";
      ctx.lineWidth = 4;
      ctx.fillStyle = "#FFFFFF";
      ctx.strokeText(categoryLabels[i], x, y);
      ctx.fillText(categoryLabels[i], x, y);
    });

    // Center label in the donut hole: the grand total ties the two rings
    // together into one headline number rather than a plain breakdown.
    const center = meta.data[0];
    ctx.font = "400 17px sans-serif";
    ctx.fillStyle = t.inkSoft;
    ctx.strokeStyle = "transparent";
    ctx.lineWidth = 0;
    ctx.fillText("Total Budget", center.x, center.y - 16);
    ctx.font = "700 30px sans-serif";
    ctx.fillStyle = t.ink;
    ctx.fillText(`$${grandTotal}M`, center.x, center.y + 16);
    ctx.restore();
  },
};

// --- Chart -------------------------------------------------------------------
new Chart(canvas, {
  type: "doughnut",
  data: {
    labels: categoryLabels,
    datasets: [
      {
        label: CATEGORY,
        data: categoryValues,
        backgroundColor: categoryColors,
        borderColor: t.pageBg,
        borderWidth: 3,
        weight: 1.4,
      },
      {
        label: DEPARTMENT,
        data: departmentTotals,
        backgroundColor: departmentColors,
        borderColor: t.pageBg,
        borderWidth: 3,
        weight: 1,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    cutout: "34%",
    layout: {
      padding: { left: 50, right: 50, top: 10, bottom: 10 },
    },
    plugins: {
      title: {
        display: true,
        text: "donut-nested · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "500" },
        padding: { bottom: 24 },
      },
      legend: {
        position: "right",
        // The default click hides arc i in every ring, which would pull a department
        // arc out of the inner ring and break the radial alignment; the key is static.
        onClick: () => {},
        labels: {
          color: t.inkSoft,
          font: { size: 15 },
          boxWidth: 16,
          boxHeight: 16,
          padding: 10,
          generateLabels() {
            return categoryLabels.map((text, i) => ({
              text,
              fillStyle: categoryColors[i],
              strokeStyle: categoryColors[i],
              fontColor: t.inkSoft,
              lineWidth: 0,
              index: i,
              datasetIndex: 0,
            }));
          },
        },
      },
      tooltip: {
        callbacks: {
          title: () => "",
          label(ctx) {
            const label =
              ctx.datasetIndex === 0
                ? categoryLabels[ctx.dataIndex]
                : departmentLabels[ctx.dataIndex];
            return `${label}: $${ctx.parsed}M`;
          },
        },
      },
    },
  },
  plugins: [ringLabelsPlugin],
});
