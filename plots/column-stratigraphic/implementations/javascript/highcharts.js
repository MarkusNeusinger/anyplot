// anyplot.ai
// column-stratigraphic: Stratigraphic Column with Lithology Patterns
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const TOP = "Top depth (m)"; // role: top
const BOTTOM = "Bottom depth (m)"; // role: bottom
const LITHOLOGY = "Lithology"; // role: lithology
const FORMATION = "Formation"; // role: formation
const AGE = "Age"; // role: age

// Data: replace this block with your own layers, one object per row, top to bottom
const data = [
  { [TOP]: 0, [BOTTOM]: 35, [LITHOLOGY]: "shale", [FORMATION]: "Lantern Fm", [AGE]: "Jurassic · 170 Ma" },
  { [TOP]: 35, [BOTTOM]: 80, [LITHOLOGY]: "sandstone", [FORMATION]: "Sandpiper Fm", [AGE]: "Jurassic · 190 Ma" },
  { [TOP]: 80, [BOTTOM]: 140, [LITHOLOGY]: "limestone", [FORMATION]: "Ivory Steps Fm", [AGE]: "Permian · 270 Ma" },
  { [TOP]: 140, [BOTTOM]: 175, [LITHOLOGY]: "siltstone", [FORMATION]: "Tumblewood Fm", [AGE]: "Permian · 275 Ma" },
  { [TOP]: 175, [BOTTOM]: 230, [LITHOLOGY]: "sandstone", [FORMATION]: "Windrow Fm", [AGE]: "Permian · 280 Ma" },
  { [TOP]: 230, [BOTTOM]: 262, [LITHOLOGY]: "shale", [FORMATION]: "Badger Hole Fm", [AGE]: "Permian · 285 Ma" },
  { [TOP]: 262, [BOTTOM]: 300, [LITHOLOGY]: "siltstone", [FORMATION]: "Threefold Group", [AGE]: "Pennsylvanian · 310 Ma" },
  { [TOP]: 300, [BOTTOM]: 360, [LITHOLOGY]: "limestone", [FORMATION]: "Rustwall Ls", [AGE]: "Mississippian · 340 Ma" },
  { [TOP]: 360, [BOTTOM]: 398, [LITHOLOGY]: "mudstone", [FORMATION]: "Quiet Angle Sh", [AGE]: "Cambrian · 510 Ma" },
];

// Plot: reads only data and the constants above
const total = Math.max(...data.map((d) => d[BOTTOM])); // deepest depth = stack height

// Assign an Imprint tint to each lithology by order of first appearance
// (first categorical series is therefore always #009E73, palette[0]).
const lithoOrder = [...new Set(data.map((d) => d[LITHOLOGY]))];
const tintFor = {};
lithoOrder.forEach((k, i) => {
  tintFor[k] = t.palette[i % t.palette.length];
});

const cap = (s) => String(s ?? "Unknown").replace(/^./, (c) => c.toUpperCase());

// SVG pattern texture per lithology (approximating FGDC/USGS symbols). The
// `load` event injects them into the chart's <defs> so `url(#litho-*)` fills resolve.
const dot = (x, y, r) => ({ tag: "circle", attrs: { cx: x, cy: y, r, fill: t.ink, "fill-opacity": 0.7 } });
const seg = (x1, y1, x2, y2, w) => ({
  tag: "line",
  attrs: { x1, y1, x2, y2, stroke: t.ink, "stroke-width": w || 1, "stroke-opacity": 0.6, "stroke-linecap": "round" },
});
const ring = (x, y, r) => ({
  tag: "circle",
  attrs: { cx: x, cy: y, r, fill: "none", stroke: t.ink, "stroke-width": 1, "stroke-opacity": 0.6 },
});

const TEXTURE = {
  // Stipple dots → sandstone
  sandstone: { w: 12, h: 12, kids: [dot(3, 3, 0.95), dot(9, 9, 0.95), dot(9, 3, 0.95), dot(3, 9, 0.95), dot(6, 6, 0.95)] },
  // Horizontal dashes → shale
  shale: { w: 14, h: 9, kids: [seg(0, 2.5, 6, 2.5), seg(8, 6.5, 14, 6.5)] },
  // Brick / blocky → limestone
  limestone: { w: 18, h: 10, kids: [seg(0, 5, 18, 5), seg(9, 0, 9, 5), seg(0, 5, 0, 10), seg(18, 5, 18, 10)] },
  // Random short dashes → siltstone
  siltstone: { w: 16, h: 16, kids: [seg(2, 4, 6, 6), seg(10, 2, 13, 6), seg(4, 12, 8, 10), seg(11, 13, 14, 11)] },
  // Pebbles / clasts → conglomerate
  conglomerate: { w: 20, h: 20, kids: [ring(6, 6, 3), ring(15, 9, 2.4), ring(10, 16, 2.8), ring(17, 17, 1.7)] },
  // Fine horizontal lines → mudstone
  mudstone: { w: 8, h: 6, kids: [seg(0, 3, 8, 3, 0.8)] },
};
// A lithology without a named symbol takes the next texture in turn.
const textureFor = (k, i) => TEXTURE[k] ?? Object.values(TEXTURE)[i % Object.keys(TEXTURE).length];

