// anyplot.ai
// area-elevation-profile: Terrain Elevation Profile Along Transect
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-16

//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DISTANCE = "Distance (km)";  // role: distance
const ELEVATION = "Elevation (m)";  // role: elevation
const PLACE = "Landmark";  // role: landmark_name
const START = "Start";  // role: start_name
const END = "End";  // role: end_name

// Data: replace this block with your own records, one object per row
// Control points [distance_km, elevation_m] of a deterministic Alpine traverse
const ctrl = [
  [0, 780], [5, 1150], [10, 1820], [13, 2280], [17, 1450],
  [21, 1320], [25, 1680], [30, 2050], [36, 2840], [40, 2450],
  [44, 2190], [48, 2380], [52, 2560], [57, 1940], [62, 1480],
  [66, 1100], [70, 900], [74, 780], [80, 650],
];
// Landmarks by distance (km); the first sample names the start, the last the end
const names = {
  13: "Northern Pass", 21: "Valley Village", 36: "Main Summit",
  44: "Plateau Hut", 52: "Eastern Pass", 70: "River Crossing",
};
// 161 samples at 0.5 km: linear interpolation plus superimposed sinusoids as micro-terrain
const data = Array.from({ length: 161 }, (_, i) => {
  const d = i * 0.5;
  const j = Math.min(ctrl.findIndex(([x]) => x >= d), ctrl.length - 1);
  const [x0, y0] = ctrl[Math.max(j - 1, 0)];
  const [x1, y1] = ctrl[j];
  const base = x1 === x0 ? y1 : y0 + ((d - x0) / (x1 - x0)) * (y1 - y0);
  const tex = 32 * Math.sin(d * 1.8 + 0.4) + 18 * Math.sin(d * 4.7 + 1.1)
            + 9 * Math.sin(d * 10.3 + 2.3) + 5 * Math.sin(d * 19.1);
  return { [DISTANCE]: d, [ELEVATION]: Math.round(base + tex), [PLACE]: names[d] ?? null,
    [START]: i === 0 ? "Trailhead" : null, [END]: i === 160 ? "Mountain Town" : null };
});

// Plot: reads only data and the constants above
const chart = echarts.init(document.getElementById("container"));

const profile = data.map((d) => [d[DISTANCE], d[ELEVATION]]);
const startPt = data.find((d) => d[START] != null) ?? data[0];
const endPt = data.find((d) => d[END] != null) ?? data[data.length - 1];
const landmarks = data.filter((d) => d[PLACE] != null);

// Axis limits from the data: x spans the samples, y runs from a round 500 m
// below the lowest sample up past two rows of landmark labels above the highest
const xMin = Math.min(...data.map((d) => d[DISTANCE]));
const xMax = Math.max(...data.map((d) => d[DISTANCE]));
const peak = Math.max(...data.map((d) => d[ELEVATION]));
const yMin = Math.floor(Math.min(...data.map((d) => d[ELEVATION])) / 500) * 500;
const rowLow = peak + 160;
const rowHigh = rowLow + 240;
const yMax = Math.ceil((rowHigh + 150) / 500) * 500;

// Vertical exaggeration from the drawn scale: vertical px per metre over horizontal px per metre
const grid = { left: 116, right: 60, top: 100, bottom: 96 };
const plotW = window.ANYPLOT_SIZE.width - grid.left - grid.right;
const plotH = window.ANYPLOT_SIZE.height - grid.top - grid.bottom;
const exaggeration = Math.round((plotH / (yMax - yMin)) / (plotW / ((xMax - xMin) * 1000)));

// Terrain silhouette fill: Imprint green fading to transparent
const areaFill = {
  type: "linear", x: 0, y: 0, x2: 0, y2: 1,
  colorStops: [
    { offset: 0, color: "rgba(0,158,115,0.55)" },
    { offset: 1, color: "rgba(0,158,115,0.04)" },
  ],
};

