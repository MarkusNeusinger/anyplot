// anyplot.ai
// quiver-basic: Basic Quiver Plot
// Library: highcharts 12.6.0 | JavaScript 22.23.1
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-07-24
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const X = "Grid x"; // role: x
const Y = "Grid y"; // role: y
const U = "u"; // role: u
const V = "v"; // role: v

// Data: idealized vortex/eddy flow field u = -y + 0.2x, v = x + 0.2y on a
// 12x12 grid (a rotating current with a slight outward drift, as in eddies)
const GRID = 12;
const data = Array.from({ length: GRID * GRID }, (_, n) => {
  const x = -6 + Math.floor(n / GRID) * (12 / (GRID - 1));
  const y = -6 + (n % GRID) * (12 / (GRID - 1));
  return { [X]: x, [Y]: y, [U]: -y + 0.2 * x, [V]: x + 0.2 * y };
});

// Plot: reads only data and the constants above
const magnitudes = data.map((d) => Math.hypot(d[U], d[V]));
const maxMagnitude = Math.max(...magnitudes);
const xs = data.map((d) => d[X]);
const ys = data.map((d) => d[Y]);
const xMin = Math.min(...xs);
const xMax = Math.max(...xs);
const yMin = Math.min(...ys);
const yMax = Math.max(...ys);
const stepX = (xMax - xMin) / Math.max(1, new Set(xs).size - 1) || 1;
const stepY = (yMax - yMin) / Math.max(1, new Set(ys).size - 1) || 1;

// One scale for the whole field: the longest arrow spans ~90% of the grid
// spacing, so no arrow reaches its neighbor.
const ARROW_SCALE = (Math.min(stepX, stepY) * 0.9) / maxMagnitude;

// Imprint sequential ramp for marks, interpolated between its stops
const hexToRgb = (hex) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));
const colorForMagnitude = (magnitude) => {
  const f = magnitude / maxMagnitude;
  const k = Math.max(1, t.seqMarks.findIndex(([pos]) => pos >= f));
  const [p0, h0] = t.seqMarks[k - 1];
  const [p1, h1] = t.seqMarks[k];
  const g = Math.min(1, Math.max(0, (f - p0) / (p1 - p0)));
  const [r0, g0, b0] = hexToRgb(h0);
  const [r1, g1, b1] = hexToRgb(h1);
  return `rgb(${Math.round(r0 + (r1 - r0) * g)}, ${Math.round(g0 + (g1 - g0) * g)}, ${Math.round(b0 + (b1 - b0) * g)})`;
};

// The core bundle has no vector-field series type: the axes fix the
// coordinate system, and every arrow is a path plus a rotated arrowhead symbol
// drawn through chart.renderer on each render pass.
Highcharts.SVGRenderer.prototype.symbols.quiverArrowhead = (x, y, w, h) => [
  "M", x, y,
  "L", x + w, y + h / 2,
  "L", x, y + h,
  "Z",
];

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    animation: false,
    marginRight: 110,
    style: { fontFamily: "inherit" },
    events: {
      render() {
        if (this.arrowGroup) this.arrowGroup.destroy();
        this.arrowGroup = this.renderer.g("arrows").add();

        data.forEach((d, n) => {
          const dx = (d[U] * ARROW_SCALE) / 2;
          const dy = (d[V] * ARROW_SCALE) / 2;
          const x0 = this.xAxis[0].toPixels(d[X] - dx);
          const y0 = this.yAxis[0].toPixels(d[Y] - dy);
          const x1 = this.xAxis[0].toPixels(d[X] + dx);
          const y1 = this.yAxis[0].toPixels(d[Y] + dy);
          const color = colorForMagnitude(magnitudes[n]);

          this.renderer
            .path(["M", x0, y0, "L", x1, y1])
            .attr({ stroke: color, "stroke-width": 2.2, opacity: 0.9 })
            .add(this.arrowGroup);

          // Arrowhead symbol rotated to the vector's angle, pivoted at the tip
          const angleDeg = (Math.atan2(y1 - y0, x1 - x0) * 180) / Math.PI;
          const headLength = Math.min(10, Math.hypot(x1 - x0, y1 - y0) * 0.45);

          this.renderer
            .symbol("quiverArrowhead", x1 - headLength, y1 - headLength / 2, headLength, headLength)
            .attr({
              fill: color,
              opacity: 0.9,
              rotation: angleDeg,
              rotationOriginX: x1,
              rotationOriginY: y1,
            })
            .add(this.arrowGroup);
        });

        // Magnitude color scale in the reserved right margin
        if (this.magnitudeScale) this.magnitudeScale.destroy();
        this.magnitudeScale = this.renderer.g("magnitude-scale").add();

        const barX = this.plotLeft + this.plotWidth + 30;
        const barWidth = 14;
        const barTop = this.plotTop + 10;
        const barHeight = this.plotHeight - 20;
        const segments = 32;

        for (let s = 0; s < segments; s++) {
          const segHeight = barHeight / segments;
          this.renderer
            .rect(barX, barTop + barHeight - (s + 1) * segHeight, barWidth, segHeight + 0.5)
            .attr({ fill: colorForMagnitude((maxMagnitude * (s + 0.5)) / segments), stroke: "none" })
            .add(this.magnitudeScale);
        }
        this.renderer
          .rect(barX, barTop, barWidth, barHeight)
          .attr({ stroke: t.inkSoft, "stroke-width": 1, fill: "none" })
          .add(this.magnitudeScale);

        [0, 0.25, 0.5, 0.75, 1].forEach((f) => {
          const y = barTop + barHeight * (1 - f);
          this.renderer
            .path(["M", barX + barWidth, y, "L", barX + barWidth + 4, y])
            .attr({ stroke: t.inkSoft, "stroke-width": 1 })
            .add(this.magnitudeScale);
          this.renderer
            .text((maxMagnitude * f).toFixed(f === 0 ? 0 : 1), barX + barWidth + 8, y + 4)
            .attr({ align: "left" })
            .css({ color: t.inkSoft, fontSize: "12px" })
            .add(this.magnitudeScale);
        });
        this.renderer
          .text("‖v‖ (speed)", barX + barWidth / 2, barTop - 12)
          .attr({ align: "center" })
          .css({ color: t.inkSoft, fontSize: "12px" })
          .add(this.magnitudeScale);
      },
    },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "quiver-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: "Idealized vortex/eddy flow field · arrow color + length encode vector magnitude",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    min: xMin - stepX,
    max: xMax + stepX,
    startOnTick: false,
    endOnTick: false,
    gridLineWidth: 1,
    title: { text: X + " position", style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  yAxis: {
    min: yMin - stepY,
    max: yMax + stepY,
    startOnTick: false,
    endOnTick: false,
    title: { text: Y + " position", style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  legend: { enabled: false },
  tooltip: { enabled: false },
  plotOptions: { series: { animation: false, enableMouseTracking: false } },
  series: [
    {
      type: "scatter",
      name: "Grid",
      data: data.map((d) => [d[X], d[Y]]),
      marker: { enabled: false },
      showInLegend: false,
    },
  ],
});
