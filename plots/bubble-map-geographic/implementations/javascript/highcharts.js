// anyplot.ai
// bubble-map-geographic: Bubble Map with Sized Geographic Markers
// Library: highcharts 13.1.1 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-21

const t = window.ANYPLOT_TOKENS;

// Basemap chrome (not data: the Imprint palette only governs data colors)
const LAND = t.theme === "light" ? "#E4E0D2" : "#33332C";
const LAND_EDGE = t.theme === "light" ? "#A79F8A" : "#4A4A40";
const OCEAN = t.theme === "light" ? "#CFE3EF" : "#16222E";

// Constants
const MIN_R = 5; // smallest bubble radius in px, keeps small values visible
const MAX_R = 30; // radius in px of the largest value
const FILL_ALPHA = 0.62;

// Columns: set these to your data's column names
const CITY = "City"; // role: label
const LAT = "Latitude (°)"; // role: latitude
const LON = "Longitude (°)"; // role: longitude
const SALES = "Annual sales (million USD)"; // role: value
const REGION = "Region"; // role: category

// Data: replace this block with your own records, one object per store city
const data = [
  { [CITY]: "New York", [LAT]: 40.71, [LON]: -74.01, [SALES]: 148, [REGION]: "Americas" },
  { [CITY]: "Los Angeles", [LAT]: 34.05, [LON]: -118.24, [SALES]: 96, [REGION]: "Americas" },
  { [CITY]: "Chicago", [LAT]: 41.88, [LON]: -87.63, [SALES]: 74, [REGION]: "Americas" },
  { [CITY]: "Toronto", [LAT]: 43.65, [LON]: -79.38, [SALES]: 62, [REGION]: "Americas" },
  { [CITY]: "Vancouver", [LAT]: 49.28, [LON]: -123.12, [SALES]: 38, [REGION]: "Americas" },
  { [CITY]: "Miami", [LAT]: 25.76, [LON]: -80.19, [SALES]: 55, [REGION]: "Americas" },
  { [CITY]: "Mexico City", [LAT]: 19.43, [LON]: -99.13, [SALES]: 88, [REGION]: "Americas" },
  { [CITY]: "Bogotá", [LAT]: 4.71, [LON]: -74.07, [SALES]: 33, [REGION]: "Americas" },
  { [CITY]: "Lima", [LAT]: -12.05, [LON]: -77.04, [SALES]: 29, [REGION]: "Americas" },
  { [CITY]: "São Paulo", [LAT]: -23.55, [LON]: -46.63, [SALES]: 112, [REGION]: "Americas" },
  { [CITY]: "Santiago", [LAT]: -33.45, [LON]: -70.67, [SALES]: 26, [REGION]: "Americas" },
  { [CITY]: "Buenos Aires", [LAT]: -34.6, [LON]: -58.38, [SALES]: 47, [REGION]: "Americas" },
  { [CITY]: "London", [LAT]: 51.51, [LON]: -0.13, [SALES]: 134, [REGION]: "Europe" },
  { [CITY]: "Paris", [LAT]: 48.86, [LON]: 2.35, [SALES]: 105, [REGION]: "Europe" },
  { [CITY]: "Berlin", [LAT]: 52.52, [LON]: 13.4, [SALES]: 71, [REGION]: "Europe" },
  { [CITY]: "Madrid", [LAT]: 40.42, [LON]: -3.7, [SALES]: 58, [REGION]: "Europe" },
  { [CITY]: "Rome", [LAT]: 41.9, [LON]: 12.5, [SALES]: 52, [REGION]: "Europe" },
  { [CITY]: "Stockholm", [LAT]: 59.33, [LON]: 18.07, [SALES]: 31, [REGION]: "Europe" },
  { [CITY]: "Reykjavik", [LAT]: 64.15, [LON]: -21.94, [SALES]: 9, [REGION]: "Europe" },
  { [CITY]: "Istanbul", [LAT]: 41.01, [LON]: 28.98, [SALES]: 59, [REGION]: "Europe" },
  { [CITY]: "Moscow", [LAT]: 55.76, [LON]: 37.62, [SALES]: 66, [REGION]: "Europe" },
  { [CITY]: "Tokyo", [LAT]: 35.68, [LON]: 139.69, [SALES]: 171, [REGION]: "Asia-Pacific" },
  { [CITY]: "Shanghai", [LAT]: 31.23, [LON]: 121.47, [SALES]: 158, [REGION]: "Asia-Pacific" },
  { [CITY]: "Beijing", [LAT]: 39.9, [LON]: 116.41, [SALES]: 143, [REGION]: "Asia-Pacific" },
  { [CITY]: "Seoul", [LAT]: 37.57, [LON]: 126.98, [SALES]: 101, [REGION]: "Asia-Pacific" },
  { [CITY]: "Mumbai", [LAT]: 19.08, [LON]: 72.88, [SALES]: 92, [REGION]: "Asia-Pacific" },
  { [CITY]: "Delhi", [LAT]: 28.61, [LON]: 77.21, [SALES]: 84, [REGION]: "Asia-Pacific" },
  { [CITY]: "Bangkok", [LAT]: 13.76, [LON]: 100.5, [SALES]: 57, [REGION]: "Asia-Pacific" },
  { [CITY]: "Singapore", [LAT]: 1.35, [LON]: 103.82, [SALES]: 79, [REGION]: "Asia-Pacific" },
  { [CITY]: "Jakarta", [LAT]: -6.21, [LON]: 106.85, [SALES]: 61, [REGION]: "Asia-Pacific" },
  { [CITY]: "Sydney", [LAT]: -33.87, [LON]: 151.21, [SALES]: 68, [REGION]: "Asia-Pacific" },
  { [CITY]: "Melbourne", [LAT]: -37.81, [LON]: 144.96, [SALES]: 49, [REGION]: "Asia-Pacific" },
  { [CITY]: "Auckland", [LAT]: -36.85, [LON]: 174.76, [SALES]: 22, [REGION]: "Asia-Pacific" },
  { [CITY]: "Cairo", [LAT]: 30.04, [LON]: 31.24, [SALES]: 54, [REGION]: "Africa & Middle East" },
  { [CITY]: "Casablanca", [LAT]: 33.57, [LON]: -7.59, [SALES]: 24, [REGION]: "Africa & Middle East" },
  { [CITY]: "Lagos", [LAT]: 6.52, [LON]: 3.38, [SALES]: 46, [REGION]: "Africa & Middle East" },
  { [CITY]: "Nairobi", [LAT]: -1.29, [LON]: 36.82, [SALES]: 19, [REGION]: "Africa & Middle East" },
  { [CITY]: "Johannesburg", [LAT]: -26.2, [LON]: 28.05, [SALES]: 41, [REGION]: "Africa & Middle East" },
  { [CITY]: "Cape Town", [LAT]: -33.92, [LON]: 18.42, [SALES]: 28, [REGION]: "Africa & Middle East" },
  { [CITY]: "Dubai", [LAT]: 25.2, [LON]: 55.27, [SALES]: 87, [REGION]: "Africa & Middle East" },
  { [CITY]: "Riyadh", [LAT]: 24.71, [LON]: 46.68, [SALES]: 51, [REGION]: "Africa & Middle East" },
];

