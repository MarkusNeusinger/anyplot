// anyplot.ai
// lollipop-basic: Basic Lollipop Chart
// Library: highcharts 12.6.0 | JavaScript 22.23.0
// Quality: pending | Created: 2026-07-01

//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const CATEGORY = "Product Category"; // role: category
const UNITS = "Units Sold (thousands)"; // role: value

// Data: Q1 units sold by tech product category (thousands), sorted ascending
const data = [
    { [CATEGORY]: "Smart Watch", [UNITS]: 12 },
    { [CATEGORY]: "Tablet", [UNITS]: 18 },
    { [CATEGORY]: "Drone", [UNITS]: 24 },
    { [CATEGORY]: "Speaker", [UNITS]: 31 },
    { [CATEGORY]: "Camera", [UNITS]: 38 },
    { [CATEGORY]: "Monitor", [UNITS]: 45 },
    { [CATEGORY]: "Keyboard", [UNITS]: 52 },
    { [CATEGORY]: "Headphones", [UNITS]: 63 },
    { [CATEGORY]: "Laptop", [UNITS]: 78 },
    { [CATEGORY]: "Smartphone", [UNITS]: 94 },
];

// Plot: reads only data and the constants above
const categories = data.map((d) => d[CATEGORY]);
const values = data.map((d) => d[UNITS]);

Highcharts.chart("container", {
    palette: { colorScheme: t.theme },
    chart: {
        backgroundColor: "transparent",
        animation: false,
        style: { fontFamily: "inherit" },
        spacing: [40, 30, 40, 30],
    },
    credits: { enabled: false },
    colors: t.palette,
    title: {
        text: "lollipop-basic · javascript · highcharts · anyplot.ai",
        style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
        margin: 30,
    },
    xAxis: {
        categories: categories,
        title: {
            text: CATEGORY,
            style: { color: t.inkSoft, fontSize: "16px" },
        },
        lineColor: t.inkSoft,
        tickColor: "transparent",
        gridLineWidth: 0,
        labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    },
    yAxis: {
        title: {
            text: UNITS,
            style: { color: t.inkSoft, fontSize: "16px" },
        },
        gridLineColor: t.grid,
        lineColor: "transparent",
        tickColor: "transparent",
        labels: { style: { color: t.inkSoft, fontSize: "14px" } },
        min: 0,
    },
    legend: { enabled: false },
    plotOptions: {
        series: { animation: false },
        column: {
            borderWidth: 0,
            pointWidth: 3,
            groupPadding: 0,
            pointPadding: 0,
            enableMouseTracking: false,
        },
        scatter: {
            marker: {
                radius: 9,
                symbol: "circle",
                lineWidth: 2,
                lineColor: t.pageBg,
            },
            dataLabels: {
                enabled: true,
                formatter: function () { return this.y + "K"; },
                style: {
                    color: t.ink,
                    fontSize: "14px",
                    fontWeight: "400",
                    textOutline: "none",
                },
                verticalAlign: "bottom",
                y: -14,
            },
        },
    },
    tooltip: {
        formatter: function () {
            return "<b>" + categories[this.x] + "</b><br/>" + UNITS + ": <b>" + this.y + "K</b>";
        },
    },
    series: [
        {
            type: "column",
            name: "Stem",
            data: values,
            color: t.palette[0],
        },
        {
            type: "scatter",
            name: UNITS,
            data: values,
            color: t.palette[0],
        },
    ],
});
