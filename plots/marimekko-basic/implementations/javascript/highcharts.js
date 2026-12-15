// anyplot.ai
// marimekko-basic: Basic Marimekko Chart
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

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
// Column width ∝ total revenue of the region (x-axis units = $M, linear scale).
// Segment height ∝ each product's share of that region's revenue (y-axis = %).
const products = [...new Set(data.map((d) => d[PRODUCT]))];
const regions = [...new Set(data.map((d) => d[REGION]))];
const valueOf = (region, product) =>
    data.find((d) => d[REGION] === region && d[PRODUCT] === product)?.[REVENUE] ?? 0;
const colTotals = regions.map((r) => products.reduce((sum, p) => sum + valueOf(r, p), 0));
const colStart = colTotals.map((_, i) => colTotals.slice(0, i).reduce((a, b) => a + b, 0));
const totalWidth = colTotals.reduce((a, b) => a + b, 0);
const midpoints = colStart.map((start, i) => start + colTotals[i] / 2);
const tickInfo = Object.fromEntries(regions.map((name, i) => [midpoints[i], { name, dataWidth: colTotals[i] }]));

// Gutter between neighbouring columns, in $M (about 3 px on the canvas).
const gutter = totalWidth * 0.002;

// Fixed plot-area height (px) so each label can be offset to its segment's middle.
const MARGIN_TOP = 60;
const MARGIN_BOTTOM = 130;
const plotHeight = window.ANYPLOT_SIZE.height - MARGIN_TOP - MARGIN_BOTTOM;
const labelInk = (hex) => (hex === t.palette[1] ? "#1A1A17" : "#FFFFFF");

// Each product is one stacked area series. A region contributes a flat run of
// points (its share is constant across the column) followed by a null that
// breaks the area, so every column is a rectangle of its own width.
const seriesFor = (product, j) => ({
    type: "area",
    name: product,
    color: t.palette[j],
    data: regions.flatMap((region, i) => {
        const value = valueOf(region, product);
        const share = (value / colTotals[i]) * 100;
        const custom = { region, product, value, share };
        const end = colStart[i] + colTotals[i];
        return [
            { x: colStart[i] + gutter, y: share, custom },
            { x: midpoints[i], y: share, custom, dataLabels: { enabled: share >= 8 && value >= 60, y: (share / 100) * plotHeight / 2 - 13, style: { color: labelInk(t.palette[j]) } } },
            { x: end - gutter, y: share, custom },
            { x: end, y: null },
        ];
    }),
});

Highcharts.chart("container", {
    palette: { colorScheme: t.theme },
    chart: {
        type: "area",
        backgroundColor: "transparent",
        animation: false,
        marginTop: MARGIN_TOP,
        marginBottom: MARGIN_BOTTOM,
        style: { fontFamily: "inherit" },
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
        gridLineWidth: 0,
        lineColor: t.inkSoft,
        labels: {
            align: "center",
            rotation: 0,
            style: { color: t.inkSoft, fontSize: "14px" },
            // Wrap each region name to its own column's pixel width so narrow
            // columns break onto two lines instead of touching their neighbours.
            formatter: function () {
                const info = tickInfo[this.value];
                if (!info) return "";
                const axis = this.axis;
                const pxWidth =
                    axis.toPixels(this.value + info.dataWidth / 2) - axis.toPixels(this.value - info.dataWidth / 2);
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
        reversedStacks: false,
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
        area: {
            stacking: "normal",
            fillOpacity: 1,
            lineWidth: 2,
            lineColor: t.pageBg,
            marker: { enabled: false, states: { hover: { enabled: false } } },
            dataLabels: {
                enabled: false,
                verticalAlign: "top",
                allowOverlap: true,
                crop: false,
                overflow: "allow",
                style: { color: "#FFFFFF", fontSize: "15px", fontWeight: "600", textOutline: "none" },
                formatter: function () {
                    return `$${this.point.custom.value}M`;
                },
            },
        },
    },
    series: products.map(seriesFor),
});
