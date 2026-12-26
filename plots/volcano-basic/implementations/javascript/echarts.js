// anyplot.ai
// volcano-basic: Volcano Plot for Statistical Significance
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-26

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
const inkMuted = window.ANYPLOT_THEME === "dark" ? "#A8A79F" : "#6B6A63";

// Constants
const FC_THRESHOLD = 1; // log2 fold change cutoff (2-fold)
const P_THRESHOLD = 1.3; // -log10(0.05)
const TOP_LABELS = 3; // most significant features named on the plot

// Columns: set these to your data's column names
const LOG2_FOLD_CHANGE = "log2 fold change (shade vs. full sun)"; // role: log2_fold_change
const NEG_LOG10_P = "-log10(p-value)"; // role: neg_log10_pvalue
const COMPOUND = "Compound"; // role: label

// Data: simulated aroma compounds, shaded vs. full-sun coffee leaves (deterministic LCG); replace with your own records
const data = (() => {
  let seed = 42;
  const rand = () => {
    seed = (seed * 1664525 + 1013904223) >>> 0;
    return seed / 4294967296;
  };
  const randNormal = () => {
    const u1 = Math.max(rand(), 1e-9);
    const u2 = rand();
    return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
  };
  const used = new Set();
  const compoundCode = () => {
    let code;
    do {
      code = `M${100 + Math.floor(rand() * 400)}T${50 + Math.floor(rand() * 900)}`;
    } while (used.has(code));
    used.add(code);
    return code;
  };
  const rows = [];
  const add = (fold, negLogP) =>
    rows.push({ [COMPOUND]: compoundCode(), [LOG2_FOLD_CHANGE]: fold, [NEG_LOG10_P]: negLogP });
  // Unchanged compounds: raw p-values spread evenly from 0 to 1
  for (let i = 0; i < 1052; i++) add(randNormal() * 0.4, -Math.log10(0.01 + 0.98 * rand()));
  // A few strongly significant compounds with only a small change
  for (let i = 0; i < 8; i++) add(randNormal() * 0.3, 2.5 + rand() * 3);
  // Two loose arms: compounds that change a lot also tend to be more significant
  for (const [count, sign] of [[80, 1], [60, -1]]) {
    for (let i = 0; i < count; i++) {
      const size = Math.abs(randNormal()) * 0.8;
      const fold = 1.05 + size;
      add(sign * fold, 1.5 + size * 3.5 * (0.5 + rand()) + rand() * 1.5);
    }
  }
  return rows;
})();

// Plot: reads only data and the constants above
const isSignificant = (d) => d[NEG_LOG10_P] >= P_THRESHOLD && Math.abs(d[LOG2_FOLD_CHANGE]) >= FC_THRESHOLD;
const toPoint = (d) => ({ name: d[COMPOUND], value: [d[LOG2_FOLD_CHANGE], d[NEG_LOG10_P]] });

const notSignificant = data.filter((d) => !isSignificant(d)).map(toPoint);
const upRegulated = data.filter((d) => isSignificant(d) && d[LOG2_FOLD_CHANGE] > 0).map(toPoint);
const downRegulated = data.filter((d) => isSignificant(d) && d[LOG2_FOLD_CHANGE] < 0).map(toPoint);
const xLim = Math.ceil(Math.max(...data.map((d) => Math.abs(d[LOG2_FOLD_CHANGE]))) * 1.15);
const yMax = Math.ceil(Math.max(...data.map((d) => d[NEG_LOG10_P])) * 1.1);

// Label the most significant compounds by name to add storytelling focus.
[...upRegulated, ...downRegulated]
  .sort((a, b) => b.value[1] - a.value[1])
  .slice(0, TOP_LABELS)
  .forEach((point) => {
    point.label = {
      show: true,
      formatter: "{b}",
      position: "top",
      distance: 6,
      color: t.ink,
      fontSize: 12,
      fontWeight: 600,
    };
  });

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "Aroma Compounds in Shaded Coffee Leaves · volcano-basic · javascript · echarts · anyplot.ai",
    left: "center",
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
  },
  legend: {
    top: 56,
    data: ["Not significant", "More in shade", "Less in shade"],
    textStyle: { color: t.inkSoft, fontSize: 14 },
    itemWidth: 14,
    itemHeight: 14,
  },
  tooltip: {
    trigger: "item",
    formatter: (p) => `${p.data.name}<br/>${LOG2_FOLD_CHANGE}: ${p.data.value[0].toFixed(2)}<br/>${NEG_LOG10_P}: ${p.data.value[1].toFixed(2)}`,
  },
  grid: { left: 90, right: 70, top: 150, bottom: 90 },
  xAxis: {
    type: "value",
    min: -xLim,
    max: xLim,
    name: LOG2_FOLD_CHANGE,
    nameLocation: "middle",
    nameGap: 42,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
  },
  yAxis: {
    type: "value",
    name: NEG_LOG10_P,
    max: yMax,
    nameLocation: "middle",
    nameGap: 60,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { onZero: false, lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: [
    {
      name: "Not significant",
      type: "scatter",
      data: notSignificant,
      symbolSize: 8,
      itemStyle: { color: inkMuted, opacity: 0.35, borderColor: t.pageBg, borderWidth: 0.5 },
      markLine: {
        silent: true,
        symbol: "none",
        label: { show: true, color: t.inkSoft, fontSize: 14, position: "insideEndTop" },
        lineStyle: { color: t.inkSoft, type: "dashed", width: 1.5, opacity: 0.6 },
        data: [
          { yAxis: P_THRESHOLD, label: { formatter: `p = ${(10 ** -P_THRESHOLD).toFixed(2)}` } },
          { xAxis: -FC_THRESHOLD, label: { formatter: `log2FC = -${FC_THRESHOLD}`, position: "insideEndTop" } },
          { xAxis: FC_THRESHOLD, label: { formatter: `log2FC = +${FC_THRESHOLD}`, position: "insideEndTop" } },
        ],
      },
    },
    {
      name: "Less in shade",
      type: "scatter",
      data: downRegulated,
      symbolSize: 9,
      itemStyle: { color: t.palette[2], opacity: 0.9, borderColor: t.pageBg, borderWidth: 0.5 },
    },
    {
      name: "More in shade",
      type: "scatter",
      data: upRegulated,
      symbolSize: 9,
      itemStyle: { color: t.palette[4], opacity: 0.9, borderColor: t.pageBg, borderWidth: 0.5 },
    },
  ],
});
