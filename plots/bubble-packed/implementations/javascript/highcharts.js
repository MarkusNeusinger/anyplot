// anyplot.ai
// bubble-packed: Basic Packed Bubble Chart
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-08-24
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Seeded generator (the browser has no seeded RNG): fixed-seed LCG.
let seed = 42;
function rand() {
  seed = (seed * 1103515245 + 12345) & 0x7fffffff;
  return seed / 0x7fffffff;
}

// Columns: set these to your data's column names
const LABEL = "Service"; // role: label
const VALUE = "Monthly spend ($K)"; // role: value
const GROUP = "Team"; // role: group

// Data: replace this block with your own records, one object per row
// Monthly cloud infrastructure spend by service, grouped by owning team.
const data = [
  { [LABEL]: "Compute", [VALUE]: 210, [GROUP]: "Platform" },
  { [LABEL]: "Storage", [VALUE]: 165, [GROUP]: "Platform" },
  { [LABEL]: "Networking", [VALUE]: 98, [GROUP]: "Platform" },
  { [LABEL]: "Load Balancer", [VALUE]: 54, [GROUP]: "Platform" },
  { [LABEL]: "CDN", [VALUE]: 72, [GROUP]: "Platform" },
  { [LABEL]: "Registry", [VALUE]: 31, [GROUP]: "Platform" },
  { [LABEL]: "Warehouse", [VALUE]: 188, [GROUP]: "Data" },
  { [LABEL]: "ETL Pipeline", [VALUE]: 124, [GROUP]: "Data" },
  { [LABEL]: "Data Lake", [VALUE]: 96, [GROUP]: "Data" },
  { [LABEL]: "Streaming", [VALUE]: 58, [GROUP]: "Data" },
  { [LABEL]: "Backups", [VALUE]: 42, [GROUP]: "Data" },
  { [LABEL]: "Cache", [VALUE]: 27, [GROUP]: "Data" },
  { [LABEL]: "Analytics", [VALUE]: 143, [GROUP]: "Growth" },
  { [LABEL]: "Marketing Auto.", [VALUE]: 82, [GROUP]: "Growth" },
  { [LABEL]: "A/B Testing", [VALUE]: 67, [GROUP]: "Growth" },
  { [LABEL]: "Personalization", [VALUE]: 55, [GROUP]: "Growth" },
  { [LABEL]: "Notifications", [VALUE]: 38, [GROUP]: "Growth" },
  { [LABEL]: "Experiments", [VALUE]: 24, [GROUP]: "Growth" },
  { [LABEL]: "Identity & Access", [VALUE]: 112, [GROUP]: "Security" },
  { [LABEL]: "Secrets Manager", [VALUE]: 45, [GROUP]: "Security" },
  { [LABEL]: "Threat Detection", [VALUE]: 39, [GROUP]: "Security" },
  { [LABEL]: "Audit Logging", [VALUE]: 33, [GROUP]: "Security" },
  { [LABEL]: "Compliance Scans", [VALUE]: 28, [GROUP]: "Security" },
  { [LABEL]: "WAF", [VALUE]: 21, [GROUP]: "Security" },
];

// Plot: reads only data and the constants above
const GROUPS = [...new Set(data.map((d) => d[GROUP]))];
const ITEMS = data.map((d) => ({ label: d[LABEL], value: d[VALUE], group: d[GROUP] }));

// --- Layout: pack circles via a small force simulation -----------------------
// Radius scales with sqrt(value) so circle AREA (not radius) is proportional
// to spend, then positions relax so same-group circles nestle tightly while
// different-group circles keep a visible gap — a manual stand-in for the
// packedbubble series type, which lives in highcharts-more and isn't loaded.
const MAX_VALUE = Math.max(...ITEMS.map((d) => d.value));
const RADIUS_SCALE = 122 / Math.sqrt(MAX_VALUE);
const radiusFor = (value) => RADIUS_SCALE * Math.sqrt(value);

