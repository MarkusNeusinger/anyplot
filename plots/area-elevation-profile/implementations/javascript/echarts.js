// anyplot.ai
// area-elevation-profile: Terrain Elevation Profile Along Transect
// Library: echarts 5.5.1 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-10

//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DISTANCE = "Distance (km)"; // role: distance
const ELEVATION = "Elevation (m)"; // role: elevation
const START_NAME = "Start"; // role: start_name
const END_NAME = "End"; // role: end_name
const LANDMARK = "Landmark"; // role: landmark_name

// Data: replace this block with your own records, one object per row
// Control points [distance_km, elevation_m] of a deterministic Alpine traverse
const ctrl = [
  [0, 780], [5, 1150], [10, 1820], [13, 2280], [17, 1450],
  [21, 1320], [25, 1680], [30, 2050], [36, 2840], [40, 2450],
  [44, 2190], [48, 2380], [52, 2560], [57, 1940], [62, 1480],
  [66, 1100], [70, 900], [74, 780], [80, 650],
];
const landmarkAt = {
  13: "Northern Pass", 21: "Valley Village", 36: "Main Summit",
  44: "Plateau Hut", 52: "Eastern Pass", 70: "River Crossing",
};

// 161 samples at 0.5 km: linear interpolation plus deterministic micro-terrain texture
const data = Array.from({ length: 161 }, (_, i) => {
  const d = i * 0.5;
  const j = Math.max(0, ctrl.findIndex(([x]) => x > d) - 1);
  const [[d0, e0], [d1, e1]] = d >= 80 ? [ctrl[ctrl.length - 1], ctrl[ctrl.length - 1]] : [ctrl[j], ctrl[j + 1]];
  const base = d1 > d0 ? e0 + ((d - d0) / (d1 - d0)) * (e1 - e0) : e0;
  const tex = 32 * Math.sin(d * 1.8 + 0.4) + 18 * Math.sin(d * 4.7 + 1.1)
            +  9 * Math.sin(d * 10.3 + 2.3) +  5 * Math.sin(d * 19.1);
  return {
    [DISTANCE]: d,
    [ELEVATION]: Math.round(base + tex),
    [START_NAME]: i === 0 ? "Trailhead" : null,
    [END_NAME]: i === 160 ? "Mountain Town" : null,
    [LANDMARK]: landmarkAt[d] ?? null,
  };
});

// Plot: reads only data and the constants above
const chart = echarts.init(document.getElementById("container"));

const profile = data.map((d) => [d[DISTANCE], d[ELEVATION]]);
const xMin = Math.min(...profile.map((p) => p[0]));
const xMax = Math.max(...profile.map((p) => p[0]));
const yMin = Math.floor((Math.min(...profile.map((p) => p[1])) - 100) / 100) * 100;
const yMax = Math.ceil((Math.max(...profile.map((p) => p[1])) + 350) / 100) * 100;
const landmarks = data.filter((d) => d[LANDMARK] != null);
const start = data.find((d) => d[START_NAME] != null) ?? data[0];
const end = data.find((d) => d[END_NAME] != null) ?? data[data.length - 1];
const labelOf = (name, d) => `${name ?? ""}${name ? " · " : ""}${d[ELEVATION]} m`;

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

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",

  title: {
    text: titleStr,
    subtext: "~16× vertical exaggeration",
    subtextStyle: { color: t.inkSoft, fontSize: 12 },
    left: "center",
    top: 18,
    textStyle: { color: t.ink, fontSize: titleSize, fontWeight: "500" },
  },

  grid: { left: 110, right: 55, top: 100, bottom: 90 },

  xAxis: {
    type: "value",
    min: xMin,
    max: xMax,
    name: DISTANCE,
    nameLocation: "middle",
    nameGap: 50,
    nameTextStyle: { color: t.inkSoft, fontSize: 14 },
    axisLabel: { color: t.inkSoft, fontSize: 13, formatter: "{value} km" },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { lineStyle: { color: t.inkSoft } },
    splitLine: { show: false },
  },

  yAxis: {
    type: "value",
    min: yMin,
    max: yMax,
    name: ELEVATION,
    nameLocation: "middle",
    nameGap: 72,
    nameTextStyle: { color: t.inkSoft, fontSize: 14 },
    axisLabel: { color: t.inkSoft, fontSize: 13, formatter: "{value} m" },
    axisLine: { show: false },
    axisTick: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },

  series: [
    // Elevation profile: filled terrain silhouette with a dashed line per landmark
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
        data: landmarks.map((d) => [
          { coord: [d[DISTANCE], yMin + 20] },
          { coord: [d[DISTANCE], d[ELEVATION] - 40] },
        ]),
      },
    },
    // Landmark dots with labels above the profile line
    {
      type: "scatter",
      data: landmarks.map((d) => ({
        name: labelOf(d[LANDMARK], d),
        value: [d[DISTANCE], d[ELEVATION] + 240],
      })),
      symbol: "circle",
      symbolSize: 5,
      itemStyle: { color: t.inkSoft, opacity: 0.7 },
      label: { show: true, position: "top", formatter: "{b}", color: t.ink, fontSize: 13 },
      z: 10,
    },
    // Start marker
    {
      type: "scatter",
      data: [[start[DISTANCE], start[ELEVATION]]],
      symbol: "circle",
      symbolSize: 12,
      itemStyle: { color: t.palette[0], borderColor: t.ink, borderWidth: 2 },
      label: { show: true, position: "right", formatter: labelOf(start[START_NAME], start), color: t.ink, fontSize: 12 },
      z: 10,
    },
    // End marker
    {
      type: "scatter",
      data: [[end[DISTANCE], end[ELEVATION]]],
      symbol: "circle",
      symbolSize: 12,
      itemStyle: { color: t.palette[0], borderColor: t.ink, borderWidth: 2 },
      label: { show: true, position: "left", offset: [-4, 22], formatter: labelOf(end[END_NAME], end), color: t.ink, fontSize: 12 },
      z: 10,
    },
  ],
});
