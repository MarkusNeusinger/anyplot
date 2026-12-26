// anyplot.ai
// gauge-basic: Basic Gauge Chart
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const SPEED = "Engine speed (rpm)"; // role: value
const LOW = "Scale minimum (rpm)"; // role: min_value
const HIGH = "Scale maximum (rpm)"; // role: max_value
const LIMITS = ["Limit 1 (rpm)", "Limit 2 (rpm)", "Limit 3 (rpm)", "Limit 4 (rpm)"]; // role: threshold_
const ZONE_NAMES = ["Zone 1 name", "Zone 2 name", "Zone 3 name", "Zone 4 name", "Zone 5 name"]; // optional: one name per zone
const GOOD = "Good zone"; // optional: the name of the good zone

// Data: replace this block with your own record. The limits 5,500 and 6,500 rpm
// mark the usual red range of petrol cars.
const data = [
  {
    [SPEED]: 2400,
    [LOW]: 0,
    [HIGH]: 8000,
    [LIMITS[0]]: 5500,
    [LIMITS[1]]: 6500,
    [ZONE_NAMES[0]]: "Normal",
    [ZONE_NAMES[1]]: "High",
    [ZONE_NAMES[2]]: "Red range",
    [GOOD]: "Normal",
  },
];

// Plot: reads only data and the constants above
const row = data[0];
const lo = row[LOW];
const hi = row[HIGH];
const value = row[SPEED];
const cuts = LIMITS.map((c) => row[c]).filter((v) => v != null);
const edges = [lo, ...cuts, hi];
const zoneCount = edges.length - 1;
const unit = SPEED.match(/\(([^)]*)\)/)?.[1] ?? "";
const measure = SPEED.replace(/\s*\(.*\)/, "");
const fmt = (n) => (n == null ? "" : n.toLocaleString("en-US"));
const names = Array.from({ length: zoneCount }, (_, i) => row[ZONE_NAMES[i]] ?? `Zone ${i + 1}`);
const ranges = names.map((_, i) => `${fmt(edges[i])} to ${fmt(edges[i + 1])} ${unit}`.trim());
const good = row[GOOD] == null ? -1 : names.indexOf(row[GOOD]);

// colour by distance from the good zone: green, amber, red, then further Imprint colours
const severity = [t.palette[0], t.amber, "#AE3030", "#BD8233", "#954477"];
// no good zone: ordered steps along the blue part of the Imprint ramp
const rampAt = (stops, v) => {
  const i = Math.max(1, stops.findIndex(([p]) => p >= v));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * ((v - p0) / (p1 - p0))).toString(16).padStart(2, "0")).join("");
};
const zoneColors = names.map((_, i) =>
  zoneCount === 1
    ? echarts.color.modifyAlpha(t.inkSoft, 0.45)
    : good >= 0
      ? severity[Math.abs(i - good) % severity.length]
      : rampAt(t.seqFields, 0.6 + (0.4 * i) / (zoneCount - 1)));
const bands = edges.slice(1).map((c, i) => [(c - lo) / (hi - lo), zoneColors[i]]);

// dial geometry in CSS pixels (the gauge radius is 76 % of half the mount)
const { width, height } = window.ANYPLOT_SIZE;
const cx = width / 2;
const cy = height * 0.58;
const R = 0.76 * (Math.min(width, height) / 2);
const RING = 30;
const sweep = 240;
const angleOf = (v) => 210 - ((v - lo) / (hi - lo)) * sweep;

// numbers just outside the ring at both ends and at every limit
const edgeLabels = edges.map((v) => {
  const a = (angleOf(v) * Math.PI) / 180;
  const c = Math.cos(a);
  const s = Math.sin(a);
  return {
    type: "text",
    x: cx + (R + 22) * c,
    y: cy - (R + 22) * s,
    style: {
      text: fmt(v),
      fill: t.inkSoft,
      font: "22px sans-serif",
      textAlign: c > 0.3 ? "left" : c < -0.3 ? "right" : "center",
      textVerticalAlign: s > 0.3 ? "bottom" : s < -0.3 ? "top" : "middle",
    },
  };
});

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "gauge-basic · javascript · echarts · anyplot.ai",
    left: "center",
    top: 28,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: "normal" },
  },
  graphic: { elements: edgeLabels },
  tooltip: {
    trigger: "item",
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    padding: [12, 18],
    textStyle: { color: t.ink, fontSize: 30 },
    formatter: (p) => `${p.name}: ${ranges[p.dataIndex]}`,
  },
  // the key below the dial; a click on an entry changes nothing
  legend: {
    data: names.map((n, i) => ({ name: n, icon: "roundRect", itemStyle: { color: zoneColors[i] } })),
    selectedMode: false,
    bottom: 36,
    itemWidth: 30,
    itemHeight: 22,
    itemGap: 44,
    formatter: (n) => `${n}: ${ranges[names.indexOf(n)]}`,
    textStyle: { color: t.ink, fontSize: 22 },
  },
  series: [
    {
      type: "gauge",
      center: ["50%", "58%"],
      radius: "76%",
      min: lo,
      max: hi,
      startAngle: 210,
      endAngle: -30,
      splitNumber: 8,
      tooltip: { show: false },
      axisLine: { lineStyle: { width: RING, color: bands } },
      pointer: {
        icon: "rect",
        length: "98%",
        width: 10,
        itemStyle: { color: t.ink, borderColor: t.pageBg, borderWidth: 2 },
      },
      axisTick: {
        splitNumber: 5,
        length: 10,
        lineStyle: { color: "auto", width: 2 },
      },
      splitLine: {
        length: 20,
        lineStyle: { color: "auto", width: 5 },
      },
      axisLabel: { show: false },
      anchor: {
        show: true,
        showAbove: true,
        size: 22,
        itemStyle: {
          borderWidth: 6,
          borderColor: t.ink,
          color: t.pageBg,
        },
      },
      title: {
        offsetCenter: [0, "22%"],
        fontSize: 22,
        color: t.inkSoft,
        fontWeight: "normal",
      },
      detail: {
        valueAnimation: false,
        offsetCenter: [0, "58%"],
        formatter: (v) => `{val|${fmt(v)}} {unit|${unit}}`,
        rich: {
          val: { fontSize: 64, fontWeight: "bold", color: t.ink },
          unit: { fontSize: 30, color: t.inkSoft },
        },
        color: t.ink,
      },
      data: [{ value, name: measure }],
    },
    // invisible ring over the zones: it only carries the hover text
    {
      type: "pie",
      center: ["50%", "58%"],
      radius: [R - RING, R],
      startAngle: 210,
      clockwise: true,
      silent: false,
      label: { show: false },
      labelLine: { show: false },
      emphasis: { disabled: true },
      itemStyle: { color: "transparent" },
      data: [
        ...names.map((n, i) => ({ name: n, value: ((edges[i + 1] - edges[i]) / (hi - lo)) * sweep })),
        { name: "", value: 360 - sweep, tooltip: { show: false } },
      ],
    },
  ],
});
