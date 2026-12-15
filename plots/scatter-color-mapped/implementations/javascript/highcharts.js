// anyplot.ai
// scatter-color-mapped: Color-Mapped Scatter Plot
// Library: Highcharts | Node
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-09-05
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const TEMPERATURE = "Reaction Temperature (°C)"; // role: x
const DURATION = "Reaction Duration (min)"; // role: y
const YIELD = "Reaction Yield (%)"; // role: color

// Data: replace this block with your own records, one object per row
let seed = 42;
const rand = () => {
  seed = (1664525 * seed + 1013904223) % 4294967296;
  return seed / 4294967296;
};
const data = Array.from({ length: 150 }, () => {
  const temperature = 150 + rand() * 100;
  const duration = 10 + rand() * 80;
  const noise = (rand() - 0.5) * 15;
  const yieldPct =
    95 - 0.012 * (temperature - 200) ** 2 - 0.02 * (duration - 50) ** 2 + noise;
  return {
    [TEMPERATURE]: temperature,
    [DURATION]: duration,
    [YIELD]: Math.max(5, Math.min(98, yieldPct)),
  };
});

// Plot: reads only data and the constants above
const yields = data.map((d) => d[YIELD]);
const yMin = Math.min(...yields);
const yMax = Math.max(...yields);

// The coloraxis module is not loaded: interpolate the Imprint marks ramp by hand
// and draw the colorbar with the core SVG renderer.
const hexToRgb = (hex) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));
const rampColor = (value) => {
  const ratio = (value - yMin) / (yMax - yMin);
  const k = Math.max(1, t.seqMarks.findIndex(([p]) => p >= ratio));
  const [p0, c0] = t.seqMarks[k - 1];
  const [p1, c1] = t.seqMarks[k];
  const f = Math.min(1, Math.max(0, (ratio - p0) / (p1 - p0)));
  const [a, b] = [hexToRgb(c0), hexToRgb(c1)];
  return `rgb(${a.map((c, i) => Math.round(c + (b[i] - c) * f)).join(",")})`;
};

const peak = data.reduce((best, d) => (d[YIELD] > best[YIELD] ? d : best));

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "scatter",
    backgroundColor: "transparent",
    animation: false,
    marginRight: 190,
    style: { fontFamily: "inherit" },
    events: {
      load: function () {
        const chart = this;
        const barW = 26;
        const barX = chart.plotLeft + chart.plotWidth + 46;
        const barY = chart.plotTop;
        const barH = chart.plotHeight;
        // Thin interpolated bands (a gradient def does not resolve on about:blank)
        const bands = 60;
        for (let i = 0; i < bands; i++) {
          const v = yMin + ((i + 0.5) / bands) * (yMax - yMin);
          chart.renderer
            .rect(barX, barY + barH - ((i + 1) * barH) / bands, barW, barH / bands + 0.5)
            .attr({ fill: rampColor(v) })
            .add();
        }
        chart.renderer
          .rect(barX, barY, barW, barH)
          .attr({ fill: "none", stroke: t.inkSoft, "stroke-width": 1 })
          .add();
        for (let i = 0; i < 5; i++) {
          const frac = i / 4;
          const ty = barY + barH * (1 - frac);
          chart.renderer
            .path(["M", barX + barW, ty, "L", barX + barW + 6, ty])
            .attr({ stroke: t.inkSoft, "stroke-width": 1 })
            .add();
          chart.renderer
            .text((yMin + frac * (yMax - yMin)).toFixed(0), barX + barW + 12, ty + 5)
            .css({ color: t.inkSoft, fontSize: "14px" })
            .add();
        }
        chart.renderer
          .text(YIELD, barX + barW + 62, barY + barH / 2)
          .attr({ rotation: 90, align: "center" })
          .css({ color: t.inkSoft, fontSize: "16px" })
          .add();

        // Ring the highest-yield point and label it
        const px = chart.xAxis[0].toPixels(peak[TEMPERATURE], false);
        const py = chart.yAxis[0].toPixels(peak[DURATION], false);
        chart.renderer
          .circle(px, py, 13)
          .attr({ fill: "none", stroke: t.ink, "stroke-width": 1.5, dashstyle: "Dash" })
          .add();
        chart.renderer
          .label(`Peak yield ${peak[YIELD].toFixed(0)}%`, px + 16, py - 26)
          .css({ color: t.ink, fontSize: "14px", fontWeight: "600" })
          .attr({ padding: 4, zIndex: 6 })
          .add();
      },
    },
  },
  credits: { enabled: false },
  accessibility: { enabled: false },
  title: {
    text: "scatter-color-mapped · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  legend: { enabled: false },
  tooltip: {
    pointFormat: `${TEMPERATURE}: {point.x:.0f}<br/>${DURATION}: {point.y:.0f}<br/>${YIELD}: {point.custom.yieldPct:.1f}`,
  },
  xAxis: {
    title: { text: TEMPERATURE, style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  yAxis: {
    title: { text: DURATION, style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  plotOptions: {
    series: { animation: false },
    scatter: {
      marker: { radius: 7, lineWidth: 1, lineColor: t.pageBg, fillOpacity: 0.88 },
    },
  },
  series: [
    {
      name: YIELD,
      showInLegend: false,
      data: data.map((d) => ({ x: d[TEMPERATURE], y: d[DURATION], color: rampColor(d[YIELD]), custom: { yieldPct: d[YIELD] } })),
    },
  ],
});
