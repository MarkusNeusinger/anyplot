// anyplot.ai
// volcano-basic: Volcano Plot for Statistical Significance
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
const inkMuted = window.ANYPLOT_THEME === "dark" ? "#A8A79F" : "#6B6A63";

// Constants
const FC_THRESHOLD = 1; // log2 fold change cutoff (2-fold)
const P_THRESHOLD = 1.3; // -log10(0.05)
const TOP_LABELS = 3; // most significant features named on the plot

// Columns: set these to your data's column names
const LOG2_FOLD_CHANGE = "log2(Fold Change)"; // role: log2_fold_change
const NEG_LOG10_P = "-log10(p-value)"; // role: neg_log10_pvalue
const GENE = "Gene"; // role: label

// Data: simulated RNA-seq differential expression (deterministic LCG); replace with your own records
const data = (() => {
  let seed = 42;
  const rand = () => {
    seed = (seed * 1664525 + 1013904223) % 4294967296;
    return seed / 4294967296;
  };
  const randNormal = () => {
    const u1 = Math.max(rand(), 1e-9);
    const u2 = rand();
    return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
  };
  const symbols = ["TP53", "BRCA1", "EGFR", "MYC", "KRAS", "PTEN", "AKT1", "PIK3CA", "STAT3", "NFKB1", "VEGFA", "CDKN2A",
    "IL6", "TNF", "CXCL8", "CCL2", "FOS", "JUN", "HIF1A", "MMP9", "CDH1", "VIM", "SNAI1", "TGFB1", "SMAD4", "RB1", "ATM", "CHEK2",
    "BCL2", "BAX", "CASP3", "MTOR", "ERBB2", "MET", "ALK", "RET", "NOTCH1", "WNT5A", "CTNNB1", "APC", "FGF2", "IGF1", "INS", "LEP",
    "ACTB", "GAPDH", "HSPA1A", "SOD2", "CAT", "NQO1", "HMOX1", "GCLC", "SIRT1", "PPARG", "CEBPA", "GATA3", "FOXP3", "CD274"];
  const families = ["SLC", "KRT", "ZNF", "CYP", "HOXA", "COL", "MAPK", "RPL"];
  const geneName = (i) =>
    i < symbols.length ? symbols[i] : `${families[i % families.length]}${Math.floor(i / families.length) % 40 + 1}`;
  return Array.from({ length: 650 }, (_, i) => {
    const fold = randNormal() * 1.7;
    const negLogP = Math.max(0, Math.abs(fold) * 1.5 + randNormal() * 1.2 + rand() * 0.3);
    return {
      [GENE]: geneName(i),
      [LOG2_FOLD_CHANGE]: fold,
      [NEG_LOG10_P]: negLogP,
    };
  });
})();

// Plot: reads only data and the constants above
const isSignificant = (d) => d[NEG_LOG10_P] >= P_THRESHOLD && Math.abs(d[LOG2_FOLD_CHANGE]) >= FC_THRESHOLD;
const toPoint = (d) => ({ name: d[GENE], value: [d[LOG2_FOLD_CHANGE], d[NEG_LOG10_P]] });

const notSignificant = data.filter((d) => !isSignificant(d)).map(toPoint);
const upRegulated = data.filter((d) => isSignificant(d) && d[LOG2_FOLD_CHANGE] > 0).map(toPoint);
const downRegulated = data.filter((d) => isSignificant(d) && d[LOG2_FOLD_CHANGE] < 0).map(toPoint);

// Label the most significant genes by name to add storytelling focus.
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
    text: "volcano-basic · javascript · echarts · anyplot.ai",
    left: "center",
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
  },
  legend: {
    top: 56,
    data: ["Not significant", "Up-regulated", "Down-regulated"],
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
    scale: true,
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
      itemStyle: { color: inkMuted, opacity: 0.5, borderColor: t.pageBg, borderWidth: 0.5 },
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
      name: "Down-regulated",
      type: "scatter",
      data: downRegulated,
      symbolSize: 9,
      itemStyle: { color: t.palette[2], opacity: 0.75, borderColor: t.pageBg, borderWidth: 0.5 },
    },
    {
      name: "Up-regulated",
      type: "scatter",
      data: upRegulated,
      symbolSize: 9,
      itemStyle: { color: t.palette[4], opacity: 0.75, borderColor: t.pageBg, borderWidth: 0.5 },
    },
  ],
});
