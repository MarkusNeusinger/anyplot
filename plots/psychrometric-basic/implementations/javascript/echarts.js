// anyplot.ai
// psychrometric-basic: Psychrometric Chart for HVAC
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14
//# anyplot-orientation: landscape

// Constants
// --- Psychrometric model (ASHRAE, standard sea-level pressure) --------------
const P = 101325; // atmospheric pressure, Pa
const Pk = 101.325; // atmospheric pressure, kPa
const Ra = 0.287042; // gas constant for dry air, kJ/(kg·K)
const T_MIN = -10;
const T_MAX = 50;
const W_MAX = 30; // humidity-ratio ceiling, g/kg dry air

// Saturation vapour pressure over water (Pa), ASHRAE fit, tc in °C.
const pws = (tc) => {
  const T = tc + 273.15;
  return Math.exp(
    -5800.2206 / T +
      1.3914993 -
      0.048640239 * T +
      0.000041764768 * T * T -
      0.000000014452093 * T * T * T +
      6.5459673 * Math.log(T),
  );
};

// Humidity ratio (g/kg dry air) from a vapour partial pressure (Pa).
const wFromPw = (pw) => (1000 * 0.621945 * pw) / (P - pw);

// Saturation humidity ratio (g/kg) at a given dry-bulb temperature.
const wSat = (tc) => wFromPw(pws(tc));

// Humidity ratio (g/kg) at dry-bulb tc and relative humidity rh (0–1).
const wAtRH = (tc, rh) => wFromPw(rh * pws(tc));

// Sample a property line over the dry-bulb range, keeping only points that
// stay inside the chart and below the saturation curve.
const sample = (fromT, wOfT) => {
  const pts = [];
  for (let T = fromT; T <= T_MAX + 1e-9; T += 0.5) {
    const W = wOfT(T);
    if (W >= 0 && W <= W_MAX + 1e-6 && W <= wSat(T) + 0.05) pts.push([T, W]);
  }
  return pts;
};

// Constant relative-humidity curve (10–100 %).
const rhCurve = (rh) => sample(T_MIN, (T) => wAtRH(T, rh));

// Constant-enthalpy line (kJ/kg dry air): h = 1.006·T + W·(2501 + 1.86·T).
const enthalpyCurve = (h) =>
  sample(T_MIN, (T) => (1000 * (h - 1.006 * T)) / (2501 + 1.86 * T));

// Constant specific-volume line (m³/kg dry air).
const volumeCurve = (v) =>
  sample(
    T_MIN,
    (T) => ((v * Pk) / (Ra * (T + 273.15)) - 1) / 1.607858 * 1000,
  );

// Constant wet-bulb line (°C), starting from saturation at tw.
const wetBulbCurve = (tw) => {
  const wsw = wSat(tw) / 1000; // kg/kg at saturation
  return sample(tw, (T) => {
    const Wkg =
      ((2501 - 2.326 * tw) * wsw - 1.006 * (T - tw)) /
      (2501 + 1.86 * T - 4.186 * tw);
    return Wkg * 1000;
  });
};

// Data: named parameters and the curves computed from them
const RH_VALUES = [10, 20, 30, 40, 50, 60, 70, 80, 90, 100];
const ENTHALPY_VALUES = [20, 40, 60, 80, 100];
const WETBULB_VALUES = [5, 10, 15, 20, 25];
const VOLUME_VALUES = [0.78, 0.82, 0.86, 0.9, 0.94];
const COMFORT = { t: [20, 26], rh: [0.3, 0.6] }; // °C, relative humidity
const STATE_A = { t: 30, rh: 0.6 }; // warm, humid return air
const STATE_B = { t: 14, rh: 0.95 }; // cooled, dehumidified supply air
const data = {
  rh: RH_VALUES.map((rh) => ({ rh, points: rhCurve(rh / 100) })),
  enthalpy: ENTHALPY_VALUES.map((h) => ({ h, points: enthalpyCurve(h).reverse() })),
  wetBulb: WETBULB_VALUES.map((tw) => ({ tw, points: wetBulbCurve(tw).reverse() })),
  volume: VOLUME_VALUES.map((v) => ({ v, points: volumeCurve(v) })),
  // Upright band: vertical edges at the two temperatures, lower edge along the
  // low-RH curve, upper edge along the high-RH curve.
  comfort: (() => {
    const inRange = ([T]) => T >= COMFORT.t[0] && T <= COMFORT.t[1];
    return [
      ...rhCurve(COMFORT.rh[0]).filter(inRange),
      ...rhCurve(COMFORT.rh[1]).filter(inRange).reverse(),
    ];
  })(),
  process: [
    [STATE_A.t, wAtRH(STATE_A.t, STATE_A.rh)],
    [STATE_B.t, wAtRH(STATE_B.t, STATE_B.rh)],
  ],
};

