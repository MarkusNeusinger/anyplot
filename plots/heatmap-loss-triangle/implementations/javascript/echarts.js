// anyplot.ai
// heatmap-loss-triangle: Actuarial Loss Development Triangle
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const YEAR = "Accident year"; // role: accident_year
const PERIOD = "Development period (years)"; // role: development_period
const AMOUNT = "Cumulative paid claims ($K)"; // role: cumulative_amount
const PROJECTED = "Projected"; // role: is_projected
const FACTOR = "Age-to-age factor"; // role: development_factor

// Data: replace this block with your own records, one object per row
// General liability portfolio: ultimate losses ($K) by accident year, paid to date
const pctPaid = [0.28, 0.45, 0.62, 0.74, 0.83, 0.9, 0.95, 0.98, 0.99, 1.0];
const ultimates = [45200, 52800, 38600, 61300, 48900, 55100, 42700, 67400, 51300, 59800];
const data = ultimates.flatMap((ultimate, i) =>
  pctPaid.map((pct, j) => ({
    [YEAR]: String(2015 + i),
    [PERIOD]: String(j + 1),
    [AMOUNT]: Math.round(ultimate * pct),
    [PROJECTED]: j > 9 - i,
    [FACTOR]: j > 0 ? +(pct / pctPaid[j - 1]).toFixed(3) : null,
  })),
);

// Plot: reads only data and the constants above
const years = [...new Set(data.map((d) => d[YEAR]))];
const periods = [...new Set(data.map((d) => d[PERIOD]))];
const factorOf = (p) => data.find((d) => d[PERIOD] === p && d[FACTOR] != null)?.[FACTOR];
const amounts = data.map((d) => d[AMOUNT]).filter((v) => v != null);
const fmt = (v) => Math.round(v).toLocaleString("en-US");

// Imprint sequential ramp for filled cells (fields stops), sampled at 256 even steps
const channel = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  return [0, 1, 2].map((k) => Math.round(channel(c0, k) + (channel(c1, k) - channel(c0, k)) * f));
};
const rgba = (rgb, a) => `rgba(${rgb.join(",")},${a})`;
const ramp = Array.from({ length: 256 }, (_, k) => rampAt(t.seqFields, k / 255));

const lo = Math.min(...amounts);
const hi = Math.max(...amounts);
const cellRgb = (v) => ramp[Math.round(((v - lo) / (hi - lo)) * 255)];
// white or page-dark text, whichever contrasts more with the cell colour
const luminance = (rgb) =>
  rgb.map((c) => c / 255).map((c) => (c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4))
    .reduce((s, c, k) => s + c * [0.2126, 0.7152, 0.0722][k], 0);
const labelOn = (rgb) => (luminance(rgb) > 0.3 ? "#1A1A17" : "#FFFFFF");

const cells = (projected) =>
  data
    .filter((d) => d[PROJECTED] === projected && d[AMOUNT] != null)
    .map((d) => ({
      value: [periods.indexOf(d[PERIOD]), years.indexOf(d[YEAR]), d[AMOUNT]],
      itemStyle: {
        color: rgba(cellRgb(d[AMOUNT]), 1),
        // Projected cells: full ramp colour under thin diagonal hatching in the label ink
        ...(projected && {
          decal: { symbol: "rect", dashArrayX: [1, 0], dashArrayY: [1, 8], rotation: Math.PI / 4, color: labelOn(cellRgb(d[AMOUNT])) },
        }),
      },
      label: { color: labelOn(cellRgb(d[AMOUNT])), textBorderColor: rgba(cellRgb(d[AMOUNT]), 1), textBorderWidth: projected ? 4 : 0 },
    }));

// Grid geometry for the evaluation-date staircase (CSS pixels)
const size = window.ANYPLOT_SIZE.width;
const gridLeft = 90, gridRight = 132, gridTop = 148, gridBottom = 145;
const cellW = (size - gridLeft - gridRight) / periods.length;
const cellH = (size - gridTop - gridBottom) / years.length;
// Last observed period of each accident year, the staircase follows its right edge
const lastActual = years.map((y) =>
  Math.max(-1, ...data.filter((d) => d[YEAR] === y && !d[PROJECTED]).map((d) => periods.indexOf(d[PERIOD]))),
);
const boundaryPoints = [[gridLeft + (lastActual[0] + 1) * cellW, gridTop]];
lastActual.forEach((last, i) => {
  const yBot = gridTop + (i + 1) * cellH;
  boundaryPoints.push([gridLeft + (last + 1) * cellW, yBot]);
  if (i < years.length - 1) boundaryPoints.push([gridLeft + (lastActual[i + 1] + 1) * cellW, yBot]);
});

const legendLeft = Math.round((size - 370) / 2);

