// anyplot.ai
// area-elevation-profile: Terrain Elevation Profile Along Transect
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14

//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DISTANCE = "Distance (km)"; // role: distance
const ELEVATION = "Elevation (m)"; // role: elevation
const START_NAME = "Start"; // role: start_name
const END_NAME = "End"; // role: end_name
const LANDMARK_NAME = "Landmark"; // role: landmark_name

// Data: replace this block with your own records, one object per sample
const data = (() => {
  // Control points of a 120 km alpine trail: [distance (km), elevation (m)]
  const waypoints = [
    [0, 892], [8, 975], [15, 1085], [18, 1145], [24, 1430],
    [30, 1790], [35, 2075], [38, 2178], [43, 2095], [48, 2050],
    [52, 2015], [55, 2034], [60, 2280], [65, 2610], [70, 2847],
    [76, 2580], [82, 2405], [88, 2310], [93, 2090], [98, 1810],
    [105, 1620], [110, 1375], [115, 1185], [120, 1005],
  ];
  const landmarks = { 18: "River Crossing", 38: "Falcon Pass", 55: "Alpine Hut", 70: "Summit Peak", 88: "Glacier View", 105: "Valley Camp" };
  // Seeded LCG for deterministic terrain noise
  let s = 42;
  const rng = () => {
    s = (Math.imul(s, 1664525) + 1013904223) >>> 0;
    return s / 4294967296;
  };
  const rows = [];
  for (let i = 0; i <= 240; i++) {
    const d = i / 2; // a sample every 0.5 km
    let k = 0;
    while (k < waypoints.length - 2 && d > waypoints[k + 1][0]) k++;
    const [d0, e0] = waypoints[k];
    const [d1, e1] = waypoints[k + 1];
    const base = e0 + ((e1 - e0) * (1 - Math.cos(((d - d0) / (d1 - d0)) * Math.PI))) / 2; // cosine interpolation
    rows.push({
      [DISTANCE]: d,
      [ELEVATION]: Math.round(Math.max(700, base + (rng() - 0.5) * 28)),
      [START_NAME]: "Trailhead",
      [END_NAME]: "Journey's End",
      [LANDMARK_NAME]: landmarks[d] ?? null,
    });
  }
  return rows;
})();

// Plot: reads only data and the constants above
const first = data[0];
const last = data[data.length - 1];
const elevations = data.map((d) => d[ELEVATION]).filter((v) => v != null);
const distances = data.map((d) => d[DISTANCE]);
const xMin = Math.min(...distances);
const xMax = Math.max(...distances);
const peak = data.reduce((best, d) => (d[LANDMARK_NAME] && d[ELEVATION] > best[ELEVATION] ? d : best), { [ELEVATION]: -Infinity });
const yMin = Math.floor((Math.min(...elevations) * 0.7) / 100) * 100;
const yMax = Math.ceil((Math.max(...elevations) * 1.12) / 100) * 100;

// Landmark marker lines: interior landmarks plus both ends, labelled with their elevation where it is the point of the label
const markers = [
  { row: first, name: first[START_NAME], align: "left", x: 6, y: 16, showElev: true },
  ...data.filter((d) => d[LANDMARK_NAME]).map((d) => ({ row: d, name: d[LANDMARK_NAME], align: "left", x: 6, y: 16, showElev: d === peak })),
  { row: last, name: last[END_NAME], align: "right", x: -6, y: 32, showElev: true },
];

const plotLines = markers.map((m) => ({
  value: m.row[DISTANCE],
  color: t.inkSoft,
  width: 1,
  dashStyle: "Dash",
  zIndex: 5,
  label: {
    text: m.showElev ? `${m.name}<br/>${m.row[ELEVATION]} m` : m.name,
    useHTML: m.showElev,
    rotation: 0,
    textAlign: m.align,
    verticalAlign: "top",
    x: m.x,
    y: m.y,
    style: { color: t.inkSoft, fontSize: "13px", fontWeight: "normal" },
  },
}));

const subtitleText = (ve) => `Alpine Trail Transect — ${xMax - xMin} km  ·  Vertical exaggeration ≈${ve}×`;

Highcharts.chart(
  "container",
  {
    palette: { colorScheme: t.theme },
    chart: {
      type: "area",
      backgroundColor: "transparent",
      animation: false,
      style: { fontFamily: "inherit" },
    },
    credits: { enabled: false },
    colors: t.palette,
    title: {
      text: "area-elevation-profile · javascript · highcharts · anyplot.ai",
      style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
    },
    subtitle: {
      text: subtitleText(10),
      style: { color: t.inkSoft, fontSize: "14px" },
    },
    xAxis: {
      title: { text: DISTANCE, style: { color: t.inkSoft, fontSize: "16px" } },
      labels: { style: { color: t.inkSoft, fontSize: "14px" } },
      lineColor: t.inkSoft,
      tickColor: t.inkSoft,
      gridLineWidth: 0,
      tickInterval: 20,
      min: xMin,
      max: xMax,
      plotLines: plotLines,
    },
    yAxis: {
      title: { text: ELEVATION, style: { color: t.inkSoft, fontSize: "16px" } },
      labels: { style: { color: t.inkSoft, fontSize: "14px" } },
      gridLineColor: t.grid,
      gridLineWidth: 1,
      tickInterval: 500,
      min: yMin,
      max: yMax,
    },
    legend: { enabled: false },
    tooltip: { enabled: false },
    plotOptions: {
      series: { animation: false },
      area: {
        lineWidth: 2.5,
        marker: { enabled: false },
        fillColor: {
          linearGradient: { x1: 0, y1: 0, x2: 0, y2: 1 },
          stops: [
            [0, Highcharts.color(t.palette[0]).setOpacity(0.55).get("rgba")],
            [1, Highcharts.color(t.palette[0]).setOpacity(0.13).get("rgba")],
          ],
        },
        states: { hover: { enabled: false } },
        threshold: null,
      },
    },
    series: [
      {
        name: ELEVATION,
        data: data.map((d) => [d[DISTANCE], d[ELEVATION]]),
        color: t.palette[0],
      },
    ],
  },
  (chart) => {
    // Vertical exaggeration of the drawn profile: pixels per metre vertically over pixels per metre horizontally
    const yAxis = chart.yAxis[0];
    const xAxis = chart.xAxis[0];
    const ve = chart.plotHeight / (yAxis.max - yAxis.min) / (chart.plotWidth / ((xAxis.max - xAxis.min) * 1000));
    chart.setSubtitle({ text: subtitleText(Math.round(ve)) });
  },
);
