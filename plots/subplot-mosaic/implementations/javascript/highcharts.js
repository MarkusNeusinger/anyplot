// anyplot.ai
// subplot-mosaic: Mosaic Subplot Layout with Varying Sizes
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-09-09

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
// "muted" semantic anchor (other/rest) — not in ANYPLOT_TOKENS, so derive it
// the same way the harness derives inkSoft/grid (theme-adaptive, off ink).
const MUTED = t.theme === "dark" ? "#A8A79F" : "#6B6A63";

// Constants
// Mosaic layout, one entry per panel in the order the panels appear in the data.
// `area` is the CSS grid-template-areas name; "." in the template is a gap.
const LAYOUT = [
  { area: "overview", type: "spline", tier: "primary", yTitle: true },
  { area: "detail1", type: "column", tier: "secondary" },
  { area: "detail2", type: "area", tier: "secondary" },
  { area: "metric0", type: "bar", tier: "tertiary", higherIsBetter: true },
  { area: "metric1", type: "bar", tier: "tertiary", higherIsBetter: true },
  { area: "metric2", type: "bar", tier: "tertiary", higherIsBetter: false },
];
// How a KPI unit prints; a unit not listed here prints as a suffix, one decimal.
const UNIT_FORMAT = { $: { prefix: "$", digits: 2, deltaSuffix: "" } };
const TEMPLATE =
  `"overview overview overview overview overview overview" ` +
  `"overview overview overview overview overview overview" ` +
  `"detail1 detail1 detail1 detail2 detail2 detail2" ` +
  `"metric0 metric0 . metric1 metric1 metric2"`;

// Columns: set these to your data's column names
const PANEL = "Panel";  // role: extra
const X = "Category";  // role: x
const SERIES = "Series";  // role: extra
const Y = "Value";  // role: y
const UNIT = "Unit";  // role: extra

// Data: replace this block with your own records, one object per row
// (retail-operations dashboard, in-memory and deterministic)
const data = [
  ...["North", "South", "West"].flatMap((region, r) =>
    [
      [82, 85, 88, 84, 91, 95, 93, 98, 101, 99, 104, 108],
      [55, 58, 57, 60, 62, 59, 64, 66, 63, 68, 67, 70],
      [40, 44, 42, 47, 45, 50, 48, 52, 55, 51, 56, 58],
    ][r].map((v, i) => ({ [PANEL]: "Weekly Revenue by Region", [X]: `Wk ${i + 1}`, [SERIES]: region, [Y]: v, [UNIT]: "Revenue ($k)" }))
  ),
  ...[
    ["Electronics", 1240],
    ["Apparel", 2860],
    ["Home Goods", 1975],
    ["Sporting Goods", 1330],
    ["Beauty", 2100],
  ].map(([c, v]) => ({ [PANEL]: "Units Sold by Category", [X]: c, [SERIES]: "Units", [Y]: v, [UNIT]: "Units" })),
  ...[
    ["9a", 120], ["10a", 180], ["11a", 240], ["12p", 310], ["1p", 360], ["2p", 340],
    ["3p", 300], ["4p", 280], ["5p", 260], ["6p", 320], ["7p", 410], ["8p", 260],
  ].map(([h, v]) => ({ [PANEL]: "Foot Traffic by Hour", [X]: h, [SERIES]: "Visitors", [Y]: v, [UNIT]: "Visitors" })),
  ...[
    ["Conversion Rate", 3.8, 4.5, "%"],
    ["Avg. Basket Size", 61.5, 58.0, "$"],
    ["Return Rate", 2.1, 3.0, "%"],
  ].flatMap(([title, actual, target, unit]) => [
    { [PANEL]: title, [X]: "Actual", [SERIES]: "Value", [Y]: actual, [UNIT]: unit },
    { [PANEL]: title, [X]: "Target", [SERIES]: "Value", [Y]: target, [UNIT]: unit },
  ]),
];

// Plot: reads only data and the constants above
// A panel needs a LAYOUT slot; the mosaic holds LAYOUT.length panels.
const panels = [...new Set(data.map((d) => d[PANEL]))].slice(0, LAYOUT.length);

const root = document.getElementById("container");

const header = document.createElement("div");
header.style.cssText = `padding:20px 28px 6px; font-size:22px; font-weight:600; color:${t.ink}; font-family:inherit;`;
header.textContent = "subplot-mosaic · javascript · highcharts · anyplot.ai";
root.appendChild(header);

const mosaic = document.createElement("div");
mosaic.style.cssText = [
  "display:grid",
  "grid-template-columns:repeat(6, 1fr)",
  "grid-template-rows:1.35fr 1.35fr 1.1fr 0.85fr",
  `grid-template-areas:${TEMPLATE}`,
  "gap:18px",
  "margin:8px 28px 26px",
  "height:calc(100% - 66px)",
].join(";");
root.appendChild(mosaic);

// Tiered card chrome — a soft lift on the dominant panel, a flatter and more
// compact treatment on the small KPI tiles — so the mosaic reads as a
// deliberate hierarchy. A helper because it runs once per panel (six cards).
function makeCell(area, id, tier) {
  const card = document.createElement("div");
  const pad = tier === "tertiary" ? "10px 16px" : "14px 18px";
  const radius = tier === "tertiary" ? "10px" : "12px";
  const shadow =
    tier === "primary" ? (t.theme === "dark" ? "0 2px 8px rgba(0,0,0,0.4)" : "0 2px 8px rgba(0,0,0,0.08)") : "none";
  card.style.cssText = `grid-area:${area}; background:${t.elevatedBg}; border-radius:${radius}; padding:${pad}; min-width:0; min-height:0; box-shadow:${shadow};`;
  const mount = document.createElement("div");
  mount.id = id;
  mount.style.cssText = "width:100%; height:100%;";
  card.appendChild(mount);
  mosaic.appendChild(card);
  return mount;
}

