// anyplot.ai
// spectrum-basic: Frequency Spectrum Plot
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const FREQUENCY = "Frequency (Hz)"; // role: frequency
const POWER = "Power (dB)"; // role: amplitude
const COMPONENT = "Dominant component"; // role: extra

// Data: replace this block with your own records, one object per row.
// COMPONENT names a dominant peak on its row and is null on every other row.
// Synthetic vibration signal: three characteristic machinery frequencies
// (running speed 60 Hz, gear mesh 240 Hz, bearing fault 850 Hz) plus a
// 1/f-shaped noise floor, expressed as a power spectrum in dB.
const SAMPLE_RATE = 4096;
const NUM_BINS = 1024;
const PEAKS = [
  { freq: 60, amplitude: 1.0, width: 3, role: "running speed" },
  { freq: 240, amplitude: 0.55, width: 5, role: "gear mesh" },
  { freq: 850, amplitude: 0.32, width: 9, role: "bearing fault" },
];

// Tiny fixed-seed LCG for reproducible pseudo-noise.
let lcgState = 42;
function nextRandom() {
  lcgState = (lcgState * 1103515245 + 12345) % 2147483648;
  return lcgState / 2147483648;
}

const rows = [];
for (let i = 1; i < NUM_BINS; i += 1) {
  const freq = (i / NUM_BINS) * (SAMPLE_RATE / 2);
  let magnitude = 0.02 + 0.6 / freq; // 1/f-shaped noise floor
  for (const peak of PEAKS) {
    const distance = (freq - peak.freq) / peak.width;
    magnitude += peak.amplitude * Math.exp(-distance * distance);
  }
  magnitude *= 1 + (nextRandom() - 0.5) * 0.08; // small measurement jitter
  rows.push({
    [FREQUENCY]: Math.round(freq * 10) / 10,
    [POWER]: Math.round(20 * Math.log10(magnitude) * 10) / 10,
    [COMPONENT]: null,
  });
}
for (const peak of PEAKS) {
  const nearest = rows.reduce((best, d) => (Math.abs(d[FREQUENCY] - peak.freq) < Math.abs(best[FREQUENCY] - peak.freq) ? d : best));
  nearest[COMPONENT] = `${peak.freq} Hz — ${peak.role}`;
}
const data = rows;

// Plot: reads only data and the constants above
const SPECTRUM = "Power spectrum";
const DOMINANT = "Dominant frequencies";
const frequencies = data.map((d) => d[FREQUENCY]);
const dominant = data.filter((d) => d[COMPONENT] != null);

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "Machinery Vibration Spectrum · spectrum-basic · javascript · echarts · anyplot.ai",
    left: "center",
    top: 18,
    textStyle: { color: t.ink, fontSize: 18, fontWeight: 500 },
  },
  legend: {
    // plain line glyph: the spectrum series draws no symbols
    data: [{ name: SPECTRUM, icon: "path://M0,0.4 L1,0.4 L1,0.6 L0,0.6 Z" }, DOMINANT],
    top: 54,
    textStyle: { color: t.ink, fontSize: 14 },
  },
  grid: { left: 90, right: 60, top: 130, bottom: 90 },
  xAxis: {
    type: "log",
    name: FREQUENCY,
    nameLocation: "middle",
    nameGap: 45,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    min: Math.min(...frequencies),
    max: Math.max(...frequencies),
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { onZero: false, lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: true, lineStyle: { color: t.grid } },
  },
  yAxis: {
    type: "value",
    scale: true,
    name: POWER,
    nameLocation: "middle",
    nameGap: 60,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { show: false },
    axisTick: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: [
    {
      type: "line",
      name: SPECTRUM,
      data: data.map((d) => [d[FREQUENCY], d[POWER]]),
      showSymbol: false,
      lineStyle: { color: t.palette[0], width: 2 },
      areaStyle: { color: t.palette[0], opacity: 0.15, origin: "start" },
    },
    {
      type: "scatter",
      name: DOMINANT,
      data: dominant.map((d) => ({ value: [d[FREQUENCY], d[POWER]], name: d[COMPONENT] })),
      symbolSize: 14,
      itemStyle: {
        color: "transparent",
        borderColor: t.palette[1],
        borderWidth: 2.5,
      },
      label: {
        show: true,
        position: "top",
        distance: 8,
        formatter: (params) => params.name,
        color: t.ink,
        fontSize: 12,
        fontWeight: 500,
      },
    },
  ],
});

chart.on("finished", () => {
  window.__anyplotReady = true;
});
