// anyplot.ai
// slope-basic: Basic Slope Chart (Slopegraph)
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const ENTITY = "Product";  // role: entity
const VALUE_START = "Survey Wave 1";  // role: value_start
const VALUE_END = "Survey Wave 2";  // role: value_end
const SCORE_TITLE = "Customer Satisfaction Score (0–100)";

// Data: replace this block with your own records, one object per row
const data = [
    { [ENTITY]: "CloudSync",  [VALUE_START]: 62, [VALUE_END]: 78 },
    { [ENTITY]: "DataVault",  [VALUE_START]: 88, [VALUE_END]: 91 },
    { [ENTITY]: "PixelPro",   [VALUE_START]: 74, [VALUE_END]: 65 },
    { [ENTITY]: "NetGuard",   [VALUE_START]: 55, [VALUE_END]: 72 },
    { [ENTITY]: "FlowStream", [VALUE_START]: 80, [VALUE_END]: 76 },
    { [ENTITY]: "Corewillow", [VALUE_START]: 69, [VALUE_END]: 84 },
    { [ENTITY]: "ByteWave",   [VALUE_START]: 91, [VALUE_END]: 88 },
    { [ENTITY]: "Gridmallow", [VALUE_START]: 58, [VALUE_END]: 61 },
    { [ENTITY]: "LinkHub",    [VALUE_START]: 77, [VALUE_END]: 59 },
    { [ENTITY]: "TaskFlow",   [VALUE_START]: 66, [VALUE_END]: 82 },
];

// Plot: reads only data and the constants above
const INCREASE = t.palette[0]; // brand green — gain
const DECREASE = t.palette[4]; // matte red — loss
const FLAT = t.muted;

const lineOf = (d) => (d[VALUE_END] > d[VALUE_START] ? INCREASE : d[VALUE_END] < d[VALUE_START] ? DECREASE : FLAT);

// Tighten the y-domain to the data band, padded by 5 points.
const scores = data.flatMap((d) => [d[VALUE_START], d[VALUE_END]]).filter((v) => v != null);
const yMin = Math.floor(Math.min(...scores) - 5);
const yMax = Math.ceil(Math.max(...scores) + 5);

// Endpoint labels within NUDGE_GAP score points of a neighbor at the same
// wave are nudged apart vertically (label only, marker stays at its value).
const NUDGE_GAP = 3;
const NUDGE_PX = 6;
const labelNudges = (column) => {
    const sorted = [...data].sort((a, b) => a[column] - b[column]);
    const nudge = new Map(data.map((d) => [d[ENTITY], 0]));
    for (let i = 1; i < sorted.length; i++) {
        const lo = sorted[i - 1];
        const hi = sorted[i];
        if (hi[column] - lo[column] <= NUDGE_GAP) {
            nudge.set(lo[ENTITY], nudge.get(lo[ENTITY]) + NUDGE_PX);
            nudge.set(hi[ENTITY], nudge.get(hi[ENTITY]) - NUDGE_PX);
        }
    }
    return nudge;
};
const startNudge = labelNudges(VALUE_START);
const endNudge = labelNudges(VALUE_END);

Highcharts.chart("container", {
    palette: { colorScheme: t.theme },
    chart: {
        type: "line",
        backgroundColor: "transparent",
        animation: false,
        style: { fontFamily: "inherit" },
        marginLeft: 90,
        marginRight: 40,
    },
    credits: { enabled: false },
    colors: t.palette,
    title: {
        text: "slope-basic · javascript · highcharts · anyplot.ai",
        style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
    },
    xAxis: {
        tickPositions: [0, 1],
        labels: { formatter() { return [VALUE_START, VALUE_END][this.value]; }, style: { color: t.inkSoft, fontSize: "14px" } },
        lineColor: t.inkSoft,
        tickColor: t.inkSoft,
        gridLineWidth: 0,
        startOnTick: false,
        endOnTick: false,
        min: -0.16,
        max: 1.16,
    },
    yAxis: {
        title: { text: SCORE_TITLE, style: { color: t.inkSoft, fontSize: "16px" } },
        min: yMin,
        max: yMax,
        startOnTick: false,
        endOnTick: false,
        gridLineWidth: 0,
        lineColor: t.inkSoft,
        tickColor: t.inkSoft,
        labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    },
    legend: {
        enabled: true,
        align: "center",
        verticalAlign: "bottom",
        itemStyle: { color: t.inkSoft, fontSize: "14px", fontWeight: "normal" },
        itemHoverStyle: { color: t.ink },
    },
    tooltip: {
        headerFormat: "",
        pointFormat: "<b>{point.custom.entity}, {point.custom.wave}</b>: {point.y}",
        backgroundColor: t.elevatedBg,
        borderColor: t.inkSoft,
        style: { color: t.ink, fontSize: "13px" },
    },
    plotOptions: {
        series: {
            animation: false,
            marker: { enabled: true, radius: 5, symbol: "circle" },
            lineWidth: 2,
            dataLabels: {
                enabled: true,
                crop: false,
                overflow: "allow",
                style: { fontSize: "14px", fontWeight: "normal", textOutline: "none" },
            },
        },
    },
    series: [
        // Legend-only entries; the product lines below stay out of the legend
        // because color carries the direction.
        { name: "Improved", type: "line", color: INCREASE, data: [], marker: { enabled: true }, enableMouseTracking: false },
        { name: "Declined", type: "line", color: DECREASE, data: [], marker: { enabled: true }, enableMouseTracking: false },
        ...data.map((d) => ({
            name: d[ENTITY],
            showInLegend: false,
            color: lineOf(d),
            data: [
                {
                    x: 0,
                    y: d[VALUE_START],
                    custom: { entity: d[ENTITY], wave: VALUE_START },
                    dataLabels: {
                        align: "right",
                        x: -12,
                        y: startNudge.get(d[ENTITY]),
                        color: t.inkSoft,
                        format: `${d[ENTITY]} · ${d[VALUE_START]}`,
                    },
                },
                {
                    x: 1,
                    y: d[VALUE_END],
                    custom: { entity: d[ENTITY], wave: VALUE_END },
                    dataLabels: {
                        align: "left",
                        x: 12,
                        y: endNudge.get(d[ENTITY]),
                        color: t.inkSoft,
                        format: `${d[VALUE_END]} · ${d[ENTITY]}`,
                    },
                },
            ],
        })),
    ],
});
