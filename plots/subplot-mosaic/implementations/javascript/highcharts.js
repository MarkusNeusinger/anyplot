// anyplot.ai
// subplot-mosaic: Mosaic Subplot Layout with Varying Sizes
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-16

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
// "muted" semantic anchor (other/rest) — not in ANYPLOT_TOKENS, so derive it
// the same way the harness derives inkSoft/grid (theme-adaptive, off ink).
const MUTED = t.theme === "dark" ? "#A8A79F" : "#6B6A63";

// Columns: set these to your data's column names
const PANEL = "Panel"; // role: x
const LABEL = "Label"; // role: extra
const SERIES = "Series"; // role: z
const VALUE = "Value"; // role: y
const PREFIX = "Prefix"; // role: extra
const SUFFIX = "Suffix"; // role: extra
const DIRECTION = "Better direction"; // role: extra

// Data: retail-operations scenario, one object per row
const NO_KPI = { [PREFIX]: null, [SUFFIX]: null, [DIRECTION]: null };
const data = [
  ...["North", "South", "West"].flatMap((region, r) =>
    [
      [82, 85, 88, 84, 91, 95, 93, 98, 101, 99, 104, 108],
      [55, 58, 57, 60, 62, 59, 64, 66, 63, 68, 67, 70],
      [40, 44, 42, 47, 45, 50, 48, 52, 55, 51, 56, 58],
    ][r].map((v, i) => ({ [PANEL]: "Weekly Revenue by Region", [LABEL]: `Wk ${i + 1}`, [SERIES]: region, [VALUE]: v, ...NO_KPI })),
  ),
  ...[
    ["Electronics", 1240],
    ["Apparel", 2860],
    ["Home Goods", 1975],
    ["Sporting Goods", 1330],
    ["Beauty", 2100],
  ].map(([label, v]) => ({ [PANEL]: "Units Sold by Category", [LABEL]: label, [SERIES]: "Units", [VALUE]: v, ...NO_KPI })),
  ...[
    ["9a", 120], ["10a", 180], ["11a", 240], ["12p", 310], ["1p", 360], ["2p", 340],
    ["3p", 300], ["4p", 280], ["5p", 260], ["6p", 320], ["7p", 410], ["8p", 260],
  ].map(([label, v]) => ({ [PANEL]: "Foot Traffic by Hour", [LABEL]: label, [SERIES]: "Visitors", [VALUE]: v, ...NO_KPI })),
  ...[
    ["Conversion Rate", null, "%", 1, 3.8, 4.5],
    ["Avg. Basket Size", "$", null, 1, 61.5, 58.0],
    ["Return Rate", null, "%", -1, 2.1, 3.0],
  ].flatMap(([panel, prefix, suffix, direction, actual, target]) =>
    [actual, target].map((v, k) => ({
      [PANEL]: panel, [LABEL]: k === 0 ? "Actual" : "Target", [SERIES]: "KPI", [VALUE]: v,
      [PREFIX]: prefix, [SUFFIX]: suffix, [DIRECTION]: direction,
    })),
  ),
];

// Plot: reads only data and the constants above
// --- Layout (mosaic grid built as DOM; each cell mounts its own Highcharts
//     instance, exactly like matplotlib's ASCII subplot_mosaic strings but
//     expressed as CSS grid-template-areas — "." marks a deliberate gap) -----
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
  `grid-template-areas:` +
    `"overview overview overview overview overview overview" ` +
    `"overview overview overview overview overview overview" ` +
    `"detail1 detail1 detail1 detail2 detail2 detail2" ` +
    `"metric0 metric0 . metric1 metric1 metric2"`,
  "gap:18px",
  "margin:8px 28px 26px",
  "height:calc(100% - 66px)",
].join(";");
root.appendChild(mosaic);

// Tiered card chrome — a soft lift on the dominant overview panel, a flatter
// and more compact treatment on the small KPI tiles — so the mosaic reads as
// a deliberate hierarchy rather than six identically-styled boxes.
function makeCell(area, id, tier) {
  const card = document.createElement("div");
  const pad = tier === "tertiary" ? "10px 16px" : "14px 18px";
  const radius = tier === "tertiary" ? "10px" : "12px";
  const shadow =
    tier === "primary"
      ? t.theme === "dark"
        ? "0 2px 8px rgba(0,0,0,0.4)"
        : "0 2px 8px rgba(0,0,0,0.08)"
      : "none";
  card.style.cssText = `grid-area:${area}; background:${t.elevatedBg}; border-radius:${radius}; padding:${pad}; min-width:0; min-height:0; box-shadow:${shadow};`;
  const mount = document.createElement("div");
  mount.id = id;
  mount.style.cssText = "width:100%; height:100%;";
  card.appendChild(mount);
  mosaic.appendChild(card);
  return mount;
}

// Panels in layout order: the grid area and tier of each cell come from the
// layout, the chart type and the title from the table. The "." cell has no
// area name, so no element is created for it and it stays a blank gap.
const cells = [
  { area: "overview", tier: "primary", type: "spline", titleSize: "18px" },
  { area: "detail1", tier: "secondary", type: "column", titleSize: "16px" },
  { area: "detail2", tier: "secondary", type: "area", titleSize: "16px" },
  { area: "metric0", tier: "tertiary", type: "bar", titleSize: "14px" },
  { area: "metric1", tier: "tertiary", type: "bar", titleSize: "14px" },
  { area: "metric2", tier: "tertiary", type: "bar", titleSize: "14px" },
];
const panels = [...new Set(data.map((d) => d[PANEL]))].slice(0, cells.length);
const mounts = panels.map((_, i) => makeCell(cells[i].area, `cell-${cells[i].area}`, cells[i].tier));

