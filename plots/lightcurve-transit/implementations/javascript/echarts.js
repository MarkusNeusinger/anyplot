// anyplot.ai
// lightcurve-transit: Astronomical Light Curve
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const TIME = "Time (days)";  // role: time
const PERIOD = "Orbital Period (days)";  // role: period
const FLUX = "Relative Flux";  // role: flux
const FLUX_ERR = "Flux Uncertainty";  // role: flux_err
const MODEL_FLUX = "Transit Model";  // role: model_flux

// Data: replace this block with your own records, one object per row
// (observation times over several orbits; the plot folds them to orbital phase)
const ORBIT_DAYS = 3.5;
let seed = 42;
function lcg() {
    seed = (seed * 1664525 + 1013904223) >>> 0;
    return seed / 0x100000000;
}
function randn() {
    const u1 = Math.max(lcg(), 1e-10);
    const u2 = lcg();
    return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
}
function transitModel(phase) {
    // Limb-darkened transit: smooth ingress/egress (a tenth of the duration each)
    // and a rounded bottom that is deepest at mid-transit.
    const depth = 0.012, center = 0.5, halfDur = 0.05, halfFlat = 0.04, limb = 0.15;
    const d = Math.abs(phase - center);
    if (d >= halfDur) return 1.0;
    const edgeDepth = depth * (1 - limb);
    if (d <= halfFlat) return 1.0 - depth * (1 - limb * (d / halfFlat) ** 2);
    const s = (halfDur - d) / (halfDur - halfFlat);
    return 1.0 - edgeDepth * s * s * (3 - 2 * s);
}
const data = Array.from({ length: 400 }, (_, i) => {
    const phase = i / 400;
    const model = transitModel(phase);
    const err = 0.0018 + lcg() * 0.0008;
    const flux = model + randn() * err;
    return {
        [TIME]: +(phase * ORBIT_DAYS).toFixed(6),
        [PERIOD]: ORBIT_DAYS,
        [FLUX]: +flux.toFixed(5),
        [FLUX_ERR]: +err.toFixed(5),
        [MODEL_FLUX]: +model.toFixed(5)
    };
});

// Plot: reads only data and the constants above
const PHASE = "Orbital Phase";  // derived by folding TIME on PERIOD
const rows = data
    .map((d) => ({ ...d, [PHASE]: (d[TIME] % d[PERIOD]) / d[PERIOD] }))
    .sort((a, b) => a[PHASE] - b[PHASE]);
