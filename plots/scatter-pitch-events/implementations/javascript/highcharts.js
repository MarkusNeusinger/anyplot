// anyplot.ai
// scatter-pitch-events: Soccer Pitch Event Map
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Deterministic LCG RNG (seed 42)
let _s = 42;
const rng = () => { _s = Math.imul(_s, 1664525) + 1013904223 | 0; return (_s >>> 0) / 4294967296; };

// Hex → rgba helper
const rgba = (hex, a) => {
    const r = parseInt(hex.slice(1, 3), 16);
    const g = parseInt(hex.slice(3, 5), 16);
    const b = parseInt(hex.slice(5, 7), 16);
    return `rgba(${r},${g},${b},${a})`;
};

// Constants: FIFA pitch dimensions (meters) and plot-type conventions
const PW = 105, PH = 68;
const PAD_Y = 1;                       // vertical breathing room around the pitch (m)
const GRASS_BG = '#2d5a27';            // semantic grass green, same in both themes
const PITCH_LINE = 'rgba(255,255,255,0.85)';
const MARK_LINE = 'rgba(255,255,255,0.65)';
const MARK_LW = 1.5;
const FADED_ALPHA = 0.22;              // fill opacity of unsuccessful events
const HEAD_LEN = 1.8, HEAD_ANGLE = Math.PI / 7;  // arrowhead size (m) and half-opening
// Per event type: marker symbol and radius (colors come from the Imprint palette in order)
const MARKER = {
    Pass: { symbol: 'circle', radius: 5 },
    Shot: { symbol: 'diamond', radius: 7 },
    Tackle: { symbol: 'triangle', radius: 6 },
    Interception: { symbol: 'square', radius: 5 },
};
const SUCCESS = "Successful";          // outcome value that gets a solid fill
const GOAL_Y = [30.34, 37.66];         // goal mouth between the posts (m)
const GOAL_INSET = 0.6;                // successful shots end this far inside the posts (m)
const FALLBACK_MARKER = { symbol: 'circle', radius: 5 };

// Columns: set these to your data's column names
const X = "x (m)";  // role: x
const Y = "y (m)";  // role: y
const EVENT = "Event type";  // role: event_type
const OUTCOME = "Outcome";  // role: outcome
const END_X = "End x (m)";  // role: end_x
const END_Y = "End y (m)";  // role: end_y

// --- Circle / arc point generators ---
const circlePts = (cx, cy, r, n = 60) =>
    Array.from({ length: n + 1 }, (_, i) => ({
        x: cx + r * Math.cos((i / n) * 2 * Math.PI),
        y: cy + r * Math.sin((i / n) * 2 * Math.PI)
    }));

const arcPts = (cx, cy, r, a0, a1, n = 24) =>
    Array.from({ length: n + 1 }, (_, i) => {
        const a = a0 + (i / n) * (a1 - a0);
        return { x: cx + r * Math.cos(a), y: cy + r * Math.sin(a) };
    });

// Arrow polyline: start → tip, then back along each wing of the head
const arrowPts = (x0, y0, x1, y1) => {
    const a = Math.atan2(y1 - y0, x1 - x0);
    const wing = s => ({ x: x1 - HEAD_LEN * Math.cos(a + s * HEAD_ANGLE), y: y1 - HEAD_LEN * Math.sin(a + s * HEAD_ANGLE) });
    return [{ x: x0, y: y0 }, { x: x1, y: y1 }, wing(1), { x: x1, y: y1 }, wing(-1)];
};