// Plot: reads only data and the constants above
const t = window.ANYPLOT_TOKENS;
const series = [];

// Constant relative-humidity curves: saturation (100 %) is the brand-green
// boundary; the rest are blue. Every curve is labelled directly on its top end.
const rhMax = Math.max(...data.rh.map((d) => d.rh));
data.rh.forEach(({ rh, points }, i) => {
  const saturation = rh === rhMax;
  series.push({
    // Series of one family share a name, so a legend click toggles them all.
    name: saturation ? `Saturation (${rhMax}% RH)` : "Relative humidity",
    type: "line",
    data: points,
    smooth: true,
    showSymbol: false,
    z: saturation ? 6 : 3,
    itemStyle: { color: saturation ? t.palette[0] : t.palette[2] },
    lineStyle: {
      color: saturation ? t.palette[0] : t.palette[2],
      width: saturation ? 4 : 1.6,
      opacity: saturation ? 1 : 0.85,
    },
    endLabel: {
      show: true,
      formatter: `${rh}%`,
      color: saturation ? t.palette[0] : t.palette[2],
      fontSize: 13,
      fontWeight: saturation ? "bold" : "normal",
      distance: 4,
    },
  });
});

// Constant-enthalpy lines (ochre, dashed), labelled at their upper-left end.
data.enthalpy.forEach(({ h, points }, i) => {
  series.push({
    name: "Enthalpy (kJ/kg)",
    type: "line",
    data: points,
    showSymbol: false,
    z: 2,
    itemStyle: { color: t.palette[3] },
    lineStyle: { color: t.palette[3], width: 1.5, type: "dashed" },
    endLabel: {
      show: true,
      formatter: `${h}`,
      color: t.palette[3],
      fontSize: 13,
      distance: 5,
    },
  });
});

// Constant wet-bulb lines (cyan, dotted, subtle).
data.wetBulb.forEach(({ tw, points }, i) => {
  series.push({
    name: "Wet-bulb (°C)",
    type: "line",
    data: points,
    showSymbol: false,
    z: 1,
    itemStyle: { color: t.palette[5] },
    lineStyle: { color: t.palette[5], width: 1.2, type: "dotted", opacity: 0.8 },
    endLabel: {
      show: true,
      formatter: `${tw}`,
      color: t.palette[5],
      fontSize: 12,
      distance: 4,
    },
  });
});

// Constant specific-volume lines (lavender, dashed), labelled at the bottom end.
data.volume.forEach(({ v, points }, i) => {
  series.push({
    name: "Specific volume (m³/kg)",
    type: "line",
    data: points,
    showSymbol: false,
    z: 1,
    itemStyle: { color: t.palette[1] },
    lineStyle: { color: t.palette[1], width: 1.2, type: "dashed", opacity: 0.8 },
    endLabel: {
      show: true,
      formatter: `${v.toFixed(2)}`,
      color: t.palette[1],
      fontSize: 12,
      distance: 4,
    },
  });
});

