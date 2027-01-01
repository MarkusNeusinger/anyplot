// anyplot.ai
// bode-basic: Bode Plot for Frequency Response
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Constants: reference levels of a Bode plot, true for any system
const GAIN_REF_DB = 0;      // unity gain
const PHASE_REF_DEG = -180; // phase-margin reference

// Columns: set these to your data's column names
const FREQ = "Frequency (Hz)";  // role: frequency_hz
const MAG = "Magnitude (dB)";  // role: magnitude_db
const PHASE = "Phase (°)";  // role: phase_deg

// Data: replace this block with your own records, one object per frequency
// Open-loop transfer function G(f) = K / ((1 + jf/fp)(1 - (f/fn)^2 + j2ζf/fn)):
// one real pole at 20 Hz plus an underdamped pair (fn = 300 Hz, ζ = 0.15), DC gain K = 2 (about 6 dB)
const K_tf = 2, pole = 20, fnat = 300, zeta = 0.15;
const N = 600;
const data = Array.from({ length: N }, (_, i) => {
    const f = Math.pow(10, -1 + 5 * i / (N - 1));
    const r = f / pole, q = f / fnat;
    const magLin = K_tf / (Math.hypot(1, r) * Math.hypot(1 - q * q, 2 * zeta * q));
    const phase = -(Math.atan(r) + Math.atan2(2 * zeta * q, 1 - q * q)) * 180 / Math.PI;
    return { [FREQ]: f, [MAG]: +(20 * Math.log10(magLin)).toFixed(3), [PHASE]: +phase.toFixed(3) };
});

// Plot: reads only data and the constants above
const magData = data.map((d) => [d[FREQ], d[MAG]]);
const phaseData = data.map((d) => [d[FREQ], d[PHASE]]);

// Axis limits from the data: whole decades in frequency, whole grid steps in dB and degrees
const freqs = data.map((d) => d[FREQ]).filter((v) => v != null);
const mags = data.map((d) => d[MAG]).filter((v) => v != null);
const phases = data.map((d) => d[PHASE]).filter((v) => v != null);
const fMin = Math.pow(10, Math.floor(Math.log10(Math.min(...freqs))));
const fMax = Math.pow(10, Math.ceil(Math.log10(Math.max(...freqs))));
const magMin = Math.floor(Math.min(...mags, GAIN_REF_DB) / 20) * 20;
const magMax = Math.ceil(Math.max(...mags, GAIN_REF_DB) / 20) * 20;
const phMin = Math.floor(Math.min(...phases, PHASE_REF_DEG) / 90) * 90;
const phMax = Math.ceil(Math.max(...phases) / 90) * 90;

// Interpolate gain crossover (|G| = reference) and phase crossover (phase = reference) in log frequency
let gcFreq = null, gcPhase = null, pcFreq = null, pcMagDb = null;
for (let i = 0; i < data.length - 1; i++) {
    const [f0, m0, p0] = [data[i][FREQ], data[i][MAG], data[i][PHASE]];
    const [f1, m1, p1] = [data[i + 1][FREQ], data[i + 1][MAG], data[i + 1][PHASE]];
    if (m0 >= GAIN_REF_DB && m1 < GAIN_REF_DB && gcFreq === null) {
        const a = (GAIN_REF_DB - m0) / (m1 - m0);
        gcFreq = Math.pow(10, Math.log10(f0) + a * Math.log10(f1 / f0));
        gcPhase = p0 + a * (p1 - p0);
    }
    if (p0 >= PHASE_REF_DEG && p1 < PHASE_REF_DEG && pcFreq === null) {
        const a = (PHASE_REF_DEG - p0) / (p1 - p0);
        pcFreq = Math.pow(10, Math.log10(f0) + a * Math.log10(f1 / f0));
        pcMagDb = m0 + a * (m1 - m0);
    }
}

const gainMarginDb = pcMagDb !== null ? +(GAIN_REF_DB - pcMagDb).toFixed(1) : null;
const phaseMarginDeg = gcPhase !== null ? +(gcPhase - PHASE_REF_DEG).toFixed(1) : null;

const chart = echarts.init(document.getElementById("container"));

const PHASE_COLOR = t.palette[1];  // second series
const PM_COLOR = t.palette[2];
const GM_COLOR = t.palette[4];

