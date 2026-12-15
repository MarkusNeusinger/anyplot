// anyplot.ai
// spectrum-nmr: NMR Spectrum (Nuclear Magnetic Resonance)
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Synthetic 1H NMR spectrum of ethanol (CH3-CH2-OH). Each signal is a
// Lorentzian line shape; multiplets sum split component lines following the
// n+1 rule (triplet 1:2:1 for CH3, quartet 1:3:3:1 for CH2).
function lorentzian(shift, center, height, halfWidth) {
  return (height * halfWidth * halfWidth) / ((shift - center) * (shift - center) + halfWidth * halfWidth);
}

// Tiny fixed-seed LCG for a touch of baseline noise (no seeded RNG in the browser)
function makeLcg(seed) {
  let state = seed;
  return () => {
    state = (state * 1103515245 + 12345) & 0x7fffffff;
    return state / 0x7fffffff - 0.5;
  };
}

// Columns: set these to your data's column names
const CHEMICAL_SHIFT = "Chemical Shift (δ, ppm)"; // role: chemical_shift
const INTENSITY = "Intensity (a.u.)"; // role: intensity

// Data: replace this block with your own records, one object per row
const nextNoise = makeLcg(42);
const minShift = -0.5;
const maxShift = 12.5;
const pointCount = 8000;
const step = (maxShift - minShift) / (pointCount - 1);
// Couplings: J = 7 Hz at 400 MHz, so adjacent lines of a multiplet sit 7 / 400 = 0.0175 ppm apart.
// Areas follow the proton ratio CH3 : CH2 : OH = 3 : 2 : 1 (area ~ height x half-width).
const lineSpacing = 7 / 400;
const lineWidth = 0.005;
// [center ppm, height, half-width ppm]
const lines = [
  [0.0, 55, lineWidth], // TMS reference singlet
  ...[[-1, 40], [0, 80], [1, 40]].map(([k, h]) => [1.2 + k * lineSpacing, h, lineWidth]), // CH3 triplet, 1:2:1
  [2.6, 13.3, 0.02], // OH singlet, broadened (exchangeable proton)
  ...[[-1.5, 13.3], [-0.5, 40], [0.5, 40], [1.5, 13.3]].map(([k, h]) => [3.7 + k * lineSpacing, h, lineWidth]), // CH2 quartet, 1:3:3:1
];
const data = Array.from({ length: pointCount }, (_, i) => {
  const shift = minShift + i * step;
  const signal = lines.reduce((sum, [center, height, halfWidth]) => sum + lorentzian(shift, center, height, halfWidth), 0);
  const intensity = signal + nextNoise() * 0.5;
  return { [CHEMICAL_SHIFT]: Number(shift.toFixed(4)), [INTENSITY]: Number(intensity.toFixed(3)) };
});

// Plot: reads only data and the constants above
const shifts = data.map((d) => d[CHEMICAL_SHIFT]);
const peakIntensity = Math.max(...data.map((d) => d[INTENSITY]));
const spectrum = data.map((d) => [d[CHEMICAL_SHIFT], d[INTENSITY]]);

function apexNear(centerPpm, windowPpm) {
  let best = -Infinity;
  for (const [x, y] of spectrum) {
    if (Math.abs(x - centerPpm) <= windowPpm) best = Math.max(best, y);
  }
  return best;
}

const peakCallouts = [
  { value: 0.0, window: 0.02, name: "TMS 0.00" },
  { value: 1.2, window: 0.1, name: "CH₃ 1.20 (t)" },
  { value: 2.6, window: 0.05, name: "OH 2.60 (s)" },
  { value: 3.7, window: 0.15, name: "CH₂ 3.70 (q)" },
].map((peak) => ({ x: peak.value, y: apexNear(peak.value, peak.window) + peakIntensity * 0.1, name: peak.name }));

// --- Chart -----------------------------------------------------------------
Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "area",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "Ethanol · spectrum-nmr · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: "Synthetic ¹H NMR spectrum (400 MHz, CDCl₃)",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    title: { text: CHEMICAL_SHIFT, style: { color: t.inkSoft, fontSize: "16px" } },
    reversed: true,
    min: Math.min(...shifts),
    max: Math.max(...shifts),
    tickInterval: 1,
    tickWidth: 0,
    gridLineWidth: 0,
    lineColor: t.inkSoft,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  yAxis: {
    title: { text: INTENSITY, style: { color: t.inkSoft, fontSize: "16px" } },
    labels: { enabled: false },
    gridLineWidth: 0,
    tickWidth: 0,
    lineWidth: 1,
    lineColor: t.inkSoft,
    min: -peakIntensity * 0.045,
  },
  legend: { enabled: false },
  tooltip: {
    headerFormat: "",
    pointFormat: "δ {point.x:.2f} ppm — intensity {point.y:.1f}",
  },
  plotOptions: {
    series: { animation: false },
    area: { lineWidth: 2.5, fillOpacity: 0.22, marker: { enabled: false }, threshold: 0 },
  },
  series: [
    { name: "Signal Intensity", data: spectrum },
    {
      name: "Peak Assignments",
      type: "scatter",
      data: peakCallouts,
      marker: { enabled: false },
      enableMouseTracking: false,
      dataLabels: {
        enabled: true,
        format: "{point.name}",
        align: "center",
        verticalAlign: "bottom",
        style: { color: t.inkSoft, fontSize: "13px", fontWeight: "500", textOutline: "none" },
      },
    },
  ],
});
