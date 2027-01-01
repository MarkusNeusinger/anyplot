// anyplot.ai
// bode-basic: Bode Plot for Frequency Response
// Library: highcharts 13.1.1 | JavaScript 22.24.0
// Quality: pending | Updated: 2027-01-01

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

// Margin segments: GM runs from the magnitude curve to the 0 dB line, PM from the phase curve to the reference phase
const marginSeries = (name, color, f, from, to, yAxis, align, text) => ({
    name,
    type: "line",
    yAxis,
    color,
    dashStyle: "ShortDash",
    lineWidth: 3,
    showInLegend: false,
    enableMouseTracking: false,
    zIndex: 3,
    data: [
        [f, from],
        { x: f, y: (from + to) / 2, dataLabels: { enabled: true, format: text, align, x: align === "left" ? 8 : -8, verticalAlign: "middle", style: { color, fontSize: "14px", fontWeight: "600", textOutline: "none" } } },
        [f, to]
    ]
});
const marginSeriesList = [];
if (fGc !== null) {
    marginSeriesList.push(marginSeries("Phase margin", t.palette[3], fGc, phaseAtGc, REF_PHASE, 1, "right", "PM = " + (phaseAtGc - REF_PHASE).toFixed(1) + "°"));
}
if (fPc !== null) {
    marginSeriesList.push(marginSeries("Gain margin", t.palette[4], fPc, magAtPc, 0, 0, "left", "GM = " + (-magAtPc).toFixed(1) + " dB"));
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
        alignTicks: false,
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
        labels: { style: { color: t.inkSoft, fontSize: "14px" } }
    },
    yAxis: [
        {
            title: { text: MAG, style: { color: t.inkSoft, fontSize: "16px" } },
            min: Math.floor((Math.min(...rows.map((d) => d[MAG])) - 5) / 10) * 10,
            max: Math.ceil((Math.max(...rows.map((d) => d[MAG])) + 5) / 10) * 10,
            startOnTick: false,
            endOnTick: false,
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
    tooltip: {
        useHTML: false,
        formatter() {
            const isMag = this.series.yAxis.options.index === 0;
            const f = Number(this.x.toPrecision(3));
            const v = Math.round(this.y * 100) / 100;
            const minus = (s) => String(s).replace("-", "−");
            return `${this.series.name}<br/>Frequency: ${f} Hz<br/>${isMag ? "Magnitude: " + minus(v) + " dB" : "Phase: " + minus(v) + "°"}`;
        }
    },
    plotOptions: {
        series: {
            animation: false,
            lineWidth: 2.5,
            marker: { enabled: false }
        }
    },
    series: [
        { name: "Magnitude", data: magData, yAxis: 0, color: t.palette[0] },
        { name: "Phase", data: phaseData, yAxis: 1, color: t.palette[1] },
        ...marginSeriesList
    ]
});
