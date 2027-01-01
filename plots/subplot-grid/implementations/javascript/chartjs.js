// anyplot.ai
// subplot-grid: Subplot Grid Layout
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: pending | Updated: 2027-01-01

//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Seeded generator (short helpers for the Data block)
function lcg(seed) {
  let state = seed >>> 0;
  return function () {
    state = (1103515245 * state + 12345) & 0x7fffffff;
    return state / 0x7fffffff;
  };
}

// Columns: set these to your data's column names
const DAY = "Trading Day"; // role: x
const PRICE = "Price ($)"; // role: y
// Further measures of the same sessions, named once like the roles above
const VOLUME = "Volume";
const RETURN = "Return (%)";

// Data: replace this block with your own records, one object per row
const data = (() => {
  const rand = lcg(42);
  const gaussian = () => {
    let sum = 0;
    for (let i = 0; i < 12; i++) sum += rand();
    return sum - 6;
  };
  let price = 150;
  const rows = [];
  for (let i = 0; i < 60; i++) {
    const prevPrice = price;
    const change = gaussian() * 1.1 + 0.15;
    price = Math.max(price + change, 50);
    rows.push({
      [DAY]: `Day ${i + 1}`,
      [PRICE]: Number(price.toFixed(2)),
      [VOLUME]: Math.round(2_200_000 + Math.abs(change) * 850_000 + rand() * 500_000),
      [RETURN]: ((price - prevPrice) / prevPrice) * 100,
    });
  }
  return rows;
})();

// Plot: reads only data and the constants above
const dayLabels = data.map((d) => d[DAY]);
const prices = data.map((d) => d[PRICE]);
const volumes = data.map((d) => d[VOLUME]);
const returns = data.map((d) => d[RETURN]);

// Binned distribution of daily returns
const validReturns = returns.filter((r) => Number.isFinite(r));
const minReturn = validReturns.length ? Math.min(...validReturns) : 0;
const maxReturn = validReturns.length ? Math.max(...validReturns) : 0;
// Bin width: about eight bins across the data range, rounded up to a 0.2 step
const binWidth = Math.max(0.2, Math.ceil((maxReturn - minReturn) / 8 / 0.2 - 1e-9) * 0.2);
// Edges are multiples of the width, so one edge always lies exactly at 0 %
const firstBin = Math.floor(minReturn / binWidth + 1e-9);
const numBins = Math.max(1, Math.ceil(maxReturn / binWidth - 1e-9) - firstBin);
const binEdge = (i) => ((firstBin + i) * binWidth).toFixed(1);
const binCounts = new Array(numBins).fill(0);
const binLabels = Array.from({ length: numBins }, (_, i) => `${binEdge(i)} to ${binEdge(i + 1)}`);
validReturns.forEach((r) => {
  const idx = Math.min(numBins - 1, Math.max(0, Math.floor(r / binWidth + 1e-9) - firstBin));
  binCounts[idx]++;
});
// profit/loss semantic exception: each bin lies wholly on one side of 0 %
const binColors = binCounts.map((_, i) => ((firstBin + i) >= 0 ? t.palette[0] : t.palette[4]));

const priceVolumePoints = data.map((d) => ({ x: d[PRICE], y: d[VOLUME] }));

// --- Layout: header + 2x2 grid of independent Chart.js canvases ------------
const root = document.createElement("div");
root.style.cssText = `
  width: 100%; height: 100%; box-sizing: border-box;
  display: flex; flex-direction: column;
  padding: 22px 26px; background: ${t.pageBg};
  font-family: -apple-system, "Segoe UI", Roboto, sans-serif;
`;
document.getElementById("container").appendChild(root);

const header = document.createElement("div");
header.textContent = "subplot-grid · javascript · chartjs · anyplot.ai";
header.style.cssText = `
  color: ${t.ink}; font-size: 22px; font-weight: 600;
  text-align: center; flex-shrink: 0; margin-bottom: 6px;
`;
root.appendChild(header);

const caption = document.createElement("div");
caption.textContent =
  "Panels 1–2 share the trading-day (x) axis for direct comparison · Panels 3–4 use independent axes fitted to their own scale";
caption.style.cssText = `
  color: ${t.inkSoft}; font-size: 13px; font-style: italic;
  text-align: center; flex-shrink: 0; margin-bottom: 16px;
`;
root.appendChild(caption);

const grid = document.createElement("div");
grid.style.cssText = `
  flex: 1; min-height: 0;
  display: grid; grid-template-columns: 1fr 1fr; grid-template-rows: 1fr 1fr;
  gap: 22px;
`;
root.appendChild(grid);

function makeCell() {
  const cell = document.createElement("div");
  cell.style.cssText = `
    position: relative; min-width: 0; min-height: 0; box-sizing: border-box;
    background: ${t.elevatedBg}; border-radius: 10px; padding: 14px 18px;
  `;
  const canvas = document.createElement("canvas");
  cell.appendChild(canvas);
  grid.appendChild(cell);
  return canvas;
}

