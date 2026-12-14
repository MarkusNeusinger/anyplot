// anyplot.ai
// kagi-basic: Basic Kagi Chart
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Updated: 2026-12-14

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DATE = "Date"; // role: date
const CLOSE = "Close (USD/bbl)"; // role: close

// Constants
const REVERSAL = 0.04; // 4% reversal threshold

// Seeded generator: the browser has no seeded Math.random
function lcg(seed) {
  let state = seed;
  return function next() {
    state = (state * 1664525 + 1013904223) % 4294967296;
    return state / 4294967296;
  };
}

// Data: synthetic Brent crude oil daily close, one record per trading day
const data = (() => {
  const rand = lcg(20260902);
  const day = new Date(Date.UTC(2025, 0, 1));
  let price = 74;
  let momentum = 0;
  const rows = [];
  for (let i = 0; i < 260; i++) {
    momentum = momentum * 0.82 + (rand() - 0.5) * 2.6;
    price += momentum + 0.03 * (70 - price); // mean reversion toward 70 keeps the walk in a plausible band
    while (day.getUTCDay() === 0 || day.getUTCDay() === 6) day.setUTCDate(day.getUTCDate() + 1);
    rows.push({ [DATE]: day.toISOString().slice(0, 10), [CLOSE]: Math.round(price * 100) / 100 });
    day.setUTCDate(day.getUTCDate() + 1);
  }
  return rows;
})();

// Plot: Kagi construction and chart, derived from data only
// Collapse the close series into turning-point vertices
const closes = data.map((d) => d[CLOSE]).filter((v) => v != null);
const vertices = [closes[0]];
let dir = null; // "up" | "down"
let extreme = closes[0];
for (let i = 1; i < closes.length; i++) {
  const p = closes[i];
  if (dir === null) {
    if ((p - closes[0]) / closes[0] >= REVERSAL) {
      dir = "up";
      extreme = p;
    } else if ((closes[0] - p) / closes[0] >= REVERSAL) {
      dir = "down";
      extreme = p;
    }
    continue;
  }
  if (dir === "up") {
    if (p >= extreme) {
      extreme = p;
    } else if ((extreme - p) / extreme >= REVERSAL) {
      vertices.push(extreme);
      dir = "down";
      extreme = p;
    }
  } else {
    if (p <= extreme) {
      extreme = p;
    } else if ((p - extreme) / extreme >= REVERSAL) {
      vertices.push(extreme);
      dir = "up";
      extreme = p;
    }
  }
}
vertices.push(extreme);

// Yang/yin: thickness flips only when a column breaks the prior same-direction
// extreme (the last shoulder for up, the last waist for down)
// The vertical flips state at the price where it crosses that extreme, so a
// breaking vertical is split there; the horizontal keeps the incoming state.
let thick = vertices[1] > vertices[0];
const segments = [];
for (let i = 1; i < vertices.length; i++) {
  const goingUp = vertices[i] > vertices[i - 1];
  const priorExtreme = i > 1 ? vertices[i - 2] : null;
  const breaks = priorExtreme !== null && (goingUp ? vertices[i] > priorExtreme : vertices[i] < priorExtreme);
  const flips = breaks && thick !== goingUp;
  if (flips) {
    segments.push({
      data: [
        [i - 1, vertices[i - 1]],
        [i, priorExtreme],
      ],
      thick,
    });
    thick = goingUp;
    segments.push({
      data: [
        [i, priorExtreme],
        [i, vertices[i]],
      ],
      thick,
    });
  } else {
    segments.push({
      data: [
        [i - 1, vertices[i - 1]],
        [i, vertices[i]],
      ],
      thick,
    });
  }
}

const YANG = t.palette[0]; // Imprint green: yang, price breaks its prior high
const YIN = t.palette[4]; // Imprint matte red: yin, price breaks its prior low

// Chart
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
    text: "kagi-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text:
      "Brent crude oil, " +
      closes.length +
      " synthetic daily closes (" +
      data[0][DATE] +
      " to " +
      data[data.length - 1][DATE] +
      ") · " +
      REVERSAL * 100 +
      "% reversal threshold",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    title: { text: "Kagi Line Index", style: { color: t.inkSoft, fontSize: "16px" } },
    allowDecimals: false,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  yAxis: {
    title: {
      text: "Brent Crude Oil Price (USD/bbl)",
      style: { color: t.inkSoft, fontSize: "16px" },
    },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  legend: {
    enabled: true,
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: {
    enabled: true,
    formatter: function formatTooltip() {
      return "Line " + this.point.x + "<br>$" + this.point.y.toFixed(2);
    },
  },
  plotOptions: {
    series: { animation: false, marker: { enabled: false }, enableMouseTracking: true },
  },
  series: [
    ...segments.map((seg) => ({
      type: "line",
      step: "left",
      data: seg.data,
      color: seg.thick ? YANG : YIN,
      lineWidth: seg.thick ? 6 : 2,
      showInLegend: false,
    })),
    {
      name: "Yang (breaks prior high)",
      type: "line",
      color: YANG,
      lineWidth: 6,
      data: [],
      showInLegend: true,
      enableMouseTracking: false,
    },
    {
      name: "Yin (breaks prior low)",
      type: "line",
      color: YIN,
      lineWidth: 2,
      data: [],
      showInLegend: true,
      enableMouseTracking: false,
    },
  ],
});
