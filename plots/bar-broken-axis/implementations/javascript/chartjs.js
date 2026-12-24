// anyplot.ai
// bar-broken-axis: Broken-Axis Bar Chart for Values with an Extreme Outlier
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: 87/100 | Created: 2026-12-24
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Constants
// a nice tick step (1, 2 or 5 times a power of ten) near a raw step
const niceStep = (raw) => {
  const mag = 10 ** Math.floor(Math.log10(raw));
  return [1, 2, 5, 10].map((m) => m * mag).find((s) => s >= raw);
};
// a number written without floating-point noise
const fmt = (v) => String(Number(v.toPrecision(6)));

// Columns: set these to your data's column names
const BED = "Greenhouse bed";  // role: category
const APHIDS = "Aphids per sticky trap (weekly count)";  // role: value

// Data: replace this block with your own records, one object per row
const data = [
  { [BED]: "Butterhead lettuce", [APHIDS]: 14 },
  { [BED]: "Baby spinach", [APHIDS]: 22 },
  { [BED]: "Sweet basil", [APHIDS]: 0 },
  { [BED]: "Curly kale", [APHIDS]: 31 },
  { [BED]: "Bell pepper", [APHIDS]: 680 },
  { [BED]: "Mini cucumber", [APHIDS]: 9 },
  { [BED]: "Cherry tomato", [APHIDS]: 26 },
  { [BED]: "Swiss chard", [APHIDS]: 17 },
];

// Plot: reads only data and the constants above
const values = data.map((d) => (Number.isFinite(d[APHIDS]) ? d[APHIDS] : null));
const known = values.filter((v) => v != null);
const sorted = [...new Set(known)].sort((a, b) => a - b);
const maxVal = Math.max(...known, 0);

// the skipped range lies in the widest gap between the sorted values
let gapStart = 0;
let gapEnd = 0;
sorted.slice(1).forEach((v, i) => {
  if (v - sorted[i] > gapEnd - gapStart) [gapStart, gapEnd] = [sorted[i], v];
});
const step = niceStep(Math.max(gapStart, maxVal / 20, 1e-9) / 4);
const top = Math.ceil((maxVal + 0.6 * step) / step) * step;
const gapUnits = 0.6 * step;
let lowerLimit = Math.ceil((gapStart + 0.5 * step) / step) * step;
const upperLimit = Math.floor((gapEnd - step) / step) * step;
// the lower part takes at least half of the axis height
lowerLimit = Math.max(lowerLimit, Math.ceil((top - upperLimit + gapUnits) / step) * step);
const broken = upperLimit - lowerLimit >= 2 * step && upperLimit < gapEnd;
const L = broken ? lowerLimit : top;
const U = broken ? upperLimit : top;
const pos = (v) => (v <= L ? v : L + gapUnits + (v - U));

const tickValues = [];
for (let v = 0; v <= L + step * 1e-6; v += step) tickValues.push(v);
if (broken) for (let v = U; v <= top + step * 1e-6; v += step) tickValues.push(v);

const labels = data.map((d) => {
  const words = String(d[BED]).split(" ");
  return words.length > 1 && String(d[BED]).length > 12 ? [words.slice(0, -1).join(" "), words.at(-1)] : String(d[BED]);
});
const isCut = values.map((v) => broken && v != null && v > U);

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

