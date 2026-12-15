// anyplot.ai
// ternary-basic: Basic Ternary Plot
// Library: highcharts 12.6.0 | JavaScript 22.23.1
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-08-04

//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const SAND = "Sand (%)"; // role: component_a
const SILT = "Silt (%)"; // role: component_b
const CLAY = "Clay (%)"; // role: component_c

// Data: soil texture samples, three proportions per row that sum to 100
// Tiny LCG so the scatter is reproducible without a network RNG.
function makeLcg(seed) {
  let state = seed;
  return () => {
    state = (state * 1664525 + 1013904223) % 4294967296;
    return state / 4294967296;
  };
}
const random = makeLcg(42);
const centers = [
  [72, 18, 10],
  [38, 38, 24],
  [16, 24, 60],
];
const data = Array.from({ length: 48 }, (_, i) => {
  const [sand, silt, clay] = centers[i % centers.length].map((m) => Math.max(2, m + (random() - 0.5) * 24));
  const total = sand + silt + clay;
  return { [SAND]: (sand / total) * 100, [SILT]: (silt / total) * 100, [CLAY]: (clay / total) * 100 };
});

// Plot
// Barycentric -> Cartesian: Sand at the apex, Silt bottom-left, Clay bottom-right.
// x = 0.5 * sand_frac + clay_frac, y = sand_frac * TRI_H
const TRI_H = Math.sqrt(3) / 2;
const PLOT_MARGIN_LR = 100;
const PLOT_MARGIN_TOP = 100;
const PLOT_MARGIN_BOTTOM = 100; // marginTop + marginBottom == 2 * marginLR -> square plot area

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "scatter",
    backgroundColor: "transparent",
    animation: false,
    marginLeft: PLOT_MARGIN_LR,
    marginRight: PLOT_MARGIN_LR,
    marginTop: PLOT_MARGIN_TOP,
    marginBottom: PLOT_MARGIN_BOTTOM,
    style: { fontFamily: "inherit" },
    events: {
      render: function () {
        const chart = this;
        if (chart.ternaryFrame) chart.ternaryFrame.destroy();
        const group = chart.renderer.g("ternary-frame").add();
        chart.ternaryFrame = group;

        const xAxis = chart.xAxis[0];
        const yAxis = chart.yAxis[0];
        const toPx = (x, y) => [xAxis.toPixels(x), yAxis.toPixels(y)];

        const apex = toPx(0.5, TRI_H); // Sand
        const bottomLeft = toPx(0, 0); // Silt
        const bottomRight = toPx(1, 0); // Clay

        // Outer triangle
        chart.renderer
          .path(["M", apex[0], apex[1], "L", bottomRight[0], bottomRight[1], "L", bottomLeft[0], bottomLeft[1], "Z"])
          .attr({ stroke: t.inkSoft, "stroke-width": 2, fill: "none" })
          .add(group);

        // Internal gridlines at 20% composition steps
        [0.2, 0.4, 0.6, 0.8].forEach((k) => {
          const sandLine = [toPx(0.5 * k, k * TRI_H), toPx(1 - 0.5 * k, k * TRI_H)];
          const siltLine = [toPx(1 - k, 0), toPx(0.5 * (1 - k), (1 - k) * TRI_H)];
          const clayLine = [toPx(k, 0), toPx(0.5 + 0.5 * k, (1 - k) * TRI_H)];
          [sandLine, siltLine, clayLine].forEach(([from, to]) => {
            chart.renderer
              .path(["M", from[0], from[1], "L", to[0], to[1]])
              .attr({ stroke: t.grid, "stroke-width": 1 })
              .add(group);
          });
        });

        // Vertex labels
        [
          { text: SAND.split(" ")[0], x: 0.5, y: TRI_H, nx: 0, ny: 0.06, anchor: "middle" },
          { text: SILT.split(" ")[0], x: 0, y: 0, nx: -0.07, ny: 0.06, anchor: "end" },
          { text: CLAY.split(" ")[0], x: 1, y: 0, nx: 0.07, ny: 0.06, anchor: "start" },
        ].forEach((v) => {
          const [px, py] = toPx(v.x + v.nx, v.y + v.ny);
          chart.renderer
            .text(v.text, px, py)
            .attr({ align: v.anchor })
            .css({ color: t.ink, fontSize: "18px", fontWeight: "600" })
            .add(group);
        });

        // Edge tick labels (% composition, every 20%) with short outward tick marks
        const edgeTicks = [];
        [0.2, 0.4, 0.6, 0.8].forEach((k) => {
          edgeTicks.push({ x: k, y: 0, nx: 0, ny: -0.055, anchor: "middle", label: Math.round(100 * k) }); // Clay, bottom edge
          edgeTicks.push({
            x: 0.5 * (1 - k),
            y: (1 - k) * TRI_H,
            nx: -0.055,
            ny: 0.03,
            anchor: "end",
            label: Math.round(100 * k),
          }); // Silt, left edge
          edgeTicks.push({
            x: 1 - 0.5 * k,
            y: k * TRI_H,
            nx: 0.055,
            ny: 0.03,
            anchor: "start",
            label: Math.round(100 * k),
          }); // Sand, right edge
        });
        edgeTicks.forEach((tick) => {
          const [tx1, ty1] = toPx(tick.x, tick.y);
          const [tx2, ty2] = toPx(tick.x + tick.nx * 0.4, tick.y + tick.ny * 0.4);
          chart.renderer
            .path(["M", tx1, ty1, "L", tx2, ty2])
            .attr({ stroke: t.inkSoft, "stroke-width": 1 })
            .add(group);
          const [lx, ly] = toPx(tick.x + tick.nx, tick.y + tick.ny);
          chart.renderer
            .text(String(tick.label), lx, ly)
            .attr({ align: tick.anchor })
            .css({ color: t.inkSoft, fontSize: "12px" })
            .add(group);
        });
      },
    },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "ternary-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
    margin: 30,
  },
  xAxis: {
    min: -0.1,
    max: 1.1,
    startOnTick: false,
    endOnTick: false,
    gridLineWidth: 0,
    lineWidth: 0,
    tickLength: 0,
    labels: { enabled: false },
    title: { text: null },
  },
  yAxis: {
    // Same 1.2 total span as xAxis (keeps the triangle undistorted), but shifted
    // down so the apex sits close to the top instead of leaving a blank band.
    min: -0.15,
    max: 1.05,
    startOnTick: false,
    endOnTick: false,
    gridLineWidth: 0,
    lineWidth: 0,
    tickLength: 0,
    labels: { enabled: false },
    title: { text: null },
  },
  legend: { enabled: false },
  tooltip: {
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    style: { color: t.ink, fontSize: "13px" },
    formatter: function () {
      return (
        `<b>${this.series.name}</b><br/>` +
        `Sand: ${this.point.sand.toFixed(1)}%<br/>` +
        `Silt: ${this.point.silt.toFixed(1)}%<br/>` +
        `Clay: ${this.point.clay.toFixed(1)}%`
      );
    },
  },
  plotOptions: {
    series: { animation: false },
    scatter: {
      marker: { radius: 5, lineWidth: 1, lineColor: t.pageBg, symbol: "circle" },
      states: { hover: { enabled: true } },
    },
  },
  series: [
    {
      name: "Soil samples",
      color: t.palette[0],
      data: data.map((d) => {
        const total = d[SAND] + d[SILT] + d[CLAY];
        return { x: 0.5 * (d[SAND] / total) + d[CLAY] / total, y: (d[SAND] / total) * TRI_H, sand: d[SAND], silt: d[SILT], clay: d[CLAY] };
      }),
    },
  ],
});
