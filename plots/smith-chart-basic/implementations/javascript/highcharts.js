// anyplot.ai
// smith-chart-basic: Smith Chart for RF/Impedance
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Constants
// The grid lives entirely in the reflection-coefficient (Gamma) plane, where
// constant-resistance and constant-reactance contours are literal circles and
// arcs, so plain Cartesian line/scatter series draw it without a polar module.
const Z0 = 50; // reference impedance in ohms (spec default)
const ARC_STEPS = 240;
const RESISTANCE_VALUES = [0.2, 0.5, 1, 2, 5];
const REACTANCE_VALUES = [0.2, 0.5, 1, 2, 5];
const REACTANCE_LABEL_OFFSET_PX = 14;
const LABEL_COUNT = 6; // frequency labels along the locus, first and last included

const resistanceCircle = (r, steps) => {
  const cx = r / (1 + r);
  const radius = 1 / (1 + r);
  return Array.from({ length: steps + 1 }, (_, i) => {
    const theta = (2 * Math.PI * i) / steps;
    return [cx + radius * Math.cos(theta), radius * Math.sin(theta)];
  });
};

// Reactance arcs pass through (1, 0); only the part inside |Gamma| <= 1 is drawn.
const reactanceArc = (x, steps) => {
  const cy = 1 / x;
  const radius = Math.abs(1 / x);
  const inside = [];
  for (let i = 0; i <= steps; i++) {
    const theta = (2 * Math.PI * i) / steps;
    const px = 1 + radius * Math.cos(theta);
    const py = cy + radius * Math.sin(theta);
    if (px * px + py * py <= 1 + 1e-6) inside.push([px, py]);
  }
  return inside;
};

// Each reactance arc meets the boundary circle where resistance = 0 (z = jx).
const reactanceBoundaryPoint = (x) => {
  const denom = 1 + x * x;
  return { gammaReal: (x * x - 1) / denom, gammaImag: (2 * x) / denom };
};

// Columns: set these to your data's column names
const FREQUENCY = "Frequency (Hz)"; // role: frequency
const Z_REAL = "Resistance (Ω)"; // role: z_real
const Z_IMAG = "Reactance (Ω)"; // role: z_imag

// Data: replace this block with your own records, one object per frequency point
// Simplified series-RLC antenna feedpoint swept from 2 to 5 GHz.
const seriesResistanceOhm = 40;
const inductanceH = 3e-9;
const capacitanceF = 6.893e-13; // tuned so reactance crosses zero near 3.5 GHz
const freqStartHz = 2e9;
const freqEndHz = 5e9;
const freqPoints = 40;
const data = Array.from({ length: freqPoints }, (_, i) => {
  const f = freqStartHz + ((freqEndHz - freqStartHz) * i) / (freqPoints - 1);
  const omega = 2 * Math.PI * f;
  return {
    [FREQUENCY]: f,
    [Z_REAL]: seriesResistanceOhm,
    [Z_IMAG]: omega * inductanceH - 1 / (omega * capacitanceF),
  };
});

// Plot: reads only data and the constants above
const boundaryCircle = resistanceCircle(0, ARC_STEPS);
const realAxis = [
  [-1, 0],
  [1, 0],
];
const resistanceGrid = RESISTANCE_VALUES.map((r) => resistanceCircle(r, ARC_STEPS));
const reactanceGrid = REACTANCE_VALUES.flatMap((x) => [reactanceArc(x, ARC_STEPS), reactanceArc(-x, ARC_STEPS)]);
const resistanceAxisLabels = RESISTANCE_VALUES.map((r) => ({
  x: (r - 1) / (r + 1),
  y: 0,
  name: String(r),
}));
const reactanceLabels = REACTANCE_VALUES.flatMap((x) =>
  [x, -x].map((signedX) => {
    const { gammaReal, gammaImag } = reactanceBoundaryPoint(signedX);
    const norm = Math.hypot(gammaReal, gammaImag) || 1;
    return {
      x: gammaReal,
      y: gammaImag,
      name: `${signedX > 0 ? "+" : "-"}j${Math.abs(signedX)}`,
      dataLabels: {
        // push the label radially outward past the boundary circle
        x: (gammaReal / norm) * REACTANCE_LABEL_OFFSET_PX,
        y: -(gammaImag / norm) * REACTANCE_LABEL_OFFSET_PX,
      },
    };
  })
);

// Normalize Z / Z0 and map to the reflection coefficient Gamma = (z - 1) / (z + 1)
const locusData = data.map((d) => {
  const zr = d[Z_REAL] / Z0;
  const zi = d[Z_IMAG] / Z0;
  const denom = (zr + 1) * (zr + 1) + zi * zi;
  return { x: (zr * zr - 1 + zi * zi) / denom, y: (2 * zi) / denom, freqGHz: d[FREQUENCY] / 1e9 };
});

const labelStep = Math.max(1, Math.round((locusData.length - 1) / (LABEL_COUNT - 1)));
const labelIndices = [...new Set([...locusData.keys()].filter((i) => i % labelStep === 0).concat(locusData.length - 1))];
// The locus lies on one constant-resistance circle; each label goes radially
// outward from that circle's centre, beside its point and clear of the line.
const locusResistance = data[0][Z_REAL] / Z0;
const locusCenterX = locusResistance / (1 + locusResistance);
const FREQ_LABEL_OFFSET_PX = 16;
const labeledPoints = labelIndices.map((i) => {
  const dx = locusData[i].x - locusCenterX;
  const dy = locusData[i].y;
  const norm = Math.hypot(dx, dy) || 1;
  return {
    x: locusData[i].x,
    y: locusData[i].y,
    name: `${locusData[i].freqGHz.toFixed(1)} GHz`,
    dataLabels: {
      align: dx < 0 ? "right" : "left",
      verticalAlign: "middle",
      x: (dx / norm) * FREQ_LABEL_OFFSET_PX,
      y: -(dy / norm) * FREQ_LABEL_OFFSET_PX,
    },
  };
});

