// anyplot.ai
// skewt-logp-atmospheric: Skew-T Log-P Atmospheric Diagram
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Constants
// ECharts has no native skew coordinate system. The pressure axis uses a real
// log/inverse yAxis (correct log-spaced geometry for free); the 45-degree
// temperature skew is applied manually in pixel space inside each custom
// series' renderItem: for a point at pixel height yPix, the x pixel is
// shifted right by SKEW * (bottomPixelY - yPix), so the shift is zero at the
// surface and grows linearly with height (SKEW = 1 gives exactly 45deg).
const SKEW = 1;
const P_BOTTOM = 1000;
const P_TOP = 100;
const X_MIN = -40;
const X_MAX = 45;

// Thermodynamics helpers (Bolton 1980 approximations)
function satVaporPressure(tempC) {
  return 6.112 * Math.exp((17.67 * tempC) / (tempC + 243.5)); // hPa
}
function satMixingRatio(tempC, pressureHpa) {
  const es = satVaporPressure(tempC);
  return (622 * es) / (pressureHpa - es); // g/kg
}
function tempFromVaporPressure(es) {
  const logTerm = Math.log(es / 6.112);
  return (243.5 * logTerm) / (17.67 - logTerm); // Celsius
}
function dryAdiabatTemp(thetaK, pressureHpa) {
  return thetaK * Math.pow(pressureHpa / 1000, 0.286) - 273.15;
}
function moistAdiabatCurve(startTempC, pressures) {
  const Rd = 287.0;
  const Cp = 1004.0;
  const Lv = 2.501e6;
  const eps = 0.622;
  const points = [[startTempC, P_BOTTOM]];
  let tempK = startTempC + 273.15;
  let pressure = P_BOTTOM;
  for (let i = 1; i < pressures.length; i++) {
    const targetPressure = pressures[i];
    const substeps = 8;
    const dP = (targetPressure - pressure) / substeps;
    for (let s = 0; s < substeps; s++) {
      const tempC = tempK - 273.15;
      const ws = satMixingRatio(tempC, pressure) / 1000; // kg/kg
      const numerator = Rd * tempK + Lv * ws;
      const denominator = pressure * (Cp + (Lv * Lv * ws * eps) / (Rd * tempK * tempK));
      tempK += (numerator / denominator) * dP;
      pressure += dP;
    }
    points.push([tempK - 273.15, targetPressure]);
  }
  return points;
}

// Reference-line families of the diagram (true for any sounding)
const isotherms = [];
for (let tempC = -100; tempC <= 50; tempC += 10) {
  isotherms.push([
    [tempC, P_BOTTOM],
    [tempC, P_TOP],
  ]);
}

const dryAdiabatPressures = [1000, 900, 800, 700, 600, 500, 400, 300, 200, 100];
const dryAdiabats = [];
for (let thetaC = -30; thetaC <= 100; thetaC += 10) {
  const thetaK = thetaC + 273.15;
  dryAdiabats.push(dryAdiabatPressures.map((p) => [dryAdiabatTemp(thetaK, p), p]));
}

const moistAdiabatPressures = [1000, 900, 800, 700, 600, 500, 400, 300, 200, 100];
const moistAdiabats = [];
for (let startTempC = -20; startTempC <= 30; startTempC += 5) {
  moistAdiabats.push(moistAdiabatCurve(startTempC, moistAdiabatPressures));
}

const mixingRatioPressures = [1000, 900, 800, 700, 600, 500, 400];
const mixingRatios = [];
for (const w of [1, 2, 4, 7, 10, 16, 24, 32]) {
  mixingRatios.push(
    mixingRatioPressures.map((p) => {
      const es = (w * p) / (622 + w);
      return [tempFromVaporPressure(es), p];
    })
  );
}

const pressureGridLevels = [1000, 850, 700, 500, 400, 300, 250, 200, 150, 100];
const WIND_LANE_T = X_MAX + 4;
const BARB_SHAFT_LEN = 56;
const BARB_TICK_LEN = 14;
const BARB_TICK_GAP = 9; // spacing between neighbouring feathers and the bare shaft after a flag
const BARB_COUNT = 8; // wind barbs drawn along the right edge

