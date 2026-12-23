// anyplot.ai
// density-normal-shaded: Normal Distribution Curve with Shaded Probability Region
// Library: echarts 6.1.0 | JavaScript 22.24.0
// Quality: 90/100 | Created: 2026-12-23
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Constants: the demand distribution and the stock level that splits it
const MEAN = 120; // mean daily demand (units)
const SD = 18; // standard deviation of daily demand (units)
const STOCK_LEVEL = 150; // units on the shelf at opening: demand above this is a stock-out

// Standard normal CDF via the Abramowitz-Stegun erf approximation (error below 1.5e-7)
const normCdf = (z) => {
  const x = Math.abs(z) / Math.SQRT2;
  const k = 1 / (1 + 0.3275911 * x);
  const poly = k * (0.254829592 + k * (-0.284496736 + k * (1.421413741 + k * (-1.453152027 + k * 1.061405429))));
  const erf = 1 - poly * Math.exp(-x * x);
  return z >= 0 ? 0.5 * (1 + erf) : 0.5 * (1 - erf);
};

// Columns: set these to your data's column names
const DEMAND = "Daily demand (units)"; // role: x
const DENSITY = "Probability density"; // role: density

// Data: replace this block with your own records, one object per row
const steps = 300;
const grid = Array.from({ length: steps + 1 }, (_, i) => MEAN - 4 * SD + (8 * SD * i) / steps);
const data = [...grid.filter((x) => x !== STOCK_LEVEL), STOCK_LEVEL]
  .sort((a, b) => a - b)
  .map((x) => ({
    [DEMAND]: x,
    [DENSITY]: Math.exp(-0.5 * ((x - MEAN) / SD) ** 2) / (SD * Math.sqrt(2 * Math.PI)),
  }));

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[DEMAND] != null).sort((a, b) => a[DEMAND] - b[DEMAND]);
const curve = rows.map((d) => [d[DEMAND], d[DENSITY]]);
const tail = rows.filter((d) => d[DEMAND] >= STOCK_LEVEL).map((d) => [d[DEMAND], d[DENSITY]]);
const xs = rows.map((d) => d[DEMAND]);
const xMin = Math.min(...xs);
const xMax = Math.max(...xs);
const peak = Math.max(...rows.map((d) => d[DENSITY]).filter((v) => v != null));

const pStockOut = 1 - normCdf((STOCK_LEVEL - MEAN) / SD);
const sdTicks = Array.from({ length: 9 }, (_, i) => MEAN + (i - 4) * SD).filter((v) => v >= xMin && v <= xMax);
const sigmaName = (v) => {
  const k = Math.round((v - MEAN) / SD);
  return k === 0 ? "μ" : `μ${k > 0 ? "+" : "−"}${Math.abs(k)}σ`;
};

const title = "Stock-Out Risk · density-normal-shaded · javascript · echarts · anyplot.ai";
const titleSize = Math.round(22 * Math.min(1, 67 / title.length));

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  textStyle: { color: t.inkSoft },
  title: {
    text: title,
    subtext: `Daily demand ~ Normal(μ = ${MEAN}, σ = ${SD}) units · ${STOCK_LEVEL} units on the shelf each morning`,
    left: "center",
    top: 18,
    itemGap: 10,
    textStyle: { color: t.ink, fontSize: titleSize, fontWeight: "normal" },
    subtextStyle: { color: t.inkSoft, fontSize: 15 },
  },
  grid: { left: 110, right: 70, top: 120, bottom: 120 },
  xAxis: {
    type: "value",
    min: xMin,
    max: xMax,
    name: DEMAND,
    nameLocation: "middle",
    nameGap: 72,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLine: { onZero: false, lineStyle: { color: t.inkSoft } },
    axisTick: { show: true, customValues: sdTicks, lineStyle: { color: t.inkSoft } },
    axisLabel: {
      customValues: sdTicks,
      color: t.inkSoft,
      fontSize: 14,
      lineHeight: 22,
      formatter: (v) => `${Number(v.toFixed(1))}\n{sig|${sigmaName(v)}}`,
      rich: { sig: { color: t.inkSoft, fontSize: 13, fontStyle: "italic" } },
    },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    min: 0,
    name: DENSITY,
    nameLocation: "middle",
    nameGap: 78,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLine: { show: false },
    axisLabel: { color: t.inkSoft, fontSize: 14, formatter: (v) => v.toFixed(4) },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: [
    {
      type: "line",
      name: "Stock-out days",
      data: tail,
      showSymbol: false,
      lineStyle: { width: 0 },
      areaStyle: { color: t.palette[0], opacity: 0.55 },
      z: 2,
      markLine: {
        silent: true,
        symbol: "none",
        lineStyle: { color: t.ink, type: "dashed", width: 2 },
        label: {
          position: "end",
          formatter: `Stock on hand: ${STOCK_LEVEL} units`,
          color: t.ink,
          fontSize: 15,
        },
        data: [{ xAxis: STOCK_LEVEL }],
      },
      markPoint: {
        silent: true,
        symbol: "circle",
        symbolSize: 0,
        label: {
          show: true,
          position: "right",
          align: "left",
          color: t.ink,
          fontSize: 17,
          lineHeight: 28,
          backgroundColor: t.elevatedBg,
          borderColor: t.grid,
          borderWidth: 1,
          borderRadius: 6,
          padding: [12, 16],
          formatter: [
            `{p|P(demand > ${STOCK_LEVEL}) = ${pStockOut.toFixed(4)}}`,
            `one upper tail: a stock-out on ${(pStockOut * 100).toFixed(1)}% of days`,
          ].join("\n"),
          rich: { p: { color: t.ink, fontSize: 19, fontWeight: "bold", lineHeight: 30 } },
        },
        data: [{ coord: [STOCK_LEVEL + 0.35 * SD, peak * 0.42] }],
      },
    },
    {
      type: "line",
      name: DENSITY,
      data: curve,
      showSymbol: false,
      smooth: false,
      lineStyle: { color: t.palette[0], width: 4 },
      z: 3,
    },
  ],
});