// --- Comfort zone (20–26 °C, 30–60 % RH) ------------------------------------
// One custom series draws the polygon and its label, so both hide with the legend entry.
series.push({
  name: "Comfort zone",
  type: "custom",
  silent: true,
  z: 4,
  data: [data.comfort[0]],
  encode: { x: 0, y: 1 },
  itemStyle: { color: t.palette[0] },
  renderItem: (params, api) => {
    const px = data.comfort.map((pt) => api.coord(pt));
    const cx = px.reduce((s, p) => s + p[0], 0) / px.length;
    const cy = px.reduce((s, p) => s + p[1], 0) / px.length;
    return {
      type: "group",
      children: [
        {
          type: "polygon",
          shape: { points: px },
          style: { fill: t.palette[0], opacity: 0.14 },
        },
        {
          type: "text",
          style: {
            text: "Comfort\nzone",
            x: cx,
            y: cy,
            fill: t.ink,
            font: "bold 15px sans-serif",
            textAlign: "center",
            textVerticalAlign: "middle",
          },
        },
      ],
    };
  },
});

// --- Example HVAC process: cooling & dehumidification ------------------------
series.push({
  name: "Process path",
  type: "line",
  data: data.process.map((pt, i) => ({ value: pt, label: { position: i === 0 ? "right" : "left", distance: 16 } })),
  z: 7,
  symbol: "circle",
  symbolSize: 12,
  markLine: {
    silent: true,
    symbol: ["none", "arrow"],
    symbolSize: 16,
    label: { show: false },
    lineStyle: { color: t.palette[4], width: 4, type: "solid" },
    data: [[{ coord: data.process[0] }, { coord: data.process[1] }]],
  },
  lineStyle: { color: t.palette[4], width: 4 },
  itemStyle: { color: t.palette[4] },
  label: {
    show: true,
    color: t.ink,
    fontSize: 14,
    fontWeight: "bold",
    formatter: (p) =>
      p.dataIndex === 0 ? `A · ${STATE_A.t}°C / ${STATE_A.rh * 100}%` : `B · ${STATE_B.t}°C / ${STATE_B.rh * 100}%`,
  },
});

// --- Init & render ----------------------------------------------------------
const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  tooltip: {
    trigger: "item",
    formatter: (p) => (Array.isArray(p.value) ? `${p.seriesName}<br/>${p.value[0].toFixed(1)} °C, ${p.value[1].toFixed(1)} g/kg` : p.seriesName),
  },
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "psychrometric-basic · javascript · echarts · anyplot.ai",
    left: "center",
    top: 10,
    textStyle: { color: t.ink, fontSize: 22 },
  },
  legend: {
    top: 48,
    left: "center",
    textStyle: { color: t.inkSoft, fontSize: 14 },
    itemWidth: 26,
    icon: "roundRect",
    data: [
      "Saturation (100% RH)",
      "Relative humidity",
      "Enthalpy (kJ/kg)",
      "Wet-bulb (°C)",
      "Specific volume (m³/kg)",
      {
        name: "Comfort zone",
        icon: "roundRect",
        itemStyle: { color: t.palette[0], opacity: 0.25, borderColor: t.palette[0], borderWidth: 1.5 },
      },
      "Process path",
    ],
  },
  grid: { left: 80, right: 150, top: 110, bottom: 80 },
  xAxis: {
    type: "value",
    name: "Dry-bulb temperature (°C)",
    nameLocation: "middle",
    nameGap: 42,
    nameTextStyle: { color: t.ink, fontSize: 17 },
    min: T_MIN,
    max: T_MAX,
    interval: 5,
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },
  yAxis: {
    type: "value",
    position: "right",
    name: "Humidity ratio (g/kg dry air)",
    nameLocation: "middle",
    nameGap: 92,
    nameRotate: -90,
    nameTextStyle: { color: t.ink, fontSize: 17 },
    min: 0,
    max: W_MAX,
    interval: 5,
    // Margin keeps the tick labels clear of the RH end labels at the grid edge.
    axisLabel: { color: t.inkSoft, fontSize: 14, margin: 52 },
    axisLine: { show: true, onZero: false, lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series,
});