// Columns: set these to your data's column names
const PRESSURE = "Pressure (hPa)"; // role: pressure
const TEMPERATURE = "Temperature (°C)"; // role: temperature
const DEWPOINT = "Dewpoint (°C)"; // role: dewpoint
const WIND_SPEED = "Wind speed (kt)"; // role: wind_speed
const WIND_DIRECTION = "Wind direction (°)"; // role: wind_direction

// Data: replace this block with your own records, one object per row
// A deterministic synthetic radiosonde profile: surface-based boundary layer,
// a shallow inversion near 850 hPa, near-moist-adiabatic cooling through the
// mid-troposphere into a cold, dry stratospheric layer above the tropopause.
const sounding = [
  [1000, 18.0, 14.5, 8, 190],
  [975, 16.4, 13.0, 10, 200],
  [950, 14.8, 11.6, 12, 205],
  [925, 13.1, 9.8, 15, 210],
  [900, 11.3, 7.5, 17, 215],
  [875, 9.6, 4.2, 19, 220],
  [850, 9.8, -1.5, 22, 225],
  [800, 6.9, -3.8, 25, 230],
  [750, 3.4, -6.9, 28, 235],
  [700, 0.8, -10.4, 32, 240],
  [650, -3.1, -15.8, 36, 245],
  [600, -7.8, -20.6, 40, 250],
  [550, -12.9, -25.9, 45, 255],
  [500, -18.6, -31.8, 50, 260],
  [450, -25.1, -38.4, 55, 265],
  [400, -32.4, -45.9, 62, 270],
  [350, -40.6, -53.2, 68, 275],
  [300, -49.9, -60.4, 74, 280],
  [250, -56.3, -64.8, 70, 285],
  [200, -56.8, -66.1, 60, 290],
  [150, -58.9, -68.5, 45, 295],
  [100, -60.2, -70.9, 35, 300],
];
const data = sounding.map(([p, tmp, dew, speed, dir]) => ({
  [PRESSURE]: p,
  [TEMPERATURE]: tmp,
  [DEWPOINT]: dew,
  [WIND_SPEED]: speed,
  [WIND_DIRECTION]: dir,
}));

// Plot: reads only data and the constants above
const temperaturePoints = data.filter((d) => d[TEMPERATURE] != null).map((d) => [d[TEMPERATURE], d[PRESSURE]]);
const dewpointPoints = data.filter((d) => d[DEWPOINT] != null).map((d) => [d[DEWPOINT], d[PRESSURE]]);
const windRows = data.filter((d) => d[WIND_SPEED] != null && d[WIND_DIRECTION] != null);
const barbStep = Math.max(1, Math.round(windRows.length / BARB_COUNT));
const barbRows = windRows.filter((_, i) => i % barbStep === 0);

