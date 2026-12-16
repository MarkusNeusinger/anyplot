// anyplot.ai
// scatter-lag: Lag Plot for Time Series Autocorrelation Diagnosis
// Library: highcharts 12.6.0 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-24

//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const VALUE = "Temperature anomaly (°C)";  // role: value
const LAG = "Lag order k";  // role: lag

// Data: replace this block with your own records, one observation per row in chronological order
let seed = 42;
function rng() {
  seed = (seed * 1664525 + 1013904223) >>> 0;
  return seed / 4294967295;
}
const series = [0.0];
for (let i = 1; i < 200; i++) {
  series.push(0.8 * series[i - 1] + (rng() - 0.5) * 4);
}
const data = series.map((v) => ({ [VALUE]: +v.toFixed(3), [LAG]: 1 }));

// Plot: reads only data and the constants above
const lag = data[0][LAG];
const values = data.map((d) => d[VALUE]);
const xs = values.slice(0, values.length - lag);
const ys = values.slice(lag);
const n = xs.length;
const mx = xs.reduce((a, b) => a + b, 0) / n;
const my = ys.reduce((a, b) => a + b, 0) / n;
const num = xs.reduce((s, x, i) => s + (x - mx) * (ys[i] - my), 0);
const r = (num / Math.sqrt(xs.reduce((s, x) => s + (x - mx) ** 2, 0) * ys.reduce((s, y) => s + (y - my) ** 2, 0))).toFixed(3);

// Shared range for both axes so y = x runs along the diagonal
const vMin = Math.floor(Math.min(...xs, ...ys));
const vMax = Math.ceil(Math.max(...xs, ...ys));

// Time order in five equal bins, each colored from the theme's sequential marks stops
const nBins = 5;
const binColor = (f) => {
  const i = Math.max(1, t.seqMarks.findIndex(([pos]) => pos >= f));
  const [p0, c0] = t.seqMarks[i - 1];
  const [p1, c1] = t.seqMarks[i];
  return Highcharts.color(c0).tweenTo(Highcharts.color(c1), (f - p0) / (p1 - p0));
};
const size = Math.ceil(n / nBins);
const pairs = xs.map((x, i) => ({ index: i + 1, x, y: ys[i] }));
const bins = Array.from({ length: nBins }, (_, k) => {
  const rows = pairs.slice(k * size, (k + 1) * size);
  return {
    rows,
    color: binColor(k / (nBins - 1)),
    name: rows[0].index + "–" + rows[rows.length - 1].index
  };
});

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    plotBorderWidth: 0
  },
  credits: { enabled: false },
  colors: t.palette,

  title: {
    text: "scatter-lag · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" }
  },
  subtitle: {
    text: "Temperature anomaly, AR(1) series · Lag k = " + lag + " · r = " + r,
    style: { color: t.inkSoft, fontSize: "14px" }
  },

  xAxis: {
    min: vMin,
    max: vMax,
    title: { text: VALUE.replace(" (", " at time t ("), style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    gridLineWidth: 1,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } }
  },
  yAxis: {
    min: vMin,
    max: vMax,
    title: { text: VALUE.replace(" (", " at time t + " + lag + " (") , style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    gridLineWidth: 1,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } }
  },

  legend: {
    enabled: true,
    title: { text: "Observation index", style: { color: t.inkSoft, fontSize: "14px", fontWeight: "400" } },
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink }
  },

  plotOptions: {
    series: { animation: false },
    scatter: {
      marker: {
        radius: 5,
        symbol: "circle",
        lineWidth: 1,
        lineColor: t.pageBg
      },
      opacity: 0.62
    },
    line: {
      marker: { enabled: false },
      enableMouseTracking: false
    }
  },

  series: [
    ...bins.map((bin) => ({
      name: bin.name,
      type: "scatter",
      color: bin.color,
      data: bin.rows.map((d) => [d.x, d.y]),
      zIndex: 2
    })),
    {
      name: "y = x (reference)",
      type: "line",
      data: [[vMin, vMin], [vMax, vMax]],
      color: t.inkSoft,
      dashStyle: "ShortDash",
      lineWidth: 2,
      zIndex: 1
    }
  ]
});
