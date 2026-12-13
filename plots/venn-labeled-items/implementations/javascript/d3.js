// anyplot.ai
// venn-labeled-items: Chartgeist-Style Venn Diagram with Labeled Items
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const THEME = window.ANYPLOT_THEME || "light";
const inkMuted = THEME === "dark" ? "#A8A79F" : "#6B6A63";

// Constants: the standard symmetric three-circle layout, true for any items
const RADIUS = 270;
const CIRCLE_CENTERS = [[600, 480], [738, 718], [462, 718]];
// Label spot of each zone, keyed by membership in circles A, B, C ("1" = inside)
const ZONE_CENTROIDS = {
  "100": [600, 314],
  "010": [878, 800],
  "001": [322, 800],
  "110": [765, 560],
  "101": [435, 560],
  "011": [600, 840],
  "111": [600, 638],
  "000": [975, 360],
};
const SPACING = 24;

// Columns: set these to your data's column names
const ITEM = "item";  // role: item
const CIRCLE_A = "Overhyped";  // role: circle_a
const CIRCLE_B = "Actually Useful";  // role: circle_b
const CIRCLE_C = "Secretly Loved";  // role: circle_c

// Data: replace this block with your own records, one object per item
const data = [
  { [ITEM]: "NFTs",              [CIRCLE_A]: true,  [CIRCLE_B]: false, [CIRCLE_C]: false },
  { [ITEM]: "Metaverse",         [CIRCLE_A]: true,  [CIRCLE_B]: false, [CIRCLE_C]: false },
  { [ITEM]: "Segway",            [CIRCLE_A]: true,  [CIRCLE_B]: false, [CIRCLE_C]: false },
  { [ITEM]: "Google Glass",      [CIRCLE_A]: true,  [CIRCLE_B]: false, [CIRCLE_C]: false },
  { [ITEM]: "Wikipedia",         [CIRCLE_A]: false, [CIRCLE_B]: true,  [CIRCLE_C]: false },
  { [ITEM]: "GPS Navigation",    [CIRCLE_A]: false, [CIRCLE_B]: true,  [CIRCLE_C]: false },
  { [ITEM]: "Cloud Backup",      [CIRCLE_A]: false, [CIRCLE_B]: true,  [CIRCLE_C]: false },
  { [ITEM]: "Password Managers", [CIRCLE_A]: false, [CIRCLE_B]: true,  [CIRCLE_C]: false },
  { [ITEM]: "Spreadsheets",      [CIRCLE_A]: false, [CIRCLE_B]: false, [CIRCLE_C]: true },
  { [ITEM]: "Fax Machines",      [CIRCLE_A]: false, [CIRCLE_B]: false, [CIRCLE_C]: true },
  { [ITEM]: "Cable TV",          [CIRCLE_A]: false, [CIRCLE_B]: false, [CIRCLE_C]: true },
  { [ITEM]: "ChatGPT",           [CIRCLE_A]: true,  [CIRCLE_B]: true,  [CIRCLE_C]: false },
  { [ITEM]: "Electric Scooters", [CIRCLE_A]: true,  [CIRCLE_B]: true,  [CIRCLE_C]: false },
  { [ITEM]: "TikTok",            [CIRCLE_A]: true,  [CIRCLE_B]: false, [CIRCLE_C]: true },
  { [ITEM]: "Gamification",      [CIRCLE_A]: true,  [CIRCLE_B]: false, [CIRCLE_C]: true },
  { [ITEM]: "Dark Mode",         [CIRCLE_A]: false, [CIRCLE_B]: true,  [CIRCLE_C]: true },
  { [ITEM]: "RSS Feeds",         [CIRCLE_A]: false, [CIRCLE_B]: true,  [CIRCLE_C]: true },
  { [ITEM]: "Sourdough",         [CIRCLE_A]: true,  [CIRCLE_B]: true,  [CIRCLE_C]: true },
  { [ITEM]: "Zoom",              [CIRCLE_A]: true,  [CIRCLE_B]: true,  [CIRCLE_C]: true },
  { [ITEM]: "Landlines",         [CIRCLE_A]: false, [CIRCLE_B]: false, [CIRCLE_C]: false },
];

