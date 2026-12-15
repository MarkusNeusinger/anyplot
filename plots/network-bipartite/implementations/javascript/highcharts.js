// anyplot.ai
// network-bipartite: Bipartite Network Graph
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Seeded generator: no seeded RNG in the browser
let seed = 42;
function rand() {
  seed = (seed * 1103515245 + 12345) & 0x7fffffff;
  return seed / 0x7fffffff;
}
function randInt(min, max) {
  return Math.floor(rand() * (max - min + 1)) + min;
}

// Columns: set these to your data's column names
const USER = "User"; // role: source
const PRODUCT = "Product"; // role: target
const PURCHASES = "Purchases"; // role: weight

// Data: user -> product purchase network, one row per edge
const userNames = [
  "Ortiz, M.",
  "Bennett, R.",
  "Kaur, S.",
  "Fischer, T.",
  "Diallo, A.",
  "Nakamura, Y.",
  "Reyes, C.",
  "Novak, P.",
  "Haddad, L.",
  "Sørensen, E.",
  "Okafor, N.",
  "Petrova, I.",
];
const productNames = [
  "Wireless Mouse",
  "USB-C Hub",
  "Mech. Keyboard",
  "Webcam",
  "Desk Lamp",
  "Monitor Stand",
  "Headset",
  "Laptop Sleeve",
  "Portable SSD",
  "Cable Organizer",
];
const data = userNames.flatMap((u) => {
  const n = randInt(2, 5);
  const picked = new Set();
  while (picked.size < n) picked.add(randInt(0, productNames.length - 1));
  return [...picked].map((pi) => ({ [USER]: u, [PRODUCT]: productNames[pi], [PURCHASES]: randInt(1, 5) }));
});

// Plot: reads only data and the constants above
const users = [...new Set(data.map((d) => d[USER]))];
const degreeA = Object.fromEntries(users.map((u) => [u, 0]));
const degreeB = {};
const userRank = {};
users.forEach((u, i) => (userRank[u] = i));
const rankSum = {};
data.forEach((d) => {
  degreeA[d[USER]] += 1;
  degreeB[d[PRODUCT]] = (degreeB[d[PRODUCT]] || 0) + 1;
  rankSum[d[PRODUCT]] = (rankSum[d[PRODUCT]] || 0) + userRank[d[USER]];
});
// Order products by the mean position of their buyers: fewer long crossings
const products = Object.keys(degreeB).sort((p, q) => rankSum[p] / degreeB[p] - rankSum[q] / degreeB[q]);

function layout(names, x) {
  const n = names.length;
  return names.map((name, i) => ({
    name,
    x,
    y: n === 1 ? 0.5 : 1 - i / (n - 1),
  }));
}
const nodesA = layout(users, 0.06);
const nodesB = layout(products, 0.94);
const posOf = {};
nodesA.forEach((d) => (posOf[d.name] = d));
nodesB.forEach((d) => (posOf[d.name] = d));

const maxDegA = Math.max(...Object.values(degreeA));
const maxDegB = Math.max(...Object.values(degreeB));
const maxWeight = Math.max(...data.map((d) => d[PURCHASES]));
function nodeRadius(deg, maxDeg) {
  return 7 + (deg / maxDeg) * 12;
}
// Label gap: clear of the node and, for the hub, of its outer halo ring (radius + 12)
function labelGap(name, r) {
  return r + (hubNode && name === hubNode.name ? 12 : 0) + 8;
}

// Hub node: highest-degree node across both sets, highlighted below
let hubNode = null;
let hubDegree = -1;
nodesA.forEach((d) => {
  if (degreeA[d.name] > hubDegree) {
    hubDegree = degreeA[d.name];
    hubNode = { ...d, isUser: true };
  }
});
nodesB.forEach((d) => {
  if (degreeB[d.name] > hubDegree) {
    hubDegree = degreeB[d.name];
    hubNode = { ...d, isUser: false };
  }
});
const hubColor = hubNode.isUser ? t.palette[0] : t.palette[1];
const hubRadius = hubNode.isUser
  ? nodeRadius(degreeA[hubNode.name], maxDegA)
  : nodeRadius(degreeB[hubNode.name], maxDegB);