const mounts = panels.map((_, i) => makeCell(LAYOUT[i].area, `cell-${LAYOUT[i].area}`, LAYOUT[i].tier));

// The template's "." is a genuinely empty grid cell; a faint tint and a dashed
// border make it read as deliberate structure, not a missing panel. It sits
// where "." is in TEMPLATE: row 4, column 3.
const gapCell = document.createElement("div");
gapCell.style.cssText = `grid-column:3 / 4; grid-row:4 / 5; border-radius:10px; border:1px dashed ${t.inkSoft}; background:${t.grid}; opacity:0.6;`;
mosaic.appendChild(gapCell);

const panelCharts = panels.map((panel, i) => {
  const { type, tier, yTitle, higherIsBetter } = LAYOUT[i];
  const rows = data.filter((d) => d[PANEL] === panel);
  const xs = [...new Set(rows.map((d) => d[X]))];
  const names = [...new Set(rows.map((d) => d[SERIES]))];
  const small = tier === "tertiary";
  const tick = small ? "13px" : tier === "secondary" ? "12px" : "13px";
  const base = {
    chart: { type, backgroundColor: "transparent", animation: false, style: { fontFamily: "inherit" } },
    palette: { colorScheme: t.theme },
    credits: { enabled: false },
    colors: t.palette,
    title: {
      text: panel,
      align: "left",
      style: { color: t.ink, fontSize: tier === "primary" ? "18px" : small ? "15px" : "16px", fontWeight: "600" },
    },
    legend: { enabled: false },
  };

  if (small) {
    // KPI tile: actual vs. target, with a signed delta so the story does not
    // rest on the green/amber hue alone.
    const [actual, target] = rows;
    const unit = actual[UNIT];
    const { prefix = "", digits = 1, deltaSuffix = "pp" } = UNIT_FORMAT[unit] ?? {};
    const suffix = prefix ? "" : unit;
    const fmt = (v) => `${prefix}${v.toFixed(digits)}${suffix}`;
    const delta = actual[Y] - target[Y];
    const good = higherIsBetter ? delta >= 0 : delta <= 0;
    const statusColor = good ? t.palette[0] : t.amber;
    const deltaText = `${delta >= 0 ? "+" : "-"}${prefix}${Math.abs(delta).toFixed(digits)}${deltaSuffix} vs target`;
    return Highcharts.chart(mounts[i].id, {
      ...base,
      subtitle: { text: deltaText, align: "left", style: { color: statusColor, fontSize: "13px", fontWeight: "600" } },
      xAxis: { categories: xs, lineWidth: 0, tickLength: 0, labels: { style: { color: t.inkSoft, fontSize: tick } } },
      yAxis: { title: { text: null }, lineWidth: 0, gridLineColor: t.grid, labels: { enabled: false } },
      plotOptions: {
        series: {
          animation: false,
          dataLabels: {
            enabled: true,
            style: { color: t.ink, fontSize: "13px", fontWeight: "600", textOutline: "none" },
            formatter() {
              return fmt(this.y);
            },
          },
        },
        bar: { borderWidth: 0, pointPadding: 0.15, groupPadding: 0.1 },
      },
      series: [{ name: names[0], data: [{ y: actual[Y], color: statusColor }, { y: target[Y], color: MUTED }] }],
    });
  }

  const primary = tier === "primary";
  return Highcharts.chart(mounts[i].id, {
    ...base,
    xAxis: {
      categories: xs,
      ...(primary ? { lineColor: t.inkSoft, tickColor: t.inkSoft } : { lineWidth: 0, tickLength: 0 }),
      labels: { style: { color: t.inkSoft, fontSize: tick } },
    },
    yAxis: {
      title: yTitle ? { text: rows[0][UNIT], style: { color: t.inkSoft, fontSize: "14px" } } : { text: null },
      ...(primary ? {} : { lineWidth: 0 }),
      gridLineColor: t.grid,
      labels: { style: { color: t.inkSoft, fontSize: tick } },
    },
    legend: primary ? { enabled: true, itemStyle: { color: t.inkSoft, fontSize: "13px" }, itemHoverStyle: { color: t.ink } } : { enabled: false },
    plotOptions: {
      series: { animation: false, ...(primary ? { lineWidth: 3, marker: { radius: 6 } } : {}) },
      column: { borderWidth: 0 },
      area: { fillOpacity: 0.18, lineWidth: 2.5, marker: { enabled: false } },
    },
    series: names.map((name) => ({
      name,
      data: xs.map((x) => rows.find((d) => d[X] === x && d[SERIES] === name)?.[Y] ?? null),
      ...(type === "column" ? { colorByPoint: true } : {}),
      ...(type === "area" ? { color: t.palette[0] } : {}),
    })),
  });
});

// A brand-new mount's percentage height resolves to 0 the instant
// Highcharts.chart() reads it (CSS Grid rows have not settled yet), so every
// panel is created at Highcharts' 400px fallback. chart.reflow() still trusts
// the container's CSS height, so set each chart's real pixel size from its
// mount's post-layout box after two animation frames, then signal the harness.
requestAnimationFrame(() => {
  requestAnimationFrame(() => {
    panelCharts.forEach((chart, i) => {
      const rect = mounts[i].getBoundingClientRect();
      chart.setSize(rect.width, rect.height, false);
    });
    window.__anyplotReady = true;
  });
});