// One stacked series per layer (single category column). With the y-axis
// reversed + normal stacking, series[0] (the shallowest layer) sits at the top.
const seen = new Set();
const series = data.map((d) => {
  const firstOfKind = !seen.has(d[LITHOLOGY]);
  seen.add(d[LITHOLOGY]);
  return {
    name: cap(d[LITHOLOGY]),
    color: `url(#litho-${lithoOrder.indexOf(d[LITHOLOGY])})`,
    showInLegend: firstOfKind,
    data: [{ y: d[BOTTOM] - d[TOP], formation: d[FORMATION], age: d[AGE] }],
  };
});

// --- Chart ------------------------------------------------------------------
Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "column",
    backgroundColor: "transparent",
    animation: false,
    spacing: [24, 28, 24, 24],
    style: { fontFamily: "inherit" },
    events: {
      // Inject lithology patterns into the chart SVG <defs> so `url(#litho-*)`
      // fills resolve (the core bundle ships no pattern-fill module).
      load() {
        const R = this.renderer;
        lithoOrder.forEach((k, i) => {
          const tex = textureFor(k, i);
          const pat = R.createElement("pattern").attr({
            id: `litho-${i}`,
            patternUnits: "userSpaceOnUse",
            width: tex.w,
            height: tex.h,
          });
          // tinted background — identical hue across light/dark themes
          R.createElement("rect").attr({ width: tex.w, height: tex.h, fill: tintFor[k], "fill-opacity": 0.58 }).add(pat);
          tex.kids.forEach((c) => R.createElement(c.tag).attr(c.attrs).add(pat));
          pat.add(R.defs);
        });

        // --- Left-side geologic time scale: group consecutive layers by period
        // and draw a labelled bracket spanning each period's depth range. This
        // fills the otherwise-empty left band and satisfies the spec hint that
        // age/period names belong on the left side.
        const periods = [];
        data.forEach((d) => {
          const name = String(d[AGE] ?? "").split(" · ")[0];
          const prev = periods[periods.length - 1];
          if (prev && prev.name === name) prev.bottom = d[BOTTOM];
          else periods.push({ name, top: d[TOP], bottom: d[BOTTOM] });
        });
        const yA = this.yAxis[0];
        const xLine = this.plotLeft + 34; // vertical spine of the bracket
        const xTip = xLine + 16; // horizontal caps point toward the column
        periods.forEach((p) => {
          const yTop = yA.toPixels(p.top);
          const yBot = yA.toPixels(p.bottom);
          R.path(["M", xTip, yTop, "L", xLine, yTop, "L", xLine, yBot, "L", xTip, yBot])
            .attr({ stroke: t.inkSoft, "stroke-width": 1.5, fill: "none" })
            .add();
          R.text(p.name, xTip + 14, (yTop + yBot) / 2 + 6)
            .attr({ align: "left" })
            .css({ color: t.ink, fontSize: "17px", fontWeight: "600" })
            .add();
        });
      },
    },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "column-stratigraphic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: "Synthetic borehole BH-1 · lithology by fill pattern",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    categories: ["BH-1"],
    visible: false,
  },
  yAxis: {
    min: 0,
    max: total,
    reversed: true, // depth increases downward
    reversedStacks: false, // keep series[0] (shallowest) at the top of the stack
    tickInterval: 50,
    title: { text: "Depth below surface (m)", style: { color: t.inkSoft, fontSize: "16px" } },
    gridLineColor: t.grid,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    labels: { format: "{value} m", style: { color: t.inkSoft, fontSize: "14px" } },
  },
  legend: {
    title: { text: LITHOLOGY, style: { color: t.ink, fontSize: "14px", fontWeight: "600" } },
    layout: "vertical",
    align: "right",
    verticalAlign: "middle",
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
    symbolRadius: 2,
    symbolHeight: 16,
    symbolWidth: 16,
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    borderWidth: 1,
    borderRadius: 6,
    padding: 14,
    itemMarginBottom: 6,
  },
  tooltip: {
    followPointer: true,
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    style: { color: t.ink, fontSize: "14px" },
    formatter() {
      const p = this.point;
      return `<b>${p.formation}</b><br>${this.series.name} · ${p.age}<br>Thickness: ${p.y} m`;
    },
  },
  plotOptions: {
    series: {
      animation: false,
      states: { hover: { enabled: false }, inactive: { opacity: 1 } },
      events: { legendItemClick: () => false }, // legend is static: layers keep their depths
    },
    column: {
      stacking: "normal",
      borderColor: t.ink, // solid layer-boundary lines
      borderWidth: 1.5,
      groupPadding: 0.05,
      pointPadding: 0,
      maxPointWidth: 520,
      dataLabels: {
        enabled: true,
        inside: true,
        align: "center",
        verticalAlign: "middle",
        useHTML: true,
        allowOverlap: true,
        crop: false,
        overflow: "allow",
        formatter() {
          const p = this.point;
          const formation = p.formation || p.options.formation;
          const age = p.age || p.options.age;
          return (
            `<div style="text-align:center;background:${t.pageBg}d9;border:1px solid ${t.grid};` +
            `border-radius:5px;padding:3px 10px;white-space:nowrap;">` +
            `<span style="color:${t.ink};font-weight:600;font-size:15px;">${formation}</span><br>` +
            `<span style="color:${t.inkSoft};font-size:12px;">${age}</span></div>`
          );
        },
        style: { textOutline: "none" },
      },
    },
  },
  series,
});
