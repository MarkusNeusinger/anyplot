// anyplot.ai
// line-arrhenius: Arrhenius Plot for Reaction Kinetics
// Library: chartjs 4.4.7 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-24

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const TEMPERATURE = "Temperature (K)";  // role: temperature_K
const LN_K = "ln(k)";  // role: rate_constant_k

// Data: H₂O₂ decomposition over MnO₂ catalyst, ln(k) measured at each temperature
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

// Inline annotation plugin: Ea/R and R² in bottom-left (away from data cluster)
const annotPlugin = {
    id: "annot",
    afterDraw(chart) {
        const { ctx, chartArea: ca } = chart;
        const line1 = `Eₐ/R = ${(-slope).toFixed(0)} K   →   Eₐ = ${EaKJ} kJ/mol`;
        const line2 = `R² = ${r2.toFixed(4)}`;
        const x = ca.left + 14;
        const y1 = ca.bottom - 74;
        const y2 = ca.bottom - 48;
        ctx.save();
        ctx.font = "bold 14px sans-serif";
        const boxW = Math.max(ctx.measureText(line1).width, ctx.measureText(line2).width) + 18;
        ctx.globalAlpha = 0.82;
        ctx.fillStyle = t.elevatedBg;
        ctx.fillRect(x - 6, y1 - 18, boxW, 62);
        ctx.globalAlpha = 1;
        ctx.fillStyle = t.ink;
        ctx.textAlign = "left";
        ctx.fillText(line1, x, y1);
        ctx.fillText(line2, x, y2);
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
        plugins: {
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
