// anyplot.ai
// depth-order-book: Order Book Depth Chart
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const PRICE = "Price (USD)"; // role: price
const QUANTITY = "Quantity (BTC)"; // role: quantity
const SIDE = "Side"; // role: side

// Data: replace this block with your own order book, one object per price level
// BTC/USD snapshot, mid price ~60,000, 50 levels per side, quantities growing away from the mid
const data = (() => {
  // Fixed-seed LCG: the browser has no seeded RNG
  let s = 42;
  const rand = () => {
    s = (1664525 * s + 1013904223) & 0xffffffff;
    return (s >>> 0) / 0xffffffff;
  };
  const rows = [];
  for (const [side, sign] of [["bid", -1], ["ask", 1]]) {
    for (let i = 0; i < 50; i++) {
      const price = Math.round((60000 + sign * (6 + i * 12 + rand() * 4)) * 10) / 10;
      const distFactor = 1 + i * 0.04 + rand() * 0.5;
      const qty = Math.round((0.15 + distFactor * 0.12 + rand() * 0.3) * 100) / 100;
      rows.push({ [PRICE]: price, [QUANTITY]: qty, [SIDE]: side });
    }
  }
  return rows;
})();

// Plot: reads only data and the constants above
// The side whose levels sit lower in price is the bid side, the other the ask side
const rows = data.filter((d) => d[PRICE] != null && d[QUANTITY] != null);
const sides = [...new Set(rows.map((d) => d[SIDE]))];
const meanPrice = (side) => {
  const p = rows.filter((d) => d[SIDE] === side).map((d) => d[PRICE]);
  return p.reduce((a, b) => a + b, 0) / p.length;
};
sides.sort((a, b) => meanPrice(a) - meanPrice(b));
const bidSide = sides[0];
const askSide = sides.length > 1 ? sides[sides.length - 1] : null;

// Cumulative quantity per side, accumulated from the best price outward
const cumulative = (side, nearestFirst) => {
  const levels = rows.filter((d) => d[SIDE] === side).sort((a, b) => nearestFirst(a[PRICE], b[PRICE]));
  let sum = 0;
  return levels.map((d) => [d[PRICE], (sum += d[QUANTITY])]);
};
const bidFromMid = cumulative(bidSide, (a, b) => b - a); // best bid first
const askFromMid = askSide === null ? [] : cumulative(askSide, (a, b) => a - b); // best ask first
const bidData = [...bidFromMid].reverse(); // ECharts needs ascending x
const hasBoth = askFromMid.length > 0;

const lowest = bidData[0][0];
const highest = hasBoth ? askFromMid.at(-1)[0] : bidFromMid[0][0];
const midPrice = hasBoth ? (bidFromMid[0][0] + askFromMid[0][0]) / 2 : bidFromMid[0][0];
const spread = hasBoth ? askFromMid[0][0] - bidFromMid[0][0] : 0;
const midLabel = `$${midPrice.toLocaleString("en-US")}  Spread: $${spread.toFixed(1)}`;

const pad = (highest - lowest) * 0.017;
const xMin = lowest - pad;
const xMax = highest + pad;
const peak = Math.max(bidFromMid.at(-1)[1], hasBoth ? askFromMid.at(-1)[1] : 0);
const yMax = Math.ceil((peak * 1.08) / 5) * 5;

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",

  title: {
    text: "BTC/USD Order Book · depth-order-book · javascript · echarts · anyplot.ai",
    left: "center",
    top: 18,
    textStyle: { color: t.ink, fontSize: 20, fontWeight: "500" },
  },

  grid: { left: 95, right: 60, top: 90, bottom: 80 },

  tooltip: {
    trigger: "axis",
    axisPointer: { type: "line", lineStyle: { color: t.inkSoft, width: 1, type: "dashed" } },
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    textStyle: { color: t.ink, fontSize: 14 },
    formatter: (params) => {
      if (!params || params.length === 0) return "";
      const p = params[0].data[0];
      const rows = params.map(
        (s) => `<span style="display:inline-block;width:10px;height:10px;border-radius:50%;background:${s.color};margin-right:6px;"></span>${s.seriesName}: <b>${s.data[1].toFixed(2)} BTC</b>`
      );
      return `<div style="padding:4px 8px"><b>$${p.toLocaleString("en-US")}</b><br/>${rows.join("<br/>")}</div>`;
    },
  },

  xAxis: {
    type: "value",
    min: xMin,
    max: xMax,
    name: PRICE,
    nameLocation: "middle",
    nameGap: 48,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: {
      color: t.inkSoft,
      fontSize: 14,
      formatter: (v) => `$${(v / 1000).toFixed(1)}k`,
    },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { show: false },
  },

  yAxis: {
    type: "value",
    name: "Cumulative Volume (BTC)",
    nameLocation: "middle",
    nameGap: 65,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    min: 0,
    max: yMax,
    axisLabel: { color: t.inkSoft, fontSize: 14, formatter: (v) => v.toFixed(0) },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid, width: 1 } },
  },

  series: [
    {
      name: "Bids",
      type: "line",
      step: "start",
      data: bidData,
      symbol: "none",
      lineStyle: { color: t.palette[0], width: 2 },
      areaStyle: { color: t.palette[0], opacity: 0.25 },
      // Mid price line with the spread annotation
      markLine: {
        symbol: "none",
        silent: true,
        lineStyle: { type: "dashed", color: t.inkSoft, width: 1.5, opacity: 0.7 },
        label: {
          show: true,
          position: "end",
          rotate: 0,
          formatter: midLabel,
          color: t.ink,
          fontSize: 14,
          fontWeight: "500",
          backgroundColor: t.elevatedBg,
          padding: [4, 8],
          borderRadius: 4,
          borderColor: t.grid,
          borderWidth: 1,
        },
        data: [{ xAxis: midPrice }],
      },
    },
    {
      name: "Asks",
      type: "line",
      step: "end",
      data: askFromMid,
      symbol: "none",
      lineStyle: { color: t.palette[4], width: 2 },
      areaStyle: { color: t.palette[4], opacity: 0.25 },
    },
  ],

  legend: {
    top: 50,
    right: 60,
    textStyle: { color: t.ink, fontSize: 16 },
    itemWidth: 20,
    itemHeight: 12,
    data: [
      { name: "Bids", itemStyle: { color: t.palette[0] } },
      { name: "Asks", itemStyle: { color: t.palette[4] } },
    ],
  },
});
