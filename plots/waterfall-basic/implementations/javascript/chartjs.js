// anyplot.ai
// waterfall-basic: Basic Waterfall Chart
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: pending | Updated: 2027-01-01

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const EVENT = "Inventory Event"; // role: category
const UNITS = "Units in Stock"; // role: value

// Constants
const END_LABEL = "Ending Stock";

// Data: replace this block with your own records, one object per row.
// Warehouse inventory through a week: the first row is the starting total,
// every other row is a change. The ending total is computed below.
const data = [
  { [EVENT]: "Starting Stock", [UNITS]: 1200 },
  { [EVENT]: "Supplier Delivery", [UNITS]: 450 },
  { [EVENT]: "Transfer from DC", [UNITS]: 300 },
  { [EVENT]: "Online Orders", [UNITS]: -520 },
  { [EVENT]: "Retail Orders", [UNITS]: -380 },
  { [EVENT]: "Returns", [UNITS]: 65 },
  { [EVENT]: "Damaged Stock", [UNITS]: -45 },
];

// Plot: running total and per-bar [low, high] span
const categories = [...data.map((d) => d[EVENT]), END_LABEL];
const cumulative = [];
let running = 0;
data.forEach((d) => {
  running += d[UNITS];
  cumulative.push(running);
});
cumulative.push(running);

const isTotal = (i) => i === 0 || i === categories.length - 1;
const bars = categories.map((_, i) => {
  if (isTotal(i)) return { lo: 0, hi: cumulative[i], kind: "total", after: cumulative[i] };
  const before = cumulative[i - 1];
  const after = cumulative[i];
  return { lo: Math.min(before, after), hi: Math.max(before, after), kind: data[i][UNITS] >= 0 ? "increase" : "decrease", after };
});

const barColor = (kind) => (kind === "total" ? t.ink : kind === "increase" ? t.palette[0] : t.palette[4]);

// --- Mount -------------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Chart ---------------------------------------------------------------------
new Chart(canvas, {
  type: "bar",
  data: {
    labels: categories,
    datasets: [
      {
        label: UNITS,
        data: bars.map((b) => [b.lo, b.hi]),
        backgroundColor: bars.map((b) => barColor(b.kind)),
        borderWidth: 0,
        barPercentage: 0.7,
        categoryPercentage: 0.75,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 40 } },
    plugins: {
      title: {
        display: true,
        text: "waterfall-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
        padding: { bottom: 24 },
      },
      legend: {
        // The legend is only a key: its entries carry no datasetIndex to toggle.
        onClick: () => {},
        labels: {
          color: t.ink,
          font: { size: 16 },
          generateLabels: () => [
            { text: "Increase", fillStyle: t.palette[0], strokeStyle: t.palette[0], lineWidth: 0, fontColor: t.ink },
            { text: "Decrease", fillStyle: t.palette[4], strokeStyle: t.palette[4], lineWidth: 0, fontColor: t.ink },
            { text: "Total", fillStyle: t.ink, strokeStyle: t.ink, lineWidth: 0, fontColor: t.ink },
          ],
        },
      },
      tooltip: {
        callbacks: {
          label: (ctx) => `Running total: ${bars[ctx.dataIndex].after.toLocaleString()} units`,
        },
      },
    },
    scales: {
      x: {
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { display: false },
        title: { display: true, text: EVENT, color: t.ink, font: { size: 16 } },
      },
      y: {
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
        title: { display: true, text: UNITS, color: t.ink, font: { size: 16 } },
        beginAtZero: true,
      },
    },
  },
  plugins: [
    {
      id: "waterfallAnnotations",
      afterDatasetsDraw(chart) {
        const { ctx, scales } = chart;
        const meta = chart.getDatasetMeta(0);

        // Connecting lines between the running-total level of consecutive bars
        ctx.save();
        ctx.strokeStyle = t.inkSoft;
        ctx.lineWidth = 1.5;
        ctx.setLineDash([5, 5]);
        for (let i = 0; i < bars.length - 1; i++) {
          const levelY = scales.y.getPixelForValue(cumulative[i]);
          const xStart = meta.data[i].x + meta.data[i].width / 2;
          const xEnd = meta.data[i + 1].x - meta.data[i + 1].width / 2;
          ctx.beginPath();
          ctx.moveTo(xStart, levelY);
          ctx.lineTo(xEnd, levelY);
          ctx.stroke();
        }
        ctx.restore();

        // Running-total labels above/below each bar
        ctx.save();
        ctx.font = "600 14px sans-serif";
        ctx.fillStyle = t.ink;
        ctx.textAlign = "center";
        bars.forEach((bar, i) => {
          const x = meta.data[i].x;
          const afterIsTop = bar.after === bar.hi;
          if (afterIsTop) {
            ctx.textBaseline = "bottom";
            ctx.fillText(bar.after.toLocaleString(), x, scales.y.getPixelForValue(bar.hi) - 10);
          } else {
            ctx.textBaseline = "top";
            ctx.fillText(bar.after.toLocaleString(), x, scales.y.getPixelForValue(bar.lo) + 10);
          }
        });
        ctx.restore();
      },
    },
  ],
});
