// anyplot.ai
// waveform-audio: Audio Waveform Plot
// Library: echarts 5.5.1 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-03
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

const waveColor = t.palette[0];
const wR = parseInt(waveColor.slice(1, 3), 16);
const wG = parseInt(waveColor.slice(3, 5), 16);
const wB = parseInt(waveColor.slice(5, 7), 16);

// Constants
const SAMPLE_RATE = 8000; // samples per second of the synthetic clip
const F0 = 175; // voiced fundamental in Hz
const CYCLES_PER_BIN = 2; // envelope bin width in carrier cycles

// Columns: set these to your data's column names
const TIME = "Time (s)"; // role: time
const AMPLITUDE = "Amplitude"; // role: amplitude

// Data: replace this block with your own records, one object per row
const data = Array.from({ length: SAMPLE_RATE }, (_, i) => {
    const time = i / SAMPLE_RATE;
    // Three Gaussian syllabic envelopes at 0.14 s, 0.47 s, 0.81 s
    const env1 = Math.exp(-32 * Math.pow(time - 0.14, 2));
    const env2 = Math.exp(-28 * Math.pow(time - 0.47, 2));
    const env3 = Math.exp(-38 * Math.pow(time - 0.81, 2));
    const envelope = (env1 + 0.88 * env2 + 0.72 * env3) * 0.85;
    const carrier =
        0.48 * Math.sin(2 * Math.PI * F0 * time) +
        0.26 * Math.sin(2 * Math.PI * 2 * F0 * time) +
        0.14 * Math.sin(2 * Math.PI * 3 * F0 * time) +
        0.09 * Math.sin(2 * Math.PI * 4 * F0 * time) +
        0.03 * Math.sin(2 * Math.PI * 5 * F0 * time);
    return { [TIME]: time, [AMPLITUDE]: Math.max(-1, Math.min(1, carrier * envelope)) };
});

// Plot: reads only data and the constants above
// Min/max envelope: each bin spans two carrier cycles, so its extremes sit on the
// true peaks; binning by time covers every sample, including the last stretch
const rows = data.filter((d) => d[TIME] != null && d[AMPLITUDE] != null);
const binSeconds = CYCLES_PER_BIN / F0;
const bins = new Map();
for (const d of rows) {
    const k = Math.floor(d[TIME] / binSeconds);
    if (!bins.has(k)) bins.set(k, []);
    bins.get(k).push(d);
}
const maxEnv = [], minEnv = [];
for (const bin of bins.values()) {
    const tCenter = (bin[0][TIME] + bin[bin.length - 1][TIME]) / 2;
    const values = bin.map((d) => d[AMPLITUDE]);
    maxEnv.push([tCenter, Math.max(...values)]);
    minEnv.push([tCenter, Math.min(...values)]);
}
const tEnd = Math.max(...rows.map((d) => d[TIME]));

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
    animation: false,
    backgroundColor: "transparent",
    title: {
        text: "waveform-audio · javascript · echarts · anyplot.ai",
        left: "center",
        top: 18,
        textStyle: { color: t.ink, fontSize: 22, fontWeight: "bold" }
    },
    grid: { left: 95, right: 50, top: 80, bottom: 85, containLabel: true },
    xAxis: {
        type: "value",
        name: TIME,
        nameLocation: "middle",
        nameGap: 46,
        nameTextStyle: { color: t.inkSoft, fontSize: 18 },
        axisLabel: {
            color: t.inkSoft,
            fontSize: 14,
            formatter: (v) => (v === 0 ? "0" : v.toFixed(2))
        },
        axisLine: { show: true, lineStyle: { color: t.inkSoft } },
        axisTick: { lineStyle: { color: t.inkSoft } },
        splitLine: { show: false },
        min: 0,
        max: Math.ceil(tEnd)
    },
    yAxis: {
        type: "value",
        name: AMPLITUDE,
        nameLocation: "middle",
        nameGap: 52,
        nameTextStyle: { color: t.inkSoft, fontSize: 18 },
        axisLabel: {
            color: t.inkSoft,
            fontSize: 14,
            formatter: (v) => (v === 0 ? "0" : v.toFixed(1))
        },
        axisLine: { show: true, lineStyle: { color: t.inkSoft } },
        axisTick: { lineStyle: { color: t.inkSoft } },
        splitLine: { lineStyle: { color: t.grid } },
        min: -1.0,
        max: 1.0
    },
    series: [
        {
            // Upper envelope: max amplitude per bin
            type: "line",
            data: maxEnv,
            symbol: "none",
            smooth: false,
            lineStyle: { color: waveColor, width: 0.8, opacity: 0.9 },
            areaStyle: {
                origin: 0,
                color: {
                    type: "linear",
                    x: 0, y: 0, x2: 0, y2: 1,
                    colorStops: [
                        { offset: 0, color: `rgba(${wR},${wG},${wB},0.62)` },
                        { offset: 1, color: `rgba(${wR},${wG},${wB},0.05)` }
                    ]
                }
            },
            markLine: {
                silent: true,
                data: [{ yAxis: 0 }],
                lineStyle: { color: t.inkSoft, width: 1.5, type: "solid", opacity: 0.5 },
                label: { show: false },
                symbol: ["none", "none"]
            },
            markArea: {
                silent: true,
                label: {
                    show: true,
                    position: "insideTop",
                    color: t.inkSoft,
                    fontSize: 12
                },
                itemStyle: {
                    color: `rgba(${wR},${wG},${wB},0.07)`,
                    borderColor: `rgba(${wR},${wG},${wB},0.22)`,
                    borderWidth: 1
                },
                data: [
                    [{ name: "Syllable 1", xAxis: 0.05 }, { xAxis: 0.24 }],
                    [{ name: "Syllable 2", xAxis: 0.36 }, { xAxis: 0.58 }],
                    [{ name: "Syllable 3", xAxis: 0.70 }, { xAxis: 0.92 }]
                ]
            }
        },
        {
            // Lower envelope: min amplitude per bin
            type: "line",
            data: minEnv,
            symbol: "none",
            smooth: false,
            lineStyle: { color: waveColor, width: 0.8, opacity: 0.9 },
            areaStyle: {
                origin: 0,
                color: {
                    type: "linear",
                    x: 0, y: 0, x2: 0, y2: 1,
                    colorStops: [
                        { offset: 0, color: `rgba(${wR},${wG},${wB},0.05)` },
                        { offset: 1, color: `rgba(${wR},${wG},${wB},0.62)` }
                    ]
                }
            }
        }
    ]
});
