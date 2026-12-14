// anyplot.ai
// line-loss-training: Training Loss Curve
// Library: Highcharts | Node
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-09-05

const t = window.ANYPLOT_TOKENS;

// Fixed-seed LCG so runs are reproducible without a browser RNG.
let seed = 42;
function lcgRandom() {
  seed = (seed * 1664525 + 1013904223) % 4294967296;
  return seed / 4294967296;
}

// Columns: set these to your data's column names
const EPOCH = "Epoch"; // role: epoch
const TRAIN_LOSS = "Training loss"; // role: train_loss
const VAL_LOSS = "Validation loss"; // role: val_loss

// Data: replace this block with your own records, one object per epoch
const data = Array.from({ length: 60 }, (_, i) => {
  const epoch = i + 1;
  const trainNoise = (lcgRandom() - 0.5) * 0.04;
  const valNoise = (lcgRandom() - 0.5) * 0.09;
  const trainValue = 0.15 + 2.1 * Math.exp(-epoch / 12) + trainNoise;
  // Validation loss tracks training early on, then overfits and creeps back up.
  const overfitTerm = epoch > 22 ? 0.0026 * Math.pow(epoch - 22, 1.35) : 0;
  const valValue = 0.28 + 2.3 * Math.exp(-epoch / 13) + overfitTerm + valNoise;
  return {
    [EPOCH]: epoch,
    [TRAIN_LOSS]: Math.max(0.05, Number(trainValue.toFixed(4))),
    [VAL_LOSS]: Math.max(0.08, Number(valValue.toFixed(4))),
  };
});

// Plot: reads only data and the constants above
const epochs = data.map((d) => d[EPOCH]);
const best = data.reduce((a, d) => (d[VAL_LOSS] < a[VAL_LOSS] ? d : a), data[0]);

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "line",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "line-loss-training · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  xAxis: {
    title: { text: EPOCH, style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    min: Math.min(...epochs),
    max: Math.max(...epochs),
    plotLines: [
      {
        value: best[EPOCH],
        color: t.amber,
        width: 1.5,
        dashStyle: "Dash",
        zIndex: 3,
        label: {
          text: `Best epoch: ${best[EPOCH]}`,
          style: { color: t.inkSoft, fontSize: "13px" },
          y: 16,
        },
      },
    ],
  },
  yAxis: {
    title: { text: "Cross-Entropy Loss", style: { color: t.inkSoft, fontSize: "16px" } },
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    min: 0,
  },
  legend: {
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  plotOptions: {
    series: {
      animation: false,
      marker: { enabled: false },
      lineWidth: 2.75,
    },
  },
  tooltip: { enabled: false },
  series: [
    {
      name: TRAIN_LOSS,
      data: data.map((d) => [d[EPOCH], d[TRAIN_LOSS]]),
      color: t.palette[0],
    },
    {
      name: VAL_LOSS,
      data: data.map((d) => [d[EPOCH], d[VAL_LOSS]]),
      color: t.palette[1],
    },
    {
      name: "Best epoch (min val. loss)",
      type: "scatter",
      data: [[best[EPOCH], best[VAL_LOSS]]],
      color: t.amber,
      marker: { enabled: true, radius: 7, symbol: "circle", lineWidth: 1.5, lineColor: t.ink },
      enableMouseTracking: false,
    },
  ],
});
