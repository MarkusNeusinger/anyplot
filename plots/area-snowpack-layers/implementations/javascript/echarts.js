// anyplot.ai
// area-snowpack-layers: Snowpack Layer Evolution over a Winter by Grain Type
// Library: echarts 6.1.0 | JavaScript 22.24.0
// Quality: pending | Created: 2026-12-25
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Constants: grain types by the international convention, mapped onto the Imprint palette
const GRAIN_STYLE = {
  "New snow": { code: "PP", color: t.palette[0] },
  "Rounded grains": { code: "RG", color: t.palette[3] },
  "Faceted crystals": { code: "FC", color: t.palette[5] },
  "Depth hoar": { code: "DH", color: t.palette[2] },
  "Surface hoar": { code: "SH", color: t.palette[1] },
  "Melt forms": { code: "MF", color: t.palette[4] },
};
const WEAK_LAYER = "Surface hoar";
const DAY_MS = 86400000;

// Columns: set these to your data's column names
const DATE = "Date"; // role: date
const LAYER = "Layer"; // role: layer
const BOTTOM = "Layer bottom (cm)"; // role: layer_bottom_cm
const TOP = "Layer top (cm)"; // role: layer_top_cm
const GRAIN = "Grain type"; // role: grain_type

// Data: replace this block with your own records, one object per layer and date
// A small snowpack model: each layer keeps its mass (kg/m²) and settles to a higher density
// (kg/m³), so its thickness is mass / density; spring melt removes mass from the top.
const data = (() => {
  let seed = 11;
  const rand = () => (seed = (seed * 1664525 + 1013904223) >>> 0) / 4294967296;
  const season = Date.UTC(2024, 10, 1);
  // [day after 1 Nov 2024, water equivalent in kg/m²]; a negative amount is a surface hoar night
  const falls = new Map([
    [17, 16], [25, 12], [34, 24], [43, 14], [51, 34], [59, 20], [68, -2.2], [72, 46], [80, 26],
    [91, 40], [100, 22], [109, 48], [118, 20], [127, 34], [136, 26], [152, 18], [166, 14],
  ]);
  const meltStart = 145;
  const layers = [];
  const rows = [];
  let nextId = 0;
  for (let day = 0; day < 212; day++) {
    // settling: compaction is fast in fresh snow and grows with the load above
    let load = 0;
    for (let i = layers.length - 1; i >= 0; i--) {
      const L = layers[i];
      const rhoMax = L.grain === "Surface hoar" ? 220 : day >= meltStart ? 500 : 430;
      L.rho += (rhoMax - L.rho) * (0.07 / (1 + L.age / 3) + 0.00006 * load);
      load += L.mass;
      L.age += 1;
    }
    // spring melt from the surface down
    if (day >= meltStart) {
      let melt = 2.5 + 0.26 * (day - meltStart) + 2 * rand();
      while (melt > 0 && layers.length) {
        const top = layers[layers.length - 1];
        const used = Math.min(melt, top.mass);
        top.mass -= used;
        melt -= used;
        if (top.mass < 0.05) layers.pop();
      }
    }
    // metamorphism: rounding, faceting in the shallow early pack, wetting in spring
    const height = layers.reduce((s, L) => s + (100 * L.mass) / L.rho, 0);
    let base = 0;
    for (const L of layers) {
      const thick = (100 * L.mass) / L.rho;
      const depth = height - base - thick;
      if (day >= meltStart && depth < 18 + 3.2 * (day - meltStart)) L.grain = "Melt forms";
      else if (L.grain !== "Surface hoar" && L.grain !== "Melt forms") {
        if (height < 55 && base + thick < 30) L.gradient += 1;
        if (L.gradient >= 26) L.grain = "Depth hoar";
        else if (L.gradient >= 9) L.grain = "Faceted crystals";
        else if (L.grain === "New snow" && L.age >= 5 + 4 * rand()) L.grain = "Rounded grains";
      }
      base += thick;
    }
    // fresh snow or a surface hoar night adds a layer on top
    if (falls.has(day)) {
      const amount = falls.get(day);
      nextId += 1;
      layers.push(
        amount < 0
          ? { id: nextId, mass: -amount, rho: 110, age: 0, gradient: 0, grain: "Surface hoar" }
          : { id: nextId, mass: amount, rho: 75 + 30 * rand(), age: 0, gradient: 0, grain: "New snow" },
      );
    }
    // one row per layer and date, stacked from the ground in order of formation
    let bottom = 0;
    const iso = new Date(season + day * DAY_MS).toISOString().slice(0, 10);
    for (const L of layers) {
      const top = bottom + (100 * L.mass) / L.rho;
      rows.push({ [DATE]: iso, [LAYER]: L.id, [BOTTOM]: Math.round(bottom * 10) / 10, [TOP]: Math.round(top * 10) / 10, [GRAIN]: L.grain });
      bottom = top;
    }
  }
  return rows;
})();

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[DATE] != null && d[LAYER] != null);
const dates = [...new Set(rows.map((d) => d[DATE]))].sort();
const times = dates.map((s) => new Date(s).getTime());
const byKey = new Map(rows.map((d) => [`${d[LAYER]}|${d[DATE]}`, d]));
const layerIds = [...new Set(rows.map((d) => d[LAYER]))].sort((a, b) => Number(a) - Number(b));
const seen = [...new Set(rows.map((d) => d[GRAIN]).filter((g) => g != null))];
const grains = [...Object.keys(GRAIN_STYLE).filter((g) => seen.includes(g)), ...seen.filter((g) => !(g in GRAIN_STYLE))];
const fallback = t.palette.filter((c) => !Object.values(GRAIN_STYLE).some((s) => s.color === c));
const colorOf = (g) => GRAIN_STYLE[g]?.color ?? fallback[grains.filter((x) => !(x in GRAIN_STYLE)).indexOf(g)];