// Colour bar geometry (CSS pixels): ticks are graphic text placed from the same top, height and range
const barTop = Math.round(gridTop + (size - gridTop - gridBottom - 420) / 2);
const barHeight = 420, barWidth = 18, barRight = 70;
const barX = size - barRight - barWidth;
const barTicks = [];
for (let v = Math.ceil(lo / 10000) * 10000; v <= hi; v += 10000) barTicks.push(v);
const tickY = (v) => barTop + barHeight * (1 - (v - lo) / (hi - lo));
const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "heatmap-loss-triangle · javascript · echarts · anyplot.ai",
    subtext: `General Liability · ${AMOUNT} · Accident Years ${years[0]}–${years[years.length - 1]}`,
    left: "center",
    top: 22,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: "normal" },
    subtextStyle: { color: t.inkSoft, fontSize: 15 },
  },
  tooltip: {
    trigger: "item",
    backgroundColor: t.pageBg,
    borderColor: t.inkSoft,
    textStyle: { color: t.ink, fontSize: 14 },
    formatter: (p) =>
      `Accident year ${years[p.value[1]]}, period ${periods[p.value[0]]}<br/>${p.seriesName}: $${fmt(p.value[2])}K`,
  },
  grid: { left: gridLeft, right: gridRight, top: gridTop, bottom: gridBottom },
  xAxis: {
    type: "category",
    data: periods,
    name: PERIOD,
    nameLocation: "middle",
    nameGap: 68,
    nameTextStyle: { color: t.inkSoft, fontSize: 16 },
    axisLabel: {
      color: t.inkSoft,
      fontSize: 13,
      interval: 0,
      lineHeight: 22,
      formatter: (value) => (factorOf(value) != null ? `${value}\n×${factorOf(value).toFixed(3)}` : `${value}\n`),
    },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  yAxis: {
    type: "category",
    data: years,
    name: YEAR,
    nameLocation: "middle",
    nameGap: 58,
    nameTextStyle: { color: t.inkSoft, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
    inverse: true,
  },
  // Colorbar only; every cell carries its own colour from the same ramp
  visualMap: {
    min: lo,
    max: hi,
    seriesIndex: [],
    show: true,
    orient: "vertical",
    right: barRight,
    top: barTop,
    padding: 0,
    itemHeight: barHeight,
    itemWidth: barWidth,
    inRange: { color: ramp.map((rgb) => rgba(rgb, 1)) },
    calculable: false,
  },
  series: [
    {
      name: "Actual",
      type: "heatmap",
      data: cells(false),
      label: { show: true, fontSize: 15, formatter: (p) => fmt(p.value[2]) },
      itemStyle: { borderColor: t.pageBg, borderWidth: 1.5 },
      emphasis: { disabled: true },
    },
    {
      name: "Projected (IBNR)",
      type: "heatmap",
      data: cells(true),
      label: { show: true, fontSize: 15, fontStyle: "italic", formatter: (p) => fmt(p.value[2]) },
      itemStyle: { borderColor: t.inkSoft, borderWidth: 1.5 },
      emphasis: { disabled: true },
    },
  ],
  graphic: [
    // Colour bar ticks at round amounts, and its unit above
    { type: "text", x: barX, y: barTop - 30, style: { text: "$K", fill: t.inkSoft, fontSize: 14, fontFamily: "sans-serif" } },
    ...barTicks.flatMap((v) => [
      { type: "rect", shape: { x: barX + barWidth, y: tickY(v) - 0.75, width: 5, height: 1.5 }, style: { fill: t.inkSoft } },
      {
        type: "text",
        x: barX + barWidth + 9,
        y: tickY(v) - 8,
        style: { text: fmt(v), fill: t.inkSoft, fontSize: 13, fontFamily: "sans-serif" },
      },
    ]),
    // Evaluation-date diagonal: bold staircase between observed and projected cells
    { type: "polyline", shape: { points: boundaryPoints }, style: { stroke: t.ink, lineWidth: 2.5, fill: "none" }, z: 10 },
    {
      type: "group",
      left: legendLeft,
      bottom: 22,
      children: [
        { type: "rect", shape: { x: 0, y: 2, width: 18, height: 14 }, style: { fill: rgba(ramp[160], 1) } },
        { type: "text", x: 22, y: 0, style: { text: "Actual (Observed)", fill: t.inkSoft, fontSize: 14, fontFamily: "sans-serif" } },
        { type: "rect", shape: { x: 200, y: 2, width: 18, height: 14 }, style: { fill: rgba(ramp[160], 1), stroke: t.inkSoft, lineWidth: 1.5 } },
        // Hatching in the swatch: diagonal strokes clipped to the 18 x 14 box
        ...[4, 9, 14].map((k) => ({
          type: "line",
          shape: { x1: 200 + Math.max(0, k - 14), y1: 2 + Math.min(14, k), x2: 200 + Math.min(18, k), y2: 2 + Math.max(0, k - 18) },
          style: { stroke: labelOn(ramp[160]), lineWidth: 1 },
        })),
        { type: "text", x: 222, y: 0, style: { text: "Projected / IBNR", fill: t.inkSoft, fontSize: 14, fontFamily: "sans-serif" } },
      ],
    },
  ],
});
