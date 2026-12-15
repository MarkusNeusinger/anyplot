// anyplot.ai
// line-stress-strain: Engineering Stress-Strain Curve
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const STRAIN = "Engineering strain (mm/mm)"; // role: strain
const STRESS = "Engineering stress (MPa)"; // role: stress_mpa

// Data: Aluminum 6061-T6 tensile test (Ramberg-Osgood elastic-plastic model)
const modulus = 69000; // Young's modulus, MPa
const yieldStrength = 276; // 0.2% offset yield strength, MPa
const tensileStrength = 310; // ultimate tensile strength, MPa
const fractureStress = 235; // fracture stress, MPa
const fractureStrain = 0.11; // strain at fracture
const hardeningExponent = 25; // Ramberg-Osgood hardening exponent
const hardeningSteps = 220;
const neckingSteps = 80;

const roStrain = (stress) => stress / modulus + 0.002 * Math.pow(stress / yieldStrength, hardeningExponent);
const strainAtUTS = roStrain(tensileStrength);

const data = [
  ...Array.from({ length: hardeningSteps + 1 }, (_, i) => {
    const stress = (tensileStrength * i) / hardeningSteps;
    return { [STRAIN]: roStrain(stress), [STRESS]: stress };
  }),
  ...Array.from({ length: neckingSteps }, (_, k) => {
    const frac = (k + 1) / neckingSteps;
    return {
      [STRAIN]: strainAtUTS + frac * (fractureStrain - strainAtUTS),
      [STRESS]: tensileStrength - (tensileStrength - fractureStress) * Math.pow(frac, 1.6),
    };
  }),
];

// Plot: reads only data and the constants above
const curve = data.map((d) => [d[STRAIN], d[STRESS]]);
const OFFSET = 0.002; // 0.2% offset convention

// Elastic modulus from the first step of the curve (still in the linear region)
const firstStep = data.find((d) => d[STRAIN] > 0 && d[STRESS] > 0) ?? data[data.length - 1];
const E = firstStep[STRESS] / firstStep[STRAIN];

// UTS is the highest stress, fracture the last sample
const utsRow = data.reduce((best, d) => (d[STRESS] > best[STRESS] ? d : best));
const fractureRow = data[data.length - 1];

// 0.2% offset method: yield is where the curve falls below the offset line
// (interpolated between the two samples that bracket the crossing)
const gap = (d) => d[STRESS] - E * (d[STRAIN] - OFFSET);
const found = data.findIndex((d, i) => i > 0 && gap(d) <= 0);
const crossing = found > 0 ? found : data.length - 1;
const before = data[Math.max(crossing - 1, 0)];
const after = data[crossing];
const span = gap(before) - gap(after);
const share = span > 0 ? Math.min(Math.max(gap(before) / span, 0), 1) : 1;
const yieldStrain = before[STRAIN] + share * (after[STRAIN] - before[STRAIN]);
const yieldStress = before[STRESS] + share * (after[STRESS] - before[STRESS]);

// Elastic slope line: stress = E * strain, drawn up to the yield stress
const elasticModulusLine = [
  [0, 0],
  [yieldStress / E, yieldStress],
];
const offsetEnd = yieldStrain + 0.0015;
const offsetLine = [
  [OFFSET, 0],
  [offsetEnd, E * (offsetEnd - OFFSET)],
];

// x-axis min pulled slightly negative so the origin-anchored elastic-modulus
// and offset construction lines get breathing room from the left edge.
const xAxisMin = -fractureRow[STRAIN] * 0.03;

const yieldUtsPoints = [
  {
    x: yieldStrain,
    y: yieldStress,
    name: "Yield (0.2% offset)",
    dataLabels: { align: "left", verticalAlign: "top", x: 12, y: 16 },
  },
  {
    x: utsRow[STRAIN],
    y: utsRow[STRESS],
    name: "UTS",
    dataLabels: { align: "center", verticalAlign: "bottom", x: 0, y: -14 },
  },
];
const fracturePoints = [
  {
    x: fractureRow[STRAIN],
    y: fractureRow[STRESS],
    name: "Fracture",
    dataLabels: { align: "right", verticalAlign: "top", x: 10, y: 16 },
  },
];
const pointLabels = {
  enabled: true,
  formatter() {
    return `${this.point.name}: ${Math.round(this.y)} MPa`;
  },
  style: { color: t.ink, fontSize: "13px", fontWeight: "500", textOutline: "none" },
};

