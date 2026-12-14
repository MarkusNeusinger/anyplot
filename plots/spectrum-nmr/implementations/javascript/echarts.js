// anyplot.ai
// spectrum-nmr: NMR Spectrum (Nuclear Magnetic Resonance)
// Library: echarts 5.5.1 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-03

//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Short helper: Lorentzian line shape
function lorentz(x, x0, amp, hw) {
  return amp * hw * hw / ((x - x0) * (x - x0) + hw * hw);
}

// Constants: spectrometer and sweep window
const PPM_LO = -0.5;
const PPM_HI = 4.5;
const N_POINTS = 3001;
const J = 7 / 300; // 7 Hz coupling constant → 0.0233 ppm at 300 MHz
const LW = 0.008; // sharp Lorentzian linewidth (ppm half-width)
// Labelled signal groups of ethanol (CH3-CH2-OH)
const PEAKS = [
  { name: "TMS (0.00 ppm)", ppm: 0.0 },
  { name: "CH₃ (1.17 ppm)", ppm: 1.17 },
  { name: "OH (2.61 ppm)", ppm: 2.61 },
  { name: "CH₂ (3.69 ppm)", ppm: 3.69 - 0.5 * J },
];

// Columns
const SHIFT = "Chemical Shift (ppm)"; // role: chemical_shift
const INTENSITY = "Intensity (a.u.)"; // role: intensity

// Data: synthetic 1H NMR of ethanol at 300 MHz
// CH3 triplet ~1.17 ppm, CH2 quartet ~3.69 ppm, OH broad singlet ~2.61 ppm, TMS at 0.00
const data = Array.from({ length: N_POINTS }, (_, i) => {
  const ppm = PPM_LO + (i * (PPM_HI - PPM_LO)) / (N_POINTS - 1);
  let y = 0;
  // TMS reference singlet (0.00 ppm)
  y += lorentz(ppm, 0.0, 20, LW);
  // CH3 triplet: 1:2:1 intensity ratio
  y += lorentz(ppm, 1.17 - J, 40, LW);
  y += lorentz(ppm, 1.17, 80, LW);
  y += lorentz(ppm, 1.17 + J, 40, LW);
  // OH broad singlet (exchangeable proton, broadened by H-bonding)
  y += lorentz(ppm, 2.61, 28, 0.055);
  // CH2 quartet: 1:3:3:1 intensity ratio
  y += lorentz(ppm, 3.69 - 1.5 * J, 26, LW);
  y += lorentz(ppm, 3.69 - 0.5 * J, 78, LW);
  y += lorentz(ppm, 3.69 + 0.5 * J, 78, LW);
  y += lorentz(ppm, 3.69 + 1.5 * J, 26, LW);
  return { [SHIFT]: parseFloat(ppm.toFixed(4)), [INTENSITY]: parseFloat(y.toFixed(3)) };
});

// Plot: reads only data and the constants above
const shifts = data.map((d) => d[SHIFT]);
const ppmMin = Math.min(...shifts);
const ppmMax = Math.max(...shifts);
const yTop = Math.max(...data.map((d) => d[INTENSITY]));
// label anchor: the data point nearest to each group's centre
const peakPoints = PEAKS.map((p) => {
  const top = data.reduce((m, d) => (Math.abs(d[SHIFT] - p.ppm) < Math.abs(m[SHIFT] - p.ppm) ? d : m), data[0]);
  return { name: p.name, coord: [top[SHIFT], top[INTENSITY]] };
});

// --- Init ---
const chart = echarts.init(document.getElementById("container"));

// --- Option ---
chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",

  title: {
    text: "spectrum-nmr · javascript · echarts · anyplot.ai",
    left: "center",
    top: 24,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: "500" },
  },

  grid: { left: 90, right: 60, top: 110, bottom: 90 },

  xAxis: {
    type: "value",
    inverse: true,
    min: ppmMin,
    max: ppmMax,
    interval: 1,
    name: SHIFT,
    nameLocation: "middle",
    nameGap: 55,
    nameTextStyle: { color: t.inkSoft, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { lineStyle: { color: t.inkSoft } },
    splitLine: { show: true, lineStyle: { color: t.grid, type: "dashed" } },
  },

  yAxis: {
    type: "value",
    name: INTENSITY,
    nameLocation: "middle",
    nameGap: 50,
    nameTextStyle: { color: t.inkSoft, fontSize: 16 },
    min: -yTop * 0.05,
    max: yTop * 1.17,
    axisLabel: { show: false },
    axisLine: { show: false },
    axisTick: { show: false },
    splitLine: { show: false },
  },

  series: [
    {
      type: "line",
      data: data.map((d) => [d[SHIFT], d[INTENSITY]]),
      showSymbol: false,
      lineStyle: { color: t.palette[0], width: 2 },
      areaStyle: {
        color: {
          type: "linear",
          x: 0, y: 0, x2: 0, y2: 1,
          colorStops: [
            { offset: 0, color: t.palette[0] + "30" },
            { offset: 1, color: t.palette[0] + "06" },
          ],
        },
      },
      markPoint: {
        symbol: "circle",
        symbolSize: 7,
        itemStyle: { color: t.palette[0] },
        label: {
          show: true,
          position: "top",
          distance: 10,
          fontSize: 13,
          fontWeight: "500",
          color: t.ink,
          formatter: "{b}",
        },
        data: peakPoints,
      },
    },
  ],
});
