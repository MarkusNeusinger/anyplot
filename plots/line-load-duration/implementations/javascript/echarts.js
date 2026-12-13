// anyplot.ai
// line-load-duration: Load Duration Curve for Energy Systems
// Library: echarts 5.5.1 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-10

const t = window.ANYPLOT_TOKENS;
const isDark = window.ANYPLOT_THEME === "dark";

// Constants: generation capacity tiers (MW) that stay true for any load profile
const PEAK_CAP = 900;   // peaking plants run above this load
const BASE_CAP = 600;   // base-load plants cover this load all year

// Columns: set these to your data's column names
const HOUR = "Duration (hours per year)";  // role: hour
const LOAD = "Load (MW)";  // role: load_mw

// Data: replace this block with your own records, one object per row, sorted by load (high to low)
const data = (() => {
    // Deterministic LCG (seed 42): the browser has no seeded Math.random()
    let s = 42;
    const rnd = () => {
        s = (Math.imul(s, 1664525) + 1013904223) >>> 0;
        return s / 4294967295;
    };
    // Synthetic annual hourly load: seasonal + daily pattern + noise
    const raw = Array.from({ length: 8760 }, (_, h) => {
        const seasonal = 250 * Math.cos((Math.floor(h / 24) / 365) * 2 * Math.PI);
        const daily = 90 * Math.sin((((h % 24) - 3) / 24) * 2 * Math.PI);
        return Math.max(380, 790 + seasonal + daily + (rnd() - 0.5) * 190);
    });
    raw.sort((a, b) => b - a);
    return raw.map((v, i) => ({ [HOUR]: i, [LOAD]: Math.round(v) }));
})();

// Plot: reads only data and the constants above
const hours = data.map((d) => d[HOUR]);
const loads = data.map((d) => d[LOAD]);
const nHours = hours.length;
const totalTWh = (loads.reduce((sum, v) => sum + v, 0) / 1e6).toFixed(2);  // one MWh per hourly row

// Region boundaries where the curve crosses the capacity tiers
const firstBelow = (cap) => {
    const i = loads.findIndex((v) => v < cap);
    return i < 0 ? nHours : i;
};
const peakEnd = firstBelow(PEAK_CAP);
const interEnd = firstBelow(BASE_CAP);

// Region fills: Imprint red / ochre / blue, a touch stronger on the dark page
const fillAlpha = isDark ? 0.20 : 0.13;
const hexAlpha = (hex, alpha) => {
    const [r, g, b] = [1, 3, 5].map((k) => parseInt(hex.slice(k, k + 2), 16));
    return `rgba(${r},${g},${b},${alpha})`;
};
const regions = [
    { name: "Peak Load", from: 0, to: peakEnd, color: t.palette[4] },
    { name: "Intermediate", from: peakEnd, to: interEnd, color: t.palette[3] },
    { name: "Base Load", from: interEnd, to: nHours, color: t.palette[2] },
];

const yMax = Math.ceil((Math.max(...loads) * 1.12) / 100) * 100;
const yLabel = Math.min(...loads) * 0.5;  // region labels sit low, under the curve

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
    animation: false,
    color: t.palette,
    backgroundColor: "transparent",

    title: {
        text: "line-load-duration · javascript · echarts · anyplot.ai",
        left: "center",
        top: 22,
        textStyle: { color: t.ink, fontSize: 22, fontWeight: "500" }
    },

    grid: { left: 105, right: 185, top: 88, bottom: 88 },

    xAxis: {
        type: "value",
        name: HOUR,
        nameLocation: "middle",
        nameGap: 48,
        min: 0,
        max: nHours,
        interval: 1000,
        nameTextStyle: { color: t.inkSoft, fontSize: 16 },
        axisLabel: { color: t.inkSoft, fontSize: 14 },
        axisLine: { lineStyle: { color: t.inkSoft } },
        axisTick: { show: false },
        splitLine: { show: false },
    },

    yAxis: {
        type: "value",
        name: LOAD,
        nameLocation: "middle",
        nameGap: 65,
        min: 0,
        max: yMax,
        nameTextStyle: { color: t.inkSoft, fontSize: 16 },
        axisLabel: { color: t.inkSoft, fontSize: 14 },
        axisLine: { lineStyle: { color: t.inkSoft } },
        axisTick: { show: false },
        splitLine: { lineStyle: { color: t.grid, width: 1 } },
    },

    series: [
        {
            type: "line",
            data: data.map((d) => [d[HOUR], d[LOAD]]),
            showSymbol: false,
            lineStyle: { color: t.palette[0], width: 3 },

            markLine: {
                silent: true,
                symbol: "none",
                lineStyle: { type: "dashed", color: t.inkSoft, width: 1.5 },
                label: {
                    show: true,
                    position: "end",
                    fontSize: 14,
                    color: t.inkSoft,
                    backgroundColor: t.elevatedBg,
                    padding: [3, 7],
                    borderRadius: 2,
                },
                data: [
                    { yAxis: PEAK_CAP, label: { formatter: "Intermediate cap: " + PEAK_CAP + " MW" } },
                    { yAxis: BASE_CAP, label: { formatter: "Base cap: " + BASE_CAP + " MW" } },
                ]
            },

            markArea: {
                silent: true,
                data: regions.map((r) => [
                    { xAxis: r.from, itemStyle: { color: hexAlpha(r.color, fillAlpha) } },
                    { xAxis: r.to },
                ]),
            },
        },
        {
            // Invisible anchors that carry the region labels and the energy total in data coordinates
            type: "scatter",
            silent: true,
            symbolSize: 0,
            data: regions.map((r) => ({
                value: [(r.from + r.to) / 2, yLabel],
                label: { formatter: r.name, color: isDark ? t.ink : r.color },
            })).concat([{
                value: [(peakEnd + interEnd) / 2, yLabel * 2.1],
                label: { formatter: "Total annual energy: " + totalTWh + " TWh", color: t.inkSoft, fontWeight: "normal" },
            }]),
            label: { show: true, position: "inside", fontSize: 15, fontWeight: "bold" },
        },
    ],
});
