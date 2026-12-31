// anyplot.ai
// scatter-marginal: Scatter Plot with Marginal Distributions
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-31

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DISPLACEMENT = "Engine Displacement (L)"; // role: x
const FUEL_ECONOMY = "Fuel Economy (mpg)"; // role: y

// Data: replace this block with your own records, one object per row
let seed = 42;
const lcgRandom = () => {
  seed = (seed * 1664525 + 1013904223) % 4294967296;
  return seed / 4294967296;
};
const randn = () => {
  const u1 = Math.max(lcgRandom(), 1e-9);
  const u2 = lcgRandom();
  return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
};
const RHO = -0.72;
// Displacement is right-skewed (a positive shift plus a chi-square tail); cars outside the
// plotted ranges are drawn again, so no value piles up on an axis bound.
const drawCar = () => {
  for (;;) {
    const chi2 = randn() ** 2 + randn() ** 2 + randn() ** 2 + randn() ** 2;
    const z1 = (chi2 - 4) / Math.sqrt(8);
    const zy = RHO * z1 + Math.sqrt(1 - RHO * RHO) * randn();
    const car = { [DISPLACEMENT]: 1.05 + 0.45 * chi2, [FUEL_ECONOMY]: 32 + zy * 6.5 };
    if (car[DISPLACEMENT] <= 6.8 && car[FUEL_ECONOMY] >= 12 && car[FUEL_ECONOMY] <= 48.2) return car;
  }
};
const data = Array.from({ length: 400 }, drawCar);

// Plot: reads only data and the constants above
const rows = data.filter((d) => Number.isFinite(d[DISPLACEMENT]) && Number.isFinite(d[FUEL_ECONOMY]));
const displacement = rows.map((d) => d[DISPLACEMENT]);
const fuelEconomy = rows.map((d) => d[FUEL_ECONOMY]);
const points = rows.map((d) => ({ x: d[DISPLACEMENT], y: d[FUEL_ECONOMY] }));

// "Nice number" axis rounding (Heckbert's algorithm) so the outer scale bounds
// land on round values (e.g. 1.0, 6.5) instead of the raw, jagged data extent.
function niceNum(range, round) {
  const exponent = Math.floor(Math.log10(range));
  const fraction = range / Math.pow(10, exponent);
  let niceFraction;
  if (round) {
    if (fraction < 1.5) niceFraction = 1;
    else if (fraction < 3) niceFraction = 2;
    else if (fraction < 7) niceFraction = 5;
    else niceFraction = 10;
  } else if (fraction <= 1) {
    niceFraction = 1;
  } else if (fraction <= 2) {
    niceFraction = 2;
  } else if (fraction <= 5) {
    niceFraction = 5;
  } else {
    niceFraction = 10;
  }
  return niceFraction * Math.pow(10, exponent);
}

function niceDomain(min, max, targetTicks = 8) {
  const step = niceNum(niceNum(max - min, false) / (targetTicks - 1), true);
  if (!(step > 0)) return { min: min - 1, max: max + 1 };
  return { min: Math.floor(min / step) * step, max: Math.ceil(max / step) * step };
}

function histogram(data, binCount, domainMin, domainMax) {
  const binWidth = (domainMax - domainMin) / binCount;
  const counts = new Array(binCount).fill(0);
  data.forEach((value) => {
    let idx = Math.floor((value - domainMin) / binWidth);
    idx = Math.min(Math.max(idx, 0), binCount - 1);
    counts[idx]++;
  });
  const centers = counts.map((_, i) => domainMin + (i + 0.5) * binWidth);
  return { counts, centers };
}

const BIN_COUNT = 22;
const xDomain = niceDomain(Math.min(...displacement), Math.max(...displacement));
const yDomain = niceDomain(Math.min(...fuelEconomy), Math.max(...fuelEconomy));
const xHist = histogram(displacement, BIN_COUNT, xDomain.min, xDomain.max);
const yHist = histogram(fuelEconomy, BIN_COUNT, yDomain.min, yDomain.max);

function hexToRgba(hex, alpha) {
  const r = parseInt(hex.slice(1, 3), 16);
  const g = parseInt(hex.slice(3, 5), 16);
  const b = parseInt(hex.slice(5, 7), 16);
  return `rgba(${r}, ${g}, ${b}, ${alpha})`;
}

const BRAND = t.palette[0];
const MARGINAL_COLOR = hexToRgba(BRAND, 0.4);
const MARGINAL_BORDER = hexToRgba(BRAND, 0.7);

// Chart.js linear scales always force a tick at the exact min/max, which can
// crowd the neighbouring "nice" step tick when min/max don't land on a round
// number. Drop a boundary tick that sits too close to its neighbour.
function pruneBoundaryTicks(scale) {
  const ticks = scale.ticks;
  if (ticks.length < 3) return;
  const threshold = (scale.max - scale.min) * 0.04;
  if (ticks[1].value - ticks[0].value < threshold) ticks.shift();
  if (ticks[ticks.length - 1].value - ticks[ticks.length - 2].value < threshold) ticks.pop();
}

// --- Layout ------------------------------------------------------------------
// Fixed reserves (CSS px) shared between the main chart and the hidden axes of
// the marginal charts, so the plot areas line up pixel-for-pixel.
const Y_AXIS_RESERVE = 100; // main y-axis (ticks + title) width
const X_AXIS_RESERVE = 70; // main x-axis (ticks + title) height
const TOP_MARGINAL_SIZE = 190;
const RIGHT_MARGINAL_SIZE = 230;
const TITLE_SIZE = 60;

