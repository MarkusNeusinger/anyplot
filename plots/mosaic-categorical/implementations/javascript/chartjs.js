// anyplot.ai
// mosaic-categorical: Mosaic Plot for Categorical Association Analysis
// Library: chartjs 4.4.7 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-02

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DEPARTMENT = "Department"; // role: category_1
const WORK_MODE = "Work mode"; // role: category_2
const EMPLOYEES = "Employees"; // role: frequency

// Data: survey of employees, department x work mode contingency table
const counts = {
  Engineering: { Remote: 180, Hybrid: 90, Onsite: 30 },
  Sales: { Remote: 40, Hybrid: 60, Onsite: 100 },
  Marketing: { Remote: 70, Hybrid: 50, Onsite: 30 },
  Support: { Remote: 20, Hybrid: 40, Onsite: 90 },
};
const data = Object.entries(counts).flatMap(([dept, row]) =>
  Object.entries(row).map(([mode, n]) => ({
    [DEPARTMENT]: dept,
    [WORK_MODE]: mode,
    [EMPLOYEES]: n,
  })),
);

// Plot: reads only data and the constants above
const departments = [...new Set(data.map((d) => d[DEPARTMENT]))];
const workModes = [...new Set(data.map((d) => d[WORK_MODE]))];
const cell = (dept, mode) =>
  data.find((d) => d[DEPARTMENT] === dept && d[WORK_MODE] === mode)?.[
    EMPLOYEES
  ] ?? 0;
const deptTotals = departments.map((dept) =>
  workModes.reduce((sum, mode) => sum + cell(dept, mode), 0),
);
const grandTotal = deptTotals.reduce((sum, n) => sum + n, 0);

// Column edges in [0, 1]: width = marginal share of each department.
const colEdges = [0];
deptTotals.forEach((total) =>
  colEdges.push(colEdges[colEdges.length - 1] + total / grandTotal),
);
// Stacked boundaries within a column: height = conditional share of a work mode.
const share = (colIndex, modeIndex) =>
  cell(departments[colIndex], workModes[modeIndex]) / deptTotals[colIndex];
const bottomOf = (colIndex, modeIndex) =>
  workModes
    .slice(0, modeIndex)
    .reduce((sum, _, k) => sum + share(colIndex, k), 0);

// Each work mode is a pair of line datasets (lower and upper edge of its tiles
// in every column, columns separated by null gaps); the upper line fills down
// to the lower one, so Chart.js itself draws every tile. Small gaps in data
// units separate the tiles.
const gapX = 0.0035;
const gapY = 0.011;
const datasets = workModes.flatMap((mode, modeIndex) => {
  const lower = [];
  const upper = [];
  departments.forEach((_, colIndex) => {
    const x0 = colEdges[colIndex] + gapX / 2;
    const x1 = colEdges[colIndex + 1] - gapX / 2;
    const y0 = bottomOf(colIndex, modeIndex) + gapY / 2;
    const y1 = y0 - gapY / 2 + share(colIndex, modeIndex) - gapY / 2;
    lower.push({ x: x0, y: y0, colIndex }, { x: x1, y: y0, colIndex });
    upper.push({ x: x0, y: y1, colIndex }, { x: x1, y: y1, colIndex });
    if (colIndex < departments.length - 1) {
      lower.push({ x: null, y: null });
      upper.push({ x: null, y: null });
    }
  });
  const common = {
    type: "line",
    pointRadius: 0,
    pointHoverRadius: 0,
    borderWidth: 0,
    spanGaps: false,
    modeIndex,
  };
  return [
    { ...common, label: mode, data: lower, fill: false },
    {
      ...common,
      label: mode,
      data: upper,
      fill: "-1",
      backgroundColor: t.palette[modeIndex],
    },
  ];
});

