// anyplot.ai
// waveform-audio: Audio Waveform Plot
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-08-24

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const TIME = "Time (s)"; // role: time
const AMPLITUDE = "Amplitude (normalized)"; // role: amplitude

// Data: replace this block with your own samples, one object per row
// Simulated spoken utterance: syllable amplitude envelope * multi-harmonic
// voice carrier, with fixed-seed jitter for a natural, non-synthetic texture.
const data = (() => {
  let seed = 42;
  const random = () => {
    seed = (seed * 1664525 + 1013904223) >>> 0;
    return seed / 4294967296;
  };
  const sampleRate = 8000; // Hz
  const sampleCount = Math.round(sampleRate * 1.5); // 12,000 samples
  const f0 = 180; // fundamental (voice pitch), Hz
  const syllables = [
    { start: 0.05, end: 0.35, peak: 0.85 },
    { start: 0.42, end: 0.68, peak: 0.65 },
    { start: 0.78, end: 1.02, peak: 0.95 },
    { start: 1.12, end: 1.42, peak: 0.55 },
  ];
  const rows = [];
  for (let i = 0; i < sampleCount; i++) {
    const time = i / sampleRate;
    let envelope = 0;
    for (const s of syllables) {
      if (time >= s.start && time <= s.end) {
        const shape = Math.sin((Math.PI * (time - s.start)) / (s.end - s.start)) ** 1.5;
        envelope = Math.max(envelope, shape * s.peak);
      }
    }
    const carrier =
      Math.sin(2 * Math.PI * f0 * time) +
      0.5 * Math.sin(2 * Math.PI * f0 * 2 * time) +
      0.25 * Math.sin(2 * Math.PI * f0 * 3 * time);
    const jitter = (random() - 0.5) * 0.08;
    rows.push({ [TIME]: time, [AMPLITUDE]: Math.max(-1, Math.min(1, envelope * (carrier / 1.75 + jitter))) });
  }
  return rows;
})();

// Plot: reads only data and the constants above
// Min/max envelope: each bucket keeps its lowest and highest sample, so no peak is lost
const samples = data.filter((d) => d[TIME] != null && d[AMPLITUDE] != null);
const bucketCount = Math.min(900, samples.length);
const samplesPerBucket = samples.length / bucketCount;
const envelopeData = [];
for (let bucket = 0; bucket < bucketCount; bucket++) {
  const startIdx = Math.floor(bucket * samplesPerBucket);
  const endIdx = Math.floor((bucket + 1) * samplesPerBucket);
  let bucketMin = Infinity;
  let bucketMax = -Infinity;
  for (let i = startIdx; i < endIdx; i++) {
    const value = samples[i][AMPLITUDE];
    if (value < bucketMin) bucketMin = value;
    if (value > bucketMax) bucketMax = value;
  }
  const bucketTime = samples[startIdx][TIME];
  envelopeData.push([bucketTime, bucketMax], [bucketTime, bucketMin]);
}
const times = samples.map((d) => d[TIME]);
const timeMin = Math.floor(Math.min(...times) * 10) / 10;
const timeMax = Math.ceil(Math.max(...times) * 10) / 10;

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
    text: "waveform-audio · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  xAxis: {
    title: { text: TIME, style: { color: t.inkSoft, fontSize: "16px" } },
    labels: {
      style: { color: t.inkSoft, fontSize: "14px" },
      formatter() {
        return this.value.toFixed(1);
      },
    },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    min: timeMin,
    max: timeMax,
  },
  yAxis: {
    title: { text: AMPLITUDE, style: { color: t.inkSoft, fontSize: "16px" } },
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    gridLineColor: t.grid,
    min: -1,
    max: 1,
    tickInterval: 0.5,
    plotLines: [{ value: 0, color: t.inkSoft, width: 1.5, zIndex: 3 }],
  },
  legend: { enabled: false },
  tooltip: {
    enabled: true,
    backgroundColor: t.elevatedBg,
    borderColor: t.inkSoft,
    style: { color: t.ink, fontSize: "13px" },
    formatter() {
      return `t=${this.x.toFixed(3)}s, a=${this.y.toFixed(2)}`;
    },
  },
  plotOptions: {
    series: { animation: false },
    area: {
      threshold: 0,
      lineWidth: 1.5,
      lineColor: "#00694A",
      fillOpacity: 0.55,
      marker: { enabled: false },
      states: { hover: { lineWidthPlus: 0, halo: { size: 0 } } },
    },
  },
  series: [{ name: AMPLITUDE, data: envelopeData, color: t.palette[0] }],
});
