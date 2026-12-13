// anyplot.ai
// line-yield-curve: Yield Curve (Interest Rate Term Structure)
// Library: echarts 6.1.0 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-10

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const MATURITY = "maturity"; // role: maturity
const MATURITY_YEARS = "maturity_years"; // role: maturity_years
const YIELD = "yield_pct"; // role: yield_pct
const DATE = "date"; // role: date

// Constants
const AXIS_NAME = "Maturity";
const YIELD_NAME = "Yield (%)";
const INVERSION_FROM_YEARS = 1; // inversion zone covers maturities from 1 year ...
const INVERSION_TO_YEARS = 10; // ... to 10 years

// Data: U.S. Treasury yield curve snapshots — normal, flattening, and inverted
const maturityTable = [
  ["1M", 0.083],
  ["3M", 0.25],
  ["6M", 0.5],
  ["1Y", 1],
  ["2Y", 2],
  ["3Y", 3],
  ["5Y", 5],
  ["7Y", 7],
  ["10Y", 10],
  ["20Y", 20],
  ["30Y", 30],
];
const snapshots = {
  "Jan 2021": [0.07, 0.07, 0.08, 0.09, 0.15, 0.22, 0.47, 0.77, 1.1, 1.74, 1.86],
  "Jul 2022": [1.87, 2.35, 2.89, 3.15, 3.17, 3.15, 3.13, 3.14, 3.02, 3.32, 3.15],
  "Mar 2023": [4.57, 4.82, 5.02, 5.01, 4.6, 4.35, 4.05, 3.97, 3.96, 4.12, 3.96],
};
const data = Object.entries(snapshots).flatMap(([date, yields]) =>
  maturityTable.map(([label, years], i) => ({
    [MATURITY]: label,
    [MATURITY_YEARS]: years,
    [YIELD]: yields[i],
    [DATE]: date,
  }))
);

// Plot: reads only data and the constants above
const dates = [...new Set(data.map((d) => d[DATE]))];
const maturities = [...new Map(data.map((d) => [d[MATURITY_YEARS], d[MATURITY]]))];
const years = maturities.map(([y]) => y);
const labelOf = new Map(maturities);
const inside = years.filter((y) => y >= INVERSION_FROM_YEARS && y <= INVERSION_TO_YEARS);
const allYields = data.map((d) => d[YIELD]).filter((v) => v != null);

const titleText = "U.S. Treasury Yield Curves · line-yield-curve · javascript · echarts · anyplot.ai";
const titleFontSize = Math.max(14, Math.round((22 * 67) / titleText.length));

const curveOf = (date) =>
  data.filter((d) => d[DATE] === date && d[YIELD] != null).map((d) => [d[MATURITY_YEARS], d[YIELD]]);

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",

  title: {
    text: titleText,
    left: "center",
    top: 24,
    textStyle: { color: t.ink, fontSize: titleFontSize, fontWeight: "bold" },
  },

  legend: {
    data: dates,
    bottom: 24,
    itemGap: 50,
    icon: "roundRect",
    textStyle: { color: t.inkSoft, fontSize: 16 },
  },

  grid: { left: 100, right: 110, top: 90, bottom: 140, borderWidth: 0 },

  tooltip: {
    trigger: "axis",
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    borderWidth: 1,
    textStyle: { color: t.ink, fontSize: 14 },
    padding: [10, 14],
    axisPointer: { type: "line", lineStyle: { color: t.inkSoft, width: 1, type: "dashed" } },
    formatter: (params) => {
      const x = params[0].value[0];
      const nearest = years.reduce((p, c) => (Math.abs(c - x) < Math.abs(p - x) ? c : p));
      let html = `<div style="font-weight:600;margin-bottom:6px">${labelOf.get(nearest)}</div>`;
      params.forEach((p) => {
        html += `${p.marker}&nbsp;${p.seriesName}:&nbsp;<b>${p.value[1].toFixed(2)}%</b><br/>`;
      });
      return html;
    },
  },

  // Log scale reflects the true time spacing of the term structure; one tick per maturity
  xAxis: {
    type: "log",
    logBase: 10,
    min: Math.min(...years) * 0.72,
    max: Math.max(...years) * 1.17,
    name: AXIS_NAME,
    nameLocation: "middle",
    nameGap: 44,
    nameTextStyle: { color: t.inkSoft, fontSize: 16 },
    axisLabel: {
      color: t.inkSoft,
      fontSize: 14,
      customValues: years,
      formatter: (val) => labelOf.get(val) ?? "",
    },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { customValues: years, lineStyle: { color: t.inkSoft } },
    splitLine: { show: false },
  },

  yAxis: {
    type: "value",
    name: YIELD_NAME,
    nameLocation: "middle",
    nameGap: 55,
    nameTextStyle: { color: t.inkSoft, fontSize: 16 },
    min: 0,
    max: Math.ceil(Math.max(...allYields)),
    interval: 1,
    axisLabel: { color: t.inkSoft, fontSize: 14, formatter: "{value}%" },
    axisLine: { show: true, lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
  },

  series: dates.map((date, i) => ({
    name: date,
    type: "line",
    data: curveOf(date),
    lineStyle: { width: 3.5, color: t.palette[i] },
    itemStyle: { color: t.palette[i] },
    symbol: "circle",
    symbolSize: 10,
    endLabel: { show: true, formatter: "{a}", color: t.palette[i], fontSize: 13, fontWeight: "bold" },
    // The inversion zone is shaded once, on the last (inverted) curve
    ...(i === dates.length - 1 && inside.length > 1
      ? {
          markArea: {
            silent: true,
            itemStyle: { color: t.palette[i], opacity: 0.14 },
            data: [[{ xAxis: Math.min(...inside) }, { xAxis: Math.max(...inside) }]],
            label: {
              show: true,
              position: "insideBottom",
              color: t.inkSoft,
              fontSize: 13,
              fontStyle: "italic",
              formatter: "Inversion Zone",
            },
          },
        }
      : {}),
  })),
});
