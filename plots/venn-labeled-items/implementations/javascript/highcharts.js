// anyplot.ai
// venn-labeled-items: Chartgeist-Style Venn Diagram with Labeled Items
// Library: highcharts 12.6.0 | JavaScript 22.22.3
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-06-25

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

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    plotBackgroundColor: "transparent",
    plotBorderWidth: 0,
    animation: false,
    margin: [72, 20, 20, 20],
    style: { fontFamily: "inherit" },
    events: {
      render: function () {
        if (this._venn) {
          this._venn.forEach((el) => el.destroy());
        }
        this._venn = [];
        const r = this.renderer;

        // Semi-transparent filled circles, so every overlap stays visible
        circles.forEach((c) => {
          this._venn.push(
            r.circle(c.cx, c.cy, R)
              .attr({
                fill: c.color,
                "fill-opacity": 0.18,
                stroke: c.color,
                "stroke-width": 2.5,
                "stroke-opacity": 0.6,
                zIndex: 2,
              })
              .add()
          );
        });

        // Bold serif category labels outside each circle
        catLabels.forEach((lb) => {
          this._venn.push(
            r.text(lb.text, lb.x, lb.y)
              .attr({ align: lb.align, zIndex: 6 })
              .css({ color: t.ink, fontSize: "19px", fontWeight: "700", fontFamily: "Georgia, serif" })
              .add()
          );
        });

        // Item labels, text only; the triple overlap is set bold and larger
        items.forEach((item) => {
          this._venn.push(
            r.text(item.label, item.x, item.y)
              .attr({ align: "center", zIndex: 5 })
              .css({
                color: t.ink,
                fontSize: item.abc ? "17px" : "15px",
                fontWeight: item.abc ? "700" : "400",
              })
              .add()
          );
        });
      },
    },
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
  xAxis: { visible: false },
  yAxis: { visible: false },
  legend: { enabled: false },
  plotOptions: { series: { animation: false } },
  series: [],
  tooltip: { enabled: false },
});