// One step area per run of a layer in one grain type, filled from its top edge to the ground and
// painted from the highest layer down, so a band shows between its edges without a seam
const holdUntil = new Map(times.map((x, i) => [x, times[i + 1] ?? x]));
const runs = [];
for (const id of layerIds.slice().reverse()) {
  let run = null;
  dates.forEach((s, i) => {
    const d = byKey.get(`${id}|${s}`);
    if (!d || d[TOP] == null) { run = null; return; }
    if (!run || run.grain !== d[GRAIN]) runs.push((run = { grain: d[GRAIN], points: [] }));
    run.points.push([times[i], d[TOP]]);
    run.end = [holdUntil.get(times[i]), d[TOP]];
  });
}
const bandSeries = runs.map((run) => ({
  type: "line",
  name: run.grain,
  step: "end",
  symbol: "none",
  silent: true,
  lineStyle: { width: 0 },
  areaStyle: { color: colorOf(run.grain), opacity: 1 },
  itemStyle: { color: colorOf(run.grain) },
  data: [...run.points, run.end],
}));
// one continuous faint page-colored line wherever two layers of one grain type lie on each other
const edgeSeries = layerIds.slice(0, -1).map((id) => {
  const points = [];
  dates.forEach((s, i) => {
    const d = byKey.get(`${id}|${s}`);
    const above = d && rows.some((u) => u[DATE] === s && u[BOTTOM] === d[TOP] && u[LAYER] !== id && u[GRAIN] === d[GRAIN]);
    const x = times[i];
    if (above) points.push([x, d[TOP]], [holdUntil.get(x), d[TOP]]);
    else if (points.length && points[points.length - 1][1] != null) points.push([x, null]);
  });
  return {
    type: "line",
    name: "Layer edge",
    symbol: "none",
    silent: true,
    z: 3,
    lineStyle: { color: t.pageBg, width: 0.8, opacity: 0.5 },
    data: points,
  };
});

// Snow height: the top of the highest layer on each date, rising and falling with vertical edges
const heights = dates.map((s) => Math.max(0, ...rows.filter((d) => d[DATE] === s && d[TOP] != null).map((d) => d[TOP])));
const maxHeight = Math.max(...heights);
const outline = [[times[0], 0], ...times.map((x, i) => [x, heights[i]]), [times[times.length - 1], 0]];

// Weak layer: the first surface hoar layer that a later layer buries
const fmtDay = (x) => new Date(x).toLocaleDateString("en-GB", { day: "numeric", month: "short", timeZone: "UTC" });
const weakIds = layerIds.filter((id) => rows.some((d) => d[LAYER] === id && d[GRAIN] === WEAK_LAYER));
const weak = weakIds
  .map((id) => {
    const life = dates.filter((s) => byKey.get(`${id}|${s}`)?.[GRAIN] === WEAK_LAYER);
    const buried = life.findIndex((s) => rows.some((d) => d[DATE] === s && Number(d[LAYER]) > Number(id)));
    return { id, life, buried };
  })
  .find((w) => w.buried >= 0);