// Shared x-axis (trading day) tick/title config reused verbatim by Panels 1 & 2
// so the two time-series panels line up for direct comparison.
const sharedDayTicks = {
  color: t.inkSoft,
  font: { size: 13 },
  autoSkip: false,
  callback: (_value, index) => (index % 10 === 0 ? dayLabels[index] : null),
};
const sharedDayTitle = { display: true, text: DAY, color: t.inkSoft, font: { size: 14 } };

const commonTitle = (text) => ({
  display: true,
  text,
  color: t.ink,
  font: { size: 17, weight: "600" },
  padding: { bottom: 10 },
});
const axisTicks = { color: t.inkSoft, font: { size: 13 } };
const axisTitle = (text) => ({ display: true, text, color: t.inkSoft, font: { size: 14 } });

// Panel 1: closing price (line)
new Chart(makeCell(), {
  type: "line",
  data: {
    labels: dayLabels,
    datasets: [
      {
        label: "Close",
        data: prices,
        borderColor: t.palette[0],
        backgroundColor: (context) => {
          const { ctx, chartArea } = context.chart;
          if (!chartArea) return `${t.palette[0]}00`;
          const gradient = ctx.createLinearGradient(0, chartArea.top, 0, chartArea.bottom);
          gradient.addColorStop(0, `${t.palette[0]}40`);
          gradient.addColorStop(1, `${t.palette[0]}00`);
          return gradient;
        },
        fill: true,
        borderWidth: 2.5,
        pointRadius: 0,
        tension: 0.15,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    plugins: { title: commonTitle("Closing Price"), legend: { display: false } },
    scales: {
      x: { ticks: sharedDayTicks, grid: { display: false }, title: sharedDayTitle },
      y: { ticks: axisTicks, grid: { color: t.grid }, title: axisTitle(PRICE) },
    },
  },
});

// Panel 2: trading volume (bar)
new Chart(makeCell(), {
  type: "bar",
  data: {
    labels: dayLabels,
    datasets: [
      {
        label: VOLUME,
        data: volumes,
        backgroundColor: t.palette[2],
        borderWidth: 0,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    plugins: { title: commonTitle("Trading Volume"), legend: { display: false } },
    scales: {
      x: { ticks: sharedDayTicks, grid: { display: false }, title: sharedDayTitle },
      y: {
        ticks: { ...axisTicks, callback: (v) => `${(v / 1e6).toFixed(1)}M` },
        grid: { color: t.grid },
        title: axisTitle("Shares"),
        beginAtZero: true,
      },
    },
  },
});

// Panel 3: daily-return distribution (histogram)
new Chart(makeCell(), {
  type: "bar",
  data: {
    labels: binLabels,
    datasets: [
      {
        label: "Sessions",
        data: binCounts,
        backgroundColor: binColors,
        borderWidth: 0,
        categoryPercentage: 1.0,
        barPercentage: 0.95,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    plugins: {
      title: commonTitle("Daily Return Distribution"),
      legend: {
        display: true,
        position: "top",
        align: "end",
        onClick: null,
        labels: {
          color: t.inkSoft,
          font: { size: 13 },
          boxWidth: 12,
          boxHeight: 12,
          generateLabels: () => [
            { text: "Gain (≥0%)", fillStyle: t.palette[0], strokeStyle: t.palette[0], fontColor: t.inkSoft },
            { text: "Loss (<0%)", fillStyle: t.palette[4], strokeStyle: t.palette[4], fontColor: t.inkSoft },
          ],
        },
      },
    },
    scales: {
      x: { ticks: axisTicks, grid: { display: false }, title: axisTitle(RETURN) },
      y: { ticks: axisTicks, grid: { color: t.grid }, title: axisTitle("Sessions"), beginAtZero: true },
    },
  },
});

// Panel 4: price vs. volume relationship (scatter)
new Chart(makeCell(), {
  type: "scatter",
  data: {
    datasets: [
      {
        label: "Session",
        data: priceVolumePoints,
        backgroundColor: t.palette[1],
        pointRadius: 4.5,
        pointHoverRadius: 4.5,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    // Extra space under the title equals the height of Panel 3's legend row, so both plot areas start at the same line
    plugins: {
      title: { ...commonTitle("Price vs. Volume"), padding: { bottom: 42 } },
      legend: { display: false },
    },
    scales: {
      x: { ticks: axisTicks, grid: { color: t.grid }, title: axisTitle(PRICE) },
      y: {
        ticks: { ...axisTicks, callback: (v) => `${(v / 1e6).toFixed(1)}M` },
        grid: { color: t.grid },
        title: axisTitle(VOLUME),
      },
    },
  },
});