const container = document.getElementById("container");
container.style.display = "grid";
container.style.gridTemplateColumns = `1fr ${RIGHT_MARGINAL_SIZE}px`;
container.style.gridTemplateRows = `${TITLE_SIZE}px ${TOP_MARGINAL_SIZE}px 1fr`;
container.style.fontFamily = "inherit";

const titleCell = document.createElement("div");
titleCell.style.gridColumn = "1 / span 2";
titleCell.style.display = "flex";
titleCell.style.alignItems = "center";
titleCell.style.justifyContent = "center";
titleCell.style.color = t.ink;
titleCell.style.fontSize = "26px";
titleCell.style.fontWeight = "600";
titleCell.textContent = "scatter-marginal · javascript · chartjs · anyplot.ai";
container.appendChild(titleCell);

const topCell = document.createElement("div");
const cornerCell = document.createElement("div");
const mainCell = document.createElement("div");
const rightCell = document.createElement("div");
[topCell, mainCell, cornerCell, rightCell].forEach((cell) => {
  cell.style.position = "relative";
  cell.style.width = "100%";
  cell.style.height = "100%";
});
container.appendChild(topCell);
container.appendChild(cornerCell);
container.appendChild(mainCell);
container.appendChild(rightCell);

function makeCanvas(cell) {
  const canvas = document.createElement("canvas");
  cell.appendChild(canvas);
  return canvas;
}

// --- Main scatter --------------------------------------------------------
const mainChart = new Chart(makeCanvas(mainCell), {
  type: "scatter",
  data: {
    datasets: [
      {
        data: points,
        backgroundColor: hexToRgba(BRAND, 0.65),
        borderColor: t.pageBg,
        borderWidth: 0.5,
        radius: 5,
        hoverRadius: 6,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    plugins: { legend: { display: false } },
    scales: {
      x: {
        type: "linear",
        min: xDomain.min,
        max: xDomain.max,
        title: { display: true, text: DISPLACEMENT, color: t.ink, font: { size: 16 } },
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
        afterBuildTicks: pruneBoundaryTicks,
        afterFit: (scale) => {
          scale.height = X_AXIS_RESERVE;
        },
      },
      y: {
        type: "linear",
        min: yDomain.min,
        max: yDomain.max,
        title: { display: true, text: FUEL_ECONOMY, color: t.ink, font: { size: 16 } },
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
        afterBuildTicks: pruneBoundaryTicks,
        afterFit: (scale) => {
          scale.width = Y_AXIS_RESERVE;
        },
      },
    },
  },
});

// --- Top marginal: distribution of x (Engine Displacement) -----------------
new Chart(makeCanvas(topCell), {
  type: "bar",
  data: {
    datasets: [
      {
        data: xHist.centers.map((center, i) => ({ x: center, y: xHist.counts[i] })),
        backgroundColor: MARGINAL_COLOR,
        borderColor: MARGINAL_BORDER,
        borderWidth: 1,
        borderRadius: { topLeft: 2, topRight: 2 },
        borderSkipped: false,
        barPercentage: 1.0,
        categoryPercentage: 1.0,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    plugins: { legend: { display: false } },
    scales: {
      x: {
        type: "linear",
        min: xDomain.min,
        max: xDomain.max,
        offset: false,
        display: true,
        ticks: { display: false },
        grid: { display: false },
        border: { display: false },
      },
      y: {
        type: "linear",
        beginAtZero: true,
        display: true,
        ticks: { display: false },
        grid: { display: false },
        border: { display: false },
        afterFit: (scale) => {
          scale.width = Y_AXIS_RESERVE;
        },
      },
    },
  },
});

// --- Right marginal: distribution of y (Fuel Economy) -----------------------
new Chart(makeCanvas(rightCell), {
  type: "bar",
  data: {
    datasets: [
      {
        data: yHist.centers.map((center, i) => ({ x: yHist.counts[i], y: center })),
        backgroundColor: MARGINAL_COLOR,
        borderColor: MARGINAL_BORDER,
        borderWidth: 1,
        borderRadius: { topRight: 2, bottomRight: 2 },
        borderSkipped: false,
        barPercentage: 1.0,
        categoryPercentage: 1.0,
      },
    ],
  },
  options: {
    indexAxis: "y",
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    plugins: { legend: { display: false } },
    scales: {
      x: {
        type: "linear",
        beginAtZero: true,
        grace: "4%",
        display: true,
        ticks: { display: false },
        grid: { display: false },
        border: { display: false },
        afterFit: (scale) => {
          scale.height = X_AXIS_RESERVE;
        },
      },
      y: {
        type: "linear",
        min: yDomain.min,
        max: yDomain.max,
        offset: false,
        display: true,
        ticks: { display: false },
        grid: { display: false },
        border: { display: false },
        // Take the same inset the main y axis reserves for its end tick labels,
        // so both value scales span the same pixels.
        afterFit: (scale) => {
          const main = mainChart.scales.y;
          scale.paddingTop = main.paddingTop;
          scale.paddingBottom = main.paddingBottom;
        },
      },
    },
  },
});
