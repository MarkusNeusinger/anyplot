// anyplot.ai
// indicator-ema: Exponential Moving Average (EMA) Indicator Chart
// Library: chartjs 4.4.7 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-02

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Constants
const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

// Columns: set these to your data's column names
const DATE = "Trading Date"; // role: date
const CLOSE = "Close price (USD)"; // role: close
const EMA_SHORT = "EMA 12"; // role: ema_short
const EMA_LONG = "EMA 26"; // role: ema_long

// Data: replace this block with your own records, one object per row
const data = (() => {
  // deterministic fixed-seed LCG
  let seed = 42;
  const rand = () => {
    seed = (seed * 1103515245 + 12345) & 0x7fffffff;
    return seed / 0x7fffffff;
  };
  const ema = (values, period) => {
    const alpha = 2 / (period + 1);
    const out = [values[0]];
    for (let i = 1; i < values.length; i++) out.push(values[i] * alpha + out[i - 1] * (1 - alpha));
    return out;
  };

  const days = [];
  const cursor = new Date(Date.UTC(2024, 0, 2));
  while (days.length < 120) {
    const wd = cursor.getUTCDay();
    if (wd !== 0 && wd !== 6) days.push(cursor.toISOString().slice(0, 10));
    cursor.setUTCDate(cursor.getUTCDate() + 1);
  }

  const close = [];
  let price = 148;
  let drift = 0.35;
  for (let i = 0; i < days.length; i++) {
    if (i % 18 === 0) drift = (rand() - 0.45) * 1.4;
    price += drift + (rand() - 0.5) * 3.2;
    price = Math.max(price, 40);
    close.push(price);
  }
  const short = ema(close, 12);
  const long = ema(close, 26);
  return days.map((day, i) => ({ [DATE]: day, [CLOSE]: close[i], [EMA_SHORT]: short[i], [EMA_LONG]: long[i] }));
})();

// Plot: reads only data and the constants above
const labels = data.map((d) => {
  const day = new Date(d[DATE]);
  return `${MONTHS[day.getUTCMonth()]} ${day.getUTCDate()}`;
});

// Crossover markers on the short EMA line: bullish (golden cross) -> brand
// green, bearish (death cross) -> matte red, the finance color convention.
const crossPointRadius = data.map(() => 0);
const crossPointColor = data.map(() => "rgba(0,0,0,0)");
for (let i = 1; i < data.length; i++) {
  const prevDiff = data[i - 1][EMA_SHORT] - data[i - 1][EMA_LONG];
  const currDiff = data[i][EMA_SHORT] - data[i][EMA_LONG];
  if (prevDiff <= 0 && currDiff > 0) {
    crossPointRadius[i] = 7;
    crossPointColor[i] = t.palette[0];
  } else if (prevDiff >= 0 && currDiff < 0) {
    crossPointRadius[i] = 7;
    crossPointColor[i] = t.palette[4];
  }
}

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "line",
  data: {
    labels,
    datasets: [
      {
        label: CLOSE,
        data: data.map((d) => d[CLOSE]),
        borderColor: t.ink,
        backgroundColor: t.ink,
        borderWidth: 3,
        pointRadius: 0,
        tension: 0,
        order: 3,
      },
      {
        label: EMA_SHORT,
        data: data.map((d) => d[EMA_SHORT]),
        borderColor: t.palette[0],
        backgroundColor: t.palette[0],
        borderWidth: 2.2,
        tension: 0.1,
        pointRadius: crossPointRadius,
        pointBackgroundColor: crossPointColor,
        pointBorderColor: t.pageBg,
        pointBorderWidth: 2,
        order: 1,
      },
      {
        label: EMA_LONG,
        data: data.map((d) => d[EMA_LONG]),
        borderColor: t.palette[1],
        backgroundColor: t.palette[1],
        borderWidth: 2.2,
        pointRadius: 0,
        tension: 0.1,
        order: 2,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    interaction: { intersect: false, mode: "index" },
    plugins: {
      title: {
        display: true,
        text: "indicator-ema · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
      },
      legend: {
        position: "top",
        align: "end",
        labels: {
          color: t.ink,
          font: { size: 16 },
          boxWidth: 24,
          usePointStyle: true,
          pointStyle: "line",
          sort: (a, b) => a.datasetIndex - b.datasetIndex,
          // the crossover markers' page-colored outline would hide the line swatch
          generateLabels: (chart) =>
            Chart.defaults.plugins.legend.labels.generateLabels(chart).map((item) => {
              const color = chart.data.datasets[item.datasetIndex].borderColor;
              return { ...item, strokeStyle: color, fillStyle: color };
            }),
        },
      },
    },
    scales: {
      x: {
        ticks: { color: t.inkSoft, font: { size: 14 }, autoSkip: true, maxRotation: 0, maxTicksLimit: 10 },
        grid: { display: false },
        title: { display: true, text: DATE, color: t.ink, font: { size: 16 } },
      },
      y: {
        ticks: { color: t.inkSoft, font: { size: 14 }, callback: (v) => `$${v.toFixed(0)}` },
        grid: { color: t.grid },
        title: { display: true, text: CLOSE, color: t.ink, font: { size: 16 } },
      },
    },
  },
});
