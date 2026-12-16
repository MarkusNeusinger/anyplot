// anyplot.ai
// spectrum-nmr: NMR Spectrum (Nuclear Magnetic Resonance)
// Library: chartjs 4.4.7 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-03
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const SHIFT = "Chemical Shift (ppm)"; // role: chemical_shift
const INTENSITY = "Intensity (a.u.)"; // role: intensity

// Data: replace this block with your own records, one object per row
// 1H NMR of ethanol (400 MHz), Lorentzian lines, 4000 points from 4.5 to -0.5 ppm
const J = 0.0175; // 7 Hz coupling at 400 MHz, in ppm
const hw = 0.006; // Lorentzian half-width (J/hw ~ 2.9 keeps multiplet lines resolved)
const lorentz = (x, c, w, h) => h / (1 + ((x - c) / w) ** 2);
const peakDefs = [
    { c: 0.0, w: hw, h: 0.1 }, // TMS singlet
    { c: 1.25 - J, w: hw, h: 0.42 }, // CH3 triplet, 1:2:1
    { c: 1.25, w: hw, h: 0.85 },
    { c: 1.25 + J, w: hw, h: 0.42 },
    { c: 2.61, w: hw * 2.5, h: 0.28 }, // OH singlet, broadened by exchange
    { c: 3.69 - 1.5 * J, w: hw, h: 0.2 }, // CH2 quartet, 1:3:3:1
    { c: 3.69 - 0.5 * J, w: hw, h: 0.6 },
    { c: 3.69 + 0.5 * J, w: hw, h: 0.6 },
    { c: 3.69 + 1.5 * J, w: hw, h: 0.2 },
];
const data = Array.from({ length: 4000 }, (_, i) => {
    const ppm = 4.5 - (5 * i) / 3999;
    return { [SHIFT]: ppm, [INTENSITY]: peakDefs.reduce((sum, p) => sum + lorentz(ppm, p.c, p.w, p.h), 0) };
});

// Plot: reads only data and the constants above
const points = data.map((d) => ({ x: d[SHIFT], y: d[INTENSITY] }));
// x limits on tick values (steps of 0.5) so the 0.0 ppm TMS reference gets a tick
const xMin = Math.floor(Math.min(...points.map((p) => p.x)) * 2) / 2;
const xMax = Math.ceil(Math.max(...points.map((p) => p.x)) * 2) / 2;
const yTop = Math.max(...points.map((p) => p.y));
// y limit on a tick value (steps of 0.2) with room for the two-line labels
const yMax = Math.ceil((yTop + 0.2) * 5) / 5;

// Signals to label; each label sits above the highest drawn point within 0.1 ppm
const signals = [
    { c: 0.0, label: "TMS\n0.00 ppm" },
    { c: 1.25, label: "CH₃\n1.25 ppm" },
    { c: 2.61, label: "OH\n2.61 ppm" },
    { c: 3.69, label: "CH₂\n3.69 ppm" },
].map((s) => ({
    ...s,
    top: Math.max(...points.filter((p) => Math.abs(p.x - s.c) <= 0.1).map((p) => p.y)),
}));

// Title with font size scaled to length (baseline 67 chars → 22px)
const titleText =
    "1H NMR Spectrum of Ethanol · spectrum-nmr · javascript · chartjs · anyplot.ai";
const titleFontSize = Math.max(15, Math.round(22 * 67 / titleText.length));

// Fill the full canvas with the page background before Chart.js draws
const bgPlugin = {
    id: "bg",
    beforeDraw({ ctx, width, height }) {
        ctx.save();
        ctx.fillStyle = t.pageBg;
        ctx.fillRect(0, 0, width, height);
        ctx.restore();
    },
};

// Draw only bottom and left axis spines (L-shaped frame, scientific style)
const spinePlugin = {
    id: "spines",
    afterDatasetsDraw({ ctx, chartArea: { top, right, bottom, left } }) {
        ctx.save();
        ctx.strokeStyle = t.inkSoft;
        ctx.lineWidth = 1;
        ctx.beginPath();
        ctx.moveTo(left, top);
        ctx.lineTo(left, bottom);
        ctx.moveTo(left, bottom);
        ctx.lineTo(right, bottom);
        ctx.stroke();
        ctx.restore();
    },
};

// Draw chemical group labels above each key peak
const labelPlugin = {
    id: "peakLabels",
    afterDatasetsDraw({ ctx, scales: { x: xs, y: ys } }) {
        ctx.save();
        ctx.textAlign = "center";
        ctx.fillStyle = t.ink;
        ctx.font = "600 13px sans-serif";
        signals.forEach(({ c, top, label }) => {
            const px = xs.getPixelForValue(c);
            const lines = label.split("\n");
            lines.forEach((line, i) => {
                const py = ys.getPixelForValue(top + 0.05) - (lines.length - 1 - i) * 17;
                ctx.fillText(line, px, py);
            });
        });
        ctx.restore();
    },
};

// Mount
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
    type: "scatter",
    data: {
        datasets: [{
            data: points,
            showLine: true,
            borderColor: t.palette[0],
            backgroundColor: t.palette[0] + "1a",
            borderWidth: 1.8,
            pointRadius: 0,
            fill: "origin",
            tension: 0,
        }],
    },
    options: {
        responsive: true,
        maintainAspectRatio: false,
        animation: false,
        plugins: {
            title: {
                display: true,
                text: titleText,
                color: t.ink,
                font: { size: titleFontSize, weight: "600" },
                padding: { top: 8, bottom: 16 },
            },
            legend: { display: false },
            tooltip: { enabled: false },
        },
        scales: {
            x: {
                type: "linear",
                reverse: true,
                min: xMin,
                max: xMax,
                border: { display: false },
                ticks: {
                    color: t.inkSoft,
                    font: { size: 14 },
                    stepSize: 0.5,
                    callback: (v) => v.toFixed(1),
                },
                grid: { color: t.grid },
                title: {
                    display: true,
                    text: SHIFT,
                    color: t.ink,
                    font: { size: 16 },
                },
            },
            y: {
                min: 0,
                max: yMax,
                border: { display: false },
                ticks: {
                    color: t.inkSoft,
                    font: { size: 14 },
                    stepSize: 0.2,
                    callback: (v) => v.toFixed(1),
                },
                grid: { color: t.grid },
                title: {
                    display: true,
                    text: INTENSITY,
                    color: t.ink,
                    font: { size: 16 },
                },
            },
        },
    },
    plugins: [bgPlugin, spinePlugin, labelPlugin],
});
