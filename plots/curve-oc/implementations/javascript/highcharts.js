// anyplot.ai
// curve-oc: Operating Characteristic (OC) Curve
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14

//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Constants
const AQL = 0.01;   // Acceptable Quality Level
const LTPD = 0.08;  // Lot Tolerance Percent Defective
const ALPHA = 0.05; // producer's risk: gap below certain acceptance at AQL
const BETA = 0.10;  // consumer's risk: acceptance probability at LTPD

// Binomial CDF P(X <= c), summed from a log-space PMF for numerical stability
function Pa(n, c, p) {
    if (p <= 0) return 1;
    if (p >= 1) return 0;
    let lnN = 0;
    for (let i = 2; i <= n; i++) lnN += Math.log(i);
    let lnK = 0, lnNK = lnN, prob = 0;
    for (let k = 0; k <= c; k++) {
        if (k > 0) { lnK += Math.log(k); lnNK -= Math.log(n - k + 1); }
        prob += Math.exp(lnN - lnK - lnNK + k * Math.log(p) + (n - k) * Math.log(1 - p));
    }
    return Math.min(1, Math.max(0, prob));
}

// Columns: set these to your data's column names
const FRACTION = "Fraction Defective (p)";  // role: fraction_defective
const ACCEPT = "Probability of Acceptance";  // role: probability_acceptance
const PLAN = "Sampling Plan";  // role: sample_plan

// Data: replace this block with your own records, one object per row
const grid = Array.from({ length: 120 }, (_, i) => (i * 0.15) / 119);
const xs = [...grid, AQL, LTPD].sort((a, b) => a - b);
const data = [{ n: 50, c: 1 }, { n: 100, c: 2 }, { n: 150, c: 3 }].flatMap(({ n, c }) =>
    xs.map((p) => ({ [FRACTION]: p, [ACCEPT]: Pa(n, c, p), [PLAN]: `n=${n}, c=${c}` })));

// Plot: reads only data and the constants above
const plans = [...new Set(data.map((d) => d[PLAN]))];
const rows = data.filter((d) => d[FRACTION] != null && d[ACCEPT] != null);
const xMax = Math.max(...rows.map((d) => d[FRACTION]));
const pct = function () { return (this.value * 100).toFixed(0) + "%"; };

const ocSeries = plans.map((plan) => ({
    name: plan,
    type: "spline",
    data: rows.filter((d) => d[PLAN] === plan).map((d) => [d[FRACTION], d[ACCEPT]]),
    lineWidth: 2.5,
    marker: { enabled: false },
}));

// Where each curve meets the AQL and LTPD reference lines
const crossoverSeries = plans.map((plan, i) => ({
    type: "scatter",
    name: plan,
    showInLegend: false,
    color: t.palette[i],
    marker: { symbol: "circle", radius: 5 },
    data: rows.filter((d) => d[PLAN] === plan && (d[FRACTION] === AQL || d[FRACTION] === LTPD)).map((d) => ({
        x: d[FRACTION],
        y: d[ACCEPT],
        // Risks of the first plan, read off its curve: producer's risk is the gap below 100% at AQL, consumer's risk the height at LTPD
        dataLabels: i === 0 ? {
            enabled: true,
            useHTML: false,
            align: d[FRACTION] === AQL ? "left" : "right",
            x: d[FRACTION] === AQL ? 14 : -12,
            y: d[FRACTION] === AQL ? -6 : 20,
            style: { color: t.ink, fontSize: "13px", fontWeight: "600", textOutline: "none" },
            formatter: function () {
                return this.x === AQL
                    ? `α = ${((1 - this.y) * 100).toFixed(1)}% (${this.series.name})`
                    : `β = ${(this.y * 100).toFixed(1)}% (${this.series.name})`;
            },
        } : { enabled: false },
    })),
}));

Highcharts.chart("container", {
    palette: { colorScheme: t.theme },
    chart: {
        backgroundColor: "transparent",
        animation: false,
        style: { fontFamily: "inherit" },
        marginRight: 30,
    },
    credits: { enabled: false },
    colors: t.palette,
    title: {
        text: "curve-oc · javascript · highcharts · anyplot.ai",
        style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
    },
    xAxis: {
        title: { text: FRACTION, style: { color: t.inkSoft, fontSize: "16px" } },
        min: 0,
        max: xMax,
        tickInterval: 0.03,
        lineColor: t.inkSoft,
        tickColor: t.inkSoft,
        gridLineWidth: 0,
        labels: { style: { color: t.inkSoft, fontSize: "14px" }, formatter: pct },
        plotBands: [
            {
                from: AQL,
                to: LTPD,
                color: t.palette[0] + "14",
                label: {
                    text: "Discrimination Zone",
                    style: { color: t.inkSoft, fontSize: "13px" },
                    align: "center",
                    verticalAlign: "bottom",
                    y: -8,
                },
                zIndex: 0,
            },
        ],
        plotLines: [
            { value: AQL, label: `AQL (${(AQL * 100).toFixed(0)}%)` },
            { value: LTPD, label: `LTPD (${(LTPD * 100).toFixed(0)}%)` },
        ].map(({ value, label }) => ({
            value,
            color: t.inkSoft,
            dashStyle: "Dash",
            width: 1.5,
            label: { text: label, style: { color: t.inkSoft, fontSize: "13px" }, rotation: 0, y: -6, x: 4 },
            zIndex: 3,
        })),
    },
    yAxis: {
        title: { text: ACCEPT, style: { color: t.inkSoft, fontSize: "16px" } },
        min: 0,
        max: 1,
        tickAmount: 6,
        gridLineColor: t.grid,
        lineColor: t.inkSoft,
        tickColor: t.inkSoft,
        labels: { style: { color: t.inkSoft, fontSize: "14px" }, formatter: pct },
        plotLines: [
            { value: 1 - ALPHA, label: `Target: ${((1 - ALPHA) * 100).toFixed(0)}% acceptance (${(ALPHA * 100).toFixed(0)}% producer's risk)` },
            { value: BETA, label: `Target: ${(BETA * 100).toFixed(0)}% acceptance (${(BETA * 100).toFixed(0)}% consumer's risk)` },
        ].map(({ value, label }) => ({
            value,
            color: t.inkSoft,
            dashStyle: "ShortDot",
            width: 1,
            label: { text: label, align: "right", style: { color: t.inkSoft, fontSize: "13px" }, x: -6 },
            zIndex: 3,
        })),
    },
    legend: {
        enabled: true,
        align: "right",
        verticalAlign: "middle",
        layout: "vertical",
        borderWidth: 0,
        backgroundColor: "transparent",
        itemStyle: { color: t.inkSoft, fontSize: "14px", fontWeight: "normal" },
        itemHoverStyle: { color: t.ink },
        title: { text: PLAN, style: { color: t.inkSoft, fontSize: "13px", fontWeight: "normal" } },
    },
    tooltip: {
        formatter: function () {
            const fmt = (v) => (v * 100).toFixed(2) + "%";
            return `<b>${this.series.name}</b><br/>${FRACTION}: ${fmt(this.x)}<br/>${ACCEPT}: ${fmt(this.y)}`;
        },
    },
    plotOptions: {
        series: { animation: false },
        spline: { lineWidth: 2.5, states: { hover: { lineWidth: 2.5 } } },
    },
    series: [...ocSeries, ...crossoverSeries],
});