const freqLow = Math.min(...data.map((d) => d[FREQUENCY])) / 1e9;
const freqHigh = Math.max(...data.map((d) => d[FREQUENCY])) / 1e9;

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "line",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    events: {
      // Keep resistance circles circular: force equal Gamma-units-per-pixel
      // on both axes regardless of how title margins shape the plot area.
      load: function () {
        const chart = this;
        const xAxis = chart.xAxis[0];
        const yAxis = chart.yAxis[0];
        const xRange = xAxis.max - xAxis.min;
        const yRange = yAxis.max - yAxis.min;
        if (chart.plotWidth > chart.plotHeight) {
          const targetRange = yRange * (chart.plotWidth / chart.plotHeight);
          const mid = (xAxis.max + xAxis.min) / 2;
          xAxis.setExtremes(mid - targetRange / 2, mid + targetRange / 2, false);
        } else if (chart.plotHeight > chart.plotWidth) {
          const targetRange = xRange * (chart.plotHeight / chart.plotWidth);
          const mid = (yAxis.max + yAxis.min) / 2;
          yAxis.setExtremes(mid - targetRange / 2, mid + targetRange / 2, false);
        }
        chart.redraw();
      },
    },
  },
  credits: { enabled: false },
  legend: { enabled: false },
  colors: t.palette,
  title: {
    text: "smith-chart-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: `Antenna feedpoint S11, ${freqLow.toFixed(0)}–${freqHigh.toFixed(0)} GHz · Z₀ = ${Z0} Ω`,
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  // Gamma lies inside the unit disc; the fixed limits leave room for the labels
  xAxis: {
    min: -1.1,
    max: 1.1,
    lineWidth: 0,
    tickLength: 0,
    gridLineWidth: 0,
    labels: { enabled: false },
    title: { text: null },
  },
  yAxis: {
    min: -1.1,
    max: 1.1,
    lineWidth: 0,
    tickLength: 0,
    gridLineWidth: 0,
    labels: { enabled: false },
    title: { text: null },
  },
  plotOptions: {
    series: { animation: false, enableMouseTracking: false, showInLegend: false },
  },
  series: [
    // r=1 passes through the matched point, so it renders heavier than the rest.
    ...resistanceGrid.map((points, i) => ({
      type: "line",
      data: points,
      color: RESISTANCE_VALUES[i] === 1 ? t.inkSoft : t.grid,
      lineWidth: RESISTANCE_VALUES[i] === 1 ? 2 : 1,
      marker: { enabled: false },
    })),
    ...reactanceGrid.map((points) => ({
      type: "line",
      data: points,
      color: t.grid,
      lineWidth: 1,
      marker: { enabled: false },
    })),
    {
      type: "line",
      data: realAxis,
      color: t.inkSoft,
      lineWidth: 2,
      marker: { enabled: false },
    },
    {
      type: "line",
      data: boundaryCircle,
      color: t.inkSoft,
      lineWidth: 2,
      marker: { enabled: false },
    },
    {
      type: "scatter",
      data: resistanceAxisLabels,
      color: t.inkSoft,
      marker: { enabled: false },
      dataLabels: {
        enabled: true,
        format: "{point.name}",
        align: "center",
        // below the real axis and to the right of the circle's vertical tangent
        x: 13,
        y: 16,
        style: { color: t.inkSoft, fontSize: "14px", textOutline: "none" },
      },
    },
    {
      type: "scatter",
      data: reactanceLabels,
      color: t.inkSoft,
      marker: { enabled: false },
      dataLabels: {
        enabled: true,
        format: "{point.name}",
        align: "center",
        verticalAlign: "middle",
        style: { color: t.inkSoft, fontSize: "14px", textOutline: "none" },
      },
    },
    {
      // matched condition: Z = Z0, so Gamma = 0 at the chart's center
      type: "scatter",
      data: [{ x: 0, y: 0, name: "Z₀" }],
      color: t.inkSoft,
      marker: { symbol: "circle", radius: 4, fillColor: t.pageBg, lineColor: t.inkSoft, lineWidth: 1.5 },
      dataLabels: {
        enabled: true,
        format: "{point.name}",
        align: "center",
        y: -14,
        style: { color: t.inkSoft, fontSize: "14px", fontStyle: "italic", textOutline: "none" },
      },
    },
    {
      type: "line",
      name: "S11 locus",
      data: locusData,
      color: t.palette[0],
      lineWidth: 3,
      marker: { enabled: false },
    },
    {
      type: "scatter",
      name: "Frequency",
      data: labeledPoints,
      color: t.palette[0],
      marker: { symbol: "circle", radius: 6, fillColor: t.palette[0], lineColor: t.pageBg, lineWidth: 1.5 },
      dataLabels: {
        enabled: true,
        format: "{point.name}",
        style: { color: t.ink, fontSize: "14px", fontWeight: "500", textOutline: "none" },
      },
    },
  ],
});
