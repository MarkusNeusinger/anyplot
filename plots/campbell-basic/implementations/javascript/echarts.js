// anyplot.ai
// campbell-basic: Campbell Diagram
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const SPEED = "Rotational Speed (RPM)"; // role: speed
const MODES = ["1st Bending", "2nd Bending", "1st Torsional", "2nd Torsional", "Axial"]; // role: frequency_mode_
const ENGINE_ORDER = "Engine order"; // role: engine_order
const CRITICAL_SPEEDS = "Critical Speed"; // role: critical_speeds
const FREQUENCY = "Natural Frequency (Hz)"; // role: extra

// Constants
const ORDERS = [1, 2, 3]; // engine orders drawn as excitation lines

// Data: replace this block with your own records, one object per row
// Rotational speed sweep, 0-6000 RPM; each mode is a base frequency plus a mild
// linear drift with speed (gyroscopic stiffening/softening).
const modeShape = {
  "1st Bending": { base: 35, drift: 20 },
  "2nd Bending": { base: 95, drift: -15 },
  "1st Torsional": { base: 145, drift: 10 },
  "2nd Torsional": { base: 230, drift: -25 },
  Axial: { base: 270, drift: 5 },
};
const data = Array.from({ length: 61 }, (_, i) => {
  const row = { [SPEED]: i * 100 };
  MODES.forEach((m) => {
    row[m] = modeShape[m].base + modeShape[m].drift * (row[SPEED] / 6000);
  });
  return row;
});

// Plot: reads only data and the constants above
const speeds = data.map((d) => d[SPEED]);
const speedMax = Math.max(...speeds);
const N = data.length;
// Imprint positions 1-4 and 6; position 5 is the reserved semantic red
const modeColors = [0, 1, 2, 3, 5].map((i) => t.palette[i]);
const modes = MODES.map((name, k) => ({
  name,
  color: modeColors[k % modeColors.length],
  freq: data.map((d) => d[name]),
}));

// Engine order excitation lines: straight lines from the origin, slope =
// order / 60 (RPM -> Hz).
const orders = ORDERS.map((order) => ({
  name: `${order}x`,
  freq: speeds.map((s) => (order * s) / 60),
}));

// Critical speeds: RPM where an engine order line crosses a natural
// frequency curve, found by scanning for a sign change and interpolating.
const criticalSpeeds = [];
orders.forEach((order) => {
  modes.forEach((mode) => {
    for (let i = 1; i < N; i++) {
      const prevDiff = order.freq[i - 1] - mode.freq[i - 1];
      const currDiff = order.freq[i] - mode.freq[i];
      if (prevDiff === 0 || prevDiff * currDiff < 0) {
        const frac = prevDiff === 0 ? 0 : prevDiff / (prevDiff - currDiff);
        const s = speeds[i - 1] + frac * (speeds[i] - speeds[i - 1]);
        const f = order.freq[i - 1] + frac * (order.freq[i] - order.freq[i - 1]);
        criticalSpeeds.push([s, f]);
      }
    }
  });
});
const zoneW = speedMax / 60;
const zoneH = Math.max(...modes.flatMap((m) => m.freq)) / 22.5;

// --- Init --------------------------------------------------------------------
const chart = echarts.init(document.getElementById("container"));

// --- Option --------------------------------------------------------------------
chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "campbell-basic · javascript · echarts · anyplot.ai",
    left: "center",
    top: 20,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
  },
  grid: { left: 90, right: 90, top: 110, bottom: 150, containLabel: true },
  legend: {
    bottom: 10,
    type: "scroll",
    textStyle: { color: t.inkSoft, fontSize: 14 },
    itemWidth: 24,
    itemHeight: 12,
    // Bare line glyphs: solid for modes, dashed for engine orders (a bare
    // moveTo pair pins the icon's box to its full height)
    data: [
      ...modes.map((m) => ({ name: m.name, icon: "path://M0,5H24V7H0Z M0,0M24,12" })),
      ...orders.map((o) => ({ name: o.name, icon: "path://M0,5H6V7H0Z M9,5H15V7H9Z M18,5H24V7H18Z M0,0M24,12", itemStyle: { opacity: 0.55 } })),
      { name: CRITICAL_SPEEDS, icon: "diamond" },
    ],
  },
  xAxis: {
    type: "value",
    name: SPEED,
    nameLocation: "middle",
    nameGap: 40,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    min: 0,
    max: speedMax,
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    name: FREQUENCY,
    nameLocation: "middle",
    nameGap: 55,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    min: 0,
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: [
    ...modes.map((mode) => ({
      name: mode.name,
      type: "line",
      data: speeds.map((s, i) => [s, mode.freq[i]]),
      symbol: "none",
      smooth: 0.2,
      lineStyle: { width: 3.5, color: mode.color },
      itemStyle: { color: mode.color },
    })),
    ...orders.map((order) => ({
      name: order.name, // ENGINE_ORDER family: "1x", "2x", ...
      type: "line",
      data: speeds.map((s, i) => [s, order.freq[i]]),
      symbol: "none",
      lineStyle: { width: 2, type: "dashed", color: t.ink, opacity: 0.55 },
      itemStyle: { color: t.ink },
      endLabel: {
        show: true,
        formatter: "{a}",
        color: t.ink,
        fontSize: 14,
      },
    })),
    {
      name: CRITICAL_SPEEDS,
      type: "scatter",
      data: criticalSpeeds,
      symbol: "diamond",
      symbolSize: 18,
      itemStyle: {
        color: t.amber,
        borderColor: t.ink,
        borderWidth: 1.5,
      },
      z: 10,
      // Light resonance-zone shading around each intersection — showcases
      // markArea while reinforcing the diamond markers as the focal points.
      markArea: {
        silent: true,
        itemStyle: { color: t.amber, opacity: 0.12 },
        data: criticalSpeeds.map(([s, f]) => [
          { xAxis: s - zoneW, yAxis: f - zoneH },
          { xAxis: s + zoneW, yAxis: f + zoneH },
        ]),
      },
    },
  ],
});
