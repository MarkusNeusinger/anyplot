// anyplot.ai
// scatter-color-mapped: Color-Mapped Scatter Plot
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Imprint sequential ramp (marks stops, theme-adaptive), sampled at 256 even steps
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
const imprintSeq = Array.from({ length: 256 }, (_, k) => rampAt(t.seqMarks, k / 255));

// Fixed-seed LCG: the browser has no seeded RNG
const makeLcg = (seed) => () => {
  seed = (seed * 1103515245 + 12345) & 0x7fffffff;
  return seed / 0x7fffffff;
};

// Columns: set these to your data's column names
const LONGITUDE = "Longitude (°W)"; // role: x
const LATITUDE = "Latitude (°N)"; // role: y
const SST = "Sea Surface Temp (°C)"; // role: color

// Data: replace this block with your own records, one object per row
const rand = makeLcg(42);
const data = Array.from({ length: 220 }, () => {
  const eastwardShare = rand(); // 0 at the western edge, 1 at the eastern edge of the basin
  const latitude = -10 + rand() * 50; // degrees N, equator to mid-latitude
  const baseTemp = 29 - 0.32 * Math.abs(latitude - 5); // warmer near the equator
  const gradient = eastwardShare * 60 * 0.02; // mild east-west drift
  const noise = (rand() - 0.5) * 2.5;
  return {
    [LONGITUDE]: 180 - eastwardShare * 50, // degrees W, 180 in the west down to 130 in the east
    [LATITUDE]: latitude,
    [SST]: Number((baseTemp + gradient + noise).toFixed(2)),
  };
});

// Plot: reads only data and the constants above
const points = data.map((d) => [d[LONGITUDE], d[LATITUDE], d[SST]]);
const valid = points.filter((p) => p[2] != null && Number.isFinite(p[2]));
const temps = valid.map((p) => p[2]);
const lons = data.map((d) => d[LONGITUDE]).filter((v) => v != null);
const lats = data.map((d) => d[LATITUDE]).filter((v) => v != null);
const warmest = valid.reduce((a, b) => (b[2] > a[2] ? b : a));
const coldest = valid.reduce((a, b) => (b[2] < a[2] ? b : a));
// Color bar range: round 2 °C steps that cover every temperature
const tempMin = Math.floor(Math.min(...temps) / 2) * 2;
const tempMax = Math.ceil(Math.max(...temps) / 2) * 2;

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: [
    {
      text: "scatter-color-mapped · javascript · echarts · anyplot.ai",
      left: "center",
      textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
    },
    {
      text: SST,
      left: 1385,
      top: 105,
      textStyle: { color: t.ink, fontSize: 15, fontWeight: 500 },
    },
  ],
  tooltip: {
    trigger: "item",
    formatter: (p) =>
      p.componentType === "markPoint"
        ? `${p.data.name}: ${p.value.toFixed(1)} °C`
        : `${LONGITUDE}: ${p.value[0].toFixed(1)}<br/>${LATITUDE}: ${p.value[1].toFixed(1)}<br/>${SST}: ${p.value[2].toFixed(1)}`,
  },
  grid: [
    { left: 90, right: 220, top: 100, bottom: 90 },
    { right: 120, width: 30, top: 150, bottom: 150 }, // color bar
  ],
  xAxis: [
    {
      type: "value",
      name: LONGITUDE,
      nameLocation: "middle",
      nameGap: 40,
      nameTextStyle: { color: t.ink, fontSize: 16 },
      inverse: true, // like a map: 180 °W on the left, 130 °W on the right
      min: Math.floor(Math.min(...lons) / 10) * 10,
      max: Math.ceil(Math.max(...lons) / 10) * 10,
      axisLabel: { color: t.inkSoft, fontSize: 14 },
      axisLine: { lineStyle: { color: t.inkSoft } },
      splitLine: { lineStyle: { color: t.grid, opacity: 0.6 } },
    },
    { type: "category", gridIndex: 1, data: [0], show: false },
  ],
  yAxis: [
    {
      type: "value",
      name: LATITUDE,
      nameLocation: "middle",
      nameGap: 55,
      nameTextStyle: { color: t.ink, fontSize: 16 },
      min: Math.floor(Math.min(...lats) / 10) * 10,
      max: Math.ceil(Math.max(...lats) / 10) * 10,
      axisLabel: { color: t.inkSoft, fontSize: 14 },
      axisLine: { lineStyle: { color: t.inkSoft } },
      splitLine: { lineStyle: { color: t.grid, opacity: 0.6 } },
    },
    {
      type: "value",
      gridIndex: 1,
      position: "right",
      min: tempMin,
      max: tempMax,
      interval: 2,
      axisLabel: { color: t.inkSoft, fontSize: 14 },
      axisLine: { show: false },
      axisTick: { lineStyle: { color: t.inkSoft } },
      splitLine: { show: false },
    },
  ],
  // Maps the third column to the ramp; the bar on the right is drawn from the same stops
  visualMap: {
    show: false,
    type: "continuous",
    dimension: 2,
    seriesIndex: 0,
    min: tempMin,
    max: tempMax,
    inRange: { color: imprintSeq },
  },
  series: [
    {
      type: "scatter",
      data: points,
      symbolSize: 16,
      itemStyle: {
        opacity: 1,
        borderColor: t.pageBg,
        borderWidth: 1,
      },
      markPoint: {
        symbol: "circle",
        symbolSize: 30,
        itemStyle: { color: "transparent", borderColor: t.ink, borderWidth: 2 },
        label: {
          color: t.ink,
          fontSize: 13,
          fontWeight: 600,
          position: "top",
          formatter: (p) => `${p.data.name} ${p.value.toFixed(1)}°C`,
        },
        data: [
          { name: "Warmest", coord: [warmest[0], warmest[1]], value: warmest[2] },
          { name: "Coldest", coord: [coldest[0], coldest[1]], value: coldest[2] },
        ],
      },
    },
    {
      // Color bar: one gradient rect over the second grid, same stops as the points
      type: "custom",
      xAxisIndex: 1,
      yAxisIndex: 1,
      silent: true,
      data: [[0, tempMin]],
      renderItem: (params) => ({
        type: "rect",
        shape: {
          x: params.coordSys.x,
          y: params.coordSys.y,
          width: params.coordSys.width,
          height: params.coordSys.height,
        },
        style: {
          fill: new echarts.graphic.LinearGradient(
            0,
            1,
            0,
            0,
            t.seqMarks.map(([offset, color]) => ({ offset, color })),
          ),
        },
      }),
    },
  ],
});