// Pitch markings: one list of segments, joined by nulls into a single line series
const pitchSegments = [
    // Outer boundary and halfway line
    [{ x: 0, y: 0 }, { x: PW, y: 0 }, { x: PW, y: PH }, { x: 0, y: PH }, { x: 0, y: 0 }],
    [{ x: PW / 2, y: 0 }, { x: PW / 2, y: PH }],
    // Center circle (r = 9.15 m) and center spot
    circlePts(PW / 2, PH / 2, 9.15),
    circlePts(PW / 2, PH / 2, 0.6, 12),
    // Penalty areas (16.5 m deep, 40.32 m wide)
    [{ x: 0, y: 13.84 }, { x: 16.5, y: 13.84 }, { x: 16.5, y: 54.16 }, { x: 0, y: 54.16 }],
    [{ x: PW, y: 13.84 }, { x: 88.5, y: 13.84 }, { x: 88.5, y: 54.16 }, { x: PW, y: 54.16 }],
    // Goal areas (5.5 m deep, 18.32 m wide)
    [{ x: 0, y: 24.84 }, { x: 5.5, y: 24.84 }, { x: 5.5, y: 43.16 }, { x: 0, y: 43.16 }],
    [{ x: PW, y: 24.84 }, { x: 99.5, y: 24.84 }, { x: 99.5, y: 43.16 }, { x: PW, y: 43.16 }],
    // Penalty spots (11 m from each goal line)
    circlePts(11, PH / 2, 0.6, 12),
    circlePts(94, PH / 2, 0.6, 12),
    // Penalty arcs: the parts of the r = 9.15 m circles outside each penalty area
    arcPts(11, PH / 2, 9.15, -Math.acos(5.5 / 9.15), Math.acos(5.5 / 9.15)),
    arcPts(94, PH / 2, 9.15, Math.PI - Math.acos(5.5 / 9.15), Math.PI + Math.acos(5.5 / 9.15)),
    // Corner arcs (r = 1 m, quarter circles facing the pitch interior)
    arcPts(0, 0, 1, 0, Math.PI / 2),
    arcPts(PW, 0, 1, Math.PI / 2, Math.PI),
    arcPts(0, PH, 1, -Math.PI / 2, 0),
    arcPts(PW, PH, 1, Math.PI, 3 * Math.PI / 2),
    // Goals (2 m deep, 7.32 m wide, centered at y = 34)
    [{ x: 0, y: 30.34 }, { x: -2, y: 30.34 }, { x: -2, y: 37.66 }, { x: 0, y: 37.66 }],
    [{ x: PW, y: 30.34 }, { x: PW + 2, y: 30.34 }, { x: PW + 2, y: 37.66 }, { x: PW, y: 37.66 }],
];
const pitchLines = pitchSegments.flatMap((seg, i) => (i ? [null, ...seg] : seg));

// Data: replace this block with your own events, one object per row
const row = (type, x, y, suc, ex = null, ey = null) =>
    ({ [X]: x, [Y]: y, [EVENT]: type, [OUTCOME]: suc ? SUCCESS : "Unsuccessful", [END_X]: ex, [END_Y]: ey });

// Passes: spread across the full pitch, end point 5-20 m away
const passRows = Array.from({ length: 70 }, () => ({ x: 5 + rng() * 90, y: 2 + rng() * 64, suc: rng() > 0.28 })).map(p => {
    const dx = (rng() * 0.6 + 0.25) * 22 * (rng() > 0.3 ? 1 : -1);
    const dy = (rng() - 0.5) * 14;
    return row("Pass", p.x, p.y, p.suc, Math.min(104, Math.max(1, p.x + dx)), Math.min(67, Math.max(1, p.y + dy)));
});

// Shots: concentrated in the attacking third, arrow points toward the goal mouth
const shotRows = Array.from({ length: 20 }, () => ({ x: 72 + rng() * 28, y: 12 + rng() * 44, suc: rng() > 0.72 })).map(s => {
    const goalY = 27 + rng() * 14;
    const dx = PW - s.x, dy = goalY - s.y;
    const dist = Math.sqrt(dx * dx + dy * dy);
    const tLen = Math.min(dist * 0.65, 14);
    // A successful shot ends on the goal line between the posts; the others stop short
    if (s.suc) return row("Shot", s.x, s.y, true, PW, Math.min(GOAL_Y[1] - GOAL_INSET, Math.max(GOAL_Y[0] + GOAL_INSET, goalY)));
    return row("Shot", s.x, s.y, false, s.x + (dx / dist) * tLen, s.y + (dy / dist) * tLen);
});

// Tackles: mid-field to defensive third
const tackleRows = Array.from({ length: 28 }, () => ({ x: 10 + rng() * 80, y: 3 + rng() * 62, suc: rng() > 0.42 }))
    .map(e => row("Tackle", e.x, e.y, e.suc));

// Interceptions: mid-field zone
const interceptionRows = Array.from({ length: 22 }, () => ({ x: 15 + rng() * 70, y: 3 + rng() * 62, suc: rng() > 0.25 }))
    .map(e => row("Interception", e.x, e.y, e.suc));

const data = [...passRows, ...shotRows, ...tackleRows, ...interceptionRows];

// Plot: reads only data and the constants above
const types = [...new Set(data.map(d => d[EVENT]))];
const color = Object.fromEntries(types.map((ty, i) => [ty, t.palette[i % t.palette.length]]));
const arrowTypes = types.filter(ty => data.some(d => d[EVENT] === ty && d[END_X] != null));
const arrowData = (ty, ok) => {
    const out = [];
    data.filter(d => d[EVENT] === ty && d[END_X] != null && (d[OUTCOME] === SUCCESS) === ok)
        .forEach(d => { if (out.length) out.push(null); out.push(...arrowPts(d[X], d[Y], d[END_X], d[END_Y])); });
    return out;
};