// Fit a data label to its circle: prefer a two-line "name + value" label,
// fall back to a single shrunk-to-fit line, then an ellipsis-truncated line,
// so text never spills past the bubble's edge regardless of radius.
const LABEL_PAD = 0.86;
const AVG_CHAR_WIDTH = 0.6;
const MIN_FONT = 9;
const MAX_FONT = 14;
function fitLabel(name, value, radius) {
  const usableWidth = radius * 2 * LABEL_PAD;
  const fits = (text, fontSize) => text.length * fontSize * AVG_CHAR_WIDTH <= usableWidth;

  let fontSize = Math.min(MAX_FONT, Math.max(MIN_FONT, Math.round(radius * 2 * 0.16)));
  const valueLine = `$${value}K`;
  const twoLineHeight = fontSize * 1.15 * 2;
  if (twoLineHeight <= usableWidth && fits(name, fontSize) && fits(valueLine, fontSize)) {
    return { text: `${name}<br/>${valueLine}`, fontSize };
  }

  while (fontSize > MIN_FONT && !fits(name, fontSize)) {
    fontSize -= 1;
  }
  if (fits(name, fontSize)) {
    return { text: name, fontSize };
  }

  const maxChars = Math.floor(usableWidth / (fontSize * AVG_CHAR_WIDTH));
  if (maxChars < 3) return null;
  return { text: `${name.slice(0, maxChars - 1)}…`, fontSize };
}

const GROUP_START_RADIUS = 220;
const nodes = ITEMS.map((item) => {
  const groupIndex = GROUPS.indexOf(item.group);
  const theta = Math.PI / 4 + groupIndex * (Math.PI / 2);
  const cx = GROUP_START_RADIUS * Math.cos(theta);
  const cy = GROUP_START_RADIUS * Math.sin(theta);
  const r = radiusFor(item.value);
  return {
    ...item,
    groupIndex,
    r,
    labelPlan: fitLabel(item.label, item.value, r),
    x: cx + (rand() - 0.5) * 160,
    y: cy + (rand() - 0.5) * 160,
  };
});

const ITERATIONS = 480;
const GROUP_PULL = 0.04;
const CENTER_PULL = 0.006;
const SAME_GROUP_GAP = 4;
const DIFF_GROUP_GAP = 22;

for (let iter = 0; iter < ITERATIONS; iter += 1) {
  const centroids = GROUPS.map((_, gi) => {
    const members = nodes.filter((n) => n.groupIndex === gi);
    const sx = members.reduce((s, n) => s + n.x, 0) / members.length;
    const sy = members.reduce((s, n) => s + n.y, 0) / members.length;
    return { x: sx, y: sy };
  });

  nodes.forEach((n) => {
    const c = centroids[n.groupIndex];
    n.x += (c.x - n.x) * GROUP_PULL;
    n.y += (c.y - n.y) * GROUP_PULL;
    n.x += (0 - n.x) * CENTER_PULL;
    n.y += (0 - n.y) * CENTER_PULL;
  });

  for (let pass = 0; pass < 3; pass += 1) {
    for (let i = 0; i < nodes.length; i += 1) {
      for (let j = i + 1; j < nodes.length; j += 1) {
        const a = nodes[i];
        const b = nodes[j];
        let dx = b.x - a.x;
        let dy = b.y - a.y;
        let dist = Math.sqrt(dx * dx + dy * dy);
        if (dist < 1e-3) {
          dx = (rand() - 0.5) * 0.5;
          dy = (rand() - 0.5) * 0.5;
          dist = Math.sqrt(dx * dx + dy * dy) || 1e-3;
        }
        const gap = a.groupIndex === b.groupIndex ? SAME_GROUP_GAP : DIFF_GROUP_GAP;
        const minDist = a.r + b.r + gap;
        if (dist < minDist) {
          const overlap = (minDist - dist) / 2;
          const ux = dx / dist;
          const uy = dy / dist;
          a.x -= ux * overlap;
          a.y -= uy * overlap;
          b.x += ux * overlap;
          b.y += uy * overlap;
        }
      }
    }
  }
}

