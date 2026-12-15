// anyplot.ai
// scatter-constellation-diagram: Digital Modulation Constellation Diagram
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const I = "In-Phase (I)"; // role: i
const Q = "Quadrature (Q)"; // role: q
const IDEAL_I = "Ideal in-phase"; // role: ideal_i
const IDEAL_Q = "Ideal quadrature"; // role: ideal_q

// Seeded Gaussian noise (LCG + Box-Muller): the browser has no seeded Math.random()
function makeRandn(seed) {
    let s = seed;
    const lcg = () => {
        s = (1664525 * s + 1013904223) >>> 0;
        return s / 0x100000000;
    };
    return () => {
        const u1 = lcg() || 1e-10;
        const u2 = lcg();
        return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
    };
}

const randn = makeRandn(42195);
const NOISE_STD = 0.22;
const LEVELS = [-3, -1, 1, 3];
const SYMBOLS_PER_POINT = 64;

// Data: replace this block with your own records, one object per received symbol
// 16-QAM ideal points at {-3,-1,+1,+3} x {-3,-1,+1,+3}, 64 received symbols each,
// additive Gaussian noise (SNR ~ 20 dB)
const data = LEVELS.flatMap((idealI) =>
    LEVELS.flatMap((idealQ) =>
        Array.from({ length: SYMBOLS_PER_POINT }, () => ({
            [I]: idealI + randn() * NOISE_STD,
            [Q]: idealQ + randn() * NOISE_STD,
            [IDEAL_I]: idealI,
            [IDEAL_Q]: idealQ,
        }))
    )
);

// Plot: reads only data and the constants above
const received = data.map((d) => ({ x: d[I], y: d[Q] }));

// Distinct ideal points, in order of appearance
const idealByKey = new Map(data.map((d) => [`${d[IDEAL_I]}|${d[IDEAL_Q]}`, { x: d[IDEAL_I], y: d[IDEAL_Q] }]));
const idealPoints = [...idealByKey.values()];

// EVM = sqrt(mean squared error / mean ideal signal power) x 100%
const sumSqErr = data.reduce((acc, d) => acc + (d[I] - d[IDEAL_I]) ** 2 + (d[Q] - d[IDEAL_Q]) ** 2, 0);
const avgSignalPower = idealPoints.reduce((acc, p) => acc + p.x ** 2 + p.y ** 2, 0) / idealPoints.length;
const evmPct = (Math.sqrt(sumSqErr / data.length / avgSignalPower) * 100).toFixed(1);
const snrDb = Math.round(10 * Math.log10(avgSignalPower / (sumSqErr / data.length)));

// Decision boundaries: midpoints between adjacent ideal levels; symmetric limits around the origin
const midpoints = (key) => {
    const levels = [...new Set(idealPoints.map((p) => p[key]))].sort((a, b) => a - b);
    return levels.slice(1).map((v, n) => (v + levels[n]) / 2);
};
const LIMIT = Math.max(...idealPoints.map((p) => Math.max(Math.abs(p.x), Math.abs(p.y)))) * 1.5;
const boundaryLines = (key) =>
    midpoints(key).map((val) => ({
        value: val,
        color: t.inkSoft,
        dashStyle: "Dash",
        width: 1.2,
        zIndex: 2,
    }));

const chart = Highcharts.chart("container", {
    palette: { colorScheme: t.theme },
    chart: {
        type: "scatter",
        backgroundColor: "transparent",
        plotBorderWidth: 0,
        animation: false,
        style: { fontFamily: "inherit" },
    },
    credits: { enabled: false },
    colors: t.palette,
    title: {
        text: "scatter-constellation-diagram · javascript · highcharts · anyplot.ai",
        style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
    },
    subtitle: {
        text: `16-QAM Constellation · SNR ≈ ${snrDb} dB`,
        style: { color: t.inkSoft, fontSize: "14px" },
    },
    xAxis: {
        title: { text: I, style: { color: t.inkSoft, fontSize: "16px" } },
        min: -LIMIT,
        max: LIMIT,
        tickInterval: 1,
        lineColor: t.inkSoft,
        tickColor: t.inkSoft,
        gridLineWidth: 0,
        startOnTick: false,
        endOnTick: false,
        labels: { style: { color: t.inkSoft, fontSize: "14px" } },
        plotLines: boundaryLines("x"),
    },
    yAxis: {
        title: { text: Q, style: { color: t.inkSoft, fontSize: "16px" } },
        min: -LIMIT,
        max: LIMIT,
        tickInterval: 1,
        lineColor: t.inkSoft,
        tickColor: t.inkSoft,
        gridLineWidth: 0,
        startOnTick: false,
        endOnTick: false,
        labels: { style: { color: t.inkSoft, fontSize: "14px" } },
        plotLines: boundaryLines("y"),
    },
    legend: {
        itemStyle: { color: t.inkSoft, fontSize: "14px" },
        itemHoverStyle: { color: t.ink },
        backgroundColor: t.elevatedBg,
        borderColor: t.grid,
        borderRadius: 3,
        borderWidth: 1,
    },
    plotOptions: {
        series: { animation: false, enableMouseTracking: false },
        scatter: { marker: { symbol: "circle" } },
    },
    series: [
        {
            name: "Received Symbols",
            data: received,
            color: t.palette[0],
            marker: {
                radius: 3,
                fillColor: t.palette[0] + "66",
                lineWidth: 0,
            },
        },
        {
            name: "Ideal Points",
            data: idealPoints,
            color: t.palette[4],
            marker: {
                symbol: "diamond",
                radius: 11,
                fillColor: t.palette[4],
                lineWidth: 2,
                lineColor: t.elevatedBg,
            },
        },
    ],
});

// Equal aspect: both axes share one range, so make the plot area square by widening the side margins
const sideMargin = (chart.chartWidth - chart.plotHeight) / 2;
chart.update({ chart: { marginLeft: sideMargin, marginRight: sideMargin } });

// EVM annotation placed directly on the plot area via Highcharts SVG renderer
chart.renderer
    .label(`EVM = ${evmPct}%`, chart.plotLeft + 8, chart.plotTop + 8)
    .css({
        color: t.inkSoft,
        fontSize: "14px",
        fontWeight: "600",
        fontFamily: "inherit",
    })
    .attr({
        fill: t.elevatedBg,
        stroke: t.grid,
        "stroke-width": 1,
        padding: 6,
        r: 3,
        zIndex: 5,
    })
    .add();
