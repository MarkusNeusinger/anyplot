// anyplot.ai
// line-load-duration: Load Duration Curve for Energy Systems
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-16

const t = window.ANYPLOT_TOKENS;
const isDark = window.ANYPLOT_THEME === "dark";

// Convert a hex palette entry to an rgba string
function hexAlpha(hex, alpha) {
    const r = parseInt(hex.slice(1, 3), 16);
    const g = parseInt(hex.slice(3, 5), 16);
    const b = parseInt(hex.slice(5, 7), 16);
    return `rgba(${r},${g},${b},${alpha})`;
}

// Deterministic LCG random number generator (seed 42)
let _s = 42;
function rnd() {
    _s = (Math.imul(_s, 1664525) + 1013904223) >>> 0;
    return _s / 4294967295;
}

// Columns: set these to your data's column names
const HOUR = "Duration rank (h)";  // role: hour
const LOAD = "Load (MW)";  // role: load_mw

// Data: replace this block with your own records, one object per row, load sorted high to low
const hourly = Array.from({length: 8760}, function(_, h) {
    const seasonal = 250 * Math.cos((Math.floor(h / 24) / 365) * 2 * Math.PI);
    const daily    =  90 * Math.sin(((h % 24 - 3) / 24) * 2 * Math.PI);
    return Math.max(380, 790 + seasonal + daily + (rnd() - 0.5) * 190);
});
hourly.sort(function(a, b) { return b - a; });
const data = hourly.map(function(v, i) { return { [HOUR]: i, [LOAD]: Math.round(v) }; });

// Plot: reads only data and the constants above
const loads = data.map((d) => d[LOAD]);
const maxLoad = Math.max(...loads);
const minLoad = Math.min(...loads);
const totalTWh = (loads.reduce((s, v) => s + v, 0) / 1e6).toFixed(2);   // one value per hour, so MW = MWh

// Capacity tiers derived from the curve: peak plants cover the top tenth of the load range, base plants the floor
const roundTo50 = (v) => Math.round(v / 50) * 50;
const PEAK_CAP = roundTo50(maxLoad * 0.9);
const BASE_CAP = roundTo50(minLoad * 1.6);
const peakEnd  = loads.findIndex((v) => v < PEAK_CAP);
const interEnd = loads.findIndex((v) => v < BASE_CAP);
const Y_STEP = 300;
const yMax = Math.ceil(maxLoad * 1.1 / Y_STEP) * Y_STEP;   // a multiple of the tick interval, so the ladder stays even

const fillAlpha = isDark ? 0.55 : 0.4;
// Regions under the curve: peak = matte red, intermediate = ochre, base = blue
const regions = [
    { name: "Peak Load",    from: 0,       to: peakEnd,       color: t.palette[4] },
    { name: "Intermediate", from: peakEnd, to: interEnd,      color: t.palette[3] },
    { name: "Base Load",    from: interEnd, to: loads.length - 1, color: t.palette[2] },
];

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

    grid: { left: 105, right: 215, top: 88, bottom: 88 },

    xAxis: {
        type: "value",
        name: "Duration (hours per year)",
        nameLocation: "middle",
        nameGap: 48,
        min: 0,
        max: loads.length,
        nameTextStyle: { color: t.inkSoft, fontSize: 16 },
        axisLabel:  { color: t.inkSoft, fontSize: 14 },
        axisLine:   { lineStyle: { color: t.inkSoft } },
        axisTick:   { show: false },
        splitLine:  { show: false },
    },

    yAxis: {
        type: "value",
        name: LOAD,
        nameLocation: "middle",
        nameGap: 65,
        min: 0,
        max: yMax,
        interval: Y_STEP,
        nameTextStyle: { color: t.inkSoft, fontSize: 16 },
        axisLabel:  { color: t.inkSoft, fontSize: 14 },
        axisLine:   { lineStyle: { color: t.inkSoft } },
        axisTick:   { show: false },
        splitLine:  { lineStyle: { color: t.grid, width: 1 } },
    },

    // One line series per region; each fills only the area under its own stretch of the curve
    series: regions.map(function(r, i) {
        const series = {
            type: "line",
            name: r.name,
            data: data.slice(r.from, r.to + 1).map((d) => [d[HOUR], d[LOAD]]),
            showSymbol: false,
            silent: true,
            lineStyle: { color: t.palette[0], width: 3 },
            areaStyle: { color: hexAlpha(r.color, fillAlpha), origin: "start" },
            z: 3,
            // The region name sits at the top of its own band, in the page's ink
            markArea: {
                silent: true,
                itemStyle: { color: "transparent" },
                label: { show: true, position: "insideTop", color: t.ink, fontSize: 16, fontWeight: "bold", offset: [i === 0 ? 40 : 0, 16] },
                data: [[
                    { name: r.name, xAxis: r.from, yAxis: yMax },
                    { xAxis: r.to, yAxis: maxLoad * 1.02 },
                ]],
            },
        };
        if (i === 0) {
            series.markLine = {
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
                ],
            };
        }
        return series;
    }),

    graphic: [
        {
            type: "text",
            left: "52%",
            top: "75%",
            style: { text: "Total annual energy: " + totalTWh + " TWh", fontSize: 16, fontWeight: "bold", fill: t.ink }
        },
    ],
});