// Center the packed cluster on the origin using its true bounding box.
const minX = Math.min(...nodes.map((n) => n.x - n.r));
const maxX = Math.max(...nodes.map((n) => n.x + n.r));
const minY = Math.min(...nodes.map((n) => n.y - n.r));
const maxY = Math.max(...nodes.map((n) => n.y + n.r));
const offsetX = (minX + maxX) / 2;
const offsetY = (minY + maxY) / 2;
nodes.forEach((n) => {
  n.x -= offsetX;
  n.y -= offsetY;
});
const clusterWidth = maxX - minX;
const clusterHeight = maxY - minY;

// --- Chart -------------------------------------------------------------------
// Position carries no meaning here — only size (area = spend) and color
// (team) do. Core bundle has no packedbubble series (that lives in a module
// that isn't loaded), so the pack above feeds plain "scatter" points with a
// per-point marker.radius, one series per group for a clean color legend.
const series = GROUPS.map((group, gi) => ({
  name: group,
  type: "scatter",
  color: t.palette[gi],
  data: nodes
    .filter((n) => n.groupIndex === gi)
    .map((n) => ({
      x: n.x,
      y: n.y,
      name: n.label,
      marker: { radius: n.r },
      custom: { value: n.value, radius: n.r },
      dataLabels: n.labelPlan
        ? { enabled: true, format: n.labelPlan.text, style: { fontSize: `${n.labelPlan.fontSize}px` } }
        : { enabled: false },
    })),
}));

Highcharts.chart(
  "container",
  {
    chart: {
      type: "scatter",
      backgroundColor: "transparent",
      animation: false,
      style: { fontFamily: "inherit" },
    },
    palette: { colorScheme: t.theme },
    credits: { enabled: false },
    colors: t.palette,
    title: {
      text: "bubble-packed · javascript · highcharts · anyplot.ai",
      style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
    },
    subtitle: {
      text: `Monthly cloud spend by service ($K) — circle area = spend, color = team`,
      style: { color: t.inkSoft, fontSize: "14px" },
    },
    xAxis: { visible: false },
    yAxis: { visible: false },
    legend: {
      enabled: true,
      layout: "horizontal",
      align: "center",
      verticalAlign: "bottom",
      itemStyle: { color: t.inkSoft, fontSize: "14px" },
      itemHoverStyle: { color: t.ink },
    },
    tooltip: {
      useHTML: true,
      backgroundColor: t.elevatedBg,
      borderColor: t.grid,
      style: { color: t.ink, fontSize: "13px" },
      pointFormatter: function pointFormatter() {
        const swatch =
          `<span style="display:inline-block;width:9px;height:9px;border-radius:50%;` +
          `background:${this.color};margin-right:5px;"></span>`;
        return (
          `<b>${this.name}</b><br/>${swatch}${this.series.name}<br/>` + `$${this.custom.value}K / month`
        );
      },
    },
    plotOptions: {
      series: {
        animation: false,
        marker: {
          symbol: "circle",
          lineColor: t.pageBg,
          lineWidth: 2,
          states: { hover: { lineWidthPlus: 2 } },
        },
        dataLabels: {
          style: { color: "contrast", textOutline: "1px contrast", fontWeight: "600" },
        },
      },
    },
    series,
  },
  function onLoad(chart) {
    // marker.radius is fixed CSS px regardless of axis scale, so spacing may
    // only ever be spread OUT (scale >= 1) to use the plot area — shrinking
    // (scale < 1) would pull circle centers closer than their fixed radii
    // and create real overlaps. The pack was sized to comfortably undershoot
    // the plot area, so the fitted scale below is expected to land above 1.
    const fitScale = Math.min(chart.plotWidth / clusterWidth, chart.plotHeight / clusterHeight);
    const scale = Math.max(1, fitScale * 0.97);
    const halfW = chart.plotWidth / (2 * scale);
    const halfH = chart.plotHeight / (2 * scale);
    chart.xAxis[0].setExtremes(-halfW, halfW, false);
    chart.yAxis[0].setExtremes(-halfH, halfH, true);
  },
);
