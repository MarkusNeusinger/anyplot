// anyplot.ai
// line-stress-strain: Engineering Stress-Strain Curve
// Library: echarts 6.1.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-08-24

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

// Piecewise curve: `knots` are [strain, stress] control points and `segments[i]`
// describes the leg between knots[i] and knots[i+1]: point count, whether to ease
// the stress (smoothstep, for a rounded knee, plateau or necking) or keep it linear
// (Hooke's law), and the noise amplitude in MPa.
function buildCurve(material, knots, segments, rand) {
  const rows = [];
  for (let s = 0; s < segments.length; s++) {
    const [x0, y0] = knots[s];
    const [x1, y1] = knots[s + 1];
    const { n, eased, noise } = segments[s];
    for (let i = s === 0 ? 0 : 1; i <= n; i++) {
      const tt = i / n;
      const et = eased ? tt * tt * (3 - 2 * tt) : tt;
      let stress = y0 + (y1 - y0) * et;
      if (noise) stress += (rand() - 0.5) * noise;
      rows.push({
        [MATERIAL]: material,
        [STRAIN]: Number((x0 + (x1 - x0) * tt).toFixed(7)),
        [STRESS]: Number(stress.toFixed(1)),
      });
    }
  }
  return rows;
}

// Data: replace this block with your own records, one object per row
const rand = makeLcg(42);
const data = [
  // Mild steel: sharp yield point, Luders plateau, hardening, necking
  ...buildCurve(
    "Mild steel",
    [[0, 0], [0.00125, 250], [0.02, 251], [0.2, 400], [0.27, 322]],
    [
      { n: 20, eased: false, noise: 0 }, // elastic
      { n: 25, eased: false, noise: 2.5 }, // Luders plateau
      { n: 90, eased: true, noise: 2.5 }, // strain hardening
      { n: 45, eased: true, noise: 2 }, // necking to fracture
    ],
    rand,
  ),
  // Aluminum alloy: gradual rounded knee, lower ductility
  ...buildCurve(
    "Aluminum alloy",
    [[0, 0], [0.0038, 266], [0.1, 310], [0.135, 296]],
    [
      { n: 15, eased: false, noise: 0 }, // elastic
      { n: 90, eased: true, noise: 1 }, // rounded knee into hardening
      { n: 30, eased: true, noise: 1 }, // necking to fracture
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
const yieldPoint = ref.find(([e, s]) => modulus * (e - OFFSET) >= s); // offset line meets the curve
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
  symbol: "circle",
  symbolSize: 4,
  itemStyle: { color: t.pageBg, borderColor: t.pageBg },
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
