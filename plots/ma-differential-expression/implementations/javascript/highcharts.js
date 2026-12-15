// anyplot.ai
// ma-differential-expression: MA Plot for Differential Expression
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Muted color for non-significant genes (theme-adaptive)
const MUTED = window.ANYPLOT_THEME === "light" ? "#6B6A63" : "#A8A79F";

// Deterministic LCG — no seeded Math.random in browser
let seed = 42;
function lcg() {
    seed = (seed * 1664525 + 1013904223) >>> 0;
    return seed / 0x100000000;
}
function normal() {
    let u;
    do { u = lcg(); } while (u === 0);
    return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * lcg());
}

// Columns: set these to your data's column names
const MEAN_EXPRESSION = "mean_expression";  // role: mean_expression
const LOG_FOLD_CHANGE = "log_fold_change";  // role: log_fold_change
const SIGNIFICANT = "significant";  // role: significant

// Data: replace this block with your own records, one object per gene
const data = Array.from({ length: 12000 }, () => {
    // Mean expression A: skewed so more genes land at moderate values
    const A = +(1 + Math.pow(lcg(), 0.55) * 13).toFixed(3);
    // Variance (fan shape): higher at low expression, tighter at high
    const sigma = Math.max(0.18, 1.7 / Math.sqrt(A + 0.5));
    // Slight systematic upward bias at low expression (realistic normalisation artefact)
    const bias = A < 4 ? 0.12 * (4 - A) / 4 : 0;
    const M = +(normal() * sigma + bias).toFixed(3);
    // Significance: genes with large |M| and sufficient coverage
    const sigScore = A > 2 ? (Math.abs(M) - 0.95) * 0.28 : 0;
    return {
        [MEAN_EXPRESSION]: A,
        [LOG_FOLD_CHANGE]: M,
        [SIGNIFICANT]: sigScore > 0 && lcg() < sigScore,
    };
});

// Plot: reads only data and the constants above
const point = (d) => [d[MEAN_EXPRESSION], d[LOG_FOLD_CHANGE]];
const nonSig  = data.filter((d) => !d[SIGNIFICANT]).map(point);
const upReg   = data.filter((d) => d[SIGNIFICANT] && d[LOG_FOLD_CHANGE] > 0).map(point);
const downReg = data.filter((d) => d[SIGNIFICANT] && d[LOG_FOLD_CHANGE] < 0).map(point);

// Smoothed trend: sliding window average over genes sorted by expression
const sorted = [...data].sort((a, b) => a[MEAN_EXPRESSION] - b[MEAN_EXPRESSION]);
const WIN = Math.round(sorted.length * 0.058);
const STEP = Math.round(WIN / 10);
const loess = [];
for (let i = 0; i + WIN <= sorted.length; i += STEP) {
    const chunk = sorted.slice(i, i + WIN);
    const avgA = +(chunk.reduce((s, d) => s + d[MEAN_EXPRESSION], 0) / WIN).toFixed(3);
    const avgM = +(chunk.reduce((s, d) => s + d[LOG_FOLD_CHANGE], 0) / WIN).toFixed(3);
    loess.push([avgA, avgM]);
}

Highcharts.chart("container", {
    palette: { colorScheme: t.theme },
    chart: {
        type: "scatter",
        backgroundColor: "transparent",
        animation: false,
        style: { fontFamily: "inherit" },
        marginRight: 60,
    },
    credits: { enabled: false },
    colors: t.palette,
    title: {
        text: "ma-differential-expression · javascript · highcharts · anyplot.ai",
        style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
    },
    xAxis: {
        title: {
            text: "A — Mean Average Expression (log₂)",
            style: { color: t.inkSoft, fontSize: "16px" },
        },
        lineColor: t.inkSoft,
        tickColor: t.inkSoft,
        gridLineColor: t.grid,
        gridLineWidth: 1,
        labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    },
    yAxis: {
        title: {
            text: "M — Log₂ Fold Change",
            style: { color: t.inkSoft, fontSize: "16px" },
        },
        lineColor: t.inkSoft,
        tickColor: t.inkSoft,
        gridLineColor: t.grid,
        gridLineWidth: 1,
        labels: { style: { color: t.inkSoft, fontSize: "14px" } },
        plotLines: [
            {
                value: 0,
                color: t.inkSoft,
                width: 1.5,
                dashStyle: "Solid",
                zIndex: 4,
            },
            {
                value: 1,
                color: t.inkSoft,
                width: 1,
                dashStyle: "ShortDash",
                zIndex: 4,
                label: {
                    text: "+1 (2× up)",
                    align: "right",
                    y: -6,
                    style: { color: t.inkSoft, fontSize: "14px" },
                },
            },
            {
                value: -1,
                color: t.inkSoft,
                width: 1,
                dashStyle: "ShortDash",
                zIndex: 4,
                label: {
                    text: "−1 (2× down)",
                    align: "right",
                    y: -6,
                    style: { color: t.inkSoft, fontSize: "14px" },
                },
            },
        ],
    },
    legend: {
        enabled: true,
        align: "right",
        verticalAlign: "top",
        itemStyle: { color: t.inkSoft, fontSize: "15px" },
        itemHoverStyle: { color: t.ink },
        backgroundColor: t.elevatedBg,
        borderColor: t.grid,
        borderWidth: 1,
        borderRadius: 4,
        padding: 12,
    },
    tooltip: { enabled: false },
    plotOptions: {
        series: { animation: false },
    },
    series: [
        {
            name: "Not significant",
            type: "scatter",
            data: nonSig,
            color: MUTED,
            opacity: 0.40,
            marker: { radius: 2, symbol: "circle" },
            enableMouseTracking: false,
        },
        {
            // Triangle-up + brand green: color AND shape encode upregulation (CVD-safe)
            name: "Upregulated (padj < 0.05)",
            type: "scatter",
            data: upReg,
            color: t.palette[0],
            opacity: 0.85,
            marker: { radius: 4, symbol: "triangle" },
            enableMouseTracking: false,
        },
        {
            // Triangle-down + matte red: color AND shape encode downregulation (CVD-safe)
            name: "Downregulated (padj < 0.05)",
            type: "scatter",
            data: downReg,
            color: t.palette[4],
            opacity: 0.85,
            marker: { radius: 4, symbol: "triangle-down" },
            enableMouseTracking: false,
        },
        {
            name: "LOESS-style bias trend",
            type: "spline",
            data: loess,
            color: t.palette[2],
            lineWidth: 2.5,
            marker: { enabled: false },
            enableMouseTracking: false,
        },
    ],
});
