// anyplot.ai
// lightcurve-transit: Astronomical Light Curve
// Library: highcharts 12.6.0 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-20

//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const PHASE = "Orbital Phase";  // role: time
const PERIOD = "Period (days)";  // role: period
const FLUX = "Relative Flux";  // role: flux
const FLUX_ERR = "Flux Error";  // role: flux_err
const MODEL_FLUX = "Model Flux";  // role: model_flux

// Deterministic LCG: the browser has no seeded RNG
let seed = 42;
function rand() {
    seed = (Math.imul(1664525, seed) + 1013904223) >>> 0;
    return seed / 4294967296;
}
function randn() {
    return Math.sqrt(-2 * Math.log(rand() + 1e-12)) * Math.cos(2 * Math.PI * rand());
}

// Transit model: smoothstep ingress/egress and quadratic limb darkening
function transitModel(ph) {
    const depth = 0.011, t14 = 0.085, t23 = 0.063;
    const p = Math.abs(ph);
    if (p >= t14 / 2) return 1.0;
    if (p <= t23 / 2) {
        const x = p / (t23 / 2);
        return 1.0 - depth * (1.0 - 0.08 * x * x);
    }
    const f = (p - t23 / 2) / ((t14 - t23) / 2);
    return 1.0 - depth * 0.92 * (1.0 - f * f * (3.0 - 2.0 * f));
}

// Data: replace this block with your own records, one object per row
const data = Array.from({ length: 500 }, (_, i) => {
    const ph = -0.28 + 0.56 * i / 499;
    const err = 0.0024 * (0.82 + 0.36 * rand());
    const model = transitModel(ph);
    return {
        [PHASE]: ph,
        [PERIOD]: 3.52,
        [FLUX]: model + randn() * 0.0024,
        [FLUX_ERR]: err,
        [MODEL_FLUX]: model,
    };
});

// Plot: reads only data and the constants above
const rows = data
    .filter((d) => d[PHASE] != null && d[FLUX] != null)
    .sort((a, b) => a[PHASE] - b[PHASE]);
const modelRows = rows.filter((d) => d[MODEL_FLUX] != null);
const phases = rows.map((d) => d[PHASE]);
const baseline = Math.max(...modelRows.map((d) => d[MODEL_FLUX]));
const depthPct = (baseline - Math.min(...modelRows.map((d) => d[MODEL_FLUX]))) / baseline * 100;
const lows = rows.map((d) => d[FLUX] - (d[FLUX_ERR] ?? 0));
const highs = rows.map((d) => d[FLUX] + (d[FLUX_ERR] ?? 0));
const yPad = (Math.max(...highs) - Math.min(...lows)) * 0.08;

const obsColor = t.palette[0];  // Imprint position 1: observed photometry
const modColor = t.palette[1];  // Imprint position 2: fitted transit model

const title = "Exoplanet Transit · lightcurve-transit · javascript · highcharts · anyplot.ai";
const chart = Highcharts.chart("container", {
    palette: { colorScheme: t.theme },
    chart: {
        backgroundColor: "transparent",
        animation: false,
        style: { fontFamily: "inherit" },
        plotBorderWidth: 0,
        marginTop: 92,
        marginBottom: 80,
        marginLeft: 96,
        marginRight: 52,
    },
    credits: { enabled: false },
    colors: t.palette,
    title: {
        text: title,
        // 22px scaled by 67 / title length keeps the long title on one line
        style: { color: t.ink, fontSize: Math.round(22 * 67 / title.length) + "px", fontWeight: "600" },
        margin: 6,
    },
    subtitle: {
        text: "Phase-folded photometry with limb-darkened transit model · depth " + depthPct.toFixed(1) + "%",
        style: { color: t.inkSoft, fontSize: "14px" },
    },
    xAxis: {
        min: phases[0],
        max: phases[phases.length - 1],
        title: { text: PHASE, style: { color: t.inkSoft, fontSize: "16px" }, margin: 12 },
        labels: { style: { color: t.inkSoft, fontSize: "14px" } },
        lineColor: t.inkSoft,
        tickColor: t.inkSoft,
        gridLineColor: t.grid,
        gridLineWidth: 1,
    },
    yAxis: {
        min: Math.min(...lows) - yPad,
        max: Math.max(...highs) + yPad,
        startOnTick: false,
        endOnTick: false,
        title: { text: FLUX, style: { color: t.inkSoft, fontSize: "16px" }, margin: 14 },
        labels: {
            style: { color: t.inkSoft, fontSize: "14px" },
            formatter: function () { return this.value.toFixed(3); },
        },
        lineColor: t.inkSoft,
        tickColor: t.inkSoft,
        gridLineColor: t.grid,
        gridLineWidth: 1,
        plotLines: [{
            value: baseline,
            color: t.inkSoft,
            dashStyle: "ShortDash",
            width: 1,
            zIndex: 2,
        }],
    },
    legend: {
        enabled: true,
        align: "right",
        verticalAlign: "top",
        layout: "vertical",
        itemStyle: { color: t.inkSoft, fontSize: "14px", fontWeight: "normal" },
        itemHoverStyle: { color: t.ink },
        backgroundColor: t.elevatedBg,
        borderRadius: 4,
        padding: 10,
        y: 8,
    },
    tooltip: { enabled: false },
    plotOptions: {
        series: { animation: false },
        scatter: {
            marker: { radius: 3, symbol: "circle", lineWidth: 0 },
            states: { hover: { enabled: false } },
        },
        line: {
            lineWidth: 2.5,
            marker: { enabled: false },
            states: { hover: { enabled: false } },
        },
    },
    series: [
        {
            type: "scatter",
            name: FLUX,
            color: obsColor,
            data: rows.map((d) => [d[PHASE], d[FLUX]]),
            zIndex: 2,
        },
        {
            type: "line",
            name: MODEL_FLUX,
            color: modColor,
            data: modelRows.map((d) => [d[PHASE], d[MODEL_FLUX]]),
            zIndex: 3,
        },
    ],
});

// Error bars: Highcharts core has no errorbar series, so draw one combined path
const xA = chart.xAxis[0];
const yA = chart.yAxis[0];
const ren = chart.renderer;
const CAP = 3;  // horizontal cap half-width in CSS px

const stems = [], caps = [];
rows.forEach((d, i) => {
    if (d[FLUX_ERR] == null) return;
    const px = xA.toPixels(d[PHASE]);
    const pyT = yA.toPixels(highs[i]);
    const pyB = yA.toPixels(lows[i]);
    stems.push("M", px, pyT, "L", px, pyB);
    caps.push(
        "M", px - CAP, pyT, "L", px + CAP, pyT,
        "M", px - CAP, pyB, "L", px + CAP, pyB
    );
});

const errGroup = ren.g("error-bars").add();
ren.path(stems)
    .attr({ stroke: obsColor, "stroke-width": 1, opacity: 0.45 })
    .add(errGroup);
ren.path(caps)
    .attr({ stroke: obsColor, "stroke-width": 1, opacity: 0.45 })
    .add(errGroup);
