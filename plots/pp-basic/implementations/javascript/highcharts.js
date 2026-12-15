// anyplot.ai
// pp-basic: Probability-Probability (P-P) Plot
// Library: highcharts 12.6.0 | JavaScript 22.22.3
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-06-09
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Deterministic LCG for reproducible data (no seeded RNG in browser)
let lcgState = 42;
function lcgRand() {
    lcgState = (1664525 * lcgState + 1013904223) >>> 0;
    return lcgState / 0x100000000;
}

// Box-Muller: standard normal samples
function stdNormal() {
    const u1 = Math.max(lcgRand(), 1e-10);
    const u2 = lcgRand();
    return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
}

// Normal CDF via Abramowitz & Stegun rational approximation (max error ~7.5e-8)
function normalCDF(x, mu, sigma) {
    const z = (x - mu) / sigma;
    const a = Math.abs(z);
    const t0 = 1 / (1 + 0.2316419 * a);
    const poly = t0 * (0.319381530 + t0 * (-0.356563782 + t0 * (1.781477937 + t0 * (-1.821255978 + t0 * 1.330274429))));
    const phi = Math.exp(-0.5 * a * a) / Math.sqrt(2 * Math.PI);
    const p = 1 - phi * poly;
    return z >= 0 ? p : 1 - p;
}

// Columns: set these to your data's column names
const OBSERVED = "Cycle time (standardised)";  // role: observed
const DISTRIBUTION = "Normal";  // role: theoretical_distribution
const SERIES_NAME = "Manufacturing Cycle Times";
const X_TITLE = "Theoretical Probability";
const Y_TITLE = "Empirical Probability";

// Data: replace this block with your own records, one object per row
// 200 right-skewed samples (short cycles dominate, occasional long runs)
const data = Array.from({ length: 200 }, () => ({
    [OBSERVED]: stdNormal() + Math.abs(stdNormal()) * 0.4
}));

// Plot: reads only data and the constants above
// Sort, fit the normal by mean/std, pair the i/(n+1) plotting position with the fitted CDF
const values = data.map((d) => d[OBSERVED]).filter((v) => v != null).sort((a, b) => a - b);
const n = values.length;
const mean = values.reduce((s, v) => s + v, 0) / n;
const std = Math.sqrt(values.reduce((s, v) => s + (v - mean) ** 2, 0) / n);
const ppPoints = values.map((x, i) => [normalCDF(x, mean, std), (i + 1) / (n + 1)]);

Highcharts.chart("container", {
    palette: { colorScheme: t.theme },
    chart: {
        backgroundColor: "transparent",
        plotBorderWidth: 0,
        animation: false,
        style: { fontFamily: "inherit" },
        margin: [80, 50, 95, 90]
    },
    credits: { enabled: false },
    colors: t.palette,
    title: {
        text: "pp-basic · javascript · highcharts · anyplot.ai",
        style: { color: t.ink, fontSize: "22px", fontWeight: "600" }
    },
    subtitle: {
        text: `${SERIES_NAME} (n=${n}) against a fitted ${DISTRIBUTION} distribution`,
        style: { color: t.inkSoft, fontSize: "14px" }
    },
    xAxis: {
        title: { text: X_TITLE, style: { color: t.inkSoft, fontSize: "16px" } },
        min: 0,
        max: 1,
        tickInterval: 0.25,
        lineColor: t.inkSoft,
        lineWidth: 1,
        tickColor: t.inkSoft,
        tickLength: 5,
        gridLineColor: t.grid,
        gridLineWidth: 1,
        labels: { style: { color: t.inkSoft, fontSize: "14px" }, format: "{value:.2f}" }
    },
    yAxis: {
        title: { text: Y_TITLE, style: { color: t.inkSoft, fontSize: "16px" } },
        min: 0,
        max: 1,
        tickInterval: 0.25,
        lineColor: t.inkSoft,
        lineWidth: 1,
        tickColor: t.inkSoft,
        tickLength: 5,
        gridLineColor: t.grid,
        gridLineWidth: 1,
        labels: { style: { color: t.inkSoft, fontSize: "14px" }, format: "{value:.2f}" }
    },
    legend: {
        enabled: true,
        align: "right",
        verticalAlign: "top",
        layout: "vertical",
        itemStyle: { color: t.inkSoft, fontSize: "14px" },
        itemHoverStyle: { color: t.ink }
    },
    tooltip: { enabled: false },
    plotOptions: {
        series: { animation: false },
        scatter: {
            marker: {
                radius: 5,
                symbol: "circle",
                fillColor: Highcharts.color(t.palette[0]).setOpacity(0.7).get(),
                lineWidth: 1,
                lineColor: t.palette[0]
            }
        }
    },
    series: [
        {
            type: "scatter",
            name: SERIES_NAME,
            data: ppPoints,
            color: t.palette[0],
            zIndex: 2
        },
        {
            type: "line",
            name: "Perfect Fit",
            data: [[0, 0], [1, 1]],
            color: t.inkSoft,
            dashStyle: "Dash",
            lineWidth: 2,
            marker: { enabled: false },
            enableMouseTracking: false,
            zIndex: 1
        }
    ]
});
