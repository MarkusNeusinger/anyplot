// anyplot.ai
// titration-curve: Acid-Base Titration Curve
// Library: highcharts 12.6.0 | JavaScript 22.23.0
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-06-24

//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const VOLUME = "Volume of NaOH added (mL)"; // role: volume_ml
const PH = "pH"; // role: ph

// Constants
const DERIV = "dpH/dV (pH per mL)"; // secondary axis title

// Data: strong acid/strong base titration, 25 mL of 0.1 M HCl with 0.1 M NaOH
const data = Array.from({ length: 101 }, (_, i) => {
  const V = i * 0.5;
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
const zoneHalfWidth = 5; // mL either side of the equivalence point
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
        label: {
          useHTML: true,
          text: `Equivalence Point<br>V = ${eqVolume} mL, pH = ${eqPh}`,
          style: { color: t.inkSoft, fontSize: "12px" },
          align: "left",
          rotation: 0,
          x: 6,
          y: 20,
        },
      },
    ],
    plotBands: [
      {
        from: eqVolume - zoneHalfWidth,
        to: eqVolume + zoneHalfWidth,
        color: zoneColor,
        label: {
          text: "Steep transition zone",
          align: "left",
          verticalAlign: "top",
          x: 8,
          y: 18,
          style: { color: t.inkSoft, fontSize: "12px" },
        },
      },
    ],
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
      type: "spline",
      data: phPoints,
      yAxis: 0,
      lineWidth: 3,
      marker: { enabled: false },
    },
    {
      name: "dpH/dV",
      type: "spline",
      data: derivPoints,
      yAxis: 1,
      lineWidth: 2,
      dashStyle: "ShortDot",
      marker: { enabled: false },
    },
  ],
});
