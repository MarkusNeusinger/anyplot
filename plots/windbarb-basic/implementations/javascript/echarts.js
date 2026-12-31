// anyplot.ai
// windbarb-basic: Wind Barb Plot for Meteorological Data
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const X = "East (km)"; // role: x
const Y = "North (km)"; // role: y
const U = "Zonal wind (kt)"; // role: u
const V = "Meridional wind (kt)"; // role: v

// Data: surface wind observations around a developing low-pressure system
// (replace this block with your own records, one object per row)
const data = [0, 50, 100, 150, 200, 250, 300, 350, 400].flatMap((x) =>
  [0, 50, 100, 150, 200].map((y) => {
    // Low center sits off-grid so no station is exactly at the vortex core.
    const dx = x - 190;
    const dy = y - 115;
    const r = Math.sqrt(dx * dx + dy * dy);
    // Counterclockwise tangential flow plus inward spiral (cyclonic pattern).
    const dirX = 0.8 * (-dy / r) + 0.5 * (-dx / r);
    const dirY = 0.8 * (dx / r) + 0.5 * (-dy / r);
    const scale = (90 * Math.exp(-r / 65)) / Math.hypot(dirX, dirY);
    return { [X]: x, [Y]: y, [U]: dirX * scale, [V]: dirY * scale };
  }),
);

// Plot: wind barb rendering (staff + half/full barbs + pennants) ---------------
const STAFF_LEN = 42;
const BARB_GAP = 8;
const FULL_SPAN = 15;
const HALF_SPAN = 8;
const CALM_KT = 2.5;
// Barbs lean outward: 120° between barb and the staff toward the station.
const LEAN_ALONG = 0.5;
const LEAN_ACROSS = Math.sin(Math.PI / 3);
const PENNANT_GAP = 5;

function speedToCounts(speedKt) {
  const rounded = Math.round(speedKt / 5) * 5;
  const pennants = Math.floor(rounded / 50);
  let remainder = rounded - pennants * 50;
  const fulls = Math.floor(remainder / 10);
  remainder -= fulls * 10;
  const half = remainder >= 5;
  return { pennants, fulls, half };
}

function renderBarb(params, api) {
  const x = api.value(0);
  const y = api.value(1);
  const u = api.value(2);
  const v = api.value(3);
  const station = api.coord([x, y]);
  const speedKt = Math.hypot(u, v);

  if (speedKt < CALM_KT) {
    return {
      type: "circle",
      shape: { cx: station[0], cy: station[1], r: 5 },
      style: api.style({ fill: "none", stroke: t.palette[0], lineWidth: 2 }),
    };
  }

  // Staff points FROM which the wind blows — opposite the (u, v) vector.
  const tip = api.coord([x - u, y - v]);
  let dirX = tip[0] - station[0];
  let dirY = tip[1] - station[1];
  const dirLen = Math.hypot(dirX, dirY);
  dirX /= dirLen;
  dirY /= dirLen;
  const perpX = -dirY;
  const perpY = dirX;

  function toPixel(along, across) {
    return [
      station[0] + dirX * along + perpX * across,
      station[1] + dirY * along + perpY * across,
    ];
  }

  const { pennants, fulls, half } = speedToCounts(speedKt);
  const lineStyle = api.style({ stroke: t.palette[0], fill: "none", lineWidth: 2.5 });
  const fillStyle = api.style({ fill: t.palette[0], stroke: t.palette[0] });
  const children = [
    { type: "polyline", shape: { points: [[station[0], station[1]], toPixel(STAFF_LEN, 0)] }, style: lineStyle },
  ];

  let pos = STAFF_LEN;
  for (let i = 0; i < pennants; i++) {
    children.push({
      type: "polygon",
      shape: { points: [toPixel(pos, 0), toPixel(pos - BARB_GAP, 0), toPixel(pos - BARB_GAP / 2, FULL_SPAN)] },
      style: fillStyle,
    });
    pos -= BARB_GAP;
  }
  if (pennants > 0 && (fulls > 0 || half)) pos -= PENNANT_GAP;
  for (let i = 0; i < fulls; i++) {
    children.push({
      type: "polyline",
      shape: { points: [toPixel(pos, 0), toPixel(pos + FULL_SPAN * LEAN_ALONG, FULL_SPAN * LEAN_ACROSS)] },
      style: lineStyle,
    });
    pos -= BARB_GAP;
  }
  if (half) {
    children.push({
      type: "polyline",
      shape: { points: [toPixel(pos, 0), toPixel(pos + HALF_SPAN * LEAN_ALONG, HALF_SPAN * LEAN_ACROSS)] },
      style: lineStyle,
    });
  }

  return { type: "group", children };
}

// --- Chart --------------------------------------------------------------
const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "Cyclonic Wind Field · windbarb-basic · javascript · echarts · anyplot.ai",
    subtext: "Barb notation: half barb = 5 kt · full barb = 10 kt · pennant = 50 kt · open circle = calm",
    left: "center",
    top: 24,
    textStyle: { color: t.ink, fontSize: 20 },
    subtextStyle: { color: t.inkSoft, fontSize: 14 },
  },
  grid: { left: 100, right: 70, top: 150, bottom: 90 },
  xAxis: {
    type: "value",
    name: "Distance east of station network origin (km)",
    nameLocation: "middle",
    nameGap: 40,
    min: Math.min(...data.map((d) => d[X])) - 30,
    max: Math.max(...data.map((d) => d[X])) + 30,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { onZero: false, lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
  },
  yAxis: {
    type: "value",
    name: "Distance north of station network origin (km)",
    nameLocation: "middle",
    nameGap: 55,
    min: Math.min(...data.map((d) => d[Y])) - 20,
    max: Math.max(...data.map((d) => d[Y])) + 20,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { onZero: false, lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: [
    {
      type: "custom",
      coordinateSystem: "cartesian2d",
      encode: { x: 0, y: 1 },
      renderItem: renderBarb,
      data: data.map((d) => [d[X], d[Y], d[U], d[V]]),
    },
  ],
});
