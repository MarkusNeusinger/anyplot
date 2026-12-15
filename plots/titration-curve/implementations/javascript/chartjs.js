// anyplot.ai
// titration-curve: Acid-Base Titration Curve
// Library: chartjs 4.4.7 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-24

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const VOLUME = "volume_ml";  // role: volume_ml
const PH = "ph";  // role: ph

// Data: 25 mL of 0.1 M HCl titrated with 0.1 M NaOH (strong acid / strong base)
const data = Array.from({ length: 101 }, (_, i) => {
    const v = i * 0.5;
    const netAcid = (0.1 * 25 - 0.1 * v) / 1000;  // mol of acid left (negative: excess base)
    const totalVol = (25 + v) / 1000;
    let ph;
    if (Math.abs(netAcid) < 1e-8) {
        ph = 7.0;
    } else if (netAcid > 0) {
        ph = -Math.log10(netAcid / totalVol);
    } else {
        ph = 14 + Math.log10(-netAcid / totalVol);
    }
    return { [VOLUME]: v, [PH]: Math.max(0, Math.min(14, ph)) };
});

// Plot: reads only data and the constants above
const volumes = data.map((d) => d[VOLUME]);
const pHValues = data.map((d) => d[PH]);

// Central-difference derivative dpH/dV
const derivatives = data.map((d, i) => {
    const lo = Math.max(i - 1, 0);
    const hi = Math.min(i + 1, data.length - 1);
    return (pHValues[hi] - pHValues[lo]) / (volumes[hi] - volumes[lo]);
});

// Equivalence point: volume at peak of derivative
let equivIdx = 0;
derivatives.forEach((d, i) => { if (d > derivatives[equivIdx]) equivIdx = i; });
const equivVol = volumes[equivIdx];
const equivPH = pHValues[equivIdx];

// Transition zone ±3 mL around equivalence point (steep pH-change region)
const shadeStart = equivVol - 3;
const shadeEnd = equivVol + 3;

// Inline Chart.js plugin for dashed equivalence line and zone shading
const annotationPlugin = {
    id: 'titrationAnnotations',
    beforeDraw(chart) {
        const { ctx, scales: { x, y } } = chart;
        const x1 = x.getPixelForValue(shadeStart);
        const x2 = x.getPixelForValue(shadeEnd);
        ctx.save();
        ctx.fillStyle = 'rgba(0, 158, 115, 0.09)';
        ctx.fillRect(x1, y.top, x2 - x1, y.bottom - y.top);
        ctx.restore();
    },
    afterDraw(chart) {
        const { ctx, scales: { x, y } } = chart;
        const xPixel = x.getPixelForValue(equivVol);

        // Vertical dashed line at equivalence point
        ctx.save();
        ctx.setLineDash([8, 5]);
        ctx.strokeStyle = t.inkSoft;
        ctx.lineWidth = 1.5;
        ctx.beginPath();
        ctx.moveTo(xPixel, y.top);
        ctx.lineTo(xPixel, y.bottom);
        ctx.stroke();

        // Equivalence point label
        ctx.setLineDash([]);
        ctx.fillStyle = t.ink;
        ctx.font = 'bold 16px system-ui, sans-serif';
        ctx.textAlign = 'left';
        ctx.textBaseline = 'middle';
        ctx.fillText(
            `Equiv. point: ${equivVol} mL, pH ${equivPH.toFixed(1)}`,
            xPixel + 10,
            y.getPixelForValue(9.5)
        );
        ctx.restore();
    },
};

// Mount canvas into the harness container
const canvas = document.createElement('canvas');
document.getElementById('container').appendChild(canvas);

new Chart(canvas, {
    type: 'line',
    data: {
        datasets: [
            {
                label: 'pH',
                data: volumes.map((v, i) => ({ x: v, y: pHValues[i] })),
                borderColor: t.palette[0],
                backgroundColor: 'transparent',
                borderWidth: 3,
                pointRadius: 0,
                tension: 0.2,
                yAxisID: 'y',
            },
            {
                label: 'dpH/dV (pH/mL)',
                data: volumes.map((v, i) => ({ x: v, y: derivatives[i] })),
                borderColor: t.palette[1],
                backgroundColor: 'transparent',
                borderWidth: 2,
                borderDash: [6, 3],
                pointRadius: 0,
                tension: 0.2,
                yAxisID: 'y2',
            },
        ],
    },
    options: {
        responsive: true,
        maintainAspectRatio: false,
        animation: false,
        plugins: {
            title: {
                display: true,
                text: 'titration-curve · javascript · chartjs · anyplot.ai',
                color: t.ink,
                font: { size: 22 },
                padding: { bottom: 16 },
            },
            legend: {
                labels: {
                    color: t.ink,
                    font: { size: 16 },
                    boxWidth: 24,
                    padding: 16,
                },
            },
        },
        scales: {
            x: {
                type: 'linear',
                title: {
                    display: true,
                    text: 'Volume of NaOH added (mL)',
                    color: t.ink,
                    font: { size: 14 },
                },
                ticks: { color: t.inkSoft, font: { size: 14 } },
                grid: { color: t.grid },
                border: { display: false },
                min: 0,
                max: Math.max(...volumes),
            },
            y: {
                title: {
                    display: true,
                    text: 'pH',
                    color: t.ink,
                    font: { size: 14 },
                },
                ticks: { color: t.inkSoft, font: { size: 14 } },
                grid: { color: t.grid },
                border: { display: false },
                min: 0,
                max: 14,
            },
            y2: {
                type: 'linear',
                position: 'right',
                title: {
                    display: true,
                    text: 'dpH/dV (pH/mL)',
                    color: t.palette[1],
                    font: { size: 14 },
                },
                ticks: { color: t.inkSoft, font: { size: 14 } },
                grid: { drawOnChartArea: false },
                border: { display: false },
                min: 0,
                max: Math.ceil(Math.max(...derivatives) / 2) * 2,
            },
        },
    },
    plugins: [annotationPlugin],
});
