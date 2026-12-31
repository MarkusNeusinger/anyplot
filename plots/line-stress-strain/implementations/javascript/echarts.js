// anyplot.ai
// line-stress-strain: Engineering Stress-Strain Curve
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const MATERIAL = "Material"; // series name, not a spec column
const STRAIN = "Engineering Strain (mm/mm)"; // role: strain
const STRESS = "Engineering Stress (MPa)"; // role: stress_mpa

// Seeded generator: a fixed-seed LCG, the browser has no seeded RNG
function makeLcg(seed) {
  let state = seed >>> 0;
  return function () {
    state = (1664525 * state + 1013904223) >>> 0;
    return state / 4294967296;
  };
}

// Piecewise curve: each segment samples `n` strains from x[0] to x[1] and takes the
// stress from y(strain); only the yield plateau carries scatter (`noise`, in MPa).
function buildCurve(material, segments, rand) {
  const rows = [];
  segments.forEach(({ x, n, y, noise }, s) => {
    for (let i = s === 0 ? 0 : 1; i <= n; i++) {
      const strain = x[0] + ((x[1] - x[0]) * i) / n;
      const stress = y(strain) + (noise ? (rand() - 0.5) * noise : 0);
      rows.push({
        [MATERIAL]: material,
        [STRAIN]: Number(strain.toFixed(7)),
        [STRESS]: Number(stress.toFixed(1)),
      });
    }
  });
  return rows;
}

// Aluminum knee: leaves its 70 GPa line at 165 MPa, rounds over to 310 MPa at 0.10
const AL_YIELD_STRAIN = 165 / 70000;
const AL_KNEE_M = 1.38;
const AL_KNEE_K = 350;
const alTail = (1 + AL_KNEE_K * (0.1 - AL_YIELD_STRAIN)) ** -AL_KNEE_M;
const alKnee = (x) =>
  310 - (145 * ((1 + AL_KNEE_K * (x - AL_YIELD_STRAIN)) ** -AL_KNEE_M - alTail)) / (1 - alTail);

// Data: replace this block with your own records, one object per row
const rand = makeLcg(42);
const data = [
  // Mild steel: 200 GPa to 250 MPa, Luders plateau, hardening to the 410 MPa UTS, necking
  ...buildCurve(
    "Mild steel",
    [
      { x: [0, 0.00125], n: 20, y: (x) => 200000 * x }, // elastic
      { x: [0.00125, 0.02], n: 25, y: (x) => 250 + (x - 0.00125) / 0.01875, noise: 2.5 }, // Luders plateau
      { x: [0.02, 0.2], n: 90, y: (x) => 251 + 159 * (1 - Math.max(0, 1 - (x - 0.02) / 0.18) ** 2.48) }, // strain hardening
      { x: [0.2, 0.27], n: 45, y: (x) => 410 - 85 * ((x - 0.2) / 0.07) ** 2 }, // necking to fracture
    ],
    rand,
  ),
  // Aluminum alloy: 70 GPa, gradual rounded knee, lower ductility
  ...buildCurve(
    "Aluminum alloy",
    [
      { x: [0, AL_YIELD_STRAIN], n: 15, y: (x) => 70000 * x }, // elastic
      { x: [AL_YIELD_STRAIN, 0.012], n: 60, y: alKnee }, // rounded knee
      { x: [0.012, 0.1], n: 60, y: alKnee }, // levels off at the UTS
      { x: [0.1, 0.135], n: 30, y: (x) => 310 - 20 * ((x - 0.1) / 0.035) ** 2 }, // necking to fracture
    ],
    rand,
  ),
];

// Plot: reads only data and the constants above
const materials = [...new Set(data.map((d) => d[MATERIAL] ?? "Series"))];
const curves = materials.map((m) =>
  data.filter((d) => (d[MATERIAL] ?? "Series") === m && d[STRAIN] != null && d[STRESS] != null).map((d) => [d[STRAIN], d[STRESS]]),
);
const allStrain = data.map((d) => d[STRAIN]).filter((v) => v != null);
const allStress = data.map((d) => d[STRESS]).filter((v) => v != null);
const maxStrain = Math.max(...allStrain);
const maxStress = Math.max(...allStress);