const regionLabelStyle = { color: t.inkSoft, fontSize: "13px", fontStyle: "italic" };
const tint = Highcharts.color(t.palette[0]).setOpacity(0.05).get();

// Title (scaled to the mandated + descriptive prefix length)
const titleText = "Al 6061-T6 tensile test · line-stress-strain · javascript · highcharts · anyplot.ai";
const titleLen = titleText.length;
const titleFontSize = Math.max(14, Math.round(22 * (titleLen > 67 ? 67 / titleLen : 1)));

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "line",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: titleText,
    style: { color: t.ink, fontSize: `${titleFontSize}px`, fontWeight: "600" },
  },
  xAxis: {
    title: { text: STRAIN, style: { color: t.inkSoft, fontSize: "16px" } },
    min: xAxisMin,
    max: fractureRow[STRAIN] * 1.05,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineWidth: 0,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    plotBands: [
      { from: xAxisMin, to: yieldStrain, color: tint, label: { text: "Elastic", align: "center", verticalAlign: "top", y: 30, style: regionLabelStyle } },
      { from: yieldStrain, to: utsRow[STRAIN], color: "transparent", label: { text: "Plastic (strain hardening)", align: "center", verticalAlign: "top", y: 30, style: regionLabelStyle } },
      { from: utsRow[STRAIN], to: fractureRow[STRAIN], color: tint, label: { text: "Necking", align: "center", verticalAlign: "top", y: 30, style: regionLabelStyle } },
    ],
    plotLines: [
      { value: yieldStrain, color: t.grid, width: 1, dashStyle: "Dot", zIndex: 0 },
      { value: utsRow[STRAIN], color: t.grid, width: 1, dashStyle: "Dot", zIndex: 0 },
    ],
  },
  yAxis: {
    title: { text: STRESS, style: { color: t.inkSoft, fontSize: "16px" } },
    min: 0,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  legend: {
    align: "center",
    verticalAlign: "bottom",
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: {
    headerFormat: "",
    pointFormat: "strain {point.x:.3f} · stress {point.y:.0f} MPa",
  },
  plotOptions: {
    series: { animation: false },
    line: { marker: { enabled: false } },
  },
  series: [
    {
      name: "Al 6061-T6 stress-strain",
      type: "line",
      data: curve,
      color: t.palette[0],
      lineWidth: 3.5,
      zIndex: 3,
    },
    {
      name: `Elastic modulus (E ≈ ${Math.round(E / 1000)} GPa)`,
      type: "line",
      data: elasticModulusLine,
      color: t.ink,
      lineWidth: 1.5,
      dashStyle: "Dash",
      enableMouseTracking: false,
      zIndex: 1,
    },
    {
      name: "0.2% offset (yield method)",
      type: "line",
      data: offsetLine,
      color: t.palette[1],
      lineWidth: 1.5,
      dashStyle: "LongDash",
      enableMouseTracking: false,
      zIndex: 1,
    },
    {
      name: "Yield and UTS",
      type: "scatter",
      data: yieldUtsPoints,
      color: t.ink,
      marker: { enabled: true, symbol: "triangle", radius: 7, lineWidth: 1.5, lineColor: t.pageBg },
      dataLabels: pointLabels,
      zIndex: 4,
    },
    {
      name: "Fracture",
      type: "scatter",
      data: fracturePoints,
      color: t.palette[4],
      marker: { enabled: true, symbol: "triangle", radius: 7, lineWidth: 1.5, lineColor: t.pageBg },
      dataLabels: pointLabels,
      zIndex: 4,
    },
  ],
});