function skewPoint(api, tempC, pressureHpa, bottomPixelY) {
  const coord = api.coord([tempC, pressureHpa]);
  const shift = SKEW * (bottomPixelY - coord[1]);
  return [coord[0] + shift, coord[1]];
}
function makeLineFamilyRenderer(lines, style) {
  return function renderItem(params, api) {
    const bottomPixelY = api.coord([0, P_BOTTOM])[1];
    const points = lines[params.dataIndex].map((pt) => skewPoint(api, pt[0], pt[1], bottomPixelY));
    const isFreezing = lines[params.dataIndex][0][0] === 0 && lines[params.dataIndex][1][0] === 0;
    return {
      type: "polyline",
      shape: { points },
      style: isFreezing ? { ...style, stroke: t.inkSoft, lineWidth: 2, opacity: 0.7 } : style,
    };
  };
}
function makeProfileRenderer(style) {
  return function renderItem(params, api) {
    const bottomPixelY = api.coord([0, P_BOTTOM])[1];
    const [cx, cy] = skewPoint(api, api.value(0), api.value(1), bottomPixelY);
    // Invisible hover target at this level, so the tooltip can read the sounding
    const children = [{ type: "circle", shape: { cx, cy, r: 12 }, style: { fill: "rgba(0,0,0,0.01)" } }];
    if (params.dataIndex === 0) {
      const points = [];
      for (let i = 0; i < params.dataInsideLength; i++) {
        points.push(skewPoint(api, api.value(0, i), api.value(1, i), bottomPixelY));
      }
      children.push({ type: "polyline", shape: { points }, style, silent: true });
    }
    return { type: "group", children };
  };
}

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "skewt-logp-atmospheric · javascript · echarts · anyplot.ai",
    left: "center",
    top: 16,
    textStyle: { color: t.ink, fontSize: 22 },
  },
  legend: {
    top: 56,
    left: "center",
    orient: "horizontal",
    itemGap: 28,
    itemWidth: 22,
    itemHeight: 3,
    selectedMode: false,
    textStyle: { color: t.ink, fontSize: 14 },
    data: [
      { name: "Temperature", icon: "path://M0,0h22v3h-22z", itemStyle: { color: t.palette[0] } },
      { name: "Dewpoint", icon: "path://M0,0h10v3h-10z M16,0h6v3h-6z", itemStyle: { color: t.palette[1] } },
      { name: "Isotherm", icon: "path://M0,0h22v3h-22z", itemStyle: { color: t.inkSoft } },
      { name: "Dry adiabat", icon: "path://M0,0h8v3h-8z M13,0h8v3h-8z", itemStyle: { color: t.palette[2] } },
      { name: "Moist adiabat", icon: "path://M0,0h3v3h-3z M8,0h3v3h-3z M16,0h3v3h-3z", itemStyle: { color: t.palette[3] } },
      { name: "Mixing ratio", icon: "path://M0,0h2v3h-2z M5,0h2v3h-2z M10,0h2v3h-2z M15,0h2v3h-2z M20,0h2v3h-2z", itemStyle: { color: t.palette[4] } },
    ],
  },
  tooltip: {
    trigger: "item",
    confine: true,
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    textStyle: { color: t.ink, fontSize: 14 },
    formatter: (p) =>
      !Array.isArray(p.value) || p.value.length < 2 || p.seriesName === "Wind barbs" || p.value[0] == null || !["Temperature", "Dewpoint"].includes(p.seriesName)
        ? ""
        : `${p.seriesName}: ${p.value[0]} °C at ${p.value[1]} hPa`,
  },
  grid: { left: 90, right: 170, top: 140, bottom: 90 },
  xAxis: {
    type: "value",
    min: X_MIN,
    max: X_MAX,
    name: TEMPERATURE,
    nameLocation: "middle",
    nameGap: 36,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14, formatter: "{value}°" },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  yAxis: {
    type: "log",
    logBase: 10,
    inverse: true,
    min: P_TOP,
    max: P_BOTTOM,
    name: PRESSURE,
    nameLocation: "middle",
    nameGap: 62,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLine: { show: false },
    axisLabel: { show: false },
    axisTick: { show: false },
    minorTick: { show: false },
    splitLine: { show: false },
    minorSplitLine: { show: false },
  },
  series: [
    {
      name: "Pressure grid",
      type: "custom",
      coordinateSystem: "cartesian2d",
      xAxisIndex: 0,
      yAxisIndex: 0,
      data: pressureGridLevels,
      renderItem: (params, api) => {
        const level = pressureGridLevels[params.dataIndex];
        const left = api.coord([X_MIN, level]);
        const right = api.coord([X_MAX, level]);
        return {
          type: "group",
          silent: true,
          children: [
            {
              type: "line",
              shape: { x1: left[0], y1: left[1], x2: right[0], y2: right[1] },
              style: { stroke: t.grid, lineWidth: 1 },
            },
            {
              type: "text",
              style: {
                text: String(level),
                x: left[0] - 12,
                y: left[1],
                fill: t.inkSoft,
                fontSize: 14,
                align: "right",
                verticalAlign: "middle",
              },
            },
          ],
        };
      },
    },
    {
      name: "Isotherm",
      type: "custom",
      coordinateSystem: "cartesian2d",
      clip: true,
      data: isotherms.map((_, i) => i),
      renderItem: makeLineFamilyRenderer(isotherms, { stroke: t.grid, lineWidth: 1, fill: "none" }),
    },
    {
      name: "Dry adiabat",
      type: "custom",
      coordinateSystem: "cartesian2d",
      clip: true,
      data: dryAdiabats.map((_, i) => i),
      renderItem: makeLineFamilyRenderer(dryAdiabats, {
        stroke: t.palette[2],
        lineWidth: 1.5,
        lineDash: [8, 5],
        opacity: 0.6,
        fill: "none",
      }),
    },
    {
      name: "Moist adiabat",
      type: "custom",
      coordinateSystem: "cartesian2d",
      clip: true,
      data: moistAdiabats.map((_, i) => i),
      renderItem: makeLineFamilyRenderer(moistAdiabats, {
        stroke: t.palette[3],
        lineWidth: 1.5,
        lineDash: [3, 5],
        opacity: 0.6,
        fill: "none",
      }),
    },
    {
      name: "Mixing ratio",
      type: "custom",
      coordinateSystem: "cartesian2d",
      clip: true,
      data: mixingRatios.map((_, i) => i),
      renderItem: makeLineFamilyRenderer(mixingRatios, {
        stroke: t.palette[4],
        lineWidth: 2,
        lineDash: [2, 4],
        opacity: 0.85,
        fill: "none",
      }),
    },
    {
      name: "Dewpoint",
      type: "custom",
      coordinateSystem: "cartesian2d",
      clip: true,
      data: dewpointPoints,
      renderItem: makeProfileRenderer({ stroke: t.palette[1], lineWidth: 3, lineDash: [10, 6], fill: "none" }),
    },
    {
      name: "Temperature",
      type: "custom",
      coordinateSystem: "cartesian2d",
      clip: true,
      data: temperaturePoints,
      renderItem: makeProfileRenderer({ stroke: t.palette[0], lineWidth: 4, fill: "none" }),
    },
    {
      name: "Wind barbs",
      type: "custom",
      coordinateSystem: "cartesian2d",
      data: barbRows.map((_, i) => i),
      renderItem: (params, api) => {
        const row = barbRows[params.dataIndex];
        const anchor = api.coord([WIND_LANE_T, row[PRESSURE]]);
        const dirRad = (row[WIND_DIRECTION] * Math.PI) / 180;
        const ux = Math.sin(dirRad);
        const uy = -Math.cos(dirRad);
        const px = -uy;
        const py = ux;
        const [ax, ay] = anchor;
        const along = (step) => {
          const frac = 1 - (step * BARB_TICK_GAP) / BARB_SHAFT_LEN;
          return [ax + ux * BARB_SHAFT_LEN * frac, ay + uy * BARB_SHAFT_LEN * frac];
        };
        const children = [
          {
            type: "line",
            shape: { x1: ax, y1: ay, x2: ax + ux * BARB_SHAFT_LEN, y2: ay + uy * BARB_SHAFT_LEN },
            style: { stroke: t.ink, lineWidth: 1.5 },
          },
        ];
        let speed = Math.round(row[WIND_SPEED] / 5) * 5;
        const flags = Math.floor(speed / 50);
        speed -= flags * 50;
        const fullFeathers = Math.floor(speed / 10);
        const halfFeather = speed % 10 >= 5;
        let step = 0;
        for (let i = 0; i < flags; i++) {
          const [bx, by] = along(step);
          const [ix, iy] = along(step + 1);
          children.push({
            type: "polygon",
            shape: {
              points: [
                [bx, by],
                [ix, iy],
                [ix + px * BARB_TICK_LEN, iy + py * BARB_TICK_LEN],
              ],
            },
            style: { fill: t.ink, stroke: "none" },
          });
          step += 1;
        }
        // Bare shaft after the last flag, as wide as the gap between two feathers
        if (flags > 0 && (fullFeathers > 0 || halfFeather)) step += 1;
        for (let i = 0; i < fullFeathers + (halfFeather ? 1 : 0); i++) {
          const [bx, by] = along(step);
          const len = i < fullFeathers ? BARB_TICK_LEN : BARB_TICK_LEN / 2;
          children.push({
            type: "line",
            shape: { x1: bx, y1: by, x2: bx + px * len, y2: by + py * len },
            style: { stroke: t.ink, lineWidth: 1.5 },
          });
          step += 1;
        }
        return { type: "group", silent: true, children };
      },
    },
  ],
});
