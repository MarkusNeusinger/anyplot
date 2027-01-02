// anyplot.ai
// indicator-macd: MACD Technical Indicator Chart
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Constants
const FAST = 12; // fast EMA period
const SLOW = 26; // slow EMA period
const SIGNAL_PERIOD = 9; // signal EMA period

// Columns: set these to your data's column names
const DATE = "Trading Date"; // role: date
const MACD = "MACD (12, 26)"; // role: macd
const SIGNAL = "Signal (9)"; // role: signal
const HISTOGRAM = "Histogram"; // role: histogram

// Data: replace this block with your own records, one object per row
// (dates as ISO strings, an absent value as null)
const data = (() => {
  // Small LCG for reproducible pseudo-randomness (Math.random() is not seeded)
  let seed = 42;
  const nextRandom = () => {
    seed = (seed * 1664525 + 1013904223) % 4294967296;
    return seed / 4294967296;
  };
  const ema = (values, period) => {
    const k = 2 / (period + 1);
    let prev = values[0];
    return values.map((value, i) => {
      prev = i === 0 ? value : value * k + prev * (1 - k);
      return prev;
    });
  };
  const periods = 120;
  const start = Date.UTC(2024, 2, 1);
  let price = 182;
  const days = [];
  const closes = [];
  for (let i = 0; i < periods; i++) {
    days.push(new Date(start + i * 86400000).toISOString());
    price += (nextRandom() - 0.47) * 3.2;
    closes.push(price);
  }
  const emaFast = ema(closes, FAST);
  const emaSlow = ema(closes, SLOW);
  const macdLine = emaFast.map((v, i) => v - emaSlow[i]);
  const signalLine = ema(macdLine, SIGNAL_PERIOD);
  return days.map((day, i) => ({
    [DATE]: day,
    [MACD]: macdLine[i],
    [SIGNAL]: signalLine[i],
    [HISTOGRAM]: macdLine[i] - signalLine[i],
  }));
})();

// Plot: reads only data and the constants above
const dates = data.map((d) => {
  const day = new Date(d[DATE]);
  return `${day.getUTCMonth() + 1}/${day.getUTCDate()}`;
});
const macdLine = data.map((d) => d[MACD]);
const signalLine = data.map((d) => d[SIGNAL]);
const histogram = data.map((d) => d[HISTOGRAM]);
const zeroLine = data.map(() => 0);

// Find the strongest crossover (largest ensuing histogram swing) to give the
// chart a focal point instead of pure data display. A missing value never crosses.
function strongestCrossover(hist) {
  let best = null;
  for (let i = 1; i < hist.length; i++) {
    if (hist[i - 1] == null || hist[i] == null) continue;
    const bullish = hist[i - 1] <= 0 && hist[i] > 0;
    const bearish = hist[i - 1] >= 0 && hist[i] < 0;
    if (!bullish && !bearish) continue;
    let strength = 0;
    for (let j = i; j < Math.min(hist.length, i + 15); j++) {
      if (hist[j] == null || (bullish && hist[j] < 0) || (bearish && hist[j] > 0)) break;
      strength = Math.max(strength, Math.abs(hist[j]));
    }
    if (!best || strength > best.strength) best = { index: i, bullish, strength };
  }
  return best;
}
const crossover = strongestCrossover(histogram);

const MACD_INDEX = 3; // position of the MACD line in the datasets below

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

const bullColor = t.palette[0]; // #009E73 brand green — positive histogram / gain
const bearColor = t.palette[4]; // #AE3030 matte red — negative histogram / loss (semantic anchor)
const macdColor = t.palette[2]; // #4467A3 blue — MACD line
const signalColor = t.palette[3]; // #BD8233 ochre — signal line