// Annotations follow the first material (the reference curve)
const ref = curves[0];
const modulus = ref[1][1] / ref[1][0]; // slope of the first elastic leg, MPa per unit strain
const OFFSET = 0.002;
const offsetGap = ([e, s]) => modulus * (e - OFFSET) - s;
const found = ref.findIndex((p) => offsetGap(p) >= 0); // first sample past the offset line
const hit = Math.min(Math.max(found, 1), ref.length - 1); // stays valid when the line never meets the curve
const w = found < 1 ? 0 : -offsetGap(ref[hit - 1]) / (offsetGap(ref[hit]) - offsetGap(ref[hit - 1]));
const yieldPoint = [0, 1].map((k) => ref[hit - 1][k] + w * (ref[hit][k] - ref[hit - 1][k])); // offset line meets the curve
const utsPoint = ref.reduce((best, p) => (p[1] > best[1] ? p : best), ref[0]);
const fracturePoint = ref[ref.length - 1];
const offsetEnd = yieldPoint[0] + 0.004 * maxStrain;
const offsetLine = [
  [OFFSET, 0],
  [offsetEnd, modulus * (offsetEnd - OFFSET)],
];

const regionY = maxStress * 1.11;
const hiddenPoint = (name, x, y, text, fontSize, extra = {}) => ({
  name,
  coord: [x, y],
  symbolSize: 0,
  label: { show: true, formatter: text, color: t.inkSoft, fontSize, position: "top", ...extra },
});

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "line-stress-strain · javascript · echarts · anyplot.ai",
    left: "center",
    top: 24,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
  },
  legend: {
    data: materials,
    top: 66,
    right: 70,
    textStyle: { color: t.inkSoft, fontSize: 15 },
    itemWidth: 24,
    itemHeight: 3,
  },
  grid: { left: 120, right: 170, top: 150, bottom: 110 },
  xAxis: {
    type: "value",
    name: STRAIN,
    nameLocation: "middle",
    nameGap: 44,
    min: 0,
    max: Math.ceil((maxStrain * 1.1) * 20) / 20,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    name: STRESS,
    nameLocation: "middle",
    nameGap: 68,
    min: 0,
    max: Math.ceil((maxStress * 1.2) / 20) * 20,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { show: false },
    axisTick: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: [
    {
      name: "0.2% Offset",
      type: "line",
      data: offsetLine,
      showSymbol: false,
      silent: true,
      lineStyle: { color: t.inkSoft, width: 2, type: "dashed" },
      z: 2,
    },
    ...materials.map((m, i) => ({
      name: m,
      type: "line",
      data: curves[i],
      showSymbol: false,
      smooth: false,
      itemStyle: { color: t.palette[i] },
      lineStyle: { color: t.palette[i], width: 3.5 - 0.5 * i },
      z: 3 - 2 * i,
      ...(i === 0 && {
        markPoint: {
          symbolSize: 16,
          itemStyle: { color: t.ink, borderColor: t.pageBg, borderWidth: 2 },
          label: { color: t.ink, fontSize: 14, fontWeight: 500 },
          data: [
            {
              name: "Yield",
              coord: yieldPoint,
              symbol: "circle",
              label: {
                formatter: `Yield ≈ ${Math.round(yieldPoint[1])} MPa\n(0.2% offset)`,
                position: [28, 44],
              },
            },
            {
              name: "UTS",
              coord: utsPoint,
              symbol: "circle",
              label: { formatter: `UTS ≈ ${Math.round(utsPoint[1])} MPa`, position: "top", distance: 10 },
            },
            {
              name: "Fracture",
              coord: fracturePoint,
              symbol: "diamond",
              symbolSize: 15,
              label: { formatter: "Fracture", position: "right", distance: 12 },
            },
            hiddenPoint("Modulus label", 0.089 * maxStrain, 0.85 * utsPoint[1], `E ≈ ${Math.round(modulus / 1000)} GPa`, 14, {
              fontStyle: "italic",
            }),
            hiddenPoint("Elastic phase", 0.056 * maxStrain, regionY, "Elastic", 15, { fontWeight: 500 }),
            hiddenPoint("Hardening phase", 0.37 * maxStrain, regionY, "Strain hardening", 15, { fontWeight: 500 }),
            hiddenPoint("Necking phase", 0.87 * maxStrain, regionY, "Necking", 15, { fontWeight: 500 }),
          ],
        },
      }),
    })),
  ],
});
