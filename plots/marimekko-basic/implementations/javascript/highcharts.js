// anyplot.ai
// marimekko-basic: Basic Marimekko Chart
// Library: highcharts 12.6.0 | JavaScript 22.23.1
// Quality: pending | Created: 2026-07-24

//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const REGION = "Region"; // role: x_category
const PRODUCT = "Product line"; // role: y_category
const REVENUE = "Revenue ($M)"; // role: value

// Data: revenue ($M) by region and product line, one record per cell
const data = [
    { [REGION]: "North America", [PRODUCT]: "Cloud Services", [REVENUE]: 420 },
    { [REGION]: "North America", [PRODUCT]: "Software Licenses", [REVENUE]: 310 },
    { [REGION]: "North America", [PRODUCT]: "Hardware", [REVENUE]: 180 },
    { [REGION]: "North America", [PRODUCT]: "Professional Services", [REVENUE]: 140 },
    { [REGION]: "Europe", [PRODUCT]: "Cloud Services", [REVENUE]: 260 },
    { [REGION]: "Europe", [PRODUCT]: "Software Licenses", [REVENUE]: 240 },
    { [REGION]: "Europe", [PRODUCT]: "Hardware", [REVENUE]: 150 },
    { [REGION]: "Europe", [PRODUCT]: "Professional Services", [REVENUE]: 110 },
    { [REGION]: "Asia Pacific", [PRODUCT]: "Cloud Services", [REVENUE]: 300 },
    { [REGION]: "Asia Pacific", [PRODUCT]: "Software Licenses", [REVENUE]: 150 },
    { [REGION]: "Asia Pacific", [PRODUCT]: "Hardware", [REVENUE]: 220 },
    { [REGION]: "Asia Pacific", [PRODUCT]: "Professional Services", [REVENUE]: 80 },
    { [REGION]: "Latin America", [PRODUCT]: "Cloud Services", [REVENUE]: 90 },
    { [REGION]: "Latin America", [PRODUCT]: "Software Licenses", [REVENUE]: 70 },
    { [REGION]: "Latin America", [PRODUCT]: "Hardware", [REVENUE]: 60 },
    { [REGION]: "Latin America", [PRODUCT]: "Professional Services", [REVENUE]: 40 },
    { [REGION]: "Middle East & Africa", [PRODUCT]: "Cloud Services", [REVENUE]: 60 },
    { [REGION]: "Middle East & Africa", [PRODUCT]: "Software Licenses", [REVENUE]: 45 },
    { [REGION]: "Middle East & Africa", [PRODUCT]: "Hardware", [REVENUE]: 50 },
    { [REGION]: "Middle East & Africa", [PRODUCT]: "Professional Services", [REVENUE]: 25 },
];

// Plot: reads only data and the constants above
// --- Derived geometry ----------------------------------------------------------
// Column width  ∝ total revenue of the region (x-axis units = $M, linear scale).
// Segment height ∝ each product's share of that region's revenue (y-axis = %).
const products = [...new Set(data.map((d) => d[PRODUCT]))];
const regions = [...new Set(data.map((d) => d[REGION]))];
const colTotals = regions.map((r) =>
    data.filter((d) => d[REGION] === r).reduce((sum, d) => sum + (d[REVENUE] ?? 0), 0)
);
const totalWidth = colTotals.reduce((a, b) => a + b, 0);

let cursor = 0;
const colStart = colTotals.map((width) => {
    const start = cursor;
    cursor += width;
    return start;
});
const midpoints = colStart.map((start, i) => start + colTotals[i] / 2);
const tickInfo = {};
regions.forEach((name, i) => (tickInfo[midpoints[i]] = { name, dataWidth: colTotals[i] }));

// One rectangle per (region, product) cell, plus an invisible point at its
// center to drive the real tooltip — both derived from the same records.
const segments = [];
const tooltipPoints = [];
regions.forEach((region, i) => {
    let shareBottom = 0;
    products.forEach((product, j) => {
        const value = data.find((d) => d[REGION] === region && d[PRODUCT] === product)?.[REVENUE] ?? 0;
        const share = (value / colTotals[i]) * 100;
        segments.push({
            x1: colStart[i],
            x2: colStart[i] + colTotals[i],
            yBottom: shareBottom,
            yTop: shareBottom + share,
            value,
            color: t.palette[j],
        });
        tooltipPoints.push({
            x: midpoints[i],
            y: shareBottom + share / 2,
            custom: { region, product, value, share },
        });
        shareBottom += share;
    });
});

// Perceived luminance decides whether a segment label reads better in white or ink.
function labelColorFor(hex) {
    const r = parseInt(hex.slice(1, 3), 16) / 255;
    const g = parseInt(hex.slice(3, 5), 16) / 255;
    const b = parseInt(hex.slice(5, 7), 16) / 255;
    const luminance = 0.299 * r + 0.587 * g + 0.114 * b;
    return luminance > 0.55 ? "#1A1A17" : "#FFFFFF";
}

