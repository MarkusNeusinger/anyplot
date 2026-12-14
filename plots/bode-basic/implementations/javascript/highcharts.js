// anyplot.ai
// bode-basic: Bode Plot for Frequency Response
// Library: highcharts 12.6.0 | JavaScript 22.22.3
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-06-17

//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const FREQ = "Frequency (Hz)"; // role: frequency_hz
const MAG = "Magnitude (dB)"; // role: magnitude_db
const PHASE = "Phase (°)"; // role: phase_deg

// Constants
const REF_PHASE = -180; // phase crossover reference, degrees

// Data: replace this block with your own records, one object per row
// Three-pole low-pass: H(s) = K / ((s/w1+1)(s/w2+1)(s/w3+1)), K=10, poles at 1, 10, 100 Hz
const data = Array.from({ length: 300 }, (_, i) => {
    const f = 0.05 * Math.pow(10, (i * Math.log10(5000 / 0.05)) / 299);
    const denom = Math.sqrt(1 + (f / 1) ** 2) * Math.sqrt(1 + (f / 10) ** 2) * Math.sqrt(1 + (f / 100) ** 2);
    const phaseDeg = -(Math.atan(f / 1) + Math.atan(f / 10) + Math.atan(f / 100)) * (180 / Math.PI);
    return { [FREQ]: f, [MAG]: 20 * Math.log10(10 / denom), [PHASE]: phaseDeg };
});

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[FREQ] != null && d[MAG] != null && d[PHASE] != null);
const magData = rows.map((d) => [d[FREQ], d[MAG]]);
const phaseData = rows.map((d) => [d[FREQ], d[PHASE]]);
const fMin = Math.min(...rows.map((d) => d[FREQ]));
const fMax = Math.max(...rows.map((d) => d[FREQ]));

// Gain crossover: first frequency where magnitude crosses 0 dB from above
let fGc = null, phaseAtGc = null;
for (let i = 1; i < rows.length; i++) {
    if (rows[i - 1][MAG] >= 0 && rows[i][MAG] < 0) {
        const r = rows[i - 1][MAG] / (rows[i - 1][MAG] - rows[i][MAG]);
        fGc = rows[i - 1][FREQ] * Math.pow(rows[i][FREQ] / rows[i - 1][FREQ], r);
        phaseAtGc = rows[i - 1][PHASE] + (rows[i][PHASE] - rows[i - 1][PHASE]) * r;
        break;
    }
}

// Phase crossover: first frequency where phase crosses REF_PHASE degrees
let fPc = null, magAtPc = null;
for (let i = 1; i < rows.length; i++) {
    if (rows[i - 1][PHASE] >= REF_PHASE && rows[i][PHASE] < REF_PHASE) {
        const r = (REF_PHASE - rows[i - 1][PHASE]) / (rows[i][PHASE] - rows[i - 1][PHASE]);
        fPc = rows[i - 1][FREQ] * Math.pow(rows[i][FREQ] / rows[i - 1][FREQ], r);
        magAtPc = rows[i - 1][MAG] + (rows[i][MAG] - rows[i - 1][MAG]) * r;
        break;
    }
}

const xPlotLines = [];
if (fGc !== null) {
    xPlotLines.push({
        value: fGc,
        color: t.palette[3],
        dashStyle: "ShortDash",
        width: 1.5,
        zIndex: 3,
        label: {
            text: "PM = " + (phaseAtGc - REF_PHASE).toFixed(1) + "°",
            style: { color: t.palette[3], fontSize: "14px", fontWeight: "600" },
            rotation: 0,
            verticalAlign: "top",
            y: 18,
            x: 5
        }
    });
}
if (fPc !== null) {
    xPlotLines.push({
        value: fPc,
        color: t.palette[4],
        dashStyle: "ShortDash",
        width: 1.5,
        zIndex: 3,
        label: {
            text: "GM = " + (-magAtPc).toFixed(1) + " dB",
            style: { color: t.palette[4], fontSize: "14px", fontWeight: "600" },
            rotation: 0,
            verticalAlign: "bottom",
            y: -16,
            x: 5
        }
    });
}

const refLabel = (text) => ({
    text,
    style: { color: t.inkSoft, fontSize: "14px" },
    align: "right",
    x: -6,
    y: -6
});

Highcharts.chart("container", {
    palette: { colorScheme: t.theme },
    chart: {
        type: "line",
        backgroundColor: "transparent",
        animation: false,
        style: { fontFamily: "inherit" },
        marginLeft: 85,
        marginRight: 40,
        marginBottom: 70,
        marginTop: 65
    },
    credits: { enabled: false },
    colors: t.palette,
    title: {
        text: "bode-basic · javascript · highcharts · anyplot.ai",
        style: { color: t.ink, fontSize: "22px", fontWeight: "600" }
    },
    subtitle: {
        text: "Three-pole system — K = 10,  f₁ = 1 Hz,  f₂ = 10 Hz,  f₃ = 100 Hz",
        style: { color: t.inkSoft, fontSize: "14px" }
    },
    legend: {
        enabled: true,
        verticalAlign: "top",
        align: "right",
        y: 6,
        itemStyle: { color: t.inkSoft, fontSize: "14px" },
        itemHoverStyle: { color: t.ink }
    },
    xAxis: {
        type: "logarithmic",
        min: fMin,
        max: fMax,
        title: { text: FREQ, style: { color: t.inkSoft, fontSize: "16px" } },
        lineColor: t.inkSoft,
        tickColor: t.inkSoft,
        gridLineColor: t.grid,
        gridLineWidth: 1,
        labels: { style: { color: t.inkSoft, fontSize: "14px" } },
        plotLines: xPlotLines
    },
    yAxis: [
        {
            title: { text: MAG, style: { color: t.inkSoft, fontSize: "16px" } },
            top: "3%",
            height: "43%",
            offset: 0,
            lineColor: t.inkSoft,
            gridLineColor: t.grid,
            labels: { style: { color: t.inkSoft, fontSize: "14px" } },
            plotLines: [{ value: 0, color: t.inkSoft, dashStyle: "Dot", width: 1.5, zIndex: 2, label: refLabel("0 dB") }]
        },
        {
            title: { text: PHASE, style: { color: t.inkSoft, fontSize: "16px" } },
            top: "54%",
            height: "43%",
            offset: 0,
            lineColor: t.inkSoft,
            gridLineColor: t.grid,
            labels: { style: { color: t.inkSoft, fontSize: "14px" } },
            plotLines: [{ value: REF_PHASE, color: t.inkSoft, dashStyle: "Dot", width: 1.5, zIndex: 2, label: refLabel(REF_PHASE.toString().replace("-", "−") + "°") }]
        }
    ],
    plotOptions: {
        series: {
            animation: false,
            lineWidth: 2.5,
            marker: { enabled: false }
        }
    },
    series: [
        { name: "Magnitude", data: magData, yAxis: 0, color: t.palette[0] },
        { name: "Phase", data: phaseData, yAxis: 1, color: t.palette[1] }
    ]
});
