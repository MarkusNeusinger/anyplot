// anyplot.ai
// spectrum-basic: Frequency Spectrum Plot
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const FREQUENCY = "Frequency (Hz)"; // role: frequency
const POWER = "Acceleration (dB re 1 (m/s²)²/Hz)"; // role: amplitude
const COMPONENT = "Dominant component"; // role: extra

// Data: replace this block with your own records, one object per row.
// COMPONENT names a dominant resonance on its row and is null on every other row.
// Invented 150 m tower in wind: three sway resonances (0.30, 0.90 and 1.50 Hz)
// over a noise floor that falls from -50 to -74 dB, in 0.005 Hz bins.
const NUM_BINS = 500;
const BIN_WIDTH = 0.005;
const FLOOR_START = -50;
const FLOOR_END = -74;
const SCATTER_DB = 1.5;
const PEAKS = [
  { freq: 0.3, level: -21, width: 0.012, role: "first sway mode" },
  { freq: 0.9, level: -34, width: 0.016, role: "second sway mode" },
  { freq: 1.5, level: -43, width: 0.02, role: "third sway mode" },
];

// Tiny fixed-seed LCG for reproducible pseudo-noise.
let lcgState = 7;
function nextRandom() {
  lcgState = (lcgState * 1664525 + 1013904223) >>> 0;
  return lcgState / 4294967296;
}

const rows = [];
for (let i = 0; i <= NUM_BINS; i += 1) {
  const freq = i * BIN_WIDTH;
  const floorDb = FLOOR_START + (FLOOR_END - FLOOR_START) * (freq / (NUM_BINS * BIN_WIDTH));
  let power = Math.pow(10, floorDb / 10);
  for (const peak of PEAKS) {
    const distance = (freq - peak.freq) / peak.width;
    power += Math.pow(10, peak.level / 10) * Math.exp(-0.5 * distance * distance);
  }
  const scatter = (nextRandom() * 2 - 1) * SCATTER_DB;
  rows.push({
    [FREQUENCY]: Math.round(freq * 1000) / 1000,
    [POWER]: Math.round((10 * Math.log10(power) + scatter) * 10) / 10,
    [COMPONENT]: null,
  });
}
for (const peak of PEAKS) {
  // the highest bin within one bin of the resonance frequency carries the name
  const nearby = rows.filter((d) => Math.abs(d[FREQUENCY] - peak.freq) <= BIN_WIDTH + 1e-9);
  const nearest = nearby.reduce((best, d) => (d[POWER] > best[POWER] ? d : best));
  nearest[COMPONENT] = `${peak.freq.toFixed(2)} Hz — ${peak.role}`;
}
const data = rows;

// Plot: reads only data and the constants above
const SPECTRUM = "Power spectrum";
const DOMINANT = "Dominant resonances";
const frequencies = data.map((d) => d[FREQUENCY]);
const dominant = data.filter((d) => d[COMPONENT] != null);
const formatDb = (v) => v.toFixed(1).replace("-", "−");

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "150 m Tower Swaying in the Wind · spectrum-basic · javascript · echarts · anyplot.ai",
    left: "center",
    top: 20,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
  },
  tooltip: {
    trigger: "axis",
    axisPointer: { type: "line", lineStyle: { color: t.inkSoft } },
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    textStyle: { color: t.ink, fontSize: 14 },
    formatter: (params) => {
      const hit = params.find((p) => p.seriesName === SPECTRUM) ?? params[0];
      const [freq, db] = hit.value;
      return `${freq.toFixed(3)} Hz<br/>${formatDb(db)} dB`;
    },
  },
  grid: { left: 110, right: 60, top: 100, bottom: 90 },
  xAxis: {
    type: "value",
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
    max: (v) => Math.ceil((v.max + 2) / 10) * 10,
    name: POWER,
    nameLocation: "middle",
    nameGap: 70,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14, formatter: (v) => formatDb(v).replace(/\.0$/, "") },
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
      symbolSize: 16,
      itemStyle: {
        color: "transparent",
        borderColor: t.palette[1],
        borderWidth: 2.5,
        opacity: 1,
      },
      label: {
        show: true,
        position: "right",
        distance: 18,
        formatter: (params) => params.name,
        color: t.ink,
        fontSize: 14,
        opacity: 1,
      },
    },
  ],
});

chart.on("finished", () => {
  window.__anyplotReady = true;
});
