// anyplot.ai
// line-training-load-pmc: Training Load Performance Management Chart
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DAY = "Date";  // role: date
const TSS = "Daily TSS (own scale)";  // role: tss
const CTL = "Fitness (CTL)";  // role: ctl
const ATL = "Fatigue (ATL)";  // role: atl
const TSB = "Form (TSB)";  // role: tsb

// Deterministic LCG for reproducible day-to-day variation
const makeLcg = (seed) => {
    let state = seed;
    return () => {
        state = (state * 1664525 + 1013904223) >>> 0;
        return state / 4294967295;
    };
};

// Data: replace this block with your own records, one object per day
const data = (() => {
    const lcg = makeLcg(7919);
    // Daily base TSS by day-of-week: rest days, long Saturday
    const dayBase = [0, 80, 90, 70, 100, 160, 0];
    const startMs = Date.UTC(2025, 11, 14);
    // CTL = 42-day EWMA (fitness), ATL = 7-day EWMA (fatigue), TSB = previous CTL - previous ATL
    let ctl = 20, atl = 25;
    return Array.from({ length: 180 }, (_, i) => {
        const week = Math.floor(i / 7);
        const cyclePhase = week % 4; // 0-2: build weeks, 3: recovery week
        const loadFactor = cyclePhase === 3 ? 0.35 : 0.6 + cyclePhase * 0.15;
        const taperFactor = week >= 24 ? Math.max(0.15, 1 - (week - 24) * 0.45) : 1;
        const base = dayBase[i % 7];
        const tss = base === 0 ? 0 : Math.max(0, Math.round(base * loadFactor * taperFactor + (lcg() - 0.5) * 22));
        const tsb = Math.round((ctl - atl) * 10) / 10;
        ctl += (tss - ctl) / 42;
        atl += (tss - atl) / 7;
        return {
            [DAY]: new Date(startMs + i * 86400000).toISOString().slice(0, 10),
            [TSS]: tss,
            [CTL]: Math.round(ctl * 10) / 10,
            [ATL]: Math.round(atl * 10) / 10,
            [TSB]: tsb,
        };
    });
})();

// Plot: reads only data and the constants above
const labels = data.map((d) => d[DAY]);
// TSB split: separate positive (fresh) and negative (fatigued) for two-tone fill
const tsbPos = data.map((d) => (d[TSB] == null ? null : Math.max(d[TSB], 0)));
const tsbNeg = data.map((d) => (d[TSB] == null ? null : Math.min(d[TSB], 0)));

// --- Mount ---------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Title ---------------------------------------------------------------
const TITLE = "Training Load PMC · line-training-load-pmc · javascript · chartjs · anyplot.ai";
const titleSize = Math.max(15, Math.round(22 * 67 / TITLE.length));

// --- Chart ---------------------------------------------------------------
new Chart(canvas, {
    type: "line",
    data: {
        labels,
        datasets: [
            // Daily TSS bars — raw workout load, drawn as background layer
            {
                type: "bar",
                label: TSS,
                data: data.map((d) => d[TSS]),
                yAxisID: "yTss",
                backgroundColor: t.palette[3] + "80",
                borderWidth: 0,
                barPercentage: 0.7,
            },
            // TSB positive fill — fresh / good form (blue, per spec and CVD safety)
            {
                type: "line",
                label: "_tsbPos",
                data: tsbPos,
                yAxisID: "y1",
                backgroundColor: t.palette[2] + "4D",
                borderWidth: 0,
                pointRadius: 0,
                fill: "origin",
                tension: 0.3,
            },
            // TSB negative fill — fatigued / overloaded (red)
            {
                type: "line",
                label: "_tsbNeg",
                data: tsbNeg,
                yAxisID: "y1",
                backgroundColor: t.palette[4] + "4D",
                borderWidth: 0,
                pointRadius: 0,
                fill: "origin",
                tension: 0.3,
            },
            // TSB = 0 reference line — separates fresh from fatigued zones
            {
                type: "line",
                label: "_zero",
                data: data.map(() => 0),
                yAxisID: "y1",
                borderColor: t.inkSoft + "80",
                borderWidth: 1,
                borderDash: [6, 4],
                pointRadius: 0,
                fill: false,
            },
            // Form (TSB) outline
            {
                type: "line",
                label: TSB,
                data: data.map((d) => d[TSB]),
                yAxisID: "y1",
                borderColor: t.inkSoft,
                borderWidth: 2,
                pointRadius: 0,
                fill: false,
                tension: 0.3,
            },
            // Fatigue (ATL) — 7-day EWMA, dashed to distinguish from CTL
            {
                type: "line",
                label: ATL,
                data: data.map((d) => d[ATL]),
                yAxisID: "y",
                borderColor: t.palette[1],
                borderWidth: 2.5,
                borderDash: [8, 4],
                pointRadius: 0,
                fill: false,
                tension: 0.2,
            },
            // Fitness (CTL) — 42-day EWMA, smoothest and thickest line
            {
                type: "line",
                label: CTL,
                data: data.map((d) => d[CTL]),
                yAxisID: "y",
                borderColor: t.palette[0],
                borderWidth: 3.5,
                pointRadius: 0,
                fill: false,
                tension: 0.2,
            },
        ],
    },
    options: {
        responsive: true,
        maintainAspectRatio: false,
        animation: false,
        layout: {
            padding: { top: 8, right: 20, bottom: 8, left: 8 },
        },
        plugins: {
            title: {
                display: true,
                text: TITLE,
                color: t.ink,
                font: { size: titleSize, weight: "bold" },
                padding: { top: 12, bottom: 20 },
            },
            legend: {
                position: "top",
                align: "end",
                labels: {
                    color: t.ink,
                    font: { size: 16 },
                    filter: (item) => !item.text.startsWith("_"),
                    usePointStyle: true,
                    pointStyleWidth: 28,
                    boxHeight: 12,
                    padding: 18,
                },
            },
        },
        scales: {
            x: {
                ticks: {
                    color: t.inkSoft,
                    font: { size: 14 },
                    maxTicksLimit: 13,
                    maxRotation: 0,
                },
                grid: { color: t.grid },
                border: { color: t.inkSoft },
                title: {
                    display: true,
                    text: DAY,
                    color: t.ink,
                    font: { size: 16 },
                    padding: { top: 6 },
                },
            },
            y: {
                position: "left",
                min: 0,
                ticks: {
                    color: t.inkSoft,
                    font: { size: 14 },
                },
                grid: { color: t.grid },
                border: { color: t.inkSoft },
                title: {
                    display: true,
                    text: "Load (CTL / ATL)",
                    color: t.ink,
                    font: { size: 16 },
                },
            },
            // Hidden TSS axis: 3x headroom keeps the raw bars in the lower third
            yTss: {
                display: false,
                min: 0,
                max: Math.max(...data.map((d) => d[TSS])) * 3,
                grid: { drawOnChartArea: false },
            },
            y1: {
                position: "right",
                ticks: {
                    color: t.inkSoft,
                    font: { size: 14 },
                },
                grid: { drawOnChartArea: false },
                border: { color: t.inkSoft },
                title: {
                    display: true,
                    text: "TSB (Form)",
                    color: t.ink,
                    font: { size: 16 },
                },
            },
        },
    },
    plugins: [
        {
            id: "canvasBg",
            beforeDraw(chart) {
                const ctx = chart.canvas.getContext("2d");
                ctx.save();
                ctx.fillStyle = t.pageBg;
                ctx.fillRect(0, 0, chart.width, chart.height);
                ctx.restore();
            },
        },
    ],
});
