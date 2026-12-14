// anyplot.ai
// bifurcation-basic: Bifurcation Diagram for Dynamical Systems
// Library: highcharts 12.6.0 | JavaScript 22.22.3
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-06-17

//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const PARAM = "Growth Rate (r)";  // role: parameter
const STATE = "Population (x)";  // role: state

// Constants: logistic map x(n+1) = r * x(n) * (1 - x(n))
const R_MIN = 2.5;
const R_MAX = 4.0;
const N_R = 1000;
const TRANSIENT = 200;
const STABLE = 100;

// Data: replace this block with your own records, one object per row
const data = [];
for (let i = 0; i <= N_R; i++) {
    const r = R_MIN + (R_MAX - R_MIN) * (i / N_R);
    let x = 0.5;
    for (let j = 0; j < TRANSIENT; j++) x = r * x * (1 - x);
    for (let j = 0; j < STABLE; j++) {
        x = r * x * (1 - x);
        data.push({ [PARAM]: r, [STATE]: x });
    }
}

// Plot: reads only data and the constants above
const params = data.map((d) => d[PARAM]);
const rLow = params.reduce((a, b) => Math.min(a, b), Infinity);
const xHigh = Math.ceil(data.reduce((a, d) => Math.max(a, d[STATE]), -Infinity));
const rHigh = params.reduce((a, b) => Math.max(a, b), -Infinity);

// Period-doubling points, labeled at their parameter values
const splits = [
    { value: 3.0, text: "Period-1→2<br/>r≈3.0", y: 16 },
    { value: 3.449, text: "Period-2→4<br/>r≈3.449", y: 16 },
    { value: 3.544, text: "Period-4→8<br/>r≈3.544", y: 60 }
];

// Imprint position 1 (#009E73) at partial opacity for density-based visualization
const seriesColor = "rgba(0, 158, 115, 0.30)";

Highcharts.chart("container", {
    palette: { colorScheme: t.theme },
    chart: {
        type: "scatter",
        backgroundColor: "transparent",
        animation: false,
        style: { fontFamily: "inherit" }
    },
    credits: { enabled: false },
    colors: t.palette,
    title: {
        text: "bifurcation-basic · javascript · highcharts · anyplot.ai",
        style: { color: t.ink, fontSize: "22px", fontWeight: "600" }
    },
    xAxis: {
        title: {
            text: PARAM,
            style: { color: t.inkSoft, fontSize: "16px" }
        },
        min: rLow,
        max: rHigh,
        lineColor: t.inkSoft,
        tickColor: t.inkSoft,
        gridLineWidth: 0,
        labels: { style: { color: t.inkSoft, fontSize: "14px" } },
        plotLines: splits.map((s) => ({
            value: s.value,
            color: t.inkSoft,
            dashStyle: "Dash",
            width: 1,
            label: {
                text: s.text,
                style: { color: t.inkSoft, fontSize: "14px" },
                rotation: 0,
                align: "left",
                x: 4,
                y: s.y
            }
        }))
    },
    yAxis: {
        title: {
            text: STATE,
            style: { color: t.inkSoft, fontSize: "16px" }
        },
        min: 0,
        max: xHigh,
        endOnTick: false,
        lineColor: t.inkSoft,
        tickColor: t.inkSoft,
        gridLineColor: t.grid,
        labels: { style: { color: t.inkSoft, fontSize: "14px" } }
    },
    legend: { enabled: false },
    tooltip: { enabled: false },
    plotOptions: {
        series: {
            animation: false,
            enableMouseTracking: false,
            turboThreshold: 0
        },
        scatter: {
            marker: {
                radius: 0.7,
                symbol: "circle",
                lineWidth: 0
            }
        }
    },
    series: [{
        name: STATE,
        data: data.map((d) => [d[PARAM], d[STATE]]),
        color: seriesColor
    }]
});
