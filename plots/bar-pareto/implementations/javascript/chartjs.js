// anyplot.ai
// bar-pareto: Pareto Chart with Cumulative Line
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Constants
const THRESHOLD = 80;  // the 80/20 reference line the spec asks for, in percent

// Columns: set these to your data's column names
const DEFECT = "Defect Category";  // role: category
const COUNT = "Defect Count";  // role: count

// Data: replace this block with your own records, one object per row
const data = [
    { [DEFECT]: "Scratches", [COUNT]: 320 },
    { [DEFECT]: "Dents", [COUNT]: 180 },
    { [DEFECT]: "Cracks", [COUNT]: 140 },
    { [DEFECT]: "Misalignment", [COUNT]: 95 },
    { [DEFECT]: "Discoloration", [COUNT]: 75 },
    { [DEFECT]: "Warping", [COUNT]: 52 },
    { [DEFECT]: "Incomplete Fill", [COUNT]: 38 },
    { [DEFECT]: "Surface Bubbles", [COUNT]: 25 },
    { [DEFECT]: "Other", [COUNT]: 18 },
];

// Plot: reads only data and the constants above
// Sort descending by count, then accumulate the share of the total
const rows = data.filter((d) => d[COUNT] != null).sort((a, b) => b[COUNT] - a[COUNT]);
const categories = rows.map((d) => d[DEFECT]);
const counts = rows.map((d) => d[COUNT]);
const total = counts.reduce((a, b) => a + b, 0);
let running = 0;
const cumPct = counts.map((c) => {
    running += c;
    return parseFloat(((running / total) * 100).toFixed(1));
});

// Title sizing — scale down linearly when title exceeds 67-char baseline
const title = 'Manufacturing Defects · bar-pareto · javascript · chartjs · anyplot.ai';
const titleSize = title.length > 67 ? Math.round(22 * 67 / title.length) : 22;

const canvas = document.createElement('canvas');
document.getElementById('container').appendChild(canvas);

new Chart(canvas, {
    type: 'bar',
    data: {
        labels: categories,
        datasets: [
            {
                type: 'bar',
                label: COUNT,
                data: counts,
                backgroundColor: t.palette[0],   // #009E73 Imprint brand green
                borderWidth: 0,
                yAxisID: 'y',
                order: 2,
            },
            {
                type: 'line',
                label: 'Cumulative %',
                data: cumPct,
                borderColor: t.palette[1],        // #C475FD lavender
                backgroundColor: 'transparent',
                borderWidth: 2.5,
                pointRadius: 6,
                pointBackgroundColor: t.palette[1],
                pointBorderColor: t.pageBg,
                pointBorderWidth: 2,
                pointHoverRadius: 6,
                tension: 0,
                clip: false,                      // the 100% marker stays a whole circle at the chart-area edge
                yAxisID: 'y2',
                order: 1,
            },
            {
                type: 'line',
                label: `${THRESHOLD}% Threshold`,
                // no points: the 'threshold' plugin below draws the line edge to edge; this dataset carries the legend entry
                data: categories.map(() => null),
                borderColor: t.amber,             // #DDCC77 warning anchor
                backgroundColor: 'transparent',
                borderWidth: 3,                   // 6 px in the 3200 px render
                borderDash: [10, 5],
                pointRadius: 0,
                pointHoverRadius: 0,
                tension: 0,
                clip: false,
                yAxisID: 'y2',
                order: 0,                         // in front of the bars and the cumulative line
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
                text: title,
                color: t.ink,
                font: { size: titleSize, weight: 'bold' },
                padding: { top: 8, bottom: 20 },
            },
            legend: {
                labels: { color: t.inkSoft, font: { size: 14 }, boxWidth: 22, padding: 16 },
            },
        },
        layout: { padding: { top: 10, bottom: 10, left: 10, right: 20 } },
        scales: {
            x: {
                ticks: {
                    color: t.inkSoft,
                    font: { size: 14 },
                    maxRotation: 30,
                    minRotation: 0,
                },
                grid: { display: false },
                border: { display: false },
                title: {
                    display: true,
                    text: DEFECT,
                    color: t.ink,
                    font: { size: 14 },
                    padding: { top: 6 },
                },
            },
            y: {
                beginAtZero: true,
                ticks: { color: t.inkSoft, font: { size: 14 } },
                grid: { color: t.grid },
                border: { display: false },
                title: {
                    display: true,
                    text: COUNT,
                    color: t.ink,
                    font: { size: 14 },
                },
            },
            y2: {
                type: 'linear',
                position: 'right',
                min: 0,
                max: 100,
                ticks: {
                    color: t.inkSoft,
                    font: { size: 14 },
                    stepSize: 20,
                    callback: (v) => v + '%',
                },
                grid: { drawOnChartArea: false },
                border: { display: false },
                title: {
                    display: true,
                    text: 'Cumulative Percentage',
                    color: t.ink,
                    font: { size: 14 },
                },
            },
        },
    },
    plugins: [{
        id: 'threshold',
        afterDatasetsDraw(chart) {
            const { ctx, chartArea, scales } = chart;
            const y = scales.y2.getPixelForValue(THRESHOLD);
            ctx.save();
            ctx.beginPath();
            ctx.setLineDash([10, 5]);
            ctx.lineWidth = 3;                // 6 px in the 3200 px render
            ctx.strokeStyle = t.amber;
            ctx.moveTo(chartArea.left, y);
            ctx.lineTo(chartArea.right, y);
            ctx.stroke();
            ctx.restore();
        },
    }, {
        id: 'bg',
        beforeDraw(chart) {
            const ctx = chart.ctx;
            ctx.save();
            ctx.fillStyle = t.pageBg;
            ctx.fillRect(0, 0, chart.width, chart.height);
            ctx.restore();
        },
    }],
});
