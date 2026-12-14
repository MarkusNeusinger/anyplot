// anyplot.ai
// scatter-color-mapped: Color-Mapped Scatter Plot
// Library: echarts 6.1.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05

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
  const rawLongitude = -170 + rand() * 60; // degrees W, Pacific basin (negative = west)
  const latitude = -10 + rand() * 50; // degrees N, equator to mid-latitude
  const baseTemp = 29 - 0.32 * Math.abs(latitude - 5); // warmer near the equator
  const gradient = (rawLongitude + 170) * 0.02; // mild east-west drift
  const noise = (rand() - 0.5) * 2.5;
  return {
    [LONGITUDE]: -rawLongitude, // positive magnitude, paired with the "(°W)" suffix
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

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "scatter-color-mapped · javascript · echarts · anyplot.ai",
    left: "center",
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
  },
  grid: { left: 90, right: 220, top: 100, bottom: 90 },
  xAxis: {
    type: "value",
    name: LONGITUDE,
    nameLocation: "middle",
    nameGap: 40,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    min: Math.floor(Math.min(...lons) / 10) * 10,
    max: Math.ceil(Math.max(...lons) / 10) * 10,
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid, opacity: 0.6 } },
  },
  yAxis: {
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
  visualMap: {
    type: "continuous",
    dimension: 2,
    min: Math.floor(Math.min(...temps)),
    max: Math.ceil(Math.max(...temps)),
    orient: "vertical",
    right: 40,
    top: "middle",
    itemHeight: 500,
    text: [SST, ""],
    textStyle: { color: t.inkSoft, fontSize: 14 },
    inRange: { color: imprintSeq },
    calculable: true,
  },
  series: [
    {
      type: "scatter",
      data: points,
      symbolSize: 16,
      itemStyle: {
        opacity: 0.75,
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
  ],
});
