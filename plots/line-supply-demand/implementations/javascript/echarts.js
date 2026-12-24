// anyplot.ai
// line-supply-demand: Supply and Demand Diagram with Market Equilibrium and Surplus Areas
// Library: echarts 6.1.0 | JavaScript 22.24.0
// Quality: 89/100 | Created: 2026-12-24
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Constants
const SURPLUS_UNIT = "thousand dollars per semester"; // price unit × quantity unit of the axes below
const FILL_OPACITY = 0.24;

// Columns: set these to your data's column names
const CURVE = "Curve"; // role: curve
const QUANTITY = "Quantity (thousand textbooks per semester)"; // role: quantity
const PRICE = "Price (dollars per textbook)"; // role: price

// Data: replace this block with your own records, one object per row
// A campus market for used textbooks; demand rises when enrollment grows by a new intake
const marketCurves = {
  Demand: (q) => 120 - 3 * q + 0.02 * q * q,
  Supply: (q) => 15 + 0.5 * q + 0.04 * q * q,
  "Demand after enrollment rise": (q) => 135 - 3 * q + 0.02 * q * q,
};
const data = Object.entries(marketCurves).flatMap(([name, price]) =>
  Array.from({ length: 81 }, (_, i) => ({
    [CURVE]: name,
    [QUANTITY]: i * 0.5,
    [PRICE]: Math.round(price(i * 0.5) * 100) / 100,
  })),
);

// Plot: reads only data and the constants above
const unitOf = (name) => (name.match(/\(([^)]*)\)/) || [null, ""])[1];
const fmt = (v) => Number(v.toPrecision(3)).toLocaleString("en-US");

// Shoelace area and centroid of a polygon given as [x, y] points
const polygonStats = (pts) => {
  let a = 0;
  let cx = 0;
  let cy = 0;
  pts.forEach(([x0, y0], k) => {
    const [x1, y1] = pts[(k + 1) % pts.length];
    const c = x0 * y1 - x1 * y0;
    a += c;
    cx += (x0 + x1) * c;
    cy += (y0 + y1) * c;
  });
  return { area: Math.abs(a / 2), centroid: a === 0 ? pts[0] : [cx / (3 * a), cy / (3 * a)] };
};

// First crossing of a falling curve over a rising one, interpolated between shared quantities
const crossing = (falling, rising) => {
  const other = new Map(rising.points.map(([q, p]) => [q, p]));
  const shared = falling.points.filter(([q]) => other.has(q));
  for (let k = 0; k + 1 < shared.length; k++) {
    const [q0, p0] = shared[k];
    const [q1, p1] = shared[k + 1];
    const d0 = p0 - other.get(q0);
    const d1 = p1 - other.get(q1);
    if (d0 >= 0 && d1 < 0) {
      const f = d0 / (d0 - d1);
      return [q0 + f * (q1 - q0), p0 + f * (p1 - p0)];
    }
  }
  return null;
};

const curves = [...new Set(data.map((d) => d[CURVE]))].map((name) => {
  const points = data
    .filter((d) => d[CURVE] === name && d[QUANTITY] != null && d[PRICE] != null)
    .map((d) => [d[QUANTITY], d[PRICE]])
    .sort((a, b) => a[0] - b[0]);
  const falling = points.length > 1 && points[points.length - 1][1] < points[0][1];
  return { name, points, falling };
});
const demand = curves.find((c) => c.falling);
const supply = curves.find((c) => !c.falling);
const shifted = curves.filter((c) => c !== demand && c !== supply);
const colorOf = (c) => (c === demand || (c !== supply && c.falling) ? t.palette[0] : t.palette[1]);

const eq = demand && supply ? crossing(demand, supply) : null;
const qMin = Math.min(...curves.flatMap((c) => c.points.map(([q]) => q)));
const qMax = Math.max(...curves.flatMap((c) => c.points.map(([q]) => q)));

const series = [];

// Surplus areas: from the price axis to the equilibrium quantity, meeting along the price guide
if (eq) {
  const [qe, pe] = eq;
  const areas = [
    { curve: demand, label: "Consumer surplus" },
    { curve: supply, label: "Producer surplus" },
  ].map(({ curve, label }) => {
    const pts = [[qMin, pe], ...curve.points.filter(([q]) => q < qe), [qe, pe]];
    return { curve, label, pts, ...polygonStats(pts) };
  });
  areas.forEach((a) => {
    series.push({
      type: "custom",
      name: a.label,
      silent: true,
      z: 1,
      data: [[a.pts[0][0], a.pts[0][1]]],
      renderItem: (params, api) => ({
        type: "polygon",
        shape: { points: a.pts.map((p) => api.coord(p)) },
        style: { fill: colorOf(a.curve), opacity: FILL_OPACITY },
      }),
    });
    series.push({
      type: "scatter",
      name: `${a.label} label`,
      silent: true,
      symbolSize: 0,
      z: 6,
      data: [a.centroid],
      label: {
        show: true,
        position: "inside",
        formatter: `{n|${a.label}}\n{v|${fmt(a.area)} ${SURPLUS_UNIT}}`,
        rich: {
          n: { color: t.ink, fontSize: 17, fontWeight: "bold", lineHeight: 24, align: "center" },
          v: { color: t.ink, fontSize: 15, lineHeight: 22, align: "center" },
        },
      },
    });
  });
}

