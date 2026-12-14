// anyplot.ai
// line-impurity-comparison: Gini Impurity vs Entropy Comparison
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const PROB = "Probability p"; // role: p
const GINI = "Gini impurity — 2p(1−p)"; // role: extra
const ENTROPY = "Entropy (normalized) — −p·log₂p − (1−p)·log₂(1−p)"; // role: extra

// Data: replace this block with your own records, one object per row
// (101 points, so p = 0.5 lands exactly on a sample)
const data = Array.from({ length: 101 }, (_, i) => {
  const p = i / 100;
  return {
    [PROB]: p,
    [GINI]: 2 * p * (1 - p),
    // edge cases p = 0 and p = 1: entropy is defined as 0
    [ENTROPY]: p === 0 || p === 1 ? 0 : -p * Math.log2(p) - (1 - p) * Math.log2(1 - p),
  };
});

// Plot: reads only data and the constants above
const columns = [GINI, ENTROPY];
const labelOffsets = [-16, 22]; // keeps the two peak labels clear of each other
const peakIndex = data.reduce((best, d, i) => (d[GINI] > data[best][GINI] ? i : best), 0);
const peakP = data[peakIndex][PROB];
const yTop = Math.max(...data.map((d) => d[ENTROPY]), ...data.map((d) => d[GINI]));

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: { type: "line", backgroundColor: "transparent", animation: false,
           style: { fontFamily: "inherit" } },
  credits: { enabled: false },
  colors: t.palette,
  title: { text: "line-impurity-comparison · javascript · highcharts · anyplot.ai",
           style: { color: t.ink, fontSize: "22px", fontWeight: "600" } },
  xAxis: {
    title: { text: PROB, style: { color: t.inkSoft, fontSize: "16px" } },
    min: 0,
    max: 1,
    tickInterval: 0.1,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    gridLineWidth: 1,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    plotLines: [{
      value: peakP,
      color: t.inkSoft,
      dashStyle: "Dash",
      width: 1.5,
      zIndex: 1,
      label: {
        text: `p = ${peakP} · maximum impurity`,
        rotation: 0,
        align: "center",
        verticalAlign: "bottom",
        y: -8,
        style: { color: t.inkSoft, fontSize: "13px" },
      },
    }],
  },
  yAxis: {
    title: { text: "Impurity Measure (normalized)", style: { color: t.inkSoft, fontSize: "16px" } },
    min: 0,
    max: yTop * 1.05,
    endOnTick: false,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  legend: {
    align: "center",
    verticalAlign: "bottom",
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: {
    backgroundColor: t.elevatedBg,
    style: { color: t.ink, fontSize: "13px" },
    valueDecimals: 3,
  },
  plotOptions: {
    series: { animation: false, marker: { enabled: false }, lineWidth: 3 },
  },
  series: columns.map((col, k) => ({
    name: col,
    color: t.palette[k],
    dashStyle: k === 0 ? "Solid" : "ShortDash",
    data: data.map((d, i) => {
      if (i !== peakIndex) return [d[PROB], d[col]];
      return {
        x: d[PROB],
        y: d[col],
        marker: { enabled: true, radius: 6, fillColor: t.palette[k], lineColor: t.pageBg, lineWidth: 2 },
        dataLabels: {
          enabled: true,
          format: "{y:.2f}",
          align: "left",
          x: 14, // right of the p = 0.5 reference line, so the line never crosses the value
          y: labelOffsets[k],
          style: { color: t.ink, fontSize: "14px", fontWeight: "600", textOutline: "none" },
        },
      };
    }),
  })),
});
