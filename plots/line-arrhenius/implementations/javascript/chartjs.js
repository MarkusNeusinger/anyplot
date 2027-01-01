// anyplot.ai
// line-arrhenius: Arrhenius Plot for Reaction Kinetics
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const TEMPERATURE = "Temperature (K)";  // role: temperature_K
const LN_K = "ln(k)";  // role: rate_constant_k

// Data: invented values of ln(k) for a first-order decomposition
const data = [
    { [TEMPERATURE]: 300, [LN_K]: 0.01 },
    { [TEMPERATURE]: 320, [LN_K]: 1.62 },
    { [TEMPERATURE]: 340, [LN_K]: 3.59 },
    { [TEMPERATURE]: 360, [LN_K]: 4.79 },
    { [TEMPERATURE]: 380, [LN_K]: 6.41 },
    { [TEMPERATURE]: 400, [LN_K]: 7.28 },
    { [TEMPERATURE]: 425, [LN_K]: 8.85 },
    { [TEMPERATURE]: 450, [LN_K]: 9.73 },
    { [TEMPERATURE]: 475, [LN_K]: 11.13 },
    { [TEMPERATURE]: 500, [LN_K]: 11.78 },
    { [TEMPERATURE]: 525, [LN_K]: 12.88 },
    { [TEMPERATURE]: 550, [LN_K]: 13.36 },
];

// Plot: reads only data and the constants above
const GAS_CONSTANT = 8.314;  // J/(mol·K)
const invT = data.map((d) => 1 / d[TEMPERATURE]);
const lnK = data.map((d) => d[LN_K]);

// Linear regression: slope = -Ea/R, intercept = ln(A)
const nn = invT.length;
const xm = invT.reduce((a, b) => a + b, 0) / nn;
const ym = lnK.reduce((a, b) => a + b, 0) / nn;
const slope = invT.reduce((s, x, i) => s + (x - xm) * (lnK[i] - ym), 0) /
              invT.reduce((s, x) => s + (x - xm) ** 2, 0);
const intercept = ym - slope * xm;

// R² and activation energy
const ssTot = lnK.reduce((s, y) => s + (y - ym) ** 2, 0);
const ssRes = invT.reduce((s, x, i) => s + (lnK[i] - (slope * x + intercept)) ** 2, 0);
const r2 = 1 - ssRes / ssTot;
const EaKJ = ((-slope * GAS_CONSTANT) / 1000).toFixed(1);

// x-axis bounds (slightly wider than data range)
const X_MIN = Math.min(...invT) * 0.9735;
const X_MAX = Math.max(...invT) * 1.0345;

const scatterData = invT.map((x, i) => ({ x, y: lnK[i] }));
const regLineData = [
    { x: X_MIN, y: slope * X_MIN + intercept },
    { x: X_MAX, y: slope * X_MAX + intercept },
];

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Inline annotation plugin: slope label anchored on the fit line, box above it in the empty upper right
const annotPlugin = {
    id: "annot",
    // afterDatasetsDraw keeps the box beneath the tooltip, which Chart.js draws in afterDraw
    afterDatasetsDraw(chart) {
        const { ctx, chartArea: ca, scales } = chart;
        const xa = X_MIN + 0.58 * (X_MAX - X_MIN);
        const px = scales.x.getPixelForValue(xa);
        const py = scales.y.getPixelForValue(slope * xa + intercept);
        const lines = [
            `slope = −Eₐ/R = ${slope.toFixed(0)} K`,
            `Eₐ = ${EaKJ} kJ/mol`,
            `R² = ${r2.toFixed(4)}`,
        ];
        ctx.save();
        ctx.font = "bold 15px sans-serif";
        const boxW = Math.max(...lines.map((s) => ctx.measureText(s).width)) + 24;
        const boxH = 82;
        const bx = Math.min(px - 20, ca.right - boxW - 8);
        const by = py - 60 - boxH;
        ctx.fillStyle = t.elevatedBg;
        ctx.fillRect(bx, by, boxW, boxH);
        ctx.strokeStyle = t.palette[1];
        ctx.lineWidth = 2;
        ctx.strokeRect(bx, by, boxW, boxH);
        // leader from the box down to the point on the fit line
        ctx.beginPath();
        ctx.moveTo(px, by + boxH);
        ctx.lineTo(px, py);
        ctx.stroke();
        ctx.beginPath();
        ctx.arc(px, py, 5, 0, 2 * Math.PI);
        ctx.fillStyle = t.palette[1];
        ctx.fill();
        ctx.fillStyle = t.ink;
        ctx.textAlign = "left";
        lines.forEach((s, i) => ctx.fillText(s, bx + 12, by + 25 + i * 24));
        ctx.restore();
    },
};

