// anyplot.ai
// recurrence-basic: Recurrence Plot for Nonlinear Time Series
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Constants
const EMBED_DIM = 2; // time-delay embedding dimension d
const EMBED_DELAY = 1; // embedding delay tau
const EPSILON = 0.15; // distance threshold below which two states recur

// Columns: set these to your data's column names
const TIME = "Time index"; // role: time
const VALUE = "State value"; // role: value
const THRESHOLD = "Threshold"; // role: threshold

// Data: replace this block with your own records, one object per row (logistic map, r = 3.82, x0 = 0.4)
let state = 0.4;
const data = Array.from({ length: 200 }, (_, i) => {
    const row = { [TIME]: i, [VALUE]: state };
    state = 3.82 * state * (1 - state);
    return row;
});

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[TIME] != null && d[VALUE] != null);
const times = rows.map((d) => d[TIME]);
const values = rows.map((d) => d[VALUE]);

// Time-delay embedding: the vector at index i is [x(i), x(i + tau), ..., x(i + (d-1) tau)]
const M = rows.length - (EMBED_DIM - 1) * EMBED_DELAY;
const emb = Array.from({ length: M }, (_, i) =>
    Array.from({ length: EMBED_DIM }, (_, k) => values[i + k * EMBED_DELAY])
);

// Binary recurrence matrix: mark (i, j) where the Euclidean distance is below epsilon
const recData = [];
for (let i = 0; i < M; i++) {
    for (let j = 0; j < M; j++) {
        let distSq = 0;
        for (let k = 0; k < EMBED_DIM; k++) {
            distSq += (emb[i][k] - emb[j][k]) ** 2;
        }
        if (distSq < EPSILON * EPSILON) {
            recData.push([times[i], times[j]]);
        }
    }
}
const tMin = times[0];
const tMax = times[M - 1];

const chart = Highcharts.chart("container", {
    palette: { colorScheme: t.theme },
    chart: {
        type: "scatter",
        backgroundColor: "transparent",
        animation: false,
        style: { fontFamily: "inherit" },
        spacing: [20, 20, 20, 20],
        // Margins sum to 200 px on each axis of the 1200 px mount, so the plot area is exactly square
        marginTop: 90,
        marginBottom: 110,
        marginLeft: 110,
        marginRight: 90,
        plotBorderWidth: 0
    },
    credits: { enabled: false },
    colors: t.palette,
    title: {
        text: "recurrence-basic · javascript · highcharts · anyplot.ai",
        style: { color: t.ink, fontSize: "22px", fontWeight: "600" }
    },
    subtitle: {
        text: `Diagonal lines = determinism · block structures = regime changes · ${THRESHOLD} ε = ${EPSILON}`,
        style: { color: t.inkSoft, fontSize: "14px" }
    },
    xAxis: {
        title: {
            text: TIME + " i",
            style: { color: t.inkSoft, fontSize: "16px" }
        },
        lineColor: t.inkSoft,
        tickColor: t.inkSoft,
        gridLineColor: t.grid,
        labels: { style: { color: t.inkSoft, fontSize: "14px" } },
        min: tMin,
        max: tMax,
        endOnTick: false
    },
    yAxis: {
        title: {
            text: TIME + " j",
            style: { color: t.inkSoft, fontSize: "16px" }
        },
        lineColor: t.inkSoft,
        tickColor: t.inkSoft,
        gridLineColor: t.grid,
        labels: { style: { color: t.inkSoft, fontSize: "14px" } },
        min: tMin,
        max: tMax,
        endOnTick: false
    },
    legend: { enabled: false },
    tooltip: { enabled: false },
    plotOptions: {
        series: { animation: false },
        scatter: {
            turboThreshold: 100000,
            marker: {
                radius: 2,
                symbol: "square",
                states: { hover: { enabled: false } }
            }
        }
    },
    series: [{
        name: "Recurrent pairs",
        data: recData,
        color: t.palette[0]
    }]
});

// Overlay the main diagonal (i = j) using Highcharts SVG renderer.
// The self-recurrence line anchors the viewer and highlights deterministic structure.
const ax = chart.xAxis[0];
const ay = chart.yAxis[0];
chart.renderer.path([
    "M", ax.toPixels(tMin), ay.toPixels(tMin),
    "L", ax.toPixels(tMax), ay.toPixels(tMax)
]).attr({
    "stroke-width": 3,
    stroke: t.amber,
    opacity: 0.85,
    zIndex: 5
}).add(chart.seriesGroup);
