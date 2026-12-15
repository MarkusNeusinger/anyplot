// anyplot.ai
// waveform-audio: Audio Waveform Plot
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-08
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const TIME = "Time (s)"; // role: time
const AMPLITUDE = "Normalized amplitude"; // role: amplitude

// Data: replace this block with your own records, one object per row
// Plucked-string model: overlapping harmonics with frequency-proportional decay
const sampleRate = 8820;
const duration = 2.0;
const f0 = 220; // A3 note: 220 cycles over 2 s gives a dense DAW-style view
const data = Array.from({ length: sampleRate * duration }, (_, i) => {
    const s = i / sampleRate;
    const y =
        0.58 * Math.exp(-s * 1.8) * Math.sin(2 * Math.PI * f0 * s) +
        0.25 * Math.exp(-s * 4.0) * Math.sin(2 * Math.PI * f0 * 2 * s) +
        0.12 * Math.exp(-s * 7.5) * Math.sin(2 * Math.PI * f0 * 3 * s) +
        0.05 * Math.exp(-s * 13.0) * Math.sin(2 * Math.PI * f0 * 4 * s);
    return { [TIME]: s, [AMPLITUDE]: y };
});

// Plot: reads only data and the constants above
const points = data
    .filter((d) => d[TIME] != null && d[AMPLITUDE] != null)
    .map((d) => ({ x: d[TIME], y: d[AMPLITUDE] }));
const tStart = points.reduce((m, p) => Math.min(m, p.x), Infinity);
const tEnd = points.reduce((m, p) => Math.max(m, p.x), -Infinity);
const zeroLine = [{ x: tStart, y: 0 }, { x: tEnd, y: 0 }];

document.getElementById("container").style.backgroundColor = t.pageBg;
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

const chartTitle = "Plucked String · waveform-audio · javascript · chartjs · anyplot.ai";

// Decompose palette[0] (#009E73) into rgba for semi-transparent fill
const hex = t.palette[0];
const rgb = [
    parseInt(hex.slice(1, 3), 16),
    parseInt(hex.slice(3, 5), 16),
    parseInt(hex.slice(5, 7), 16),
].join(", ");

new Chart(canvas, {
    type: "line",
    data: {
        datasets: [
            {
                label: "Amplitude",
                data: points,
                parsing: false,
                normalized: true,
                borderColor: t.palette[0],
                backgroundColor: `rgba(${rgb}, 0.3)`,
                borderWidth: 1.2,
                pointRadius: 0,
                fill: "origin",
                tension: 0,
            },
            {
                label: "Zero",
                data: zeroLine,
                parsing: false,
                borderColor: t.inkSoft,
                borderDash: [6, 4],
                borderWidth: 1,
                pointRadius: 0,
                fill: false,
                tension: 0,
            },
        ],
    },
    options: {
        responsive: true,
        maintainAspectRatio: false,
        animation: false,
        plugins: {
            // min/max envelope: each pixel column keeps its true lowest and highest sample
            decimation: { enabled: true, algorithm: "min-max" },
            title: {
                display: true,
                text: chartTitle,
                color: t.ink,
                font: { size: 22, weight: "600" },
                padding: { top: 10, bottom: 18 },
            },
            legend: { display: false },
        },
        scales: {
            x: {
                type: "linear",
                min: tStart,
                max: tEnd,
                title: {
                    display: true,
                    text: TIME,
                    color: t.ink,
                    font: { size: 18 },
                },
                ticks: {
                    color: t.inkSoft,
                    font: { size: 14 },
                    callback: (v) => `${v.toFixed(1)}s`,
                },
                grid: { color: t.grid },
            },
            y: {
                min: -1.0,
                max: 1.0,
                title: {
                    display: true,
                    text: AMPLITUDE,
                    color: t.ink,
                    font: { size: 18 },
                },
                ticks: {
                    color: t.inkSoft,
                    font: { size: 14 },
                    stepSize: 0.5,
                },
                grid: { color: t.grid },
            },
        },
    },
});
