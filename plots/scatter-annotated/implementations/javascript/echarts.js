// anyplot.ai
// scatter-annotated: Annotated Scatter Plot with Text Labels
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const CITY = "City"; // role: label
const AREA = "Metropolitan Area (km²)"; // role: x
const POPULATION = "Population (millions)"; // role: y

// Data: illustrative metropolitan-area figures, same definition for area and population
const data = [
  { [CITY]: "Tokyo", [AREA]: 13452, [POPULATION]: 37.4 },
  { [CITY]: "Delhi", [AREA]: 2344, [POPULATION]: 30.3 },
  { [CITY]: "Shanghai", [AREA]: 6341, [POPULATION]: 27.1 },
  { [CITY]: "São Paulo", [AREA]: 7946, [POPULATION]: 22.0 },
  { [CITY]: "Mexico City", [AREA]: 7866, [POPULATION]: 21.8 },
  { [CITY]: "Dhaka", [AREA]: 2161, [POPULATION]: 21.7 },
  { [CITY]: "Cairo", [AREA]: 3085, [POPULATION]: 21.3 },
  { [CITY]: "Mumbai", [AREA]: 4355, [POPULATION]: 20.7 },
  { [CITY]: "Beijing", [AREA]: 16410, [POPULATION]: 20.5 },
  { [CITY]: "Osaka", [AREA]: 13228, [POPULATION]: 19.1 },
  { [CITY]: "New York", [AREA]: 11875, [POPULATION]: 18.8 },
  { [CITY]: "Karachi", [AREA]: 3780, [POPULATION]: 16.8 },
  { [CITY]: "Buenos Aires", [AREA]: 4758, [POPULATION]: 15.4 },
  { [CITY]: "Istanbul", [AREA]: 5461, [POPULATION]: 15.2 },
  { [CITY]: "Kolkata", [AREA]: 1886, [POPULATION]: 14.9 },
  { [CITY]: "Kinshasa", [AREA]: 2590, [POPULATION]: 14.3 },
  { [CITY]: "Lagos", [AREA]: 1171, [POPULATION]: 14.4 },
  { [CITY]: "Manila", [AREA]: 1620, [POPULATION]: 13.5 },
  { [CITY]: "Rio de Janeiro", [AREA]: 4557, [POPULATION]: 13.5 },
  { [CITY]: "Guangzhou", [AREA]: 7434, [POPULATION]: 13.3 },
  { [CITY]: "Los Angeles", [AREA]: 12562, [POPULATION]: 12.4 },
  { [CITY]: "Moscow", [AREA]: 2511, [POPULATION]: 12.6 },
  { [CITY]: "Paris", [AREA]: 2853, [POPULATION]: 11.0 },
];

// Plot: reads only data and the constants above
// Only a subset of points carries a label; annotating all would clutter the chart.
// A dx/dy pair offsets the label by pixels (tight cluster, joined by a leader line);
// a position keyword sits it beside its point.
const PLACEMENT = {
  "São Paulo": { position: "top", dx: 0, dy: -38 },
  "Mexico City": { position: "bottom", dx: 0, dy: 38 },
  Dhaka: { dx: -85, dy: -46 },
  Mumbai: { dx: 75, dy: 42 },
  Beijing: { position: "top" },
  "New York": { dx: -60, dy: 62 },
  Lagos: { position: "bottom" },
  "Los Angeles": { position: "bottom" },
  Paris: { position: "bottom" },
};
// Other data: label the nine largest points when none of the names above is present.
const known = data.some((d) => PLACEMENT[d[CITY]]);
const largest = new Set([...data].sort((a, b) => b[POPULATION] - a[POPULATION]).slice(0, 9).map((d) => d[CITY]));
const placementOf = (d) => (known ? PLACEMENT[d[CITY]] : largest.has(d[CITY]) ? { position: "top" } : undefined);

const LABEL_STYLE = { color: t.ink, fontSize: 14, fontWeight: "medium" };

