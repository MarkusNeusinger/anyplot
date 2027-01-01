// anyplot.ai
// scatter-lag: Lag Plot for Time Series Autocorrelation Diagnosis
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const VALUE = "y";  // role: value
const LAG = "Lag order k";  // role: lag

// Data: replace this block with your own records, one object per row (chronological order)
// Synthetic AR(1) process from a deterministic LCG + Box-Muller
let lcgState = 42 >>> 0;
const lcg = () => { lcgState = (lcgState * 1664525 + 1013904223) >>> 0; return lcgState / 0x100000000; };
const randn = () => Math.sqrt(-2 * Math.log(Math.max(lcg(), 1e-10))) * Math.cos(2 * Math.PI * lcg());
const series = [randn() * 2];
for (let i = 1; i < 250; i++) series.push(0.82 * series[i - 1] + randn());
const data = series.map((v) => ({ [VALUE]: v, [LAG]: 1 }));

// Plot: reads only data and the constants above
const lag = data.find((d) => d[LAG] != null)[LAG];
const values = data.map((d) => d[VALUE]);
const pairs = [];
for (let i = 0; i + lag < values.length; i++) {
    if (values[i] != null && values[i + lag] != null) pairs.push([values[i], values[i + lag], i]);
}
const m = pairs.length;

// Pearson correlation coefficient of the pairs
const mX = pairs.reduce((a, p) => a + p[0], 0) / m;
const mY = pairs.reduce((a, p) => a + p[1], 0) / m;
let num = 0, dX = 0, dY = 0;
for (const [x, y] of pairs) {
    num += (x - mX) * (y - mY); dX += (x - mX) ** 2; dY += (y - mY) ** 2;
}
const r = num / Math.sqrt(dX * dY);

// Same variable on both axes: one shared range, whole numbers at the edges
const allVals = pairs.flatMap((p) => [p[0], p[1]]);
const rawMin = Math.min(...allVals);
const rawMax = Math.max(...allVals);
const pad = (rawMax - rawMin) * 0.05;
const minV = Math.floor(rawMin - pad);
const maxV = Math.ceil(rawMax + pad);

// Imprint sequential ramp (marks stops), sampled at 256 even steps for visualMap
const rampAt = (stops, v) => {
    const x = Math.min(1, Math.max(0, v));
    const i = Math.max(1, stops.findIndex(([p]) => p >= x));
    const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
    const f = (x - p0) / (p1 - p0);
    const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
    return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
const ramp = Array.from({ length: 256 }, (_, k) => rampAt(t.seqMarks, k / 255));

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
    animation: false,
    color: t.palette,
    backgroundColor: "transparent",
    title: {
        text: "scatter-lag · javascript · echarts · anyplot.ai",
        subtext: "AR(1) process · lag k = " + lag + " · n = " + m + " pairs",
        left: "center",
        top: 20,
        textStyle: { color: t.ink, fontSize: 22, fontWeight: "normal" },
        subtextStyle: { color: t.inkSoft, fontSize: 14 }
    },
    tooltip: {
        trigger: "item",
        formatter: (p) => {
            const v = p.value;
            if (!v || v.length < 3) return "";
            return "t = " + v[2] + "<br/>" + VALUE + "(t): " + v[0].toFixed(2) +
                "<br/>" + VALUE + "(t + " + lag + "): " + v[1].toFixed(2);
        }
    },
    grid: { left: 100, right: 160, top: 115, bottom: 90, borderWidth: 0 },
    xAxis: {
        type: "value",
        name: VALUE + "(t)",
        nameLocation: "middle",
        nameGap: 50,
        nameTextStyle: { color: t.inkSoft, fontSize: 16 },
        axisLabel: { color: t.inkSoft, fontSize: 14 },
        axisLine: { show: true, onZero: false, lineStyle: { color: t.inkSoft } },
        splitLine: { lineStyle: { color: t.grid } },
        min: minV,
        max: maxV
    },
    yAxis: {
        type: "value",
        name: VALUE + "(t + " + lag + ")",
        nameLocation: "middle",
        nameGap: 60,
        nameTextStyle: { color: t.inkSoft, fontSize: 16 },
        axisLabel: { color: t.inkSoft, fontSize: 14 },
        axisLine: { show: true, onZero: false, lineStyle: { color: t.inkSoft } },
        splitLine: { lineStyle: { color: t.grid } },
        min: minV,
        max: maxV
    },
    visualMap: {
        type: "continuous",
        min: 0,
        max: m - 1,
        dimension: 2,
        seriesIndex: 1,
        inRange: { color: ramp },
        show: true,
        right: 20,
        top: "center",
        orient: "vertical",
        itemHeight: 180,
        itemWidth: 16,
        text: ["Later (t = " + (m - 1) + ")", "Earlier (t = 0)"],
        textStyle: { color: t.inkSoft, fontSize: 13 }
    },
    series: [
        {
            type: "line",
            data: [[minV, minV], [maxV, maxV]],
            symbol: "none",
            silent: true,
            lineStyle: { color: t.inkSoft, type: "dashed", opacity: 0.55, width: 2 },
            emphasis: { disabled: true }
        },
        {
            type: "scatter",
            data: pairs,
            symbolSize: 9,
            itemStyle: {
                opacity: 0.75,
                borderColor: t.pageBg,
                borderWidth: 0.5
            }
        }
    ],
    graphic: [
        {
            type: "text",
            right: 170,
            bottom: 105,
            style: {
                text: "r = " + r.toFixed(3),
                fill: t.ink,
                fontSize: 18,
                fontWeight: "bold"
            }
        }
    ]
});
