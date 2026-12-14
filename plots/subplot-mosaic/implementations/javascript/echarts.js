// anyplot.ai
// subplot-mosaic: Mosaic Subplot Layout with Varying Sizes
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const PANEL = "Panel"; // role: extra
const LABEL = "Period or category"; // role: extra
const X = "Pages / Session"; // role: x
const Y = "Value"; // role: y

// Data: replace this block with your own records, one object per row
function makeLcg(seed) {
  let state = seed;
  return () => {
    state = (state * 1664525 + 1013904223) % 4294967296;
    return state / 4294967296;
  };
}
const rand = makeLcg(42);
const P_WEEKLY = "Weekly Website Traffic — Full Year";
const P_DEVICE = "Visits by Device";
const P_SESSION = "Session Duration vs. Pages Viewed";
const P_BOUNCE = "Bounce Rate (%)";
const P_AVG = "Avg. Session (min)";
const P_CONV = "Conversion Rate (%)";
const quarterRows = (panel, values) => values.map((v, i) => ({ [PANEL]: panel, [LABEL]: `Q${i + 1}`, [X]: null, [Y]: v }));
const data = [
  // Panel A: weekly website traffic across a full year
  ...Array.from({ length: 52 }, (_, i) => {
    const trend = 8200 + i * 42;
    const seasonal = 900 * Math.sin((i / 52) * 4 * Math.PI) + (i > 40 ? 2400 * ((i - 40) / 12) : 0);
    const noise = (rand() - 0.5) * 800;
    return { [PANEL]: P_WEEKLY, [LABEL]: `W${i + 1}`, [X]: null, [Y]: Math.round(trend + seasonal + noise) };
  }),
  // Panel B: traffic share by device
  { [PANEL]: P_DEVICE, [LABEL]: "Desktop", [X]: null, [Y]: 186000 },
  { [PANEL]: P_DEVICE, [LABEL]: "Mobile", [X]: null, [Y]: 142000 },
  { [PANEL]: P_DEVICE, [LABEL]: "Tablet", [X]: null, [Y]: 31000 },
  // Panel C: session duration vs. pages viewed
  ...Array.from({ length: 45 }, () => {
    const pages = Number((1 + rand() * 9).toFixed(1));
    return { [PANEL]: P_SESSION, [LABEL]: null, [X]: pages, [Y]: Number((pages * 1.7 + rand() * 3.5).toFixed(1)) };
  }),
  // Panels D/E/F: small quarterly metric tiles
  ...quarterRows(P_BOUNCE, [52, 47, 44, 41]),
  ...quarterRows(P_AVG, [3.1, 3.4, 3.8, 4.2]),
  ...quarterRows(P_CONV, [2.1, 2.4, 2.9, 3.3]),
];

// Plot: reads only data and the constants above
// The layout is a mosaic string: repeated letters span cells, rows split at ";".
// Letters map to panels in order of appearance in the data.
const MOSAIC = "AAAAAA;BBBCCC;DDEEFF";
const ROW_TOP = [13, 46, 76]; // % from the top of the canvas, one entry per mosaic row
const ROW_HEIGHT = [26, 22, 18]; // % of the canvas height
const EDGE = 5; // % margin left and right
const GAP = 2.4; // % gap between neighbouring columns
const mosaicRows = MOSAIC.split(";");
const cellW = (100 - 2 * EDGE - (mosaicRows[0].length - 1) * GAP) / mosaicRows[0].length;
const letters = [...new Set(MOSAIC.replace(/;/g, ""))];
const cellsOf = (letter) => mosaicRows.flatMap((row, r) => [...row].flatMap((ch, c) => (ch === letter ? [[r, c]] : [])));
const grids = letters.map((letter) => {
  const cells = cellsOf(letter);
  const rs = cells.map(([r]) => r);
  const cs = cells.map(([, c]) => c);
  const [r0, r1, c0, c1] = [Math.min(...rs), Math.max(...rs), Math.min(...cs), Math.max(...cs)];
  return {
    left: `${EDGE + c0 * (cellW + GAP)}%`,
    width: `${(c1 - c0 + 1) * cellW + (c1 - c0) * GAP}%`,
    top: `${ROW_TOP[r0]}%`,
    height: `${ROW_TOP[r1] + ROW_HEIGHT[r1] - ROW_TOP[r0]}%`,
    containLabel: true,
    row: r0,
  };
});
const panels = [...new Set(data.map((d) => d[PANEL]))].slice(0, letters.length);
const rowsOf = (panel) => data.filter((d) => d[PANEL] === panel);
const labelsOf = (panel) => rowsOf(panel).map((d) => d[LABEL]);
const valuesOf = (panel) => rowsOf(panel).map((d) => d[Y]);
const pointsOf = (panel) => rowsOf(panel).map((d) => [d[X], d[Y]]);

// Panel title sits above the top-left corner of its grid; size follows the mosaic row
const titleSize = [16, 15, 14];