const breakMarks = {
  id: "breakMarks",
  afterDatasetsDraw(chart) {
    const { ctx, chartArea, scales } = chart;
    const y = scales.y;
    const lowTop = y.getPixelForValue(L);
    const highBottom = y.getPixelForValue(pos(U));
    const axisX = chartArea.left;
    ctx.save();
    // value axis line, interrupted at the gap
    ctx.strokeStyle = t.inkSoft;
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(axisX, chartArea.bottom);
    ctx.lineTo(axisX, broken ? lowTop : chartArea.top);
    if (broken) {
      ctx.moveTo(axisX, highBottom);
      ctx.lineTo(axisX, chartArea.top);
    }
    ctx.stroke();
    if (broken) {
      ctx.strokeStyle = t.ink;
      ctx.lineWidth = 3;
      ctx.lineCap = "round";
      ctx.beginPath();
      [lowTop, highBottom].forEach((yy) => {
        ctx.moveTo(axisX - 12, yy + 7);
        ctx.lineTo(axisX + 12, yy - 7);
      });
      ctx.stroke();
      // each cut bar ends in a slanted slash at both cut ends, with the page showing in the cut
      const lower = chart.getDatasetMeta(0).data;
      lower.forEach((bar, i) => {
        if (!isCut[i]) return;
        const left = bar.x - bar.width / 2;
        const right = bar.x + bar.width / 2;
        const rise = 0.25 * bar.width;
        ctx.fillStyle = t.pageBg;
        ctx.beginPath();
        ctx.moveTo(left - 1, lowTop - 1);
        ctx.lineTo(left - 1, lowTop + rise);
        ctx.lineTo(right + 1, lowTop - 1);
        ctx.closePath();
        ctx.moveTo(right + 1, highBottom + 1);
        ctx.lineTo(right + 1, highBottom - rise);
        ctx.lineTo(left - 1, highBottom + 1);
        ctx.closePath();
        ctx.fill();
        ctx.beginPath();
        ctx.moveTo(left, lowTop + rise);
        ctx.lineTo(right, lowTop);
        ctx.moveTo(left, highBottom);
        ctx.lineTo(right, highBottom - rise);
        ctx.stroke();
      });
    }
    // value label on top of every bar, above the upper piece of a cut bar
    ctx.fillStyle = t.ink;
    ctx.font = "600 17px sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "bottom";
    chart.getDatasetMeta(0).data.forEach((bar, i) => {
      if (values[i] == null) return;
      const yTop = isCut[i] ? chart.getDatasetMeta(1).data[i].y : bar.y;
      ctx.fillText(fmt(values[i]), bar.x, yTop - 8);
    });
    ctx.restore();
  },
};

const barStyle = { backgroundColor: t.palette[0], borderWidth: 0, grouped: false, barPercentage: 0.62, categoryPercentage: 1 };

new Chart(canvas, {
  type: "bar",
  data: {
    labels,
    datasets: [
      { label: APHIDS, data: values.map((v) => (v == null ? null : [0, Math.min(v, L)])), ...barStyle },
      { label: APHIDS, data: values.map((v, i) => (isCut[i] ? [pos(U), pos(v)] : null)), ...barStyle },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 8, right: 32, bottom: 8, left: 16 } },
    plugins: {
      title: {
        display: true,
        text: "bar-broken-axis · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "600" },
        padding: { top: 8, bottom: 6 },
      },
      subtitle: {
        display: broken,
        text: `Value axis skips ${fmt(L)} to ${fmt(U)}: a cut bar is drawn shorter than its value`,
        color: t.inkSoft,
        font: { size: 16, style: "italic" },
        padding: { bottom: 18 },
      },
      legend: { display: false },
      tooltip: {
        filter: (item) => item.datasetIndex === 0,
        callbacks: { label: (item) => `${APHIDS}: ${fmt(values[item.dataIndex])}` },
      },
    },
    scales: {
      x: {
        ticks: { color: t.inkSoft, font: { size: 15 }, maxRotation: 0, autoSkip: false },
        grid: { display: false },
        border: { color: t.inkSoft, width: 2 },
        title: { display: true, text: BED, color: t.ink, font: { size: 17 }, padding: { top: 10 } },
      },
      y: {
        min: 0,
        max: pos(top),
        afterBuildTicks: (scale) => {
          scale.ticks = tickValues.map((v) => ({ value: pos(v) }));
        },
        ticks: { color: t.inkSoft, font: { size: 15 }, padding: 16, callback: (value, i) => fmt(tickValues[i]) },
        grid: { color: t.grid },
        border: { display: false },
        title: { display: true, text: APHIDS, color: t.ink, font: { size: 17 } },
      },
    },
  },
  plugins: [breakMarks],
});
