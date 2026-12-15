// anyplot.ai
// line-stock-comparison: Stock Price Comparison Chart
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-08-26

const t = window.ANYPLOT_TOKENS;

function makeLcg(seed) {
  let state = seed >>> 0;
  return () => {
    state = (state * 1664525 + 1013904223) >>> 0;
    return state / 4294967296;
  };
}

// Constants
const BASE = 100; // rebased starting level

// Columns: set these to your data's column names
const DAY = "Trading Date"; // role: date
const SYMBOL = "Symbol"; // role: symbol
const PRICE = "Closing Price (USD)"; // role: price

// Data: replace this block with your own records, one object per row.
// Three clean-energy stocks plus a sector benchmark index, one trading year of
// deterministic seeded random walks (fictional, 252 trading days from 2024-01-02).
const tradingDays = Array.from({ length: 252 * 7 / 5 + 7 }, (_, i) => Date.UTC(2024, 0, 2) + i * 86400000)
  .filter((ms) => ![0, 6].includes(new Date(ms).getUTCDay()))
  .slice(0, 252)
  .map((ms) => new Date(ms).toISOString().slice(0, 10));
const stocks = [
  { ticker: "SOLR", seed: 11, start: 42, drift: 0.0009, vol: 0.018 },
  { ticker: "WNDF", seed: 23, start: 58, drift: 0.0004, vol: 0.022 },
  { ticker: "HYDR", seed: 37, start: 76, drift: -0.0003, vol: 0.02 },
  { ticker: "XCEI", seed: 51, start: 100, drift: 0.0003, vol: 0.009 },
];
const data = stocks.flatMap((s) => {
  const rng = makeLcg(s.seed);
  let price = s.start;
  return tradingDays.map((day, i) => {
    if (i > 0) price *= 1 + s.drift + (rng() - 0.5) * 2 * s.vol;
    return { [DAY]: day, [SYMBOL]: s.ticker, [PRICE]: price };
  });
});

// Plot: rebase each symbol to 100 at its first date
const symbols = [...new Set(data.map((d) => d[SYMBOL]))];
const rebased = symbols.map((sym) => {
  const rows = data.filter((d) => d[SYMBOL] === sym && d[PRICE] != null);
  const base = rows[0][PRICE];
  return {
    symbol: sym,
        points: rows.map((d) => [new Date(d[DAY]).getTime(), (d[PRICE] / base) * BASE]),
  };
});

// Storytelling: shade the window where the first two stocks diverge the most
// (core xAxis.plotBands), computed from the data rather than hardcoded.
let peakIdx = 0;
let peakGap = -Infinity;
rebased[0].points.forEach((p, i) => {
  const gap = Math.abs(p[1] - (rebased[1]?.points[i]?.[1] ?? p[1]));
  if (gap > peakGap) {
    peakGap = gap;
    peakIdx = i;
  }
});
const lastIdx = rebased[0].points.length - 1;
const divergenceBand = {
  from: rebased[0].points[Math.max(0, peakIdx - 6)][0],
  to: rebased[0].points[Math.min(lastIdx, peakIdx + 6)][0],
};

const series = rebased.map((r, i) => {
  const isBenchmark = i === rebased.length - 1 && rebased.length > 1;
  const points = r.points.map(([x, y], idx) => {
    if (idx !== r.points.length - 1) return [x, y];
    // Connector-style end label so each line's final ranking reads at a glance.
    return {
      x,
      y,
      dataLabels: {
        enabled: true,
        format: r.symbol,
        align: "left",
        x: 8,
        verticalAlign: "middle",
        crop: false,
        overflow: "allow",
        style: { color: t.ink, fontSize: "13px", fontWeight: "600", textOutline: "none" },
        backgroundColor: t.elevatedBg,
        borderRadius: 3,
        padding: 3,
      },
    };
  });
  return {
    name: r.symbol,
    data: points,
    lineWidth: isBenchmark ? 2 : 2.75,
    dashStyle: isBenchmark ? "Dash" : "Solid",
    // Benchmark recedes behind the individual stocks.
    zIndex: isBenchmark ? 1 : 2,
  };
});

// --- Chart -------------------------------------------------------------------
Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "line",
    backgroundColor: "transparent",
    animation: false,
    marginRight: 130,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "line-stock-comparison · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  xAxis: {
    type: "datetime",
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    title: { text: DAY, style: { color: t.inkSoft, fontSize: "16px" } },
    plotBands: [
      {
        from: divergenceBand.from,
        to: divergenceBand.to,
        color: Highcharts.color(t.amber).setOpacity(0.12).get("rgba"),
        label: {
          text: "Peak SOLR / WNDF divergence",
          align: "center",
          verticalAlign: "top",
          y: 14,
          style: { color: t.inkSoft, fontSize: "12px" },
        },
      },
    ],
  },
  yAxis: {
    title: { text: "Rebased Price (Start = 100)", style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    plotLines: [
      {
        value: BASE,
        color: t.inkSoft,
        dashStyle: "Dash",
        width: 1.5,
        zIndex: 3,
        label: {
          text: "Start (100)",
          align: "right",
          x: -4,
          y: -6,
          style: { color: t.inkSoft, fontSize: "13px" },
        },
      },
    ],
  },
  legend: {
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: { xDateFormat: "%b %e, %Y", valueDecimals: 1 },
  plotOptions: {
    series: { animation: false, marker: { enabled: false } },
  },
  series,
});