// X-axis padding to maintain the pitch aspect ratio (equal px per meter on both axes)
// Plot area CSS: (1600 - 80) x (900 - 124) px, from the chart margins below
const MARGIN = [60, 40, 64, 40];
const X_PAD = (((1600 - MARGIN[1] - MARGIN[3]) / ((900 - MARGIN[0] - MARGIN[2]) / (PH + 2 * PAD_Y))) - PW) / 2;

Highcharts.chart("container", {
    palette: { colorScheme: t.theme },
    chart: {
        type: "scatter",
        backgroundColor: "transparent",
        plotBackgroundColor: GRASS_BG,
        animation: false,
        style: { fontFamily: "inherit" },
        margin: MARGIN,
    },
    credits: { enabled: false },
    colors: t.palette,
    title: {
        text: "scatter-pitch-events · javascript · highcharts · anyplot.ai",
        style: { color: t.ink, fontSize: "22px", fontWeight: "600" }
    },
    subtitle: {
        text: "Filled = successful · Faded = unsuccessful · Arrows show pass/shot direction · Attacking direction →",
        style: { color: t.inkSoft, fontSize: "15px" }
    },
    xAxis: {
        min: -X_PAD, max: PW + X_PAD, startOnTick: false, endOnTick: false,
        lineWidth: 0, tickWidth: 0, gridLineWidth: 0,
        labels: { enabled: false },
        title: { text: null },
    },
    yAxis: {
        min: -PAD_Y, max: PH + PAD_Y, startOnTick: false, endOnTick: false,
        lineWidth: 0, tickWidth: 0, gridLineWidth: 0,
        labels: { enabled: false },
        title: { text: null },
    },
    legend: {
        enabled: true,
        align: 'center',
        verticalAlign: 'bottom',
        layout: 'horizontal',
        itemStyle: { color: t.inkSoft, fontSize: "14px" },
        itemHoverStyle: { color: t.ink },
        backgroundColor: t.elevatedBg,
        borderColor: t.grid,
        borderWidth: 1,
        borderRadius: 4,
        padding: 8,
    },
    tooltip: {
        backgroundColor: t.elevatedBg,
        borderColor: t.grid,
        style: { color: t.ink, fontSize: "14px" },
        formatter() {
            const ok = this.point.options.custom.outcome === SUCCESS;
            return `${this.series.name}, ${ok ? "successful" : "unsuccessful"}: x ${this.x.toFixed(1)} m, y ${this.y.toFixed(1)} m`;
        },
    },
    plotOptions: {
        series: { animation: false, states: { inactive: { enabled: false } } },
        scatter: {
            marker: { states: { hover: { enabled: false } } },
            marker: { lineWidth: MARK_LW, lineColor: MARK_LINE },
        },
        line: {
            enableMouseTracking: false,
            marker: { enabled: false },
            connectNulls: false,
            cropThreshold: Infinity,
        },
    },
    series: [
        // Pitch markings (white lines on grass)
        {
            type: 'line', name: '_pitch',
            data: pitchLines,
            color: PITCH_LINE, lineWidth: 1.5,
            showInLegend: false, zIndex: 1,
        },
        // Event markers: one scatter series per type, outcome encoded in the fill
        ...types.map(ty => ({
            type: 'scatter', name: ty, id: ty,
            data: data.filter(d => d[EVENT] === ty).map(d => ({
                x: d[X], y: d[Y],
                custom: { outcome: d[OUTCOME] },
                marker: { fillColor: d[OUTCOME] === SUCCESS ? color[ty] : rgba(color[ty], FADED_ALPHA) },
            })),
            color: color[ty],
            marker: { symbol: (MARKER[ty] || FALLBACK_MARKER).symbol, radius: (MARKER[ty] || FALLBACK_MARKER).radius, lineColor: MARK_LINE, lineWidth: MARK_LW },
            zIndex: 4,
        })),
        // Direction arrows, linked to their marker series so a legend click hides both (shaft + arrowhead) for every pass and shot; unsuccessful ones faded
        ...arrowTypes.flatMap(ty => [true, false].map(ok => ({
            type: 'line', name: `_${ty}Arrows${ok ? 'Ok' : 'Miss'}`,
            data: arrowData(ty, ok),
            color: rgba(color[ty], ok ? 0.65 : 0.35), lineWidth: 1.5,
            showInLegend: false, linkedTo: ty, zIndex: 2,
        }))),
    ],
});
