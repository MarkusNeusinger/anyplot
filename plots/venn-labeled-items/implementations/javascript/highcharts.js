// anyplot.ai
// venn-labeled-items: Chartgeist-Style Venn Diagram with Labeled Items
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const ITEM = "item";  // role: item
const CIRCLE_A = "Overhyped";  // role: circle_a
const CIRCLE_B = "Actually Useful";  // role: circle_b
const CIRCLE_C = "Secretly Loved";  // role: circle_c

// Data: replace this block with your own records, one object per row
const row = (item, a, b, c) => ({ [ITEM]: item, [CIRCLE_A]: a, [CIRCLE_B]: b, [CIRCLE_C]: c });
const data = [
  row("NFTs", true, false, false),
  row("Web3", true, false, false),
  row("Metaverse", true, false, false),
  row("Spreadsheets", false, true, false),
  row("Git", false, true, false),
  row("Terminal", false, true, false),
  row("Fax Machines", false, false, true),
  row("MySpace", false, false, true),
  row("AI Chatbots", true, true, false),
  row("Cloud Storage", true, true, false),
  row("Vinyl Records", true, false, true),
  row("Life Hacks", true, false, true),
  row("Wikipedia", false, true, true),
  row("RSS Feeds", false, true, true),
  row("Podcasts", true, true, true),
  row("Sourdough", true, true, true),
];

// Plot: symmetric 3-circle Venn in CSS px of the 1600×900 mount (equilateral
// triangle of centres, side 300, radius 230)
const sets = [CIRCLE_A, CIRCLE_B, CIRCLE_C];
const R = 230;
const SIDE = 300;
const CX = 800;
const TOP = 340;
const circles = [
  { name: CIRCLE_A, cx: CX - SIDE / 2, cy: TOP, color: t.palette[0] },
  { name: CIRCLE_B, cx: CX + SIDE / 2, cy: TOP, color: t.palette[1] },
  { name: CIRCLE_C, cx: CX, cy: TOP + SIDE * Math.sin(Math.PI / 3), color: t.palette[2] },
];
const mid = {
  x: circles.reduce((s, c) => s + c.cx, 0) / 3,
  y: circles.reduce((s, c) => s + c.cy, 0) / 3,
};

// Category names sit on each circle's outer side, away from the diagram centre
const catLabels = circles.map((c) => {
  const len = Math.hypot(c.cx - mid.x, c.cy - mid.y);
  const reach = R + 34;
  return {
    text: c.name,
    x: c.cx + ((c.cx - mid.x) / len) * reach,
    y: c.cy + ((c.cy - mid.y) / len) * reach,
    align: Math.abs(c.cx - mid.x) < 1 ? "center" : c.cx < mid.x ? "right" : "left",
  };
});

// Zone anchors: the centroid of the area that lies in exactly that set of circles
const zoneArea = {};
for (let gx = 0; gx < 1600; gx += 4) {
  for (let gy = 0; gy < 900; gy += 4) {
    const key = circles.map((c) => (Math.hypot(gx - c.cx, gy - c.cy) < R ? 1 : 0)).join("");
    const z = (zoneArea[key] = zoneArea[key] || { x: 0, y: 0, n: 0 });
    z.x += gx;
    z.y += gy;
    z.n += 1;
  }
}

// Items of one zone are stacked around its anchor; items outside every circle
// go to the whitespace in the bottom-left corner
const LINE = 28;
const byZone = {};
data.forEach((d) => {
  const key = sets.map((s) => (d[s] ? 1 : 0)).join("");
  (byZone[key] = byZone[key] || []).push(d);
});
const items = [];
Object.entries(byZone).forEach(([key, rows]) => {
  const outside = key === "000";
  const anchor = outside ? { x: 150, y: 780 } : { x: zoneArea[key].x / zoneArea[key].n, y: zoneArea[key].y / zoneArea[key].n };
  const multi = key.split("").filter((k) => k === "1").length === 3;
  rows.forEach((d, i) => {
    items.push({
      label: d[ITEM],
      x: anchor.x,
      y: anchor.y + (i - (rows.length - 1) / 2) * LINE + 5,
      abc: multi,
    });
  });
});

// Plot coordinates are the CSS px of the mount: the axes span the plot area exactly
const M = { top: 72, right: 20, bottom: 20, left: 20 };
const W = 1600;
const H = 900;
const labelStyle = { textOutline: "none", color: t.ink };

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "scatter",
    backgroundColor: "transparent",
    plotBackgroundColor: "transparent",
    plotBorderWidth: 0,
    animation: false,
    margin: [M.top, M.right, M.bottom, M.left],
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "venn-labeled-items · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
    margin: 8,
  },
  subtitle: {
    text: "A Cultural Taxonomy of Technology Trends",
    style: { color: t.inkSoft, fontSize: "14px", fontStyle: "italic" },
  },
  xAxis: { visible: false, min: M.left, max: W - M.right, startOnTick: false, endOnTick: false },
  yAxis: { visible: false, min: M.top, max: H - M.bottom, reversed: true, startOnTick: false, endOnTick: false },
  legend: { enabled: false },
  tooltip: { enabled: false },
  plotOptions: {
    series: { animation: false, enableMouseTracking: false, states: { inactive: { enabled: false } } },
    scatter: { dataLabels: { enabled: true, allowOverlap: true, crop: false, overflow: "allow" } },
  },
  series: [
    // One semi-transparent disc per set (marker radius in px), so every overlap stays visible
    ...circles.map((c) => ({
      name: c.name,
      data: [{ x: c.cx, y: c.cy }],
      dataLabels: { enabled: false },
      marker: {
        symbol: "circle",
        radius: R,
        fillColor: Highcharts.color(c.color).setOpacity(0.18).get("rgba"),
        lineColor: Highcharts.color(c.color).setOpacity(0.6).get("rgba"),
        lineWidth: 2.5,
        states: { hover: { enabled: false } },
      },
    })),
    // Category names outside each circle, on its outer side
    {
      name: "Categories",
      marker: { enabled: false },
      data: catLabels.map((lb) => ({
        x: lb.x,
        y: lb.y,
        name: lb.text,
        dataLabels: { align: lb.align, x: lb.align === "right" ? 4 : lb.align === "left" ? -4 : 0 },
      })),
      dataLabels: {
        format: "{point.name}",
        verticalAlign: "middle",
        style: { ...labelStyle, fontSize: "19px", fontWeight: "700", fontFamily: "Georgia, serif" },
      },
    },
    // Item labels, text only; the triple overlap is set bold and larger
    {
      name: "Items",
      marker: { enabled: false },
      data: items.map((item) => ({
        x: item.x,
        y: item.y,
        name: item.label,
        dataLabels: { style: { ...labelStyle, fontSize: item.abc ? "17px" : "15px", fontWeight: item.abc ? "700" : "400" } },
      })),
      dataLabels: { format: "{point.name}", align: "center", verticalAlign: "middle" },
    },
  ],
});