// Edge series: one gently bowed spline per edge (drawn beneath nodes). A slight
// perpendicular bend (alternating by index) separates edges that would
// otherwise stack into straight overlapping segments in the crossing zone.
const edgeSeries = data.map((e, i) => {
  const w = e[PURCHASES] / maxWeight;
  const s = posOf[e[USER]];
  const dst = posOf[e[PRODUCT]];
  const mx = (s.x + dst.x) / 2;
  const my = (s.y + dst.y) / 2;
  const dx = dst.x - s.x;
  const dy = dst.y - s.y;
  const len = Math.hypot(dx, dy) || 1;
  const bend = (0.03 * (((i % 3) - 1) || 1)) / (0.6 + w);
  const cx = mx + (-dy / len) * bend;
  const cy = my + (dx / len) * bend;
  return {
    type: "spline",
    data: [
      [s.x, s.y],
      [cx, cy],
      [dst.x, dst.y],
    ],
    color: t.inkSoft,
    opacity: 0.06 + w * 0.32,
    lineWidth: 0.8 + w * 1.8,
    marker: { enabled: false },
    enableMouseTracking: false,
    showInLegend: false,
  };
});

// --- Node series: scatter, color = set membership, size = degree -----------
const userSeries = {
  type: "scatter",
  name: USER+"s",
  color: t.palette[0],
  data: nodesA.map((d) => ({
    x: d.x,
    y: d.y,
    name: d.name,
    marker: { radius: nodeRadius(degreeA[d.name], maxDegA) },
    dataLabels: { x: -labelGap(d.name, nodeRadius(degreeA[d.name], maxDegA)) },
  })),
  marker: { lineColor: t.pageBg, lineWidth: 1.5 },
  dataLabels: {
    enabled: true,
    format: "{point.name}",
    align: "right",
    style: { color: t.inkSoft, fontSize: "14px", textOutline: "none" },
  },
};

const productSeries = {
  type: "scatter",
  name: PRODUCT+"s",
  color: t.palette[1],
  data: nodesB.map((d) => ({
    x: d.x,
    y: d.y,
    name: d.name,
    marker: { radius: nodeRadius(degreeB[d.name], maxDegB) },
    dataLabels: { x: labelGap(d.name, nodeRadius(degreeB[d.name], maxDegB)) },
  })),
  marker: { lineColor: t.pageBg, lineWidth: 1.5 },
  dataLabels: {
    enabled: true,
    format: "{point.name}",
    align: "left",
    style: { color: t.inkSoft, fontSize: "14px", textOutline: "none" },
  },
};

// --- Chart -------------------------------------------------------------------
Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "scatter",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    events: {
      // Distinctive Highcharts touch: a renderer-drawn double halo gives the
      // busiest hub a clear focal point instead of relying on size alone.
      load() {
        const chart = this;
        const px = chart.xAxis[0].toPixels(hubNode.x);
        const py = chart.yAxis[0].toPixels(hubNode.y);

        [hubRadius + 6, hubRadius + 12].forEach((r, i) => {
          chart.renderer
            .circle(px, py, r)
            .attr({
              fill: "none",
              stroke: hubColor,
              "stroke-width": 1.5,
              opacity: i === 0 ? 0.55 : 0.25,
              zIndex: 6,
            })
            .add();
        });
      },
    },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "network-bipartite · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: "User–product purchase network · node size encodes degree, edge weight encodes purchase frequency",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: { visible: false, min: -0.32, max: 1.32 },
  yAxis: { visible: false, min: -0.06, max: 1.06, title: { text: null } },
  legend: {
    enabled: true,
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: { enabled: false },
  plotOptions: {
    series: { animation: false, states: { hover: { enabled: false } } },
  },
  series: [...edgeSeries, userSeries, productSeries],
});