// Scale title font for the long string (default 22 px, floor 13 px)
const titleStr = "Alpine Mountain Traverse · area-elevation-profile · javascript · echarts · anyplot.ai";
const titleSize = Math.max(13, Math.round(22 * 67 / titleStr.length));

const label = (name, d) => `${name} · ${d[ELEVATION]} m`;

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",

  title: {
    text: titleStr,
    subtext: `~${exaggeration}× vertical exaggeration`,
    subtextStyle: { color: t.inkSoft, fontSize: 12 },
    left: "center",
    top: 18,
    textStyle: { color: t.ink, fontSize: titleSize, fontWeight: "500" },
  },

  grid,

  xAxis: {
    type: "value",
    min: xMin,
    max: xMax,
    name: DISTANCE,
    nameLocation: "middle",
    nameGap: 54,
    nameTextStyle: { color: t.inkSoft, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14, formatter: "{value} km" },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { lineStyle: { color: t.inkSoft } },
    splitLine: { show: false },
  },

  yAxis: {
    type: "value",
    min: yMin,
    max: yMax,
    interval: 500,
    name: ELEVATION,
    nameLocation: "middle",
    nameGap: 78,
    nameTextStyle: { color: t.inkSoft, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14, formatter: "{value} m" },
    axisLine: { show: false },
    axisTick: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },

  series: [
    // Elevation profile: filled terrain silhouette with a dashed guide per landmark
    {
      type: "line",
      data: profile,
      smooth: 0.3,
      symbol: "none",
      lineStyle: { color: t.palette[0], width: 2.5 },
      areaStyle: { color: areaFill },
      markLine: {
        silent: true,
        symbol: ["none", "none"],
        lineStyle: { color: t.inkSoft, type: "dashed", width: 1.3, opacity: 0.6 },
        label: { show: false },
        data: landmarks.map((d, i) => [
          { coord: [d[DISTANCE], yMin] },
          { coord: [d[DISTANCE], i % 2 === 0 ? rowLow : rowHigh] },
        ]),
      },
    },
    // Dots where each guide meets the profile
    {
      type: "scatter",
      data: landmarks.map((d) => [d[DISTANCE], d[ELEVATION]]),
      symbol: "circle",
      symbolSize: 9,
      itemStyle: { color: t.palette[0], borderColor: t.ink, borderWidth: 1.5 },
      z: 10,
    },
    // Landmark labels at the top of each guide, on two staggered rows above the terrain
    {
      type: "scatter",
      data: landmarks.map((d, i) => ({
        name: label(d[PLACE], d),
        value: [d[DISTANCE], i % 2 === 0 ? rowLow : rowHigh],
      })),
      symbol: "circle",
      symbolSize: 1,
      itemStyle: { color: "transparent" },
      label: { show: true, position: "top", formatter: "{b}", color: t.ink, fontSize: 14 },
      z: 10,
    },
    // Trailhead start marker, label below the profile on the fill
    {
      type: "scatter",
      data: [{ name: label(startPt[START] ?? "Start point", startPt), value: [startPt[DISTANCE], startPt[ELEVATION]] }],
      symbol: "circle",
      symbolSize: 12,
      itemStyle: { color: t.palette[0], borderColor: t.ink, borderWidth: 2 },
      label: { show: true, position: "bottom", align: "left", distance: 12, formatter: "{b}", color: t.ink, fontSize: 14 },
      z: 10,
    },
    // Mountain Town end marker, label below the profile on the fill
    {
      type: "scatter",
      data: [{ name: label(endPt[END] ?? "End point", endPt), value: [endPt[DISTANCE], endPt[ELEVATION]] }],
      symbol: "circle",
      symbolSize: 12,
      itemStyle: { color: t.palette[0], borderColor: t.ink, borderWidth: 2 },
      label: { show: true, position: "bottom", align: "right", distance: 12, formatter: "{b}", color: t.ink, fontSize: 14 },
      z: 10,
    },
  ],
});
