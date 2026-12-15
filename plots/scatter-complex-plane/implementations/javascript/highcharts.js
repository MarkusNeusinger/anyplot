// anyplot.ai
// scatter-complex-plane: Complex Plane Visualization (Argand Diagram)
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const REAL = "Real"; // role: real
const IMAG = "Imaginary"; // role: imaginary
const GROUP = "Category"; // role: label

// Constants
const EDGE_MARGIN = 0.7; // flip a label's anchor inward within this distance of an axis edge

// Data: replace this block with your own records, one object per row
// 5th roots of unity z_k = e^(2*pi*i*k/5) sit exactly on the unit circle,
// followed by a few arbitrary complex numbers away from it.
const data = [
  ...[0, 1, 2, 3, 4].map((k) => ({
    [REAL]: Math.cos((2 * Math.PI * k) / 5),
    [IMAG]: Math.sin((2 * Math.PI * k) / 5),
    [GROUP]: "5th roots of unity",
  })),
  { [REAL]: 2.4, [IMAG]: 1.2, [GROUP]: "Arbitrary points" },
  { [REAL]: -1.9, [IMAG]: 0.5, [GROUP]: "Arbitrary points" },
  { [REAL]: -0.6, [IMAG]: -2.1, [GROUP]: "Arbitrary points" },
];

// Plot: reads only data and the constants above
const points = data.filter((d) => d[REAL] != null && d[IMAG] != null);
const groups = [...new Set(points.map((d) => d[GROUP]))];
const axisLimit = Math.ceil(Math.max(...points.map((d) => Math.max(Math.abs(d[REAL]), Math.abs(d[IMAG])))));

// Label anchored away from the canvas border once a point nears an edge;
// the first group (unit modulus) also gets its polar form.
function pointLabelConfig(d, withPolar) {
  const re = d[REAL];
  const im = d[IMAG];
  const rect = `${re.toFixed(2)} ${im >= 0 ? "+" : "-"} ${Math.abs(im).toFixed(2)}i`;
  const modulus = Math.hypot(re, im);
  const angleDeg = Math.round(((Math.atan2(im, re) * 180) / Math.PI + 360) % 360);
  const text = withPolar ? `${rect}<br/>r=${modulus.toFixed(2)}, θ=${angleDeg}°` : rect;
  const nearRight = re > axisLimit - EDGE_MARGIN;
  const nearLeft = re < -axisLimit + EDGE_MARGIN;
  const nearTop = im > axisLimit - EDGE_MARGIN;
  const nearBottom = im < -axisLimit + EDGE_MARGIN;
  const align = nearRight ? "right" : nearLeft ? "left" : re >= 0 ? "left" : "right";
  const verticalAlign = nearTop ? "top" : nearBottom ? "bottom" : im >= 0 ? "bottom" : "top";
  return {
    align,
    verticalAlign,
    x: align === "left" ? 10 : -10,
    y: verticalAlign === "bottom" ? -10 : 10,
    formatter: function () {
      return text;
    },
  };
}

// Core Highcharts has no vector/arrow series, so the arrowhead triangles are
// drawn onto the SVG with the renderer once the axis pixel mapping (including
// the equal-aspect adjustment below) is final.
function drawArrowhead(chart, xAxis, yAxis, re, im, color) {
  const x0 = xAxis.toPixels(0);
  const y0 = yAxis.toPixels(0);
  const x1 = xAxis.toPixels(re);
  const y1 = yAxis.toPixels(im);
  const dx = x1 - x0;
  const dy = y1 - y0;
  const len = Math.sqrt(dx * dx + dy * dy) || 1;
  const ux = dx / len;
  const uy = dy / len;
  const headLength = 14;
  const headWidth = 8;
  const baseX = x1 - ux * headLength;
  const baseY = y1 - uy * headLength;
  const px = -uy;
  const py = ux;
  chart.renderer
    .path([
      "M", x1, y1,
      "L", baseX + px * headWidth, baseY + py * headWidth,
      "L", baseX - px * headWidth, baseY - py * headWidth,
      "Z",
    ])
    .attr({ fill: color, zIndex: 6 })
    .add();
}

// Unit circle reference (dashed), sampled every 5 degrees
const circlePoints = [];
for (let deg = 0; deg <= 360; deg += 5) {
  const rad = (deg * Math.PI) / 180;
  circlePoints.push([Math.cos(rad), Math.sin(rad)]);
}

