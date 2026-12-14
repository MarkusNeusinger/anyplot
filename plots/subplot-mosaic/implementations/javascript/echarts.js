// anyplot.ai
// subplot-mosaic: Mosaic Subplot Layout with Varying Sizes
// Library: echarts 6.1.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-09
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
const P_DEVICE = "Traffic Share by Device";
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
// Mosaic pattern:  AAAA / BBCC / DEF, one grid per panel in order of appearance
// The layout has six cells; further panels would need further cells
const panels = [...new Set(data.map((d) => d[PANEL]))].slice(0, 6);
const rowsOf = (panel) => data.filter((d) => d[PANEL] === panel);
const labelsOf = (panel) => rowsOf(panel).map((d) => d[LABEL]);
const valuesOf = (panel) => rowsOf(panel).map((d) => d[Y]);
const pointsOf = (panel) => rowsOf(panel).map((d) => [d[X], d[Y]]);

const GRID_A = { left: "5%", right: "5%", top: "13%", height: "26%", containLabel: true };
const GRID_B = { left: "5%", width: "42%", top: "46%", height: "22%", containLabel: true };
const GRID_C = { left: "53%", width: "42%", top: "46%", height: "22%", containLabel: true };
const GRID_D = { left: "5%", width: "27%", top: "76%", height: "18%", containLabel: true };
const GRID_E = { left: "36.5%", width: "27%", top: "76%", height: "18%", containLabel: true };
const GRID_F = { left: "68%", width: "27%", top: "76%", height: "18%", containLabel: true };
const grids = [GRID_A, GRID_B, GRID_C, GRID_D, GRID_E, GRID_F];
// Panel title position and size per grid (top-left of each cell)
const titleTop = ["9%", "42%", "42%", "72%", "72%", "72%"];
const titleSize = [16, 15, 15, 13, 13, 13];

const tileAxis = {
  axisLabel: { color: t.inkSoft, fontSize: 11 },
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
      top: titleTop[i],
      textStyle: { color: i < 3 ? t.ink : t.inkSoft, fontSize: titleSize[i], fontWeight: 500 },
    })),
  ],
  grid: grids,
  xAxis: [
    { gridIndex: 0, type: "category", data: labelsOf(panels[0]), boundaryGap: false,
      axisLabel: { color: t.inkSoft, fontSize: 12, interval: 7 },
      axisLine: { lineStyle: { color: t.inkSoft } }, axisTick: { show: false } },
    { gridIndex: 1, type: "category", data: labelsOf(panels[1]),
      axisLabel: { color: t.inkSoft, fontSize: 13 },
      axisLine: { lineStyle: { color: t.inkSoft } }, axisTick: { show: false } },
    { gridIndex: 2, type: "value", name: X, nameLocation: "middle", nameGap: 28,
      nameTextStyle: { color: t.inkSoft, fontSize: 12 },
      axisLabel: { color: t.inkSoft, fontSize: 12 },
      axisLine: { lineStyle: { color: t.inkSoft } }, axisTick: { show: false },
      splitLine: { lineStyle: { color: t.grid } } },
    ...[3, 4, 5].map((i) => ({ gridIndex: i, type: "category", data: labelsOf(panels[i]), ...tileAxis })),
  ],
  yAxis: [
    { gridIndex: 0, type: "value",
      axisLabel: { color: t.inkSoft, fontSize: 12 },
      axisLine: { lineStyle: { color: t.inkSoft } }, axisTick: { show: false },
      splitLine: { lineStyle: { color: t.grid } } },
    { gridIndex: 1, type: "value",
      axisLabel: { color: t.inkSoft, fontSize: 12 },
      axisLine: { lineStyle: { color: t.inkSoft } }, axisTick: { show: false },
      splitLine: { lineStyle: { color: t.grid } } },
    { gridIndex: 2, type: "value", name: "Duration (min)", nameLocation: "middle", nameGap: 40,
      nameTextStyle: { color: t.inkSoft, fontSize: 12 },
      axisLabel: { color: t.inkSoft, fontSize: 12 },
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
        label: { color: t.inkSoft, fontSize: 12, formatter: (p) => `avg ${Math.round(p.value).toLocaleString()}` },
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