// Native Chart.js plugin (no external dependency) marking the strongest
// bullish/bearish crossover — a distinctive, library-idiomatic way to give
// the chart a storytelling focal point beyond generic combo-chart usage.
const crossoverPlugin = {
  id: "crossoverAnnotation",
  afterDatasetsDraw(chart) {
    const meta = chart.getDatasetMeta(MACD_INDEX); // MACD line dataset
    const before = crossover && meta.data[crossover.index - 1];
    const after = crossover && meta.data[crossover.index];
    if (!before || !after) return;
    // The lines meet between the two dates where the histogram changes sign:
    // interpolate where it reaches zero along the MACD line.
    const h0 = histogram[crossover.index - 1];
    const h1 = histogram[crossover.index];
    const frac = h0 / (h0 - h1);
    const point = {
      x: before.x + (after.x - before.x) * frac,
      y: before.y + (after.y - before.y) * frac,
    };
    const { ctx } = chart;
    const markerColor = crossover.bullish ? bullColor : bearColor;
    ctx.save();
    ctx.beginPath();
    ctx.arc(point.x, point.y, 9, 0, Math.PI * 2);
    ctx.lineWidth = 2.5;
    ctx.strokeStyle = markerColor;
    ctx.stroke();

    // Label to the right of the ring and a little below it
    const label = crossover.bullish ? "Strongest bullish crossover" : "Strongest bearish crossover";
    ctx.font = "600 15px sans-serif";
    ctx.fillStyle = t.ink;
    ctx.textAlign = "left";
    ctx.textBaseline = "top";
    ctx.fillText(label, point.x + 16, point.y + 10);
    ctx.restore();
  },
};

new Chart(canvas, {
  type: "bar",
  data: {
    labels: dates,
    datasets: [
      {
        type: "bar",
        label: `${HISTOGRAM} above zero`,
        data: histogram.map((v) => (v != null && v >= 0 ? v : null)),
        backgroundColor: bullColor,
        borderWidth: 0,
        barPercentage: 1.0,
        categoryPercentage: 0.9,
        grouped: false,
        order: 5, // drawn first, behind the lines
      },
      {
        type: "bar",
        label: `${HISTOGRAM} below zero`,
        data: histogram.map((v) => (v != null && v < 0 ? v : null)),
        backgroundColor: bearColor,
        borderWidth: 0,
        barPercentage: 1.0,
        categoryPercentage: 0.9,
        grouped: false,
        order: 5,
      },
      {
        type: "line",
        label: "Zero line",
        order: 3,
        data: zeroLine,
        borderColor: t.inkSoft,
        borderWidth: 1.5,
        borderDash: [6, 4],
        pointRadius: 0,
        pointHoverRadius: 0,
      },
      {
        type: "line",
        label: MACD,
        order: 1,
        data: macdLine,
        borderColor: macdColor,
        backgroundColor: macdColor,
        borderWidth: 3,
        pointRadius: 0,
        pointHoverRadius: 0,
        tension: 0.15,
      },
      {
        type: "line",
        label: SIGNAL,
        order: 2,
        data: signalLine,
        borderColor: signalColor,
        backgroundColor: signalColor,
        borderWidth: 2.5,
        pointRadius: 0,
        pointHoverRadius: 0,
        tension: 0.15,
      },
    ],
  },
  plugins: [crossoverPlugin],
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    interaction: { mode: "index", intersect: false },
    layout: { padding: { right: 32 } },
    plugins: {
      tooltip: {
        // One histogram row per day, whichever sign-colored bar dataset holds it
        filter: (item) => item.raw != null && item.dataset.label !== "Zero line",
        callbacks: {
          label: (item) => {
            const name = item.dataset.label.startsWith(HISTOGRAM) ? HISTOGRAM : item.dataset.label;
            return ` ${name}: ${item.raw.toFixed(3)}`;
          },
        },
      },
      title: {
        display: true,
        text: "indicator-macd · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "500" },
        padding: { bottom: 14 },
      },
      subtitle: {
        display: true,
        text: "12-day / 26-day EMA convergence-divergence, 9-day signal EMA",
        color: t.inkSoft,
        font: { size: 13, style: "italic" },
        padding: { bottom: 14 },
      },
      legend: {
        position: "top",
        labels: {
          color: t.ink,
          font: { size: 14 },
          boxWidth: 24,
          usePointStyle: true,
          filter: (item) => item.text !== "Zero line",
        },
      },
    },
    scales: {
      x: {
        ticks: { color: t.inkSoft, font: { size: 14 }, maxTicksLimit: 12, autoSkip: true },
        grid: { display: false },
        title: { display: true, text: DATE, color: t.ink, font: { size: 16 } },
      },
      y: {
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
        title: { display: true, text: "MACD Value ($)", color: t.ink, font: { size: 16 } },
      },
    },
  },
});