// --- Chart -----------------------------------------------------------------
// Core Highcharts has no variable-width column series (that lives in the
// variwide module, which isn't loaded) — segments are drawn as plain rects via
// the renderer, positioned with axis.toPixels() so they land exactly on the
// linear width/percent axes below. Legend swatches and the tooltip come from
// real (near-empty) series so hover still works in the exported HTML.
Highcharts.chart("container", {
    palette: { colorScheme: t.theme },
    chart: {
        type: "column",
        backgroundColor: "transparent",
        animation: false,
        style: { fontFamily: "inherit" },
        events: {
            load: function () {
                const xAxis = this.xAxis[0];
                const yAxis = this.yAxis[0];
                const renderer = this.renderer;

                segments.forEach((seg) => {
                    const px1 = xAxis.toPixels(seg.x1);
                    const px2 = xAxis.toPixels(seg.x2);
                    const pyTop = yAxis.toPixels(seg.yTop);
                    const pyBottom = yAxis.toPixels(seg.yBottom);
                    const rectX = px1 + 1;
                    const rectWidth = Math.max(px2 - px1 - 2, 0);
                    const rectHeight = pyBottom - pyTop;

                    renderer
                        .rect(rectX, pyTop, rectWidth, rectHeight)
                        .attr({ fill: seg.color, stroke: t.pageBg, "stroke-width": 2, zIndex: 3 })
                        .add();

                    if (rectWidth >= 70 && rectHeight >= 45) {
                        renderer
                            .text(`$${seg.value}M`, rectX + rectWidth / 2, pyTop + rectHeight / 2 + 5)
                            .attr({ align: "center", zIndex: 4 })
                            .css({ color: labelColorFor(seg.color), fontSize: "15px", fontWeight: "600" })
                            .add();
                    }
                });
            },
        },
    },
    credits: { enabled: false },
    colors: t.palette,
    title: {
        text: "marimekko-basic · javascript · highcharts · anyplot.ai",
        style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
    },
    xAxis: {
        min: 0,
        max: totalWidth,
        tickPositions: midpoints,
        tickLength: 0,
        gridLineWidth: 0, // no vertical grid: column edges are the structure here
        lineColor: t.inkSoft,
        labels: {
            align: "center",
            rotation: 0, // never auto-rotate: keeps the labels plain SVG text
            style: { color: t.inkSoft, fontSize: "14px" },
            // Wrap each region name to its own column's pixel width so narrow
            // columns (e.g. Middle East & Africa) break onto two lines instead
            // of overlapping their neighbor's label.
            formatter: function () {
                const info = tickInfo[this.value];
                if (!info) return "";
                const axis = this.axis;
                const pxWidth = Math.max(
                    axis.toPixels(this.value + info.dataWidth / 2) - axis.toPixels(this.value - info.dataWidth / 2),
                    40
                );
                // ~8 px per character at 14 px font: break at the space nearest the middle when too wide
                if (info.name.length * 8 <= pxWidth || !info.name.includes(" ")) return info.name;
                const mid = info.name.length / 2;
                const spaces = [...info.name].map((c, k) => (c === " " ? k : -1)).filter((k) => k >= 0);
                const cut = spaces.reduce((a, b) => (Math.abs(b - mid) < Math.abs(a - mid) ? b : a));
                return `${info.name.slice(0, cut)}<br/>${info.name.slice(cut + 1)}`;
            },
        },
        title: {
            text: `${REGION} — column width ∝ total regional revenue`,
            style: { color: t.inkSoft, fontSize: "16px" },
        },
    },
    yAxis: {
        min: 0,
        max: 100,
        tickInterval: 25,
        gridLineColor: t.grid,
        lineColor: t.inkSoft,
        title: {
            text: "Share of Regional Revenue (%)",
            style: { color: t.inkSoft, fontSize: "16px" },
        },
        labels: {
            style: { color: t.inkSoft, fontSize: "14px" },
            formatter: function () {
                return this.value + "%";
            },
        },
    },
    legend: {
        itemStyle: { color: t.inkSoft, fontSize: "14px" },
        itemHoverStyle: { color: t.ink },
    },
    tooltip: {
        backgroundColor: t.elevatedBg,
        borderColor: t.grid,
        style: { color: t.ink, fontSize: "14px" },
        formatter: function () {
            const p = this.point.custom;
            return `<b>${p.region}</b><br/>${p.product}: $${p.value}M (${p.share.toFixed(1)}% of region)`;
        },
    },
    plotOptions: {
        series: { animation: false },
        column: { borderWidth: 0 },
    },
    series: [
        ...products.map((name, j) => ({
            type: "column",
            name,
            color: t.palette[j],
            data: [],
            showInLegend: true,
        })),
        {
            type: "scatter",
            name: "Segments",
            showInLegend: false,
            color: "transparent",
            data: tooltipPoints,
            marker: {
                enabled: false,
                states: { hover: { enabled: true, radius: 6, fillColor: t.ink, lineWidth: 0 } },
            },
        },
    ],
});
