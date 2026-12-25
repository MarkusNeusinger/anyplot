// anyplot.ai
// map-route-path: Route Path Map
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-09-02

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const LAT = "lat"; // role: latitude
const LON = "lon"; // role: longitude
const SEQUENCE = "sequence"; // role: order
const TIMESTAMP = "timestamp"; // role: time

// Data: a hiking trail GPS track near Bear Lake, Rocky Mountain National Park
const data = (() => {
  // Small LCG so the meander is reproducible without a network-fetched track.
  let state = 42;
  const rand = () => {
    state = (1103515245 * state + 12345) % 2147483648;
    return state / 2147483648;
  };
  const rows = [];
  let lat = 40.3428;
  let lon = -105.6836;
  const waypoints = 140;
  for (let i = 0; i < waypoints; i++) {
    const progress = i / (waypoints - 1);
    const meanderDeg = Math.sin(progress * Math.PI * 5.5) * 55 + (rand() - 0.5) * 30;
    const bearing = ((55 + meanderDeg) * Math.PI) / 180; // north-east climb with meander
    const stepKm = 0.045 + rand() * 0.02;
    rows.push({
      [LAT]: lat,
      [LON]: lon,
      [SEQUENCE]: i,
      [TIMESTAMP]: new Date(Date.UTC(2024, 6, 13, 8, 0, 0) + i * 30000).toISOString(),
    });
    lat += (stepKm / 111) * Math.cos(bearing);
    lon += (stepKm / (111 * Math.cos((lat * Math.PI) / 180))) * Math.sin(bearing);
  }
  return rows;
})();

// Plot: reads only data and the constants above
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0 || 1);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};

const times = data.map((d) => new Date(d[TIMESTAMP]).getTime());
const elapsedMin = (i) => (times[i] - times[0]) / 60000;
const totalMin = elapsedMin(data.length - 1);

// Short stretches of the track, each colored by its elapsed time
const stretchSize = Math.ceil((data.length - 1) / 28);
const stretches = [];
for (let a = 0; a < data.length - 1; a += stretchSize) {
  const b = Math.min(a + stretchSize, data.length - 1);
  stretches.push({
    type: "line",
    name: `Waypoints ${a}-${b}`,
    data: data.slice(a, b + 1).map((d) => ({ x: d[LON], y: d[LAT], seq: d[SEQUENCE] })),
    color: rampAt(t.seqMarks, (elapsedMin(a) + elapsedMin(b)) / 2 / totalMin),
    lineWidth: 3.5,
    marker: { enabled: false, states: { hover: { enabled: true, radius: 5 } } },
    showInLegend: false,
  });
}

const start = data[0];
const finish = data[data.length - 1];

const title = "Hiking Trail GPS Track · map-route-path · javascript · highcharts · anyplot.ai";
const titleFontSize = Math.max(15, Math.round(22 * Math.min(1, 67 / title.length)));

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "line",
    backgroundColor: "transparent",
    animation: false,
    zoomType: "xy",
    style: { fontFamily: "inherit" },
    spacingRight: 150,
    events: {
      load() {
        // Color bar for elapsed time (the core bundle has no colorAxis)
        const c = this;
        const x = c.plotLeft + c.plotWidth + 36;
        const h = c.plotHeight * 0.5;
        const y = c.plotTop + (c.plotHeight - h) / 2;
        c.renderer
          .rect(x, y, 18, h)
          .attr({
            fill: { linearGradient: { x1: 0, y1: 1, x2: 0, y2: 0 }, stops: t.seqMarks },
            stroke: t.inkSoft,
            "stroke-width": 1,
          })
          .add();
        const label = (text, ly, opts = {}) =>
          c.renderer
            .text(text, x + 26, ly)
            .css({ color: t.inkSoft, fontSize: "14px", ...opts })
            .add();
        label("0 min", y + h + 5);
        label(`${Math.round(totalMin)} min`, y + 5);
        c.renderer
          .text("Elapsed time", x - 2, y - 14)
          .css({ color: t.inkSoft, fontSize: "14px", fontWeight: "600" })
          .add();
      },
    },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: title,
    style: { color: t.ink, fontSize: `${titleFontSize}px`, fontWeight: "600" },
  },
  subtitle: {
    text: "Line color traces elapsed time from start to finish · drag to zoom",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    title: { text: "Longitude (°)", style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    gridLineWidth: 1,
    labels: { style: { color: t.inkSoft, fontSize: "14px" }, format: "{value:.3f}" },
  },
  yAxis: {
    title: { text: "Latitude (°)", style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    gridLineWidth: 1,
    labels: { style: { color: t.inkSoft, fontSize: "14px" }, format: "{value:.3f}" },
  },
  tooltip: {
    formatter() {
      return `Waypoint ${this.point.seq}<br/>Lon: ${this.x.toFixed(4)}°<br/>Lat: ${this.y.toFixed(4)}°`;
    },
  },
  legend: {
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  plotOptions: {
    series: { animation: false, cropThreshold: Infinity },
  },
  series: [
    ...stretches,
    {
      type: "scatter",
      name: "Start",
      data: [{ x: start[LON], y: start[LAT], seq: start[SEQUENCE] }],
      color: t.palette[0],
      marker: { symbol: "circle", radius: 11, lineColor: t.pageBg, lineWidth: 2 },
      dataLabels: {
        enabled: true,
        format: "Start",
        y: -18,
        style: { color: t.ink, fontSize: "14px", fontWeight: "600", textOutline: "none" },
      },
    },
    {
      type: "scatter",
      name: "Finish",
      data: [{ x: finish[LON], y: finish[LAT], seq: finish[SEQUENCE] }],
      color: t.palette[4],
      marker: { symbol: "square", radius: 10, lineColor: t.pageBg, lineWidth: 2 },
      dataLabels: {
        enabled: true,
        format: "Finish",
        y: -18,
        style: { color: t.ink, fontSize: "14px", fontWeight: "600", textOutline: "none" },
      },
    },
  ],
});