const tileAxis = {
  axisLabel: { color: t.inkSoft, fontSize: 14 },
  axisLine: { show: false },
  axisTick: { show: false },
};

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  textStyle: { color: t.inkSoft },
  title: [
    {
      text: "subplot-mosaic · javascript · echarts · anyplot.ai",
      left: "center",
      top: "2%",
      textStyle: { color: t.ink, fontSize: 22 },
    },
    ...panels.map((panel, i) => ({
      text: panel,
      left: grids[i].left,
      top: `${ROW_TOP[grids[i].row] - 4}%`,
      textStyle: { color: grids[i].row < 2 ? t.ink : t.inkSoft, fontSize: titleSize[grids[i].row], fontWeight: 500 },
    })),
  ],
  grid: grids,
  xAxis: [
    { gridIndex: 0, type: "category", data: labelsOf(panels[0]), boundaryGap: false,
      axisLabel: { color: t.inkSoft, fontSize: 14, interval: 7 },
      axisLine: { lineStyle: { color: t.inkSoft } }, axisTick: { show: false } },
    { gridIndex: 1, type: "category", data: labelsOf(panels[1]),
      axisLabel: { color: t.inkSoft, fontSize: 14 },
      axisLine: { lineStyle: { color: t.inkSoft } }, axisTick: { show: false } },
    { gridIndex: 2, type: "value", name: X, nameLocation: "middle", nameGap: 34,
      nameTextStyle: { color: t.ink, fontSize: 16 },
      axisLabel: { color: t.inkSoft, fontSize: 14 },
      axisLine: { lineStyle: { color: t.inkSoft } }, axisTick: { show: false },
      splitLine: { lineStyle: { color: t.grid } } },
    ...[3, 4, 5].map((i) => ({ gridIndex: i, type: "category", data: labelsOf(panels[i]), ...tileAxis })),
  ],
  yAxis: [
    { gridIndex: 0, type: "value", name: "Visits / week", nameLocation: "middle", nameGap: 64,
      nameTextStyle: { color: t.ink, fontSize: 16 },
      axisLabel: { color: t.inkSoft, fontSize: 14 },
      axisLine: { lineStyle: { color: t.inkSoft } }, axisTick: { show: false },
      splitLine: { lineStyle: { color: t.grid } } },
    { gridIndex: 1, type: "value", name: "Visits", nameLocation: "middle", nameGap: 64,
      nameTextStyle: { color: t.ink, fontSize: 16 },
      axisLabel: { color: t.inkSoft, fontSize: 14 },
      axisLine: { lineStyle: { color: t.inkSoft } }, axisTick: { show: false },
      splitLine: { lineStyle: { color: t.grid } } },
    { gridIndex: 2, type: "value", name: "Duration (min)", nameLocation: "middle", nameGap: 48,
      nameTextStyle: { color: t.ink, fontSize: 16 },
      axisLabel: { color: t.inkSoft, fontSize: 14 },
      axisLine: { lineStyle: { color: t.inkSoft } }, axisTick: { show: false },
      splitLine: { lineStyle: { color: t.grid } } },
    ...[3, 4, 5].map((i) => ({ gridIndex: i, type: "value", ...tileAxis, splitLine: { show: false } })),
  ],
  series: [
    { name: panels[0], type: "line", xAxisIndex: 0, yAxisIndex: 0,
      data: valuesOf(panels[0]), smooth: true, symbol: "none",
      lineStyle: { width: 3 }, areaStyle: { opacity: 0.15 },
      markLine: {
        symbol: "none",
        lineStyle: { color: t.inkSoft, type: "dashed", width: 1.5 },
        label: { color: t.inkSoft, fontSize: 14, formatter: (p) => `avg ${Math.round(p.value).toLocaleString()}` },
        data: [{ type: "average", name: "Average" }],
      },
      markPoint: {
        symbol: "circle",
        symbolSize: 11,
        itemStyle: { color: t.palette[0], borderColor: t.pageBg, borderWidth: 2 },
        label: { position: "top", color: t.ink, fontSize: 13, fontWeight: 600,
          formatter: (p) => Math.round(p.value).toLocaleString() },
        data: [{ type: "max", name: "Peak" }],
      } },
    { name: panels[1], type: "bar", xAxisIndex: 1, yAxisIndex: 1,
      data: valuesOf(panels[1]), barWidth: "50%", itemStyle: { opacity: 0.85 } },
    { name: panels[2], type: "scatter", xAxisIndex: 2, yAxisIndex: 2,
      data: pointsOf(panels[2]), symbolSize: 12, itemStyle: { opacity: 0.85 } },
    { name: panels[3], type: "bar", xAxisIndex: 3, yAxisIndex: 3,
      data: valuesOf(panels[3]), barWidth: "55%", itemStyle: { opacity: 0.6 } },
    { name: panels[4], type: "line", xAxisIndex: 4, yAxisIndex: 4,
      data: valuesOf(panels[4]), smooth: true, symbol: "circle", symbolSize: 8,
      lineStyle: { width: 3, opacity: 0.6 }, itemStyle: { opacity: 0.6 } },
    { name: panels[5], type: "bar", xAxisIndex: 5, yAxisIndex: 5,
      data: valuesOf(panels[5]), barWidth: "55%", itemStyle: { opacity: 0.6 } },
  ],
});
