// anyplot.ai
// errorbar-basic: Basic Error Bar Plot
// Library: highcharts 12.6.0 | JavaScript 22.23.0
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-06-30

//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const TEMPERATURE = "Temperature (°C)"; // role: x
const ACTIVITY = "Enzyme activity (nmol/min)"; // role: y
const SD = "Standard deviation (nmol/min)"; // role: error

// Data: enzyme activity across temperature conditions (mean ± SD, n=12 per group)
const data = [
    { [TEMPERATURE]: 20, [ACTIVITY]: 18.4, [SD]: 2.3 },
    { [TEMPERATURE]: 25, [ACTIVITY]: 31.7, [SD]: 3.1 },
    { [TEMPERATURE]: 30, [ACTIVITY]: 52.3, [SD]: 4.2 },
    { [TEMPERATURE]: 35, [ACTIVITY]: 67.8, [SD]: 3.8 },
    { [TEMPERATURE]: 37, [ACTIVITY]: 74.5, [SD]: 5.1 },
    { [TEMPERATURE]: 40, [ACTIVITY]: 71.2, [SD]: 4.9 },
    { [TEMPERATURE]: 45, [ACTIVITY]: 48.6, [SD]: 6.3 },
    { [TEMPERATURE]: 50, [ACTIVITY]: 22.1, [SD]: 3.7 },
];

// Plot: one null-separated line series draws every stem and both caps
const xs = data.map((d) => d[TEMPERATURE]);
const gaps = xs.slice(1).map((x, i) => x - xs[i]);
const capHalf = Math.min(...gaps) * 0.3;
const errorPath = data.flatMap((d) => {
    const x = d[TEMPERATURE];
    const lo = d[ACTIVITY] - d[SD];
    const hi = d[ACTIVITY] + d[SD];
    return [
        [x - capHalf, hi], [x + capHalf, hi], null,
        [x, hi], [x, lo], null,
        [x - capHalf, lo], [x + capHalf, lo], null,
    ];
});

Highcharts.chart("container", {
    palette: { colorScheme: t.theme },
    chart: {
        backgroundColor: "transparent",
        animation: false,
        plotBorderWidth: 0,
        style: { fontFamily: "inherit" },
    },
    credits: { enabled: false },
    colors: t.palette,
    title: {
        text: "errorbar-basic · javascript · highcharts · anyplot.ai",
        style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
    },
    subtitle: {
        text: "Error bars represent ± 1 standard deviation",
        style: { color: t.inkSoft, fontSize: "14px" },
    },
    xAxis: {
        lineColor: t.inkSoft,
        tickColor: t.inkSoft,
        tickInterval: 5,
        min: Math.min(...xs) - 2.5,
        max: Math.max(...xs) + 2.5,
        startOnTick: false,
        endOnTick: false,
        labels: { style: { color: t.inkSoft, fontSize: "14px" } },
        title: { text: TEMPERATURE, style: { color: t.inkSoft, fontSize: "16px" } },
    },
    yAxis: {
        lineColor: t.inkSoft,
        gridLineColor: t.grid,
        labels: { style: { color: t.inkSoft, fontSize: "14px" } },
        title: { text: ACTIVITY, style: { color: t.inkSoft, fontSize: "16px" } },
    },
    legend: { enabled: false },
    tooltip: { enabled: false },
    plotOptions: { series: { animation: false, enableMouseTracking: false } },
    series: [
        {
            type: "line",
            name: SD,
            data: errorPath,
            color: t.palette[0],
            lineWidth: 2.5,
            marker: { enabled: false },
            zIndex: 1,
        },
        {
            type: "scatter",
            name: ACTIVITY,
            data: data.map((d) => [d[TEMPERATURE], d[ACTIVITY]]),
            color: t.palette[0],
            zIndex: 2,
            marker: {
                enabled: true,
                symbol: "circle",
                radius: 7,
                lineWidth: 2,
                lineColor: t.pageBg,
                fillColor: t.palette[0],
            },
        },
    ],
});