const phases = rows.map((d) => d[PHASE]);
const step = phases.length > 1 ? (phases[phases.length - 1] - phases[0]) / (phases.length - 1) : 0;
const baseline = Math.max(...rows.map((d) => d[MODEL_FLUX]));
const bottom = Math.min(...rows.map((d) => d[MODEL_FLUX]));
const inTransit = rows.filter((d) => d[MODEL_FLUX] < baseline).map((d) => d[PHASE]);
const hasTransit = inTransit.length > 0;
const windowStart = hasTransit ? Math.min(...inTransit) - step : null;
const windowEnd = hasTransit ? Math.max(...inTransit) + step : null;
const depthPct = ((1 - bottom / baseline) * 100).toFixed(1);

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
    animation: false,
    color: t.palette,
    backgroundColor: "transparent",
    title: {
        text: "Astronomical Light Curve · lightcurve-transit · javascript · echarts · anyplot.ai",
        left: "center",
        top: 20,
        textStyle: { color: t.ink, fontSize: 22 }
    },
    tooltip: {
        trigger: "item",
        backgroundColor: t.elevatedBg,
        borderColor: t.grid,
        textStyle: { color: t.ink, fontSize: 16 },
        formatter: (p) =>
            p.seriesName + "<br/>" + PHASE + ": " + p.value[0].toFixed(3) +
            "<br/>" + FLUX + ": " + p.value[1].toFixed(4)
    },
    legend: {
        right: 40,
        top: 80,
        orient: "vertical",
        textStyle: { color: t.inkSoft, fontSize: 16 },
        itemGap: 20,
        backgroundColor: t.elevatedBg,
        borderColor: t.grid,
        borderWidth: 1,
        padding: [12, 16],
        itemWidth: 28,
        itemHeight: 14,
        data: [
            { name: "Photometry", icon: "circle" },
            { name: MODEL_FLUX, icon: "path://M0,0 L28,0 L28,2 L0,2 Z" }
        ]
    },
    grid: { left: 120, right: 230, top: 100, bottom: 90 },
    xAxis: {
        type: "value",
        name: PHASE,
        nameLocation: "middle",
        nameGap: 44,
        nameTextStyle: { color: t.ink, fontSize: 16 },
        min: Math.min(...phases),
        max: 1,
        axisLabel: { color: t.inkSoft, fontSize: 14 },
        axisLine: { lineStyle: { color: t.inkSoft } },
        axisTick: { lineStyle: { color: t.inkSoft } },
        splitLine: { show: false }
    },
    yAxis: {
        type: "value",
        name: FLUX,
        nameLocation: "middle",
        nameGap: 70,
        nameTextStyle: { color: t.ink, fontSize: 16 },
        scale: true,
        axisLabel: {
            color: t.inkSoft,
            fontSize: 14,
            formatter: (v) => v.toFixed(3)
        },
        axisLine: { lineStyle: { color: t.inkSoft } },
        axisTick: { lineStyle: { color: t.inkSoft } },
        splitLine: { lineStyle: { color: t.grid } }
    },
    series: [
        {
            // Shares the name "Photometry" with the scatter, so one legend click
            // hides or shows the points and their error bars together.
            type: "custom",
            name: "Photometry",
            silent: true,
            z: 2,
            itemStyle: { color: t.palette[0] },
            data: rows.map((d) => [d[PHASE], d[FLUX], d[FLUX_ERR]]),
            renderItem(params, api) {
                const cx = api.coord([api.value(0), api.value(1)]);
                const top = api.coord([api.value(0), api.value(1) + api.value(2)]);
                const bot = api.coord([api.value(0), api.value(1) - api.value(2)]);
                const cap = 3;
                const style = { stroke: t.palette[0], lineWidth: 1, opacity: 0.55 };
                return {
                    type: "group",
                    children: [
                        { type: "line", shape: { x1: cx[0], y1: top[1], x2: cx[0], y2: bot[1] }, style },
                        { type: "line", shape: { x1: cx[0] - cap, y1: top[1], x2: cx[0] + cap, y2: top[1] }, style },
                        { type: "line", shape: { x1: cx[0] - cap, y1: bot[1], x2: cx[0] + cap, y2: bot[1] }, style }
                    ]
                };
            }
        },
        {
            type: "scatter",
            name: "Photometry",
            data: rows.map((d) => [d[PHASE], d[FLUX]]),
            symbol: "circle",
            symbolSize: 5,
            itemStyle: { color: t.palette[0], opacity: 0.95 },
            z: 3,
            markArea: hasTransit ? {
                silent: true,
                z: 1,
                itemStyle: { color: t.inkSoft, opacity: 0.08 },
                label: {
                    show: true,
                    position: "insideTop",
                    formatter: "Transit Window",
                    color: t.inkSoft,
                    fontSize: 14
                },
                data: [[{ xAxis: windowStart }, { xAxis: windowEnd }]]
            } : undefined,
            markLine: hasTransit ? {
                silent: true,
                symbol: "none",
                lineStyle: { color: t.inkSoft, type: "dashed", width: 1, opacity: 0.5 },
                label: {
                    position: "insideStartTop",
                    formatter: `depth ≈ ${depthPct}%`,
                    color: t.inkSoft,
                    fontSize: 14
                },
                precision: 5,
                data: [{ yAxis: bottom }]
            } : undefined
        },
        {
            type: "line",
            name: MODEL_FLUX,
            data: rows.map((d) => [d[PHASE], d[MODEL_FLUX]]),
            symbol: "none",
            lineStyle: { color: t.palette[1], width: 2.5 },
            itemStyle: { color: t.palette[1] },
            z: 4
        }
    ]
});