const rowsOf = (group) => points.filter((d) => d[GROUP] === group);

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "line",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    events: {
      load: function () {
        const chart = this;
        const xAxis = chart.xAxis[0];
        const yAxis = chart.yAxis[0];
        const xRange = xAxis.max - xAxis.min;
        const yRange = yAxis.max - yAxis.min;
        const xScale = chart.plotWidth / xRange;
        const yScale = chart.plotHeight / yRange;

        // Force equal units-per-pixel on both axes so the unit circle renders circular
        if (xScale > yScale) {
          const targetRange = chart.plotWidth / yScale;
          const mid = (xAxis.min + xAxis.max) / 2;
          xAxis.setExtremes(mid - targetRange / 2, mid + targetRange / 2, false);
        } else if (yScale > xScale) {
          const targetRange = chart.plotHeight / xScale;
          const mid = (yAxis.min + yAxis.max) / 2;
          yAxis.setExtremes(mid - targetRange / 2, mid + targetRange / 2, false);
        }
        chart.redraw();

        const finalXAxis = chart.xAxis[0];
        const finalYAxis = chart.yAxis[0];
        // Unit-disk shading, a parametric closed curve the core bundle cannot fill
        const cx = finalXAxis.toPixels(0);
        const cy = finalYAxis.toPixels(0);
        const r = Math.abs(finalXAxis.toPixels(1) - cx);
        chart.renderer.circle(cx, cy, r).attr({ fill: t.inkSoft, opacity: 0.07, zIndex: 0 }).add();
        groups.forEach((group, i) => {
          rowsOf(group).forEach((d) => drawArrowhead(chart, finalXAxis, finalYAxis, d[REAL], d[IMAG], t.palette[i]));
        });
      },
    },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "scatter-complex-plane · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  xAxis: {
    title: { text: REAL, align: "high", x: -4, y: -4, style: { color: t.inkSoft, fontSize: "16px" } },
    min: -axisLimit,
    max: axisLimit,
    tickInterval: 1,
    crossing: 0, // axis line, ticks and labels pass through the origin
    lineWidth: 1.5,
    lineColor: t.inkSoft,
    tickWidth: 1.5,
    tickLength: 7,
    tickPosition: "outside",
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" }, y: 24 },
  },
  yAxis: {
    title: { text: IMAG, align: "high", rotation: 0, x: 8, y: -4, textAlign: "left", style: { color: t.inkSoft, fontSize: "16px" } },
    min: -axisLimit,
    max: axisLimit,
    tickInterval: 1,
    crossing: 0, // axis line, ticks and labels pass through the origin
    lineWidth: 1.5,
    lineColor: t.inkSoft,
    tickWidth: 1.5,
    tickLength: 7,
    tickPosition: "outside",
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" }, x: -12, formatter: function () { return this.value === 0 ? "" : this.value; } },
  },
  legend: {
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: { enabled: false },
  plotOptions: {
    series: { animation: false },
    line: { enableMouseTracking: false, marker: { enabled: false } },
    scatter: {
      // Small: the arrowhead tip drawn on load already marks the point; this
      // just keeps the point under the triangle and anchors its label.
      marker: { radius: 3, lineWidth: 0 },
      dataLabels: {
        enabled: true,
        useHTML: false,
        style: { color: t.ink, fontSize: "13px", fontWeight: "400", textOutline: "none" },
        backgroundColor: t.elevatedBg,
        borderRadius: 4,
        padding: 4,
      },
    },
  },
  series: [
    {
      type: "line",
      name: "Unit circle",
      data: circlePoints,
      color: t.inkSoft,
      dashStyle: "Dash",
      lineWidth: 1.5,
      showInLegend: false,
      zIndex: 1,
    },
    // One vector series per group: segments from the origin, null-separated
    ...groups.map((group, i) => ({
      type: "line",
      name: `${group} vectors`,
      data: rowsOf(group).flatMap((d) => [[0, 0], [d[REAL], d[IMAG]], null]),
      color: t.palette[i],
      lineWidth: 2,
      dashStyle: i === 0 ? "Solid" : "ShortDash",
      showInLegend: false,
      zIndex: 2,
    })),
    ...groups.map((group, i) => ({
      type: "scatter",
      name: group,
      data: rowsOf(group).map((d) => ({
        x: d[REAL],
        y: d[IMAG],
        dataLabels: pointLabelConfig(d, i === 0),
      })),
      color: t.palette[i],
      zIndex: 3,
    })),
  ],
});
