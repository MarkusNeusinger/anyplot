// anyplot.ai
// histogram-capability: Process Capability Plot with Specification Limits
// Library: highcharts 12.6.0 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-20

//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const MEASUREMENT = "Shaft diameter (mm)"; // role: measurement
const LSL_COL = "Lower spec limit (mm)"; // role: lsl
const USL_COL = "Upper spec limit (mm)"; // role: usl
const TARGET_COL = "Target (mm)"; // role: target

// Seeded generator: the browser has no seeded RNG
function makeLcg(seed) {
    let state = seed;
    return () => {
        state = (Math.imul(1664525, state) + 1013904223) >>> 0;
        return state / 4294967296;
    };
}

// Data: replace this block with your own records, one object per row
const rand = makeLcg(42);
const data = Array.from({ length: 200 }, () => {
    const u1 = Math.max(rand(), 1e-15);
    const u2 = rand();
    const z = Math.sqrt(-2.0 * Math.log(u1)) * Math.cos(2.0 * Math.PI * u2);
    return {
        [MEASUREMENT]: 10.003 + 0.013 * z,
        [LSL_COL]: 9.95,
        [USL_COL]: 10.05,
        [TARGET_COL]: 10.0,
    };
});

// Plot: reads only data and the constants above
const values = data.map((d) => d[MEASUREMENT]);
const n = values.length;
const LSL = data[0][LSL_COL];
const USL = data[0][USL_COL];
const TARGET = data[0][TARGET_COL];

// Sample statistics and capability indices
const sampleMean = values.reduce((a, b) => a + b, 0) / n;
const sampleSigma = Math.sqrt(values.reduce((s, x) => s + (x - sampleMean) ** 2, 0) / (n - 1));
const cp = (USL - LSL) / (6 * sampleSigma);
const cpk = Math.min((USL - sampleMean) / (3 * sampleSigma), (sampleMean - LSL) / (3 * sampleSigma));

// Histogram bins: the axis spans both limits with a margin of 30 % of the tolerance band
const margin = 0.3 * (USL - LSL);
const binMin = Math.min(LSL, ...values) - margin;
const binMax = Math.max(USL, ...values) + margin;
const nBins = 20;
const binWidth = (binMax - binMin) / nBins;

const binCounts = new Array(nBins).fill(0);
values.forEach((v) => {
    const i = Math.min(Math.floor((v - binMin) / binWidth), nBins - 1);
    binCounts[i]++;
});
const histData = binCounts.map((count, i) => ({ x: binMin + (i + 0.5) * binWidth, y: count }));

// Fitted normal curve, scaled to count space
const curvePoints = 120;
const normalCurveData = Array.from({ length: curvePoints }, (_, i) => {
    const x = binMin + (i / (curvePoints - 1)) * (binMax - binMin);
    const pdf = Math.exp(-0.5 * ((x - sampleMean) / sampleSigma) ** 2) / (sampleSigma * Math.sqrt(2 * Math.PI));
    return [x, n * binWidth * pdf];
});

const limitLabel = (text, align, x, y, color) => ({
    text,
    align,
    rotation: 0,
    x,
    y,
    style: { color, fontSize: "14px", fontWeight: "bold" },
});

const chart = Highcharts.chart("container", {
    palette: { colorScheme: t.theme },
    chart: {
        type: "column",
        backgroundColor: "transparent",
        animation: false,
        plotBorderWidth: 0,
        spacingBottom: 24,
        style: { fontFamily: "inherit" },
    },
    credits: { enabled: false },
    colors: t.palette,
    title: {
        text: "histogram-capability · javascript · highcharts · anyplot.ai",
        style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
    },
    subtitle: {
        text: `${MEASUREMENT.split(" (")[0]} measurements  ·  n = ${n}  ·  Mean = ${sampleMean.toFixed(4)} mm  ·  σ = ${sampleSigma.toFixed(4)} mm`,
        style: { color: t.inkSoft, fontSize: "14px" },
    },
    xAxis: {
        title: { text: MEASUREMENT, style: { color: t.inkSoft, fontSize: "16px" } },
        lineColor: t.inkSoft,
        tickColor: t.inkSoft,
        tickInterval: 0.02,
        startOnTick: false,
        endOnTick: false,
        min: binMin,
        max: binMax,
        labels: {
            formatter: function () {
                return this.value.toFixed(2);
            },
            style: { color: t.inkSoft, fontSize: "14px" },
        },
        gridLineWidth: 0,
        plotBands: [
            { from: binMin, to: LSL, color: "rgba(174, 48, 48, 0.08)", zIndex: 0 },
            { from: USL, to: binMax, color: "rgba(174, 48, 48, 0.08)", zIndex: 0 },
        ],
        plotLines: [
            {
                color: "#AE3030",
                width: 3,
                value: LSL,
                dashStyle: "Dash",
                zIndex: 5,
                label: limitLabel("LSL", "left", 5, 20, "#AE3030"),
            },
            {
                color: "#AE3030",
                width: 3,
                value: USL,
                dashStyle: "Dash",
                zIndex: 5,
                label: limitLabel("USL", "right", -5, 20, "#AE3030"),
            },
            {
                color: "#BD8233",
                width: 2.5,
                value: TARGET,
                dashStyle: "ShortDot",
                zIndex: 4,
                label: limitLabel("Target", "left", 5, 50, "#BD8233"),
            },
        ],
    },
    yAxis: {
        title: { text: "Count", style: { color: t.inkSoft, fontSize: "16px" } },
        gridLineColor: t.grid,
        lineWidth: 0,
        labels: { style: { color: t.inkSoft, fontSize: "14px" } },
        min: 0,
    },
    legend: {
        enabled: true,
        margin: 20,
        itemStyle: { color: t.inkSoft, fontSize: "14px" },
        itemHoverStyle: { color: t.ink },
    },
    tooltip: { enabled: false },
    plotOptions: {
        series: { animation: false },
        column: {
            pointRange: binWidth,
            groupPadding: 0,
            pointPadding: 0,
            borderWidth: 0,
        },
    },
    series: [
        {
            name: "Measurements",
            type: "column",
            data: histData,
            color: t.palette[0],
        },
        {
            name: "Normal Fit",
            type: "line",
            data: normalCurveData,
            color: t.palette[1],
            lineWidth: 3,
            marker: { enabled: false },
        },
    ],
});

// Cp / Cpk annotation box in the plot area
const BOX_W = 190;
const BOX_H = 70;
const BOX_PAD = 16;
const boxX = chart.plotLeft + chart.plotWidth - BOX_W - BOX_PAD;
const boxY = chart.plotTop + BOX_PAD;

chart.renderer
    .rect(boxX, boxY, BOX_W, BOX_H, 5)
    .attr({ fill: t.elevatedBg, stroke: t.inkSoft, "stroke-width": 1, zIndex: 7 })
    .add();

chart.renderer
    .text(`Cp = ${cp.toFixed(2)}`, boxX + BOX_W / 2, boxY + 28)
    .attr({ align: "center", zIndex: 8 })
    .css({ color: t.ink, fontSize: "15px", fontWeight: "600" })
    .add();

chart.renderer
    .text(`Cpk = ${cpk.toFixed(2)}`, boxX + BOX_W / 2, boxY + 56)
    .attr({ align: "center", zIndex: 8 })
    .css({ color: t.ink, fontSize: "15px", fontWeight: "600" })
    .add();