// Second visual dimension: marker size scales with population density
// (people per km², sqrt-mapped so encoded area stays perceptually linear).
const density = (d) => (d[POPULATION] * 1e6) / d[AREA];
const sqrtDensities = data.map((d) => Math.sqrt(density(d)));
const sqrtMin = Math.min(...sqrtDensities);
const sqrtSpan = Math.max(...sqrtDensities) - sqrtMin || 1;
const sizeForDensity = (d) => 14 + ((Math.sqrt(density(d)) - sqrtMin) / sqrtSpan) * 30;

const seriesData = data.map((d) => {
  const item = { name: d[CITY], value: [d[AREA], d[POPULATION]], symbolSize: sizeForDensity(d) };
  const place = placementOf(d);
  if (place) {
    item.label = {
      show: true,
      formatter: d[CITY],
      ...LABEL_STYLE,
      position: place.position ?? "top",
      distance: 10,
    };
  }
  return item;
});

const areas = data.map((d) => d[AREA]).filter((v) => v != null && v > 0);
// Log-axis limits snap to round numbers (1, 2, 5 times a power of ten) so the end ticks read cleanly.
const niceBound = (v, up) => {
  const base = 10 ** Math.floor(Math.log10(v));
  const step = [1, 2, 5, 10].find((m) => (up ? m * base >= v : m * base <= v)) ?? 1;
  return up ? step * base : ([5, 2, 1].find((m) => m * base <= v) ?? 1) * base;
};
const pops = data.map((d) => d[POPULATION]);
const xMin = niceBound(Math.min(...areas), false);
const xMax = niceBound(Math.max(...areas) * 1.05, true);
// Labelled ticks: 1-2-5 steps when the axis spans up to four powers of ten, powers of ten only beyond that.
const decades = Math.log10(xMax / xMin);
const xTicks = [];
for (let e = Math.floor(Math.log10(xMin)); 10 ** e <= xMax; e++) {
  for (const m of decades > 4 ? [1] : [1, 2, 5]) {
    const v = m * 10 ** e;
    if (v >= xMin && v <= xMax) xTicks.push(v);
  }
}

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "scatter-annotated · javascript · echarts · anyplot.ai",
    subtext: "Marker size scales with population density",
    left: "center",
    textStyle: { color: t.ink, fontSize: 22 },
    subtextStyle: { color: t.inkSoft, fontSize: 13 },
  },
  grid: { left: 110, right: 70, top: 130, bottom: 100 },
  tooltip: {
    trigger: "item",
    formatter: (p) =>
      `${p.name}<br/>Area: ${p.value[0].toLocaleString()} km²<br/>Population: ${p.value[1]}M` +
      `<br/>Density: ${Math.round((p.value[1] * 1e6) / p.value[0]).toLocaleString()} /km²`,
  },
  xAxis: {
    type: "log",
    logBase: 10,
    min: xMin,
    max: xMax,
    name: `${AREA}, log scale`,
    nameLocation: "middle",
    nameGap: 46,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: {
      color: t.inkSoft,
      fontSize: 14,
      customValues: xTicks,
      formatter: (v) => Math.round(v).toLocaleString("en-US"),
    },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    name: POPULATION,
    nameLocation: "middle",
    nameGap: 60,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    min: Math.floor(Math.min(...pops) * 0.75),
    max: Math.max(...pops) * 1.07,
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: [
    {
      type: "scatter",
      data: seriesData,
      itemStyle: { color: t.palette[0], opacity: 0.75, borderColor: t.pageBg, borderWidth: 1.5 },
      // Vertical grid at every labelled tick (a log axis draws split lines at powers of ten only)
      markLine: {
        silent: true,
        symbol: "none",
        label: { show: false },
        lineStyle: { color: t.grid, type: "solid", width: 1 },
        data: xTicks.map((v) => ({ xAxis: v })),
      },
      labelLine: { show: true, lineStyle: { color: t.inkSoft, width: 1, opacity: 0.5 } },
      // Offset labels move by dx/dy and the labelLine joins them to their point; the rest are decluttered.
      labelLayout: (p) => {
        const place = placementOf(data[p.dataIndex]);
        return place?.dx !== undefined ? { dx: place.dx, dy: place.dy } : { hideOverlap: true, moveOverlap: "shiftY" };
      },
    },
  ],
});
