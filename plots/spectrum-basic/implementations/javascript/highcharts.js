// anyplot.ai
// spectrum-basic: Frequency Spectrum Plot
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-09

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const FREQUENCY = "Frequency (Hz)"; // role: frequency
const AMPLITUDE = "Amplitude (dB)"; // role: amplitude

// Data: simulated FFT magnitude spectrum of a sustained A4 note (440 Hz)
// with decaying harmonics on a noisy broadband floor, one record per bin
let seed = 42;
function nextRandom() {
  seed = (seed * 1103515245 + 12345) & 0x7fffffff;
  return seed / 0x7fffffff;
}
const harmonics = [440, 880, 1320, 1760, 2200];
const harmonicDb = [-5, -15, -22, -28, -33];
const noiseFloorDb = -70;
const peakWidthOctaves = 0.04;
const nBins = 300;
const data = Array.from({ length: nBins }, (_, i) => {
  const frequency = 20 * Math.pow(1000, i / (nBins - 1));
  let amplitude = noiseFloorDb + (nextRandom() - 0.5) * 3;
  harmonics.forEach((f0, k) => {
    const octaveDist = Math.log2(frequency / f0);
    amplitude +=
      (harmonicDb[k] - noiseFloorDb) *
      Math.exp(-(octaveDist * octaveDist) / (2 * peakWidthOctaves * peakWidthOctaves));
  });
  return { [FREQUENCY]: frequency, [AMPLITUDE]: amplitude };
});

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[FREQUENCY] != null && d[FREQUENCY] > 0);
const freqs = rows.map((d) => d[FREQUENCY]);
const amps = rows.map((d) => d[AMPLITUDE]);
const known = amps.filter((v) => v != null);
const yMin = Math.floor(Math.min(...known) / 5) * 5;
const yMax = Math.ceil(Math.max(...known) / 5) * 5 + 5;

// Highlight the dominant peak (the fundamental) with a marker and a label
const peakIndex = amps.indexOf(Math.max(...known));
const points = rows.map((d) => [d[FREQUENCY], d[AMPLITUDE]]);
points[peakIndex] = {
  x: freqs[peakIndex],
  y: amps[peakIndex],
  marker: { enabled: true, radius: 4, fillColor: t.palette[0], lineColor: t.pageBg, lineWidth: 2 },
  dataLabels: {
    enabled: true,
    format: `Fundamental (${Math.round(freqs[peakIndex] / 10) * 10} Hz)`,
    align: "left",
    x: 12,
    y: 2,
    style: { color: t.ink, fontSize: "13px", fontWeight: "600", textOutline: "none" },
  },
};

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
    text: "spectrum-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  xAxis: {
    type: "logarithmic",
    min: Math.min(...freqs),
    max: Math.max(...freqs),
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    title: { text: FREQUENCY, style: { color: t.inkSoft, fontSize: "16px" } },
  },
  yAxis: {
    min: yMin,
    max: yMax,
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    title: { text: AMPLITUDE, style: { color: t.inkSoft, fontSize: "16px" } },
  },
  legend: { enabled: false },
  plotOptions: {
    series: { animation: false, marker: { enabled: false }, dataLabels: { enabled: false } },
    area: { threshold: yMin, fillOpacity: 0.15, lineWidth: 2.5 },
  },
  series: [{ name: AMPLITUDE, data: points }],
});