// Plot: reads only data and the constants above
const regions = [...new Set(data.map((d) => d[REGION]))];
const maxSales = Math.max(...data.map((d) => d[SALES]));

// Bubble area (not radius) is proportional to the value, with a minimum radius
function radiusFor(value) {
  return Math.max(MIN_R, MAX_R * Math.sqrt(value / maxSales));
}

// Large bubbles first, so smaller ones are drawn on top and never hidden
const series = regions.map((region, i) => ({
  type: "scatter",
  name: region,
  color: t.palette[i],
  zIndex: 5,
  data: data
    .filter((d) => d[REGION] === region)
    .sort((a, b) => b[SALES] - a[SALES])
    .map((d) => ({
      x: d[LON],
      y: d[LAT],
      name: d[CITY],
      sales: d[SALES],
      marker: {
        radius: radiusFor(d[SALES]),
        fillColor: Highcharts.color(t.palette[i]).setOpacity(FILL_ALPHA).get(),
        lineColor: t.pageBg,
        lineWidth: 1.5,
      },
    })),
}));

// Simplified world coastlines as closed lon/lat polygons: core Highcharts
// has no map module, so the basemap is drawn with the renderer
const CONTINENTS = [
  [[-170, 60], [-160, 58], [-145, 60], [-130, 55], [-125, 48], [-124, 40], [-117, 32], [-110, 31], [-105, 28], [-97, 26], [-90, 29], [-82, 24], [-80, 26], [-75, 35], [-67, 44], [-60, 46], [-65, 50], [-75, 50], [-80, 52], [-95, 52], [-110, 52], [-125, 55], [-135, 58], [-150, 58], [-170, 60]],
  [[-117, 32], [-113, 28], [-110, 23], [-106, 21], [-102, 18], [-96, 15.8], [-92, 14.5], [-88, 13.3], [-85, 11], [-83, 8.5], [-80, 7.5], [-78, 9], [-80, 9.5], [-83, 10.5], [-84, 14], [-88, 15.8], [-87, 21], [-90, 21.5], [-91, 18.5], [-94, 18.3], [-97, 20], [-97, 26], [-105, 28], [-110, 31], [-117, 32]],
  [[-81, 9], [-77, 4], [-70, -2], [-59, -3], [-50, -1], [-44, -3], [-35, -8], [-35, -15], [-40, -23], [-48, -26], [-53, -33], [-58, -38], [-68, -55], [-72, -50], [-75, -42], [-72, -34], [-71.5, -26], [-70.5, -18], [-76, -13.5], [-78, -9], [-81.5, -5], [-80, -1], [-78, 2], [-77, 8], [-81, 9]],
  [[-55, 60], [-45, 60], [-20, 70], [-20, 80], [-45, 83], [-65, 80], [-70, 72], [-55, 60]],
  [[-9, 43], [-5, 44], [2, 42], [3, 44], [7, 44], [10, 46], [13, 45], [13, 41], [16, 40], [20, 40], [24, 36], [27, 39], [29, 41], [35, 42], [41, 42], [45, 42], [41, 47], [35, 49], [30, 50], [24, 54], [19, 54], [14, 54], [9, 54], [5, 52], [3, 51], [1, 51], [-3, 50], [-6, 48], [-9, 43]],
  [[-6, 50], [-5, 54], [-4, 58], [-8, 58], [-6, 55], [-6, 50]],
  [[-24, 64], [-18, 66], [-14, 65], [-18, 63], [-24, 64]],
  [[-17, 15], [-16, 21], [-9, 32], [-1, 36], [10, 37], [20, 32], [30, 31], [33, 30], [36, 27], [43, 12], [51, 12], [51, 2], [42, -4], [40, -15], [35, -22], [32, -27], [27, -33], [20, -35], [14, -23], [12, -6], [9, 4], [2, 6], [-5, 5], [-11, 7], [-17, 15]],
  [[27, 68], [45, 68], [60, 68], [75, 72], [95, 75], [120, 75], [140, 72], [160, 65], [170, 62], [165, 55], [150, 46], [140, 44], [135, 35], [128, 35], [122, 32], [110, 22], [108, 15], [109, 11], [105, 8.6], [103.5, 5], [104.4, 1.1], [103, 1.1], [101, 3], [100, 6], [98.5, 9], [98.5, 15], [94, 17], [92, 22], [88, 22], [80, 20], [76, 10], [70, 25], [60, 25], [50, 30], [43, 12], [36, 27], [33, 30], [30, 31], [27, 68]],
  [[130, 32], [132, 34], [135, 35], [139, 36], [141, 40], [141, 45], [144, 44], [144, 38], [140, 36], [135, 35], [130, 32]],
  [[95.3, 5.5], [98, 4], [103, -1], [106, -3], [106, -5.9], [104, -5.8], [101, -3], [98, 0.5], [95.3, 5.5]],
  [[105.8, -5.9], [108, -6.2], [111, -6.5], [114.6, -7.6], [114, -8.8], [110, -8.3], [106, -7.8], [105.8, -5.9]],
  [[109, 1], [117, 7], [119, 1], [116, -4], [110, -3], [109, 1]],
  [[113, -22], [122, -18], [130, -12], [137, -16], [141, -13], [145, -16], [150, -23], [153, -28], [150, -38], [141, -38], [130, -32], [117, -35], [113, -25], [113, -22]],
  [[172, -34], [178, -38], [175, -41], [172, -34]],
  [[172, -41], [174, -41], [170, -46], [167, -46], [172, -41]],
];