// Shared chrome for every panel
const base = (type) => ({
  palette: { colorScheme: t.theme },
  chart: { type, backgroundColor: "transparent", animation: false, style: { fontFamily: "inherit" } },
  credits: { enabled: false },
  colors: t.palette,
  legend: { enabled: false },
});

// --- Plot --------------------------------------------------------------------
const panelCharts = panels.map((panel, i) => {
  const rows = data.filter((d) => d[PANEL] === panel);
  const { type, titleSize } = cells[i];
  const labels = [...new Set(rows.map((d) => d[LABEL]))];
  const names = [...new Set(rows.map((d) => d[SERIES]))];
  const title = { text: panel, align: "left", style: { color: t.ink, fontSize: titleSize, fontWeight: "600" } };

  // Overview: wide dominant panel, one spline per region
  if (type === "spline") {
    return Highcharts.chart(mounts[i].id, {
      ...base(type),
      title,
      legend: { enabled: true, itemStyle: { color: t.inkSoft, fontSize: "13px" }, itemHoverStyle: { color: t.ink } },
      xAxis: {
        categories: labels,
        lineColor: t.inkSoft,
        tickColor: t.inkSoft,
        labels: { style: { color: t.inkSoft, fontSize: "13px" } },
      },
      yAxis: {
        title: { text: "Revenue ($k)", style: { color: t.inkSoft, fontSize: "14px" } },
        gridLineColor: t.grid,
        labels: { style: { color: t.inkSoft, fontSize: "13px" } },
      },
      plotOptions: { series: { animation: false, lineWidth: 3, marker: { radius: 6 } } },
      series: names.map((name) => ({
        name,
        data: labels.map((l) => rows.find((d) => d[SERIES] === name && d[LABEL] === l)?.[VALUE] ?? null),
      })),
    });
  }

  // Detail panels: column and area, with three to five y ticks to read values
  if (type === "column" || type === "area") {
    return Highcharts.chart(mounts[i].id, {
      ...base(type),
      title,
      xAxis: {
        categories: labels,
        lineWidth: 0,
        tickLength: 0,
        labels: { style: { color: t.inkSoft, fontSize: "12px" } },
      },
      yAxis: {
        title: { text: null },
        lineWidth: 0,
        tickAmount: 4,
        gridLineColor: t.grid,
        labels: { style: { color: t.inkSoft, fontSize: "12px" } },
      },
      plotOptions: {
        series: { animation: false },
        column: { borderWidth: 0 },
        area: { fillOpacity: 0.18, lineWidth: 2.5, marker: { enabled: false } },
      },
      series: [
        {
          name: names[0],
          data: labels.map((l) => rows.find((d) => d[LABEL] === l)?.[VALUE] ?? null),
          ...(type === "column" ? { colorByPoint: true } : { color: t.palette[0] }),
        },
      ],
    });
  }

  // KPI tiles: actual vs. target; the delta text carries the status next to the bar color
  const { [PREFIX]: prefix, [SUFFIX]: suffix, [DIRECTION]: direction } = rows[0];
  const [pre, suf] = [prefix ?? "", suffix ?? ""];
  const digits = pre ? 2 : 1;
  const format = (v) => (v == null ? "" : `${pre}${v.toFixed(digits)}${suf}`);
  const [actual, target] = rows.map((d) => d[VALUE]);
  const delta = actual != null && target != null ? actual - target : null;
  const good = delta != null && delta * direction >= 0;
  const statusColor = good ? t.palette[0] : t.amber;
  const deltaText =
    delta == null
      ? ""
      : `${delta >= 0 ? "+" : "-"}${pre}${Math.abs(delta).toFixed(digits)}${suf ? "pp" : ""} · ${good ? "on track" : "off track"}`;
  return Highcharts.chart(mounts[i].id, {
    ...base(type),
    title,
    subtitle: { text: deltaText, align: "left", style: { color: t.ink, fontSize: "13px", fontWeight: "600" } },
    xAxis: {
      categories: labels,
      lineWidth: 0,
      tickLength: 0,
      labels: { style: { color: t.inkSoft, fontSize: "12px" } },
    },
    yAxis: { title: { text: null }, lineWidth: 0, gridLineColor: t.grid, labels: { enabled: false } },
    plotOptions: {
      series: {
        animation: false,
        dataLabels: {
          enabled: true,
          style: { color: t.ink, fontSize: "12px", fontWeight: "600", textOutline: "none" },
          formatter() {
            return format(this.y);
          },
        },
      },
      bar: { borderWidth: 0, pointPadding: 0.15, groupPadding: 0.1 },
    },
    series: [
      {
        name: names[0],
        data: labels.map((l, k) => ({
          y: rows.find((d) => d[LABEL] === l)?.[VALUE] ?? null,
          color: k === 0 ? statusColor : MUTED,
        })),
      },
    ],
  });
});

// A brand-new mount's percentage height resolves to 0 the instant
// Highcharts.chart() reads it (CSS Grid rows haven't settled a layout pass
// yet), so every panel above was created at Highcharts' 400px fallback.
// chart.reflow() alone doesn't fix this — it still trusts the container's
// computed CSS height, which stays wrong for a percentage-height mount in
// some Chromium timing cases — so set each chart's real pixel size directly
// from its mount's post-layout bounding box once two animation frames have
// let the grid settle, then signal the harness explicitly.
requestAnimationFrame(() => {
  requestAnimationFrame(() => {
    panelCharts.forEach((chart, i) => {
      const rect = mounts[i].getBoundingClientRect();
      chart.setSize(rect.width, rect.height, false);
    });
    window.__anyplotReady = true;
  });
});