const weakSeries = [];
if (weak) {
  const anchor = weak.life[weak.buried + Math.round((weak.life.length - weak.buried) * 0.3)];
  const band = byKey.get(`${weak.id}|${anchor}`);
  const step = DAY_MS * 0.5;
  const endX = new Date(anchor).getTime() + step;
  weakSeries.push({
    type: "line",
    name: "weak layer label",
    silent: true,
    symbol: "circle",
    symbolSize: 7,
    showAllSymbol: true,
    labelLayout: { hideOverlap: false },
    lineStyle: { color: t.ink, width: 1.5 },
    itemStyle: { color: t.ink, borderColor: t.pageBg, borderWidth: 1.5 },
    z: 5,
    label: { show: false },
    data: [
      {
        value: [endX, maxHeight * 1.1],
        symbolSize: 0,
        label: {
          show: true,
          position: "top",
          distance: 6,
          formatter: `${WEAK_LAYER}, buried ${fmtDay(new Date(weak.life[weak.buried]).getTime())}`,
          color: t.ink,
          fontSize: 16,
          fontWeight: 500,
        },
      },
      { value: [endX, (band[BOTTOM] + band[TOP]) / 2], symbol: "circle" },
    ],
  });
}

const first = new Date(times[0]);
const last = new Date(times[times.length - 1]);
const title = `Kalchstein Pass, 1,920 m · winter ${first.getUTCFullYear()}/${String(last.getUTCFullYear()).slice(2)} · area-snowpack-layers · javascript · echarts · anyplot.ai`;
const axisCommon = {
  nameTextStyle: { color: t.ink, fontSize: 16 },
  axisLabel: { color: t.inkSoft, fontSize: 14 },
  axisLine: { lineStyle: { color: t.inkSoft } },
  axisTick: { show: false },
};

const chart = echarts.init(document.getElementById("container"));
chart.setOption({
  animation: false,
  useUTC: true,
  backgroundColor: "transparent",
  textStyle: { color: t.inkSoft },
  title: {
    text: title,
    left: "center",
    top: 18,
    textStyle: { color: t.ink, fontSize: Math.max(16, Math.round(22 * Math.min(1, 67 / title.length))), fontWeight: 600 },
  },
  legend: {
    top: 58,
    left: "center",
    data: [...grains, "Snow height"],
    formatter: (g) => (GRAIN_STYLE[g] ? `${g} (${GRAIN_STYLE[g].code})` : g),
    itemWidth: 26,
    itemHeight: 14,
    itemGap: 26,
    textStyle: { color: t.ink, fontSize: 16 },
    selectedMode: false,
  },
  grid: { left: 90, right: 50, top: 115, bottom: 75 },
  xAxis: {
    ...axisCommon,
    type: "time",
    name: DATE,
    nameLocation: "middle",
    nameGap: 40,
    min: Date.UTC(first.getUTCFullYear(), first.getUTCMonth(), 1),
    max: Date.UTC(last.getUTCFullYear(), last.getUTCMonth() + 1, 1),
    minInterval: 28 * DAY_MS,
    maxInterval: 31 * DAY_MS,
    axisLabel: { ...axisCommon.axisLabel, formatter: (v) => new Date(v).toLocaleDateString("en-GB", { month: "short", timeZone: "UTC" }) },
    splitLine: { show: true, lineStyle: { color: t.grid } },
  },
  yAxis: {
    ...axisCommon,
    type: "value",
    name: "Height above ground (cm)",
    nameLocation: "middle",
    nameGap: 58,
    min: 0,
    max: Math.ceil((maxHeight * 1.22) / 20) * 20,
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: [
    ...bandSeries,
    ...edgeSeries,
    {
      type: "line",
      name: "Snow height",
      step: "end",
      symbol: "none",
      silent: true,
      z: 4,
      lineStyle: { color: t.ink, width: 2.5 },
      itemStyle: { color: t.ink },
      data: outline,
    },
    ...weakSeries,
  ],
});