// Value labels: contrast colour computed against the tile's own fill.
const readableTextColor = (hex) => {
  const [r, g, b] = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));
  return (0.299 * r + 0.587 * g + 0.114 * b) / 255 > 0.5 ? "#1A1A17" : "#FAF8F1";
};
const tileLabels = {
  id: "tileLabels",
  afterDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    ctx.save();
    ctx.font = "bold 16px sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    departments.forEach((_, colIndex) => {
      workModes.forEach((mode, modeIndex) => {
        const frac = share(colIndex, modeIndex);
        const w = (colEdges[colIndex + 1] - colEdges[colIndex]) * (scales.x.right - scales.x.left);
        const h = frac * (scales.y.bottom - scales.y.top);
        if (w < 70 || h < 36) return; // tile too small to hold a label
        const cx = scales.x.getPixelForValue((colEdges[colIndex] + colEdges[colIndex + 1]) / 2);
        const cy = scales.y.getPixelForValue(bottomOf(colIndex, modeIndex) + frac / 2);
        ctx.fillStyle = readableTextColor(t.palette[modeIndex]);
        ctx.fillText(`${Math.round(frac * 100)}%`, cx, cy);
      });
    });
    ctx.restore();
  },
};

// Hover resolves the tile under the cursor (not the nearest point), so the
// native tooltip reports the whole cell.
Chart.Interaction.modes.tile = (chart, event) => {
  const xv = chart.scales.x.getValueForPixel(event.x);
  const yv = chart.scales.y.getValueForPixel(event.y);
  const colIndex = colEdges.findIndex((edge, i) => i < departments.length && xv >= edge && xv < colEdges[i + 1]);
  if (colIndex < 0 || yv < 0 || yv > 1) return [];
  const modeIndex = workModes.findIndex((_, k) => yv >= bottomOf(colIndex, k) && yv < bottomOf(colIndex, k) + share(colIndex, k));
  if (modeIndex < 0) return [];
  const datasetIndex = modeIndex * 2 + 1;
  const index = colIndex * 3;
  const element = chart.getDatasetMeta(datasetIndex).data[index];
  return element ? [{ element, datasetIndex, index }] : [];
};

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "line",
  data: { datasets },
  plugins: [tileLabels],
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    parsing: false,
    layout: { padding: { top: 8, right: 16, bottom: 8, left: 8 } },
    interaction: { mode: "tile", intersect: false },
    plugins: {
      title: {
        display: true,
        text: "mosaic-categorical · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
      },
      subtitle: {
        display: true,
        text: "Engineering skews remote, Support skews onsite — hover a tile for exact counts",
        color: t.inkSoft,
        font: { size: 15, style: "italic" },
        padding: { bottom: 8 },
      },
      legend: {
        position: "right",
        labels: {
          color: t.ink,
          font: { size: 16 },
          boxWidth: 20,
          generateLabels: () =>
            workModes.map((mode, i) => ({
              text: mode,
              fillStyle: t.palette[i],
              strokeStyle: t.palette[i],
              lineWidth: 0,
            })),
        },
        title: { display: true, text: WORK_MODE, color: t.ink, font: { size: 16 } },
        onClick: () => {},
      },
      tooltip: {
        filter: (item) => item.datasetIndex % 2 === 1,
        callbacks: {
          title: (items) => {
            const { colIndex } = items[0].raw;
            return `${departments[colIndex]} · ${items[0].dataset.label}`;
          },
          label: (item) => {
            const { colIndex } = item.raw;
            const n = cell(departments[colIndex], item.dataset.label);
            return [
              `${n} employees`,
              `${Math.round((n / deptTotals[colIndex]) * 100)}% of ${departments[colIndex]}`,
              `${((n / grandTotal) * 100).toFixed(1)}% of all employees`,
            ];
          },
        },
      },
    },
    scales: {
      x: {
        type: "linear",
        min: 0,
        max: 1,
        grid: { display: false },
        border: { display: false },
        // One tick per column, centred under it and named after the department.
        afterBuildTicks: (axis) => {
          axis.ticks = departments.map((_, i) => ({
            value: (colEdges[i] + colEdges[i + 1]) / 2,
          }));
        },
        ticks: {
          color: t.ink,
          font: { size: 16, weight: "bold" },
          callback: (value) =>
            departments[colEdges.findIndex((e, i) => i < departments.length && value > e && value < colEdges[i + 1])],
        },
        title: {
          display: true,
          text: `${DEPARTMENT} (column width ∝ headcount share)`,
          color: t.ink,
          font: { size: 15 },
        },
      },
      y: {
        min: 0,
        max: 1,
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          callback: (value) => `${Math.round(value * 100)}%`,
        },
        grid: { color: t.grid },
        border: { display: false },
        title: {
          display: true,
          text: `Share within ${DEPARTMENT.toLowerCase()}`,
          color: t.ink,
          font: { size: 15 },
        },
      },
    },
  },
});