// Plot: reads only data and the constants above
const circleNames = [CIRCLE_A, CIRCLE_B, CIRCLE_C];
const circles = circleNames.map((name, i) => ({
  name, cx: CIRCLE_CENTERS[i][0], cy: CIRCLE_CENTERS[i][1], r: RADIUS,
}));

// D3 ordinal scale maps category names to Imprint palette in canonical order
const colorScale = d3.scaleOrdinal()
  .domain(circleNames)
  .range(circleNames.map((_, i) => t.palette[i]));

// Zone of an item = which circles it belongs to; stack each zone's items vertically
const items = data.map((d) => ({
  label: d[ITEM],
  zone: circleNames.map((c) => (d[c] ? "1" : "0")).join(""),
}));
items.forEach((d) => { d.outside = d.zone === "000"; });
d3.group(items, (d) => d.zone).forEach((zoneItems, zone) => {
  const [zx, zy] = ZONE_CENTROIDS[zone];
  const totalH = (zoneItems.length - 1) * SPACING;
  zoneItems.forEach((item, i) => {
    item.x = zx;
    item.y = zy - totalH / 2 + i * SPACING;
  });
});

const svg = d3.select("#container").append("svg")
  .attr("width", width)
  .attr("height", height);

// Circles (data join, semi-transparent fills, colored strokes)
svg.selectAll("circle.venn-circle").data(circles).join("circle")
  .attr("class", "venn-circle")
  .attr("cx", (d) => d.cx).attr("cy", (d) => d.cy).attr("r", (d) => d.r)
  .attr("fill", (d) => colorScale(d.name)).attr("fill-opacity", 0.12)
  .attr("stroke", (d) => colorScale(d.name))
  .attr("stroke-width", 2.5).attr("stroke-opacity", 0.65);

// Category labels on each circle's outer side (editorial serif)
const catFont = "Georgia, 'Times New Roman', serif";
const catLabelDefs = [
  { circle: circles[0], x: circles[0].cx,                  y: circles[0].cy - circles[0].r - 20, anchor: "middle" },
  { circle: circles[1], x: circles[1].cx + circles[1].r + 26, y: circles[1].cy - 13,               anchor: "start" },
  { circle: circles[2], x: circles[2].cx - circles[2].r - 26, y: circles[2].cy - 13,               anchor: "end" },
];

catLabelDefs.forEach((def) => {
  svg.append("g").selectAll("text").data(def.circle.name.split(" ")).join("text")
    .attr("x", def.x)
    .attr("y", (_, i) => def.y + i * 28)
    .attr("text-anchor", def.anchor)
    .attr("fill", colorScale(def.circle.name))
    .style("font-size", "20px").style("font-weight", "700")
    .style("font-family", catFont)
    .text((d) => d);
});

// "outside all circles" annotation
const outsideItems = items.filter((d) => d.outside);
if (outsideItems.length) {
  svg.append("text")
    .attr("x", ZONE_CENTROIDS["000"][0])
    .attr("y", d3.min(outsideItems, (d) => d.y) - 22)
    .attr("text-anchor", "middle").attr("fill", inkMuted)
    .style("font-size", "14px").style("font-style", "italic")
    .text("outside all circles");
}

// Items (data join over all items)
svg.selectAll("text.venn-item").data(items).join("text")
  .attr("class", "venn-item")
  .attr("x", (d) => d.x)
  .attr("y", (d) => d.y)
  .attr("text-anchor", "middle")
  .attr("dominant-baseline", "middle")
  .attr("fill", (d) => (d.outside ? inkMuted : t.inkSoft))
  .style("font-size", "14px")
  .style("font-style", (d) => (d.outside ? "italic" : "normal"))
  .style("font-family", "system-ui, -apple-system, sans-serif")
  .text((d) => d.label);

// Title
svg.append("text")
  .attr("x", width / 2).attr("y", 46)
  .attr("text-anchor", "middle").attr("fill", t.ink)
  .style("font-size", "22px").style("font-weight", "600")
  .text("venn-labeled-items · javascript · d3 · anyplot.ai");
