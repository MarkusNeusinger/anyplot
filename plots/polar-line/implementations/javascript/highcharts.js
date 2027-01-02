// anyplot.ai
// polar-line: Polar Line Plot
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const HOUR = "Hour of day";  // role: theta
const RADIUS = ["Weekday", "Weekend"];  // role: radius

// Data: average household electricity demand (kWh) by hour of day. Weekday shows
// the classic double peak (commute-driven morning ramp, evening cooking/lighting);
// weekend is flatter with one broad midday-into-evening bump.
const weekdayKwh = [
  0.32, 0.28, 0.26, 0.25, 0.27, 0.34, 0.52, 0.88, 0.95, 0.62, 0.48, 0.44, 0.42,
  0.4, 0.38, 0.41, 0.5, 0.68, 1.05, 1.22, 1.1, 0.82, 0.58, 0.42,
];
const weekendKwh = [
  0.4, 0.36, 0.33, 0.31, 0.3, 0.32, 0.38, 0.48, 0.58, 0.66, 0.72, 0.78, 0.82,
  0.8, 0.76, 0.74, 0.78, 0.88, 0.98, 1.02, 0.94, 0.8, 0.62, 0.48,
];
const data = weekdayKwh.map((kwh, hour) => ({
  [HOUR]: hour,
  [RADIUS[0]]: kwh,
  [RADIUS[1]]: weekendKwh[hour],
}));

// Plot: reads only data and the constants above
// Core Highcharts has no `chart.polar` (that lives in the unloaded highcharts-more
// module — see prompts/library/highcharts.md "No add-on modules"). The polar
// geometry is built by hand: each (hour, kWh) reading is converted to an (x, y)
// pair and drawn as a line series on a hidden, equal-range Cartesian grid, with
// the angular/radial gridlines drawn to the same scale via the renderer.
const HOURS = Math.max(...data.map((d) => d[HOUR])) + 1; // one full cycle
const peak = Math.max(...data.flatMap((d) => RADIUS.map((c) => d[c])).filter((v) => v != null));
const AXIS_MAX = Math.ceil(peak * 10) / 10 + 0.08; // headroom over the peak
const RADIUS_STEP = Math.round((AXIS_MAX / 4) * 10) / 10;
const RADIUS_TICKS = Array.from({ length: Math.floor(AXIS_MAX / RADIUS_STEP) }, (_, k) => (k + 1) * RADIUS_STEP);
const HOUR_STEP = Math.max(1, Math.round(HOURS / 8));

function polarPoint(radius, hour) {
  const theta = (hour / HOURS) * 2 * Math.PI; // 0 = top (midnight), clockwise
  return { x: radius * Math.sin(theta), y: radius * Math.cos(theta) };
}

const seriesList = RADIUS.map((name) => {
  const points = data
    .filter((d) => d[name] != null)
    .sort((a, b) => a[HOUR] - b[HOUR])
    .map((d) => ({ ...polarPoint(d[name], d[HOUR]), custom: { hour: d[HOUR], kwh: d[name] } }));
  points.push({ ...points[0] }); // close the loop: repeat the first hour at the end
  return { name, data: points };
});

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "line",
    backgroundColor: "transparent",
    animation: false,
    margin: [160, 140, 120, 140],
    style: { fontFamily: "inherit" },
    events: {
      render() {
        const chart = this;
        if (chart.polarGrid) chart.polarGrid.destroy();
        const group = chart.renderer.g("polar-grid").add();
        group.attr({ zIndex: 1 });
        const xAxis = chart.xAxis[0];
        const yAxis = chart.yAxis[0];
        const cx = xAxis.toPixels(0);
        const cy = yAxis.toPixels(0);

        // Concentric radius rings, labeled along the 15:00 spoke — at that hour
        // both series sit comfortably clear of every ring, unlike the 01:00
        // spoke where the 0.3 ring used to crowd the lines (values ~0.28-0.36
        // kWh at hour 1, right on top of the ring).
        RADIUS_TICKS.forEach((r) => {
          const rPix = Math.abs(xAxis.toPixels(r) - cx);
          chart.renderer
            .circle(cx, cy, rPix)
            .attr({ fill: "none", stroke: t.grid, "stroke-width": 1 })
            .add(group);
          const labelAt = polarPoint(r, 15);
          chart.renderer
            .text(`${r.toFixed(1)} kWh`, xAxis.toPixels(labelAt.x) + 4, yAxis.toPixels(labelAt.y) - 4)
            .css({ color: t.inkSoft, fontSize: "14px" })
            .add(group);
        });

        // Radial spokes + hour labels every 3 hours.
        for (let hour = 0; hour < HOURS; hour += HOUR_STEP) {
          const edge = polarPoint(AXIS_MAX, hour);
          chart.renderer
            .path(["M", cx, cy, "L", xAxis.toPixels(edge.x), yAxis.toPixels(edge.y)])
            .attr({ stroke: t.grid, "stroke-width": 1 })
            .add(group);

          const labelAt = polarPoint(AXIS_MAX * 1.1, hour);
          chart.renderer
            .text(`${String(hour).padStart(2, "0")}:00`, xAxis.toPixels(labelAt.x), yAxis.toPixels(labelAt.y))
            .attr({ align: "center" })
            .css({ color: t.inkSoft, fontSize: "14px" })
            .add(group);
        }

        chart.polarGrid = group;
      },
    },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "Hourly Energy Demand · polar-line · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "20px", fontWeight: "600" },
  },
  subtitle: {
    text: "Average U.S. household electricity use by hour, weekday vs. weekend",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: { min: -AXIS_MAX, max: AXIS_MAX, visible: false },
  yAxis: { min: -AXIS_MAX, max: AXIS_MAX, visible: false, title: { text: null } },
  legend: {
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: {
    backgroundColor: t.elevatedBg,
    style: { color: t.ink },
    formatter() {
      const { hour, kwh } = this.point.custom;
      return `<b>${this.series.name}</b><br>${String(hour).padStart(2, "0")}:00 — ${kwh.toFixed(2)} kWh`;
    },
  },
  plotOptions: {
    series: {
      animation: false,
      // The loops run back in x, so the default x-only search names the wrong hour
      findNearestPointBy: "xy",
      lineWidth: 2.5,
      marker: { enabled: true, radius: 5, lineWidth: 0 },
    },
  },
  series: seriesList,
});
