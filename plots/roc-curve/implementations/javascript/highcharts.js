// anyplot.ai
// roc-curve: ROC Curve with AUC
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;

// Constants
const RANDOM_AUC = 0.5; // a random classifier, the diagonal
const THRESHOLD_FPR = 0.1; // example operating point called out on the best curve

// Columns: set these to your data's column names
const MODEL = "Model"; // role: extra
const FPR = "False Positive Rate"; // role: fpr
const TPR = "True Positive Rate"; // role: tpr
const AUC = "AUC"; // role: auc

// Data: replace this block with your own records, one object per threshold point
// Two diagnostic tests evaluated across classifier thresholds. tpr = fpr^(1/power)
// is concave and bows toward the top-left corner for power > 1, like a real ROC.
const numPoints = 101;
const tests = [
  { name: "Antibody test", power: 9 },
  { name: "Enzyme test", power: 4 },
];
const data = tests.flatMap(({ name, power }) => {
  const fprs = Array.from({ length: numPoints }, (_, i) => i / (numPoints - 1));
  const tprs = fprs.map((fpr) => Math.pow(fpr, 1 / power));
  let auc = 0;
  for (let i = 1; i < fprs.length; i += 1) {
    auc += ((fprs[i] - fprs[i - 1]) * (tprs[i] + tprs[i - 1])) / 2;
  }
  return fprs.map((fpr, i) => ({ [MODEL]: name, [FPR]: fpr, [TPR]: tprs[i], [AUC]: auc }));
});

// Plot: reads only data and the constants above
const models = [...new Set(data.map((d) => d[MODEL]))];
const rowsOf = (model) => data.filter((d) => d[MODEL] === model && d[FPR] != null && d[TPR] != null);
const aucOf = (model) => data.find((d) => d[MODEL] === model && d[AUC] != null)?.[AUC] ?? NaN;
const best = models.reduce((a, b) => (aucOf(b) > aucOf(a) ? b : a));
// first point of the best curve at or beyond the example false positive rate
const threshold = rowsOf(best).find((d) => d[FPR] >= THRESHOLD_FPR - 1e-9);
const thresholdFpr = threshold[FPR];
const thresholdTpr = threshold[TPR];

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "line",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    // equal side and top/bottom margins on the square mount give a square plot area,
    // so the random-classifier diagonal runs at slope 1
    marginLeft: 100,
    marginRight: 100,
    marginTop: 80,
    marginBottom: 120,
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "roc-curve · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  xAxis: {
    title: { text: FPR, style: { color: t.inkSoft, fontSize: "16px" } },
    min: 0,
    max: 1,
    tickInterval: 0.2,
    minorTickInterval: 0.1,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    gridLineWidth: 1,
    minorGridLineColor: t.grid,
    minorGridLineWidth: 1,
    minorGridLineDashStyle: "Dot",
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    plotLines: [
      {
        value: thresholdFpr,
        color: t.inkSoft,
        dashStyle: "ShortDash",
        width: 1.5,
        zIndex: 5,
        label: {
          text: `FPR = ${thresholdFpr.toFixed(2)}`,
          style: { color: t.inkSoft, fontSize: "14px" },
          align: "left",
          x: 6,
          y: 14,
        },
      },
    ],
  },
  yAxis: {
    title: { text: TPR, style: { color: t.inkSoft, fontSize: "16px" } },
    min: 0,
    max: 1,
    tickInterval: 0.2,
    minorTickInterval: 0.1,
    gridLineColor: t.grid,
    minorGridLineColor: t.grid,
    minorGridLineWidth: 1,
    minorGridLineDashStyle: "Dot",
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  legend: {
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
    verticalAlign: "bottom",
  },
  tooltip: {
    valueDecimals: 2,
  },
  plotOptions: {
    series: { animation: false, marker: { enabled: false } },
  },
  series: [
    // Area fill on the best curve turns "AUC" from a legend number into a visible
    // shape: the filled region under it literally is the area it names.
    ...models.map((model, i) => ({
      type: model === best ? "area" : "line",
      name: `${model} (AUC = ${aucOf(model).toFixed(2)})`,
      data: rowsOf(model).map((d) => [d[FPR], d[TPR]]),
      color: t.palette[i],
      fillOpacity: 0.08,
      threshold: 0,
      lineWidth: 3,
    })),
    {
      name: `Random classifier (AUC = ${RANDOM_AUC.toFixed(2)})`,
      data: [
        [0, 0],
        [1, 1],
      ],
      color: t.ink,
      dashStyle: "Dash",
      lineWidth: 2,
      enableMouseTracking: false,
    },
    {
      // Callout marker for the example operating threshold above.
      type: "scatter",
      name: "Example threshold",
      data: [[thresholdFpr, thresholdTpr]],
      color: t.palette[models.indexOf(best)],
      marker: { enabled: true, radius: 6, lineWidth: 2, lineColor: t.ink },
      dataLabels: {
        enabled: true,
        format: `TPR = ${thresholdTpr.toFixed(2)}`,
        style: { color: t.ink, fontSize: "14px", fontWeight: "600", textOutline: "none" },
        align: "left",
        x: 14,
        y: 18,
      },
      showInLegend: false,
      enableMouseTracking: false,
    },
  ],
});