// Two rounds of corner cutting turn the low-vertex polygons into smooth coasts
function smoothPolygon(points, iterations) {
  let pts = points;
  for (let iter = 0; iter < iterations; iter++) {
    const refined = [];
    for (let i = 0; i < pts.length - 1; i++) {
      const [x0, y0] = pts[i];
      const [x1, y1] = pts[i + 1];
      refined.push([x0 + 0.25 * (x1 - x0), y0 + 0.25 * (y1 - y0)]);
      refined.push([x0 + 0.75 * (x1 - x0), y0 + 0.75 * (y1 - y0)]);
    }
    refined.push(refined[0]);
    pts = refined;
  }
  return pts;
}

function drawContinents(chart) {
  CONTINENTS.forEach((polygon) => {
    const path = smoothPolygon(polygon, 2).map((p, i) => [
      i === 0 ? "M" : "L",
      chart.xAxis[0].toPixels(p[0], false),
      chart.yAxis[0].toPixels(p[1], false),
    ]);
    path.push(["Z"]);
    chart.renderer
      .path(path)
      .attr({ fill: LAND, stroke: LAND_EDGE, "stroke-width": 1, zIndex: 1 })
      .add();
  });
}

// Size legend: reference bubbles use the same radius scale and fill style as
// the data marks, at round values taken from the data's magnitude
const legendTop = 10 ** Math.floor(Math.log10(maxSales));
const legendValues = [
  Math.floor(maxSales / legendTop) * legendTop,
  (Math.floor(maxSales / legendTop) * legendTop) / 2,
  (Math.floor(maxSales / legendTop) * legendTop) / 10,
];

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    plotBackgroundColor: OCEAN,
    animation: false,
    style: { fontFamily: "inherit" },
    events: {
      load: function () {
        drawContinents(this);

        // Size legend box, bottom-left of the plot area
        const boxX = this.plotLeft + 20;
        const boxW = 170;
        const boxH = 200;
        const boxY = this.plotTop + this.plotHeight - boxH - 16;
        this.renderer
          .rect(boxX, boxY, boxW, boxH, 6)
          .attr({ fill: t.elevatedBg, stroke: t.inkSoft, "stroke-width": 1, zIndex: 6, opacity: 0.94 })
          .add();
        this.renderer
          .text("Annual sales", boxX + boxW / 2, boxY + 22)
          .attr({ align: "center", zIndex: 7 })
          .css({ color: t.ink, fontSize: "14px", fontWeight: "600" })
          .add();
        this.renderer
          .text("(million USD)", boxX + boxW / 2, boxY + 40)
          .attr({ align: "center", zIndex: 7 })
          .css({ color: t.inkSoft, fontSize: "13px" })
          .add();

        // Reference bubbles share the data marks' radius scale, alpha and outline
        let cursorY = boxY + 52;
        for (const value of legendValues) {
          const r = radiusFor(value);
          this.renderer
            .circle(boxX + 20 + MAX_R, cursorY + r, r)
            .attr({
              fill: Highcharts.color(t.inkSoft).setOpacity(FILL_ALPHA).get(),
              stroke: t.pageBg,
              "stroke-width": 1.5,
              zIndex: 7,
            })
            .add();
          this.renderer
            .text(`$${value}M`, boxX + 20 + 2 * MAX_R + 14, cursorY + r + 5)
            .attr({ zIndex: 7 })
            .css({ color: t.inkSoft, fontSize: "14px" })
            .add();
          cursorY += 2 * r + 12;
        }
      },
    },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "bubble-map-geographic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: "Flagship store sales by city: bubble area shows annual sales, color shows region",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    min: -180,
    max: 180,
    tickInterval: 30,
    title: { text: LON, style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineWidth: 1,
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  yAxis: {
    min: -60,
    max: 85,
    tickInterval: 30,
    startOnTick: false,
    endOnTick: false,
    title: { text: LAT, style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineWidth: 1,
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  legend: {
    title: { text: REGION, style: { color: t.inkSoft, fontSize: "14px" } },
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: {
    headerFormat: "",
    pointFormatter: function () {
      return `<b>${this.name}</b><br/>${SALES}: $${this.sales}M<br/>${this.series.name}`;
    },
  },
  plotOptions: {
    series: {
      animation: false,
      marker: { symbol: "circle", states: { hover: { enabled: false } } },
    },
  },
  series,
});