// Curves, named directly at their right ends
curves.forEach((c) => {
  const isShift = shifted.includes(c);
  series.push({
    type: "line",
    name: c.name,
    data: c.points,
    showSymbol: false,
    smooth: false,
    z: 4,
    lineStyle: { color: colorOf(c), width: isShift ? 3 : 4, type: isShift ? [10, 7] : "solid" },
    endLabel: {
      show: true,
      formatter: c.name,
      color: colorOf(c),
      fontSize: 17,
      fontWeight: "bold",
      distance: 10,
    },
  });
});

// Equilibrium: marker on the crossing, dashed guides to both axes, values with their units
if (eq) {
  const [qe, pe] = eq;
  series.push({
    type: "line",
    name: "Equilibrium guides",
    silent: true,
    showSymbol: false,
    z: 3,
    data: [
      [qe, 0],
      [qe, pe],
      [qMin, pe],
    ],
    lineStyle: { color: t.ink, width: 2, type: [8, 6], opacity: 0.8 },
  });
  series.push({
    type: "scatter",
    name: "Equilibrium",
    z: 8,
    symbolSize: 18,
    data: [eq],
    itemStyle: { color: t.ink, borderColor: t.pageBg, borderWidth: 3 },
    label: {
      show: true,
      position: "right",
      distance: 10,
      offset: [0, 48],
      formatter: "Equilibrium",
      color: t.ink,
      fontSize: 16,
      fontWeight: "bold",
      backgroundColor: t.pageBg,
      padding: [2, 4],
    },
  });
  series.push({
    type: "scatter",
    name: "Equilibrium values",
    silent: true,
    symbolSize: 0,
    z: 7,
    data: [
      { value: [qe, 0], label: { position: "insideBottomLeft", offset: [10, -12], formatter: `Q* = ${fmt(qe)} ${unitOf(QUANTITY)}` } },
      { value: [qMin, pe], label: { position: "insideBottomLeft", offset: [10, -10], formatter: `P* = ${fmt(pe)} ${unitOf(PRICE)}` } },
    ],
    label: { show: true, color: t.ink, fontSize: 15, align: "left" },
  });
}

// Shifted curves: own marker on the crossing with the other original curve, no shading
shifted.forEach((c) => {
  const cross = c.falling ? (supply ? crossing(c, supply) : null) : demand ? crossing(demand, c) : null;
  if (!cross) return;
  series.push({
    type: "scatter",
    name: `${c.name} equilibrium`,
    z: 8,
    symbolSize: 15,
    data: [cross],
    itemStyle: { color: t.pageBg, borderColor: colorOf(c), borderWidth: 3 },
    labelLayout: { dx: -30, dy: -200 },
    labelLine: { show: true, lineStyle: { color: t.inkSoft, width: 1.5 } },
    label: {
      show: true,
      position: "left",
      distance: 12,
      formatter: `New equilibrium\n${fmt(cross[1])} ${unitOf(PRICE)}\n${fmt(cross[0])} ${unitOf(QUANTITY)}`,
      color: t.inkSoft,
      fontSize: 14,
      lineHeight: 19,
      align: "right",
      backgroundColor: t.pageBg,
      padding: [4, 6],
      borderRadius: 3,
    },
  });
});

const title = "Campus Used Textbook Market · line-supply-demand · javascript · echarts · anyplot.ai";
const chart = echarts.init(document.getElementById("container"));
chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  textStyle: { color: t.inkSoft },
  title: {
    text: title,
    left: "center",
    top: 18,
    textStyle: { color: t.ink, fontSize: Math.round(22 * Math.min(1, 67 / title.length)), fontWeight: "normal" },
  },
  grid: { left: 100, right: 290, top: 80, bottom: 90 },
  xAxis: {
    type: "value",
    min: 0,
    max: qMax,
    name: QUANTITY,
    nameLocation: "middle",
    nameGap: 44,
    nameTextStyle: { color: t.ink, fontSize: 17 },
    axisLabel: { color: t.inkSoft, fontSize: 15 },
    axisLine: { show: true, onZero: false, lineStyle: { color: t.inkSoft, width: 1.5 } },
    axisTick: { show: true, lineStyle: { color: t.inkSoft } },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    min: 0,
    name: PRICE,
    nameLocation: "middle",
    nameGap: 62,
    nameTextStyle: { color: t.ink, fontSize: 17 },
    axisLabel: { color: t.inkSoft, fontSize: 15 },
    axisLine: { show: true, lineStyle: { color: t.inkSoft, width: 1.5 } },
    axisTick: { show: true, lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series,
});
