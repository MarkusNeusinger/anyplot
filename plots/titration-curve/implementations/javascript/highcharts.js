// anyplot.ai
// titration-curve: Acid-Base Titration Curve
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const VOLUME = "Volume of NaOH added (mL)"; // role: volume_ml
const PH = "pH"; // role: ph

// Constants
const DERIV = "dpH/dV (pH per mL)"; // secondary axis title

// Data: strong acid/strong base titration, 25 mL of 0.1 M HCl with 0.1 M NaOH
// Volumes: 0.5 mL steps, refined to 0.1 mL from 21 to 29 mL around the jump (42 + 81 + 42 = 165 points)
const data = Array.from({ length: 165 }, (_, i) => {
  const raw = i < 42 ? i * 0.5 : i < 123 ? 21 + (i - 42) * 0.1 : 29.5 + (i - 123) * 0.5;
  const V = Math.round(raw * 10) / 10;
  const excess = (V * 0.1 - 25 * 0.1) / 1000; // mol NaOH minus mol HCl
  const totalVol = (25 + V) / 1000; // litres
  let ph;
  if (Math.abs(excess) < 1e-9) ph = 7; // equivalence: neutral salt solution
  else if (excess < 0) ph = -Math.log10(-excess / totalVol); // excess HCl
  else ph = 14 + Math.log10(excess / totalVol); // excess NaOH
  return { [VOLUME]: V, [PH]: Math.max(0, Math.min(14, ph)) };
});

// Plot: reads only data and the constants above
const n = data.length;
const phPoints = data.map((d) => [d[VOLUME], Math.round(d[PH] * 1000) / 1000]);

// dpH/dV by central differences (one-sided at the ends)
const derivPoints = data.map((d, i) => {
  const a = data[Math.max(i - 1, 0)];
  const b = data[Math.min(i + 1, n - 1)];
  const slope = (b[PH] - a[PH]) / (b[VOLUME] - a[VOLUME]);
  return [d[VOLUME], Math.round(slope * 1000) / 1000];
});

// Equivalence point: where the derivative peaks
const peak = derivPoints.reduce((best, p, i) => (p[1] > derivPoints[best][1] ? i : best), 0);
const eqVolume = data[peak][VOLUME];
const eqPh = data[peak][PH];
const zoneHalfWidth = 1; // mL either side of the equivalence point
const zoneColor = Highcharts.color(t.palette[0]).setOpacity(0.15).get();

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    animation: false,
    alignTicks: false,
    style: { fontFamily: "inherit" },
    marginRight: 90,
  },
  credits: { enabled: false },
  colors: t.palette,

  title: {
    text: "titration-curve · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: "0.1 M HCl (25 mL) titrated with 0.1 M NaOH — strong acid/strong base system",
    style: { color: t.inkSoft, fontSize: "14px" },
  },

  xAxis: {
    title: { text: VOLUME, style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    min: 0,
    max: data[n - 1][VOLUME],
    tickInterval: 5,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    plotLines: [
      {
        value: eqVolume,
        color: t.palette[2],
        dashStyle: "Dash",
        width: 2,
        zIndex: 5,
      },
      {
        // invisible line on the band's right edge: anchors the equivalence label beside it
        value: eqVolume + zoneHalfWidth,
        width: 0,
        label: {
          text: `Equivalence Point V = ${eqVolume} mL, pH = ${eqPh}`,
          style: { color: t.inkSoft, fontSize: "14px", whiteSpace: "nowrap" },
          align: "left",
          verticalAlign: "middle",
          rotation: 0,
          x: 8,
          y: 90,
        },
      },
      {
        // invisible line on the band's left edge: anchors the zone label beside it
        value: eqVolume - zoneHalfWidth,
        width: 0,
        label: {
          text: "Steep transition zone",
          style: { color: t.inkSoft, fontSize: "14px", whiteSpace: "nowrap" },
          align: "right",
          verticalAlign: "top",
          rotation: 0,
          x: -8,
          y: 24,
        },
      },
    ],
    plotBands: [{ from: eqVolume - zoneHalfWidth, to: eqVolume + zoneHalfWidth, color: zoneColor }],
  },

  yAxis: [
    {
      title: { text: PH, style: { color: t.inkSoft, fontSize: "16px" } },
      min: 0,
      max: 14,
      tickInterval: 2,
      lineColor: t.inkSoft,
      tickColor: t.inkSoft,
      gridLineColor: t.grid,
      labels: { style: { color: t.inkSoft, fontSize: "14px" } },
      plotLines: [{ value: eqPh, color: t.inkSoft, dashStyle: "Dot", width: 1, zIndex: 2 }],
    },
    {
      title: { text: DERIV, style: { color: t.palette[1], fontSize: "16px" } },
      min: 0,
      max: 35,
      tickInterval: 5,
      opposite: true,
      gridLineColor: "transparent",
      lineColor: t.palette[1],
      tickColor: t.palette[1],
      labels: { style: { color: t.palette[1], fontSize: "14px" } },
    },
  ],

  legend: {
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },

  plotOptions: {
    series: { animation: false },
  },

  series: [
    {
      name: PH,
      type: "line",
      data: phPoints,
      yAxis: 0,
      lineWidth: 3,
      marker: { enabled: false },
    },
    {
      name: "dpH/dV",
      type: "line",
      data: derivPoints,
      yAxis: 1,
      lineWidth: 2,
      dashStyle: "ShortDot",
      marker: { enabled: false },
    },
  ],
});