const titleStr = "line-arrhenius · javascript · chartjs · anyplot.ai";

new Chart(canvas, {
    data: {
        datasets: [
            {
                type: "scatter",
                label: "Experimental ln(k)",
                data: scatterData,
                order: 1,
                backgroundColor: t.palette[0],
                borderColor: t.pageBg,
                borderWidth: 2,
                pointRadius: 9,
                pointHoverRadius: 11,
            },
            {
                type: "line",
                label: "Arrhenius fit",
                data: regLineData,
                order: 2,
                borderColor: t.palette[1],
                borderWidth: 3.0,
                backgroundColor: "transparent",
                pointRadius: 0,
                pointHitRadius: 16,
                tension: 0,
                fill: false,
            },
        ],
    },
    options: {
        responsive: true,
        maintainAspectRatio: false,
        animation: false,
        layout: { padding: { top: 6, right: 24, bottom: 6, left: 8 } },
        interaction: { mode: "nearest", intersect: true },
        plugins: {
            tooltip: {
                displayColors: false,
                backgroundColor: t.elevatedBg,
                titleColor: t.ink,
                bodyColor: t.ink,
                borderColor: t.grid,
                borderWidth: 1,
                bodyFont: { size: 14 },
                callbacks: {
                    title: () => "",
                    label(ctx) {
                        const x = ctx.parsed.x;
                        const y = ctx.parsed.y;
                        const temp = ctx.datasetIndex === 0 ? data[ctx.dataIndex][TEMPERATURE] : Math.round(1 / x);
                        const text = `T = ${temp} K, 1/T = ${x.toExponential(3)} K⁻¹, ln(k) = ${y.toFixed(2)}`;
                        return ctx.datasetIndex === 0 ? text : `Arrhenius fit: ${text}`;
                    },
                },
            },
            title: {
                display: true,
                text: titleStr,
                color: t.ink,
                font: { size: 22, weight: "500" },
                padding: { top: 8, bottom: 12 },
            },
            legend: {
                labels: {
                    color: t.ink,
                    font: { size: 14 },
                    padding: 20,
                    boxWidth: 30,
                },
            },
        },
        scales: {
            x: {
                type: "linear",
                min: X_MIN,
                max: X_MAX,
                title: {
                    display: true,
                    text: "1/T  (K⁻¹)",
                    color: t.ink,
                    font: { size: 15 },
                    padding: { top: 8 },
                },
                ticks: {
                    color: t.inkSoft,
                    font: { size: 13 },
                    maxTicksLimit: 8,
                    callback: (v) => v.toExponential(2),
                },
                grid: { color: t.grid },
            },
            y: {
                title: {
                    display: true,
                    text: LN_K,
                    color: t.ink,
                    font: { size: 15 },
                },
                ticks: {
                    color: t.inkSoft,
                    font: { size: 13 },
                },
                grid: { color: t.grid },
            },
            x2: {
                type: "linear",
                position: "top",
                min: X_MIN,
                max: X_MAX,
                title: {
                    display: true,
                    text: TEMPERATURE,
                    color: t.ink,
                    font: { size: 15 },
                    padding: { bottom: 8 },
                },
                afterBuildTicks(scale) {
                    scale.ticks = data.map((d) => ({ value: 1 / d[TEMPERATURE] }));
                },
                ticks: {
                    color: t.inkSoft,
                    font: { size: 13 },
                    callback: (v) => `${Math.round(1 / v)}`,
                },
                grid: { display: false },
                border: { display: false },
            },
        },
    },
    plugins: [annotPlugin],
});