const logLabel = (v) => (v >= 1000 ? v / 1000 + "k" : String(v));
const refLine = (value, text) => ({
    yAxis: value,
    lineStyle: { color: t.inkSoft, type: "dashed", width: 1.5, opacity: 0.6 },
    label: { show: true, position: "insideEndTop", formatter: text, color: t.inkSoft, fontSize: 14, opacity: 1 }
});
// A margin is a segment from the curve to its reference line at the crossover frequency
const marginSegment = (freq, from, to, color) => [
    { coord: [freq, from], lineStyle: { color, type: "solid", width: 4 }, label: { show: false } },
    { coord: [freq, to] }
];
const gainSegments = pcFreq !== null ? [marginSegment(pcFreq, pcMagDb, GAIN_REF_DB, GM_COLOR)] : [];
const phaseSegments = gcFreq !== null ? [marginSegment(gcFreq, gcPhase, PHASE_REF_DEG, PM_COLOR)] : [];
const marginPoint = (coord, color) => ({
    coord,
    itemStyle: { color, borderColor: t.pageBg, borderWidth: 2 }
});
// The label rides an invisible point at the middle of the margin bar, beside it, with no box
const marginLabel = (freq, from, to, text, position) => ({
    coord: [freq, (from + to) / 2],
    symbolSize: 0,
    label: {
        show: true, position, distance: 14, formatter: text, color: t.ink,
        fontSize: 16, fontWeight: "bold"
    }
});

const axisStyle = {
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid, width: 1 } }
};
const logAxis = {
    type: "log", min: fMin, max: fMax, ...axisStyle,
    minorTick: { show: true, splitNumber: 9, lineStyle: { color: t.grid } },
    minorSplitLine: { show: true, lineStyle: { color: t.grid, width: 0.5 } }
};

chart.setOption({
    animation: false,
    color: t.palette,
    backgroundColor: "transparent",

    tooltip: {
        trigger: "axis",
        backgroundColor: t.elevatedBg,
        borderColor: t.grid,
        textStyle: { color: t.ink },
        formatter: (params) => {
            const p = params[0];
            const unit = p.seriesName === "Magnitude" ? " dB" : "°";
            return `${p.seriesName}<br/>${FREQ.replace(" (Hz)", "")}: ${(+p.value[0]).toPrecision(4)} Hz<br/>${(+p.value[1]).toFixed(1)}${unit}`;
        }
    },

    title: {
        text: "bode-basic · javascript · echarts · anyplot.ai",
        left: "center",
        top: 16,
        textStyle: { color: t.ink, fontSize: 22, fontWeight: "bold" }
    },

    grid: [
        { left: 95, right: 55, top: 65, height: "44%" },
        { left: 95, right: 55, bottom: 68, height: "34%" }
    ],

    xAxis: [
        { gridIndex: 0, ...logAxis, axisLabel: { show: false } },
        {
            gridIndex: 1, ...logAxis,
            name: FREQ, nameLocation: "center", nameGap: 44,
            nameTextStyle: { color: t.inkSoft, fontSize: 16 },
            axisLabel: { color: t.inkSoft, fontSize: 14, formatter: logLabel }
        }
    ],

    yAxis: [
        {
            gridIndex: 0, type: "value", min: magMin, max: magMax, interval: 20, ...axisStyle,
            name: MAG, nameLocation: "center", nameGap: 60,
            nameTextStyle: { color: t.inkSoft, fontSize: 16 },
            axisLabel: { color: t.inkSoft, fontSize: 14 }
        },
        {
            gridIndex: 1, type: "value", min: phMin, max: phMax, interval: 90, ...axisStyle,
            name: PHASE, nameLocation: "center", nameGap: 60,
            nameTextStyle: { color: t.inkSoft, fontSize: 16 },
            axisLabel: { color: t.inkSoft, fontSize: 14, formatter: (v) => v + "°" }
        }
    ],

    series: [
        {
            name: "Magnitude",
            type: "line",
            xAxisIndex: 0, yAxisIndex: 0,
            data: magData,
            lineStyle: { color: t.palette[0], width: 3 },
            symbol: "none",
            markLine: {
                silent: true,
                symbol: ["none", "none"],
                data: [refLine(GAIN_REF_DB, `${GAIN_REF_DB} dB`), ...gainSegments]
            },
            markPoint: {
                symbol: "circle",
                symbolSize: 12,
                data: pcFreq !== null ? [
                    marginPoint([pcFreq, pcMagDb], GM_COLOR),
                    marginLabel(pcFreq, pcMagDb, GAIN_REF_DB, `GM = ${gainMarginDb} dB`, "right")
                ] : []
            }
        },
        {
            name: "Phase",
            type: "line",
            xAxisIndex: 1, yAxisIndex: 1,
            data: phaseData,
            lineStyle: { color: PHASE_COLOR, width: 3 },
            symbol: "none",
            markLine: {
                silent: true,
                symbol: ["none", "none"],
                data: [refLine(PHASE_REF_DEG, `${String(PHASE_REF_DEG).replace("-", "−")}°`), ...phaseSegments]
            },
            markPoint: {
                symbol: "circle",
                symbolSize: 12,
                data: gcFreq !== null ? [
                    marginPoint([gcFreq, gcPhase], PM_COLOR),
                    marginLabel(gcFreq, gcPhase, PHASE_REF_DEG, `PM = ${phaseMarginDeg}°`, "left")
                ] : []
            }
        }
    ]
});
