// anyplot.ai
// line-loss-training: Training Loss Curve
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const EPOCH = "Epoch"; // role: epoch
const TRAIN_LOSS = "Training loss"; // role: train_loss
const VAL_LOSS = "Validation loss"; // role: val_loss
const LOSS_NAME = "Cross-Entropy Loss";

// Data: replace this block with your own records, one object per row
function makeLcg(seed) {
  let state = seed;
  return () => {
    state = (state * 1664525 + 1013904223) % 4294967296;
    return state / 4294967296;
  };
}
const rand = makeLcg(42);
const data = Array.from({ length: 60 }, (_, i) => {
  const epoch = i + 1;
  // Training loss: smooth exponential decay
  const train = 0.15 + 2.1 * Math.exp(-epoch / 12) + (rand() - 0.5) * 0.015;
  // Validation loss: tracks training loss early on, then plateaus and
  // creeps back up past ~epoch 30 to show overfitting
  const overfitOnset = 28;
  const overfitTerm = epoch > overfitOnset ? 0.0022 * (epoch - overfitOnset) ** 1.3 : 0;
  const val = 0.22 + 2.0 * Math.exp(-epoch / 13) + overfitTerm + (rand() - 0.5) * 0.02;
  return { [EPOCH]: epoch, [TRAIN_LOSS]: Number(train.toFixed(4)), [VAL_LOSS]: Number(val.toFixed(4)) };
});

// Plot: reads only data and the constants above
const epochs = data.map((d) => d[EPOCH]);
const trainLoss = data.map((d) => d[TRAIN_LOSS]);
const valLoss = data.map((d) => d[VAL_LOSS]);
const minValLoss = Math.min(...valLoss.filter((v) => v != null));
const stopIdx = valLoss.indexOf(minValLoss);
const minValLossEpoch = epochs[stopIdx];
const stopFrac = (minValLossEpoch - epochs[0]) / (epochs[epochs.length - 1] - epochs[0] || 1);
const faintInk = `rgba(${[1, 3, 5].map((k) => parseInt(t.ink.slice(k, k + 2), 16)).join(",")},0.5)`;
const gapBase = epochs.map((e, i) => [e, i >= stopIdx ? trainLoss[i] : null]);
const gapFill = epochs.map((e, i) =>
  i >= stopIdx ? [e, Number((valLoss[i] - trainLoss[i]).toFixed(4))] : [e, null],
);

// --- Init --------------------------------------------------------------------
const chart = echarts.init(document.getElementById("container"));

// --- Option --------------------------------------------------------------------
chart.setOption({
  animation: false,
  color: [t.palette[0], t.palette[1]],
  backgroundColor: "transparent",
  title: {
    text: "line-loss-training · javascript · echarts · anyplot.ai",
    left: "center",
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
  },
  legend: {
    data: [TRAIN_LOSS, VAL_LOSS],
    top: 60,
    textStyle: { color: t.inkSoft, fontSize: 15 },
    icon: "roundRect",
    itemWidth: 24,
    itemHeight: 3,
  },
  grid: { left: 90, right: 60, top: 130, bottom: 80 },
  xAxis: {
    type: "value",
    name: EPOCH,
    nameLocation: "middle",
    nameGap: 40,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    min: Math.min(...epochs),
    max: Math.max(...epochs),
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { show: false },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    name: LOSS_NAME,
    nameLocation: "middle",
    nameGap: 60,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: [
    {
      name: "__gap_base",
      type: "line",
      data: gapBase,
      stack: "gap",
      showSymbol: false,
      silent: true,
      tooltip: { show: false },
      lineStyle: { opacity: 0 },
      areaStyle: { opacity: 0 },
      z: 1,
    },
    {
      name: "__gap_fill",
      type: "line",
      data: gapFill,
      stack: "gap",
      showSymbol: false,
      silent: true,
      tooltip: { show: false },
      lineStyle: { opacity: 0 },
      areaStyle: { color: t.palette[1], opacity: 0.14 },
      z: 1,
    },
    {
      name: TRAIN_LOSS,
      type: "line",
      data: epochs.map((e, i) => [e, trainLoss[i]]),
      showSymbol: false,
      lineStyle: { width: 3.5, color: t.palette[0] },
    },
    {
      name: VAL_LOSS,
      type: "line",
      data: epochs.map((e, i) => [e, valLoss[i]]),
      showSymbol: false,
      lineStyle: { width: 3.5, color: t.palette[1] },
    },
    {
      name: "Optimal stopping point",
      type: "scatter",
      data: [[minValLossEpoch, minValLoss]],
      symbolSize: 16,
      itemStyle: {
        color: "transparent",
        borderColor: t.ink,
        borderWidth: 2.5,
      },
      z: 10,
      tooltip: { show: false },
      markLine: {
        symbol: "none",
        silent: true,
        // fade only the line (alpha in its color), so the label keeps the full text color
        lineStyle: { color: faintInk, type: "dashed", width: 1.5 },
        label: {
          formatter: `Min val loss · epoch ${minValLossEpoch}`,
          color: t.inkSoft,
          fontSize: 15,
          position: "end",
          rotate: 0,
          distance: 8,
          // keep the words whole inside the picture when the minimum sits near either end
          align: stopFrac < 0.15 ? "left" : stopFrac > 0.85 ? "right" : "center",
        },
        data: [{ xAxis: minValLossEpoch }],
      },
    },
  ],
});
